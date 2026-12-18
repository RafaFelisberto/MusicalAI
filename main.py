from pathlib import Path
from urllib.parse import urlencode

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from audio_analysis import AudioAnalyzer
from audio_player import AudioPlayer, router
from chat_processor import answer
from practice import BANKS, TOPICS, check, select_questions

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="MusicalAI")
app.include_router(router)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
analyzer = AudioAnalyzer()


class Pergunta(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    texto: str = Field(min_length=1, max_length=240)


class Treino(BaseModel):
    tipo: str = "misto"
    nivel: str = "basico"
    quantidade: int = Field(default=5, ge=1, le=8)
    semente: int | None = Field(default=None, ge=0, le=2**32 - 1)


class Tentativa(BaseModel):
    id: str = Field(max_length=40)
    resposta: str = Field(max_length=300)


class Nota(BaseModel):
    note: str = Field(min_length=1, max_length=5)
    octave: int = Field(default=4, ge=0, le=8)
    duration: float = Field(default=1, ge=.05, le=10)


@app.get("/")
def home():
    return FileResponse(ROOT / "index.html")


@app.get("/licoes")
def lessons():
    return {key: dict(titulo=title, resumo=body) for key, (title, body) in TOPICS.items()}


def questions(request):
    aliases = {"interval": "intervalos", "chord": "acordes", "scale": "escalas",
               "cadence": "cadencias", "mode": "modos", "progression": "campo"}
    topic = aliases.get(request.tipo, request.tipo)
    if (topic not in TOPICS and topic != "misto") or request.nivel not in BANKS:
        raise HTTPException(422, "Tema ou nível inválido.")
    return select_questions(topic, request.nivel, request.quantidade, request.semente)


@app.post("/treino")
def treino(request: Treino):
    return {"questoes": questions(request)}


@app.post("/gerar_exercicio")
def exercise(request: Treino):
    return {"sucesso": True, "exercicio": questions(request)[0]}


@app.post("/corrigir")
def grade(request: Tentativa):
    try:
        return check(request.id, request.resposta)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.post("/perguntar")
def ask(request: Pergunta):
    try:
        return {"resposta": answer(request.texto)}
    except ValueError as exc:
        return {"resposta": str(exc)}


@app.post("/tocar_nota")
def play(request: Nota):
    try:
        AudioPlayer().note_to_freq(request.note, request.octave)
    except ValueError as exc:
        raise HTTPException(422, "Nota inválida.") from exc
    return {"sucesso": True, "audio_url": "/audio/note?" + urlencode(request.model_dump())}


@app.post("/analisar_audio")
def analyze(file: UploadFile):
    if file.size and file.size > 12 * 1024 * 1024:
        raise HTTPException(413, "Arquivo maior que 12 MB.")
    try:
        return {"sucesso": True, "analise": analyzer.analyze_audio_file(file.file)}
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
