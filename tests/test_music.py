import unittest

from chat_processor import answer
from music_theory import MODES, SCALES, chord, field, interval, note, pitch, scale
from practice import BANKS, TOPICS, check, public_question, select_questions


class TheoryTests(unittest.TestCase):
    def test_portuguese_and_accidentals(self):
        for text, expected in [("Dó", "C"), ("sol♯", "G#"), ("Si♭", "Bb"), ("Bb", "Bb")]:
            self.assertEqual(note(text), expected)
        with self.assertRaises(ValueError):
            note("H")

    def test_scale_notes(self):
        self.assertEqual(scale("D", "maior"), "D E F# G A B C#".split())
        self.assertEqual(scale("F", "maior"), "F G A Bb C D E".split())
        self.assertEqual(scale("A", "menor natural"), list("ABCDEFG"))
        self.assertEqual(scale("F#", "maior")[-1], "E#")

    def test_modes_keep_letters_and_semitones(self):
        for root in ("C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"):
            for mode, steps in (SCALES | MODES).items():
                notes = scale(root, mode)
                self.assertEqual(len({n[0] for n in notes}), 7)
                self.assertEqual(tuple((pitch(n) - pitch(root)) % 12 for n in notes), steps)

    def test_chord_spelling(self):
        self.assertEqual(chord("Bb", "menor"), ("Bbm", ["Bb", "Db", "F"]))
        self.assertEqual(chord("G", "dominante com sétima"), ("G7", ["G", "B", "D", "F"]))

    def test_intervals_use_both_letter_and_pitch(self):
        self.assertEqual(interval("C", "F#"), ("4ª aumentada", 6))
        self.assertEqual(interval("C", "Gb"), ("5ª diminuta", 6))
        self.assertEqual(interval("B", "D"), ("3ª menor", 3))
        self.assertEqual(interval("E", "E"), ("Uníssono", 0))

    def test_harmonic_fields(self):
        major = field("C", "maior")
        minor = field("A", "menor natural")
        self.assertEqual([d["cifra"] for d in major], "C Dm Em F G Am Bdim".split())
        self.assertEqual([d["grau"] for d in minor], "i ii° III iv v VI VII".split())
        self.assertEqual(minor[-1]["nome"], "Subtônica")
        self.assertEqual(minor[4]["cifra"], "Em")

    def test_tutor(self):
        for question, text in [
            ("Qual o intervalo entre dó e mi?", "3ª maior"),
            ("Escala de Si bemol maior", "Bb · C · D · Eb"),
            ("campo harmonico de Am", "ii° · Bdim"),
            ("Como formar o acorde de F#m?", "F# · A · C#"),
            ("modo dórico de Ré", "D · E · F · G · A · B · C"),
            ("cadência plagal", "subdominante"),
            ("função harmônica V na tonalidade menor", "Em"),
            ("assunto desconhecido", "Tente"),
        ]:
            with self.subTest(question=question):
                self.assertIn(text, answer(question))


class ExercisesTests(unittest.TestCase):
    def test_every_choice_in_every_bank(self):
        for level, bank in BANKS.items():
            for i, question in enumerate(bank):
                item = public_question(level, i)
                with self.subTest(key=item["id"]):
                    self.assertFalse({"resposta", "explicacao", "comparar"} & item.keys())
                    options = item["opcoes"]
                    self.assertEqual(len(options), len(set(options)))
                    self.assertGreaterEqual(len(options), 2)
                    self.assertIn(question.answer, options)
                    for option in options:
                        result = check(item["id"], option)
                        self.assertEqual(result["acertou"], question.answer == option)
                        self.assertTrue(result["explicacao"])

    def test_seed_and_no_duplicates(self):
        for topic in (*TOPICS, "misto"):
            for level in BANKS:
                items = select_questions(topic, level, 8, 42)
                self.assertEqual(items, select_questions(topic, level, 8, 42))
                self.assertEqual(len({i["id"] for i in items}), 8)
                if topic == "misto":
                    self.assertEqual({i["tipo"] for i in items}, set(TOPICS))

    def test_ear_training_preserves_bass(self):
        for item in select_questions("ouvido", "intermediario", 8, 1):
            result = check(item["id"], item["opcoes"][0])
            bass = item["som"][0]
            self.assertEqual(result["comparar"]["maior"], [bass, bass+4, bass+7])
            self.assertEqual(result["comparar"]["menor"], [bass, bass+3, bass+7])
            self.assertEqual(result["comparar"][result["resposta"]], list(item["som"]))
