import json
import re
import time
import uuid
from pathlib import Path

_AUDIO_ID = re.compile(r"^[0-9a-f]{32}$")
_MEDIA_TYPES = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".ogg": "audio/ogg"}


def new_file(audio_dir, suffix=".wav"):
    Path(audio_dir).mkdir(parents=True, exist_ok=True)
    audio_id = uuid.uuid4().hex
    return audio_id, Path(audio_dir) / f"{audio_id}{suffix}"


def path_for(audio_dir, audio_id):
    # The id check also keeps the glob pattern safe and blocks path traversal.
    if not _AUDIO_ID.match(audio_id):
        raise FileNotFoundError("Audio not found or expired")
    for path in Path(audio_dir).glob(f"{audio_id}.*"):
        if path.suffix != ".json":  # the .json file is the provenance note, not audio
            return path
    raise FileNotFoundError("Audio not found or expired")


def media_type(path):
    return _MEDIA_TYPES.get(path.suffix, "application/octet-stream")


def write_meta(audio_dir, audio_id, meta):
    """Remember where a piece of audio came from, so saving it to the library keeps that."""
    Path(audio_dir).mkdir(parents=True, exist_ok=True)
    (Path(audio_dir) / f"{audio_id}.json").write_text(json.dumps(meta))


def read_meta(audio_dir, audio_id):
    """Where the audio came from, or {} when that is not known (the note is optional)."""
    try:
        meta = json.loads((Path(audio_dir) / f"{audio_id}.json").read_text())
    except (OSError, ValueError):
        return {}
    return meta if isinstance(meta, dict) else {}


def delete_expired(audio_dir, ttl_seconds):
    cutoff = time.time() - ttl_seconds
    for path in Path(audio_dir).glob("*.*"):
        if path.is_file() and path.stat().st_mtime < cutoff:
            path.unlink(missing_ok=True)
