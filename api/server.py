from fastapi import Body, Depends, FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from api import config, speech
from api.auth import require_key
from api.mcp import handle_rpc
from engine import audio_store

app = FastAPI()
protected = [Depends(require_key)]


class SpeechRequest(BaseModel):
    text: str
    voice: str
    speed: float = 1.0


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/voices", dependencies=protected)
def voices():
    return speech.list_voices()


@app.post("/api/speech", dependencies=protected)
def create_speech(body: SpeechRequest):
    try:
        return speech.create_speech(body.text, body.voice, body.speed)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.get("/api/audio/{audio_id}", dependencies=protected)
def get_audio(audio_id: str):
    try:
        path = audio_store.path_for(config.AUDIO_DIR, audio_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Audio not found or expired")
    return FileResponse(path, media_type="audio/wav", filename=f"{audio_id}.wav")


@app.post("/mcp", dependencies=protected)
def mcp(message: dict = Body(...)):
    reply = handle_rpc(message)
    if reply is None:
        return Response(status_code=202)
    return reply


# Mounted last so it never shadows the routes above.
app.mount("/", StaticFiles(directory="web", html=True), name="web")
