from fastapi import Body, Depends, FastAPI, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from api import config, editing, library_routes, providers, server_status, speech, transcription
from api.auth import require_key
from api.mcp import handle_rpc
from api.rate_limit import RateLimitError
from engine import audio_store

app = FastAPI()
protected = [Depends(require_key)]


class SpeechRequest(BaseModel):
    text: str
    voice: str
    speed: float = 1.0


class PreviewRequest(BaseModel):
    voice: str


class EditRequest(BaseModel):
    audio_ids: list[str]
    start: float | None = None
    end: float | None = None
    gain_db: float = 0.0
    format: str = "wav"


async def read_upload(request: Request):
    # shortcut: chunked uploads skip this early size check, the validators still enforce the limit
    if int(request.headers.get("content-length") or 0) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Audio file is too large")
    return await request.body()


@app.middleware("http")
async def revalidate_pages(request: Request, call_next):
    response = await call_next(request)
    # Pages and scripts change with every deploy, so make browsers re-check them instead of reusing old copies.
    if not request.url.path.startswith(("/api/", "/download/", "/mcp")):
        response.headers["Cache-Control"] = "no-cache"
    return response


@app.exception_handler(RateLimitError)
def rate_limited(request: Request, error: RateLimitError):
    return JSONResponse(status_code=429, content={"detail": str(error)})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/status", dependencies=protected)
def status():
    return server_status.get_status()


@app.get("/api/providers", dependencies=protected)
def provider_health():
    return providers.health()


@app.get("/api/voices", dependencies=protected)
def voices(language: str | None = None):
    return speech.list_voices(language)


@app.post("/api/voices/preview", dependencies=protected)
def preview_voice(body: PreviewRequest):
    try:
        return speech.preview_voice(body.voice)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/api/speech", dependencies=protected)
def create_speech(body: SpeechRequest):
    try:
        return speech.create_speech(body.text, body.voice, body.speed)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/api/audio", dependencies=protected)
async def upload_audio(request: Request):
    data = await read_upload(request)
    try:
        return await run_in_threadpool(editing.upload_audio, data)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.get("/api/audio/{audio_id}", dependencies=protected)
def get_audio(audio_id: str):
    try:
        path = audio_store.path_for(config.AUDIO_DIR, audio_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Audio not found or expired")
    return FileResponse(path, media_type=audio_store.media_type(path), filename=path.name)


@app.post("/api/edit", dependencies=protected)
def edit_audio(body: EditRequest):
    try:
        return editing.edit_audio(body.audio_ids, body.start, body.end, body.gain_db, body.format)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/api/transcribe", dependencies=protected)
async def transcribe(request: Request, language: str | None = None):
    data = await read_upload(request)
    try:
        return await run_in_threadpool(transcription.transcribe_audio, data, language)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/mcp", dependencies=protected)
def mcp(message: dict = Body(...)):
    reply = handle_rpc(message)
    if reply is None:
        return Response(status_code=202)
    return reply


app.include_router(library_routes.router)

# Mounted last so it never shadows the routes above.
app.mount("/", StaticFiles(directory="web", html=True), name="web")
