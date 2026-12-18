import io
import unittest
import wave

import numpy as np
from fastapi.testclient import TestClient

from audio_analysis import RATE, estimate_tempo
from audio_player import AudioPlayer
from main import app

client = TestClient(app)


def wav(samples):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", "NONE"))
        out.writeframes((samples * 32767).astype("<i2").tobytes())
    return buf.getvalue()


def analyze(data):
    return client.post("/analisar_audio", files={"file": ("test.wav", data, "audio/wav")})


class ApiTests(unittest.TestCase):
    def test_page_and_resources(self):
        for path in ["/", "/static/style.css", "/static/app.js", "/licoes"]:
            self.assertEqual(client.get(path).status_code, 200)

    def test_session_and_grading(self):
        params = {"tipo": "campo", "nivel": "intermediario", "semente": 15}
        data = client.post("/treino", json=params).json()
        self.assertEqual(len(data["questoes"]), 5)
        self.assertEqual(client.post("/treino", json=params).json(), data)
        item = data["questoes"][0]
        self.assertNotIn("resposta", item)
        scores = [client.post("/corrigir", json={"id": item["id"], "resposta": opt}).json()
                  for opt in item["opcoes"]]
        self.assertEqual(sum(s["acertou"] for s in scores), 1)

    def test_bad_requests(self):
        for path, data in [("/treino", {"tipo": "inválido"}), ("/treino", {"quantidade": 0}),
                           ("/treino", {"nivel": "x"}), ("/perguntar", {"texto": " "}),
                           ("/corrigir", {"id": "basico-1", "resposta": "x"}),
                           ("/corrigir", {"id": "basico-990000", "resposta": "x"}),
                           ("/tocar_nota", {"note": "H?"})]:
            self.assertEqual(client.post(path, json=data).status_code, 422)

    def test_single_exercise_and_query(self):
        question = client.post("/gerar_exercicio", json={"tipo": "chord"}).json()
        self.assertEqual(question["exercicio"]["tipo"], "acordes")
        response = client.post("/perguntar", json={"texto": "Acorde de Cm"}).json()
        self.assertIn("C · Eb · G", response["resposta"])

    def test_note_endpoint(self):
        url = client.post("/tocar_nota", json={"note": "C#", "duration": .1}).json()["audio_url"]
        sound = client.get(url)
        self.assertEqual(sound.headers["content-type"], "audio/wav")
        with wave.open(io.BytesIO(sound.content)) as audio:
            self.assertEqual(audio.getnframes(), 4410)
        self.assertEqual(client.get("/audio/note?note=A&duration=0.001").status_code, 200)
        self.assertEqual(AudioPlayer().note_to_freq("A", 4), 440)

    def test_invalid_audio(self):
        for data in (b"", b"bad", wav(np.zeros(RATE)), wav(np.ones(RATE//2)),
                     wav(np.zeros(61 * RATE)), wav(np.zeros(RATE))[:-80]):
            self.assertEqual(analyze(data).status_code, 422)

    def test_single_tone_is_not_a_key(self):
        result = analyze(AudioPlayer().synthesize_note("A", 4, 2)).json()["analise"]
        self.assertEqual(max(result["croma"], key=result["croma"].get), "A")
        self.assertIsNone(result["tonalidade_global"])
        self.assertIsNone(result["tempo"])
        self.assertEqual(result["acordes_globais_detectados"], [])
        self.assertEqual(len(result["forma_onda"]), 160)

    def test_isolated_triad(self):
        t = np.arange(4 * RATE) / RATE
        signals = [np.sin(2*np.pi*f*t) for f in (261.626, 329.628, 391.995)]
        result = analyze(wav(sum(signals) / 4)).json()["analise"]
        self.assertEqual(result["acordes_globais_detectados"][0], "C")
        self.assertTrue(result["analise_segmentada"])

    def test_regular_impulses(self):
        impulse = np.zeros(4 * RATE)
        impulse[RATE//4::RATE//2] = 1
        self.assertAlmostEqual(estimate_tempo(impulse), 120, delta=1)
