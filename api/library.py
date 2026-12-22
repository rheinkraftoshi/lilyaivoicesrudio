"""The voice library: saved audio with titles and tags, and export to other services."""
import base64
import re
from datetime import datetime, timezone
from pathlib import Path

from api import config, downloads
from engine import audio_edit, audio_store
from engine import library as store

MAX_TAGS = 10
MAX_TAG_LENGTH = 32
MAX_TITLE_LENGTH = 120
MAX_NOTES_LENGTH = 500
SAVEABLE = tuple(f".{name}" for name in store.FORMATS)
NOT_DURABLE = (
    "No persistent disk was detected, so library items are lost when the service restarts. "
    "Export anything you need to keep to a storage service."
)


def _persistent():
    # shortcut: a mounted disk (such as a Render disk) somewhere above the library folder counts as durable
    directory = Path(config.LIBRARY_DIR).resolve()
    return any(path.is_mount() for path in [directory, *directory.parents] if str(path) != "/")


def _require_id(value, name):
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} is required")
    return value


def _clean_title(title, source):
    title = str(title or "").strip() or str(source.get("text") or "").strip()[:60] or "Untitled"
    if len(title) > MAX_TITLE_LENGTH:
        raise ValueError(f"title is longer than {MAX_TITLE_LENGTH} characters")
    return title


def _clean_tags(tags):
    if tags is None:
        return []
    if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
        raise ValueError("tags must be a list of text")
    cleaned = list(dict.fromkeys(tag.strip().lower() for tag in tags if tag.strip()))
    if len(cleaned) > MAX_TAGS:
        raise ValueError(f"at most {MAX_TAGS} tags are allowed")
    if any(len(tag) > MAX_TAG_LENGTH for tag in cleaned):
        raise ValueError(f"a tag is longer than {MAX_TAG_LENGTH} characters")
    return cleaned


def _clean_notes(notes):
    notes = str(notes or "").strip()
    if len(notes) > MAX_NOTES_LENGTH:
        raise ValueError(f"notes are longer than {MAX_NOTES_LENGTH} characters")
    return notes


def _summary(record):
    keys = ("id", "title", "tags", "created_at", "duration", "format", "size_bytes")
    return {**{key: record.get(key) for key in keys}, "voice": (record.get("source") or {}).get("voice")}


def _slug(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60] or "audio"


def storage_info():
    return {"items": store.count(config.LIBRARY_DIR), "max_items": config.MAX_LIBRARY_ITEMS, "persistent": _persistent()}


def save_item(audio_id, title=None, tags=None, notes=None):
    """Copy generated or edited audio from the temporary store into the library."""
    path = audio_store.path_for(config.AUDIO_DIR, _require_id(audio_id, "audio_id"))
    if path.suffix not in SAVEABLE:
        raise ValueError("Only generated or edited audio (wav, mp3, ogg) can be saved; run uploads through edit_audio first")
    source = audio_store.read_meta(config.AUDIO_DIR, audio_id)
    meta = {
        "title": _clean_title(title, source),
        "tags": _clean_tags(tags),
        "notes": _clean_notes(notes),
        "source": source,
    }
    if store.count(config.LIBRARY_DIR) >= config.MAX_LIBRARY_ITEMS:
        raise ValueError(f"The library is full ({config.MAX_LIBRARY_ITEMS} items); delete some first")
    record = store.add(config.LIBRARY_DIR, path, {**meta, "duration": audio_edit.probe_duration(path)})
    return record if _persistent() else {**record, "warning": NOT_DURABLE}


def list_items(query=None, tag=None, limit=50):
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("limit must be a whole number")
    if not 1 <= limit <= 200:
        raise ValueError("limit must be between 1 and 200")
    records = store.list_items(config.LIBRARY_DIR)
    wanted_tag = str(tag or "").strip().lower()
    if wanted_tag:
        records = [record for record in records if wanted_tag in record.get("tags", [])]
    text = str(query or "").strip().lower()
    if text:
        records = [record for record in records if text in _searchable(record)]
    return [_summary(record) for record in records[:limit]]


def _searchable(record):
    parts = [record.get("title", ""), record.get("notes", ""), " ".join(record.get("tags", []))]
    parts.append((record.get("source") or {}).get("text", ""))
    return " ".join(str(part) for part in parts).lower()


def get_item(item_id):
    record, _ = store.get(config.LIBRARY_DIR, _require_id(item_id, "item_id"))
    return record


def update_item(item_id, title=None, tags=None, notes=None):
    """Change an item's title, tags or notes. A field left as None stays as it is."""
    _require_id(item_id, "item_id")
    changes = {}
    if title is not None:
        if not str(title).strip():
            raise ValueError("title cannot be empty")
        changes["title"] = _clean_title(title, {})
    if tags is not None:
        changes["tags"] = _clean_tags(tags)
    if notes is not None:
        changes["notes"] = _clean_notes(notes)
    if not changes:
        raise ValueError("nothing to change: give a title, tags or notes")
    return store.update(config.LIBRARY_DIR, item_id, changes)


def delete_item(item_id):
    store.remove(config.LIBRARY_DIR, _require_id(item_id, "item_id"))
    return {"deleted": item_id}


def locate(ref):
    """Find audio by library item id, else by temporary audio_id. Returns (path, filename, record or None)."""
    _require_id(ref, "id")
    try:
        record, path = store.get(config.LIBRARY_DIR, ref)
        return path, f"{_slug(record.get('title', ''))}.{record['format']}", record
    except FileNotFoundError:
        pass
    try:
        path = audio_store.path_for(config.AUDIO_DIR, ref)
    except FileNotFoundError:
        raise FileNotFoundError("No library item or temporary audio has that id")
    return path, path.name, None


def export_audio(ref, inline_base64=False):
    """Describe audio so another service can take it: a signed download link, or the bytes inline."""
    path, filename, record = locate(ref)
    size = path.stat().st_size
    if inline_base64 and size > config.MAX_INLINE_BYTES:
        raise ValueError(f"audio is {size} bytes, over the {config.MAX_INLINE_BYTES} byte inline limit; use download_url")
    url, expires = downloads.make_link(ref)
    manifest = {
        "id": ref,
        "kind": "library" if record else "temporary",
        "filename": filename,
        "mime_type": audio_store.media_type(path),
        "size_bytes": size,
        "sha256": record["sha256"] if record else store.sha256_of(path),
        "download_url": url,
        "expires_at": datetime.fromtimestamp(expires, timezone.utc).isoformat(timespec="seconds"),
    }
    if record:
        manifest.update(title=record.get("title"), duration=record.get("duration"))
    if url is None:
        manifest["note"] = "No public URL is configured (set PUBLIC_BASE_URL); ask for inline_base64 instead"
    if inline_base64:
        manifest["base64"] = base64.b64encode(path.read_bytes()).decode()
    return manifest
