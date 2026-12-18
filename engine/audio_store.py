import re
import time
import uuid
from pathlib import Path

_AUDIO_ID = re.compile(r"^[0-9a-f]{32}$")


def new_file(audio_dir):
    Path(audio_dir).mkdir(parents=True, exist_ok=True)
    audio_id = uuid.uuid4().hex
    return audio_id, Path(audio_dir) / f"{audio_id}.wav"


def path_for(audio_dir, audio_id):
    # The id check also blocks path traversal.
    path = Path(audio_dir) / f"{audio_id}.wav"
    if not _AUDIO_ID.match(audio_id) or not path.is_file():
        raise FileNotFoundError("Audio not found or expired")
    return path


def delete_expired(audio_dir, ttl_seconds):
    cutoff = time.time() - ttl_seconds
    for path in Path(audio_dir).glob("*.wav"):
        if path.stat().st_mtime < cutoff:
            path.unlink(missing_ok=True)
