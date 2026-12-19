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
        return path
    raise FileNotFoundError("Audio not found or expired")


def media_type(path):
    return _MEDIA_TYPES.get(path.suffix, "application/octet-stream")


def delete_expired(audio_dir, ttl_seconds):
    cutoff = time.time() - ttl_seconds
    for path in Path(audio_dir).glob("*.*"):
        if path.is_file() and path.stat().st_mtime < cutoff:
            path.unlink(missing_ok=True)
