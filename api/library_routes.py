"""HTTP routes for the library and for signed downloads."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from api import downloads, library
from api.auth import require_key
from engine import audio_store

router = APIRouter()
protected = [Depends(require_key)]


class SaveRequest(BaseModel):
    audio_id: str
    title: str | None = None
    tags: list[str] | None = None
    notes: str | None = None


class UpdateRequest(BaseModel):
    title: str | None = None
    tags: list[str] | None = None
    notes: str | None = None


class ExportRequest(BaseModel):
    id: str
    inline_base64: bool = False


def call(function, *args):
    try:
        return function(*args)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


def audio_response(ref):
    path, filename, _ = call(library.locate, ref)
    return FileResponse(path, media_type=audio_store.media_type(path), filename=filename)


@router.post("/api/library", dependencies=protected)
def save_to_library(body: SaveRequest):
    return call(library.save_item, body.audio_id, body.title, body.tags, body.notes)


@router.get("/api/library", dependencies=protected)
def list_library(query: str | None = None, tag: str | None = None, limit: int = 50):
    return call(library.list_items, query, tag, limit)


@router.post("/api/library/export", dependencies=protected)
def export_audio(body: ExportRequest):
    return call(library.export_audio, body.id, body.inline_base64)


@router.get("/api/library/{item_id}", dependencies=protected)
def get_library_item(item_id: str):
    return call(library.get_item, item_id)


@router.patch("/api/library/{item_id}", dependencies=protected)
def update_library_item(item_id: str, body: UpdateRequest):
    return call(library.update_item, item_id, body.title, body.tags, body.notes)


@router.get("/api/library/{item_id}/audio", dependencies=protected)
def library_audio(item_id: str):
    return audio_response(item_id)


@router.delete("/api/library/{item_id}", dependencies=protected)
def delete_library_item(item_id: str):
    return call(library.delete_item, item_id)


@router.get("/download/{ref}")
def download(ref: str, expires: int, sig: str):
    # No access key here: the signature is the credential, so another service can fetch the file.
    if not downloads.verify(ref, expires, sig):
        raise HTTPException(status_code=403, detail="Link is invalid or has expired")
    return audio_response(ref)
