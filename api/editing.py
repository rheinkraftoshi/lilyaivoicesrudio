import math

from api import config, library, rate_limit
from engine import audio_edit, audio_store

FORMATS = ("wav", "mp3", "ogg")
MAX_GAIN_DB = 30


def _number(value, name):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a number")
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite number")
    return number


def upload_audio(data):
    """Store an uploaded clip so it can be edited or transcribed by its id."""
    if not data:
        raise ValueError("audio is empty")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise ValueError(f"audio is larger than {config.MAX_UPLOAD_BYTES} bytes")
    audio_store.delete_expired(config.AUDIO_DIR, config.AUDIO_TTL_SECONDS)
    audio_id, path = audio_store.new_file(config.AUDIO_DIR, ".upload")
    path.write_bytes(data)
    try:
        duration = audio_edit.probe_duration(path)
    except ValueError:
        path.unlink(missing_ok=True)
        raise
    return {"audio_id": audio_id, "duration": duration}


def edit_audio(audio_ids, start=None, end=None, gain_db=0, fmt="wav"):
    """Join the clips in order (temporary audio ids or library item ids), trim, change volume, encode as fmt."""
    if not isinstance(audio_ids, list) or not audio_ids or not all(isinstance(i, str) for i in audio_ids):
        raise ValueError("audio_ids must be a non-empty list of ids")
    if len(audio_ids) > config.MAX_EDIT_INPUTS:
        raise ValueError(f"at most {config.MAX_EDIT_INPUTS} clips can be joined")
    if fmt not in FORMATS:
        raise ValueError(f"format must be one of: {', '.join(FORMATS)}")
    start = None if start is None else _number(start, "start")
    end = None if end is None else _number(end, "end")
    gain_db = _number(0 if gain_db is None else gain_db, "gain_db")
    if start is not None and start < 0:
        raise ValueError("start cannot be negative")
    if end is not None and end <= (start or 0):
        raise ValueError("end must be after start")
    if abs(gain_db) > MAX_GAIN_DB:
        raise ValueError(f"gain_db must be between -{MAX_GAIN_DB} and {MAX_GAIN_DB}")
    audio_store.delete_expired(config.AUDIO_DIR, config.AUDIO_TTL_SECONDS)
    paths = [library.locate(audio_id)[0] for audio_id in audio_ids]
    rate_limit.check()
    if sum(audio_edit.probe_duration(path) for path in paths) > config.MAX_EDIT_SECONDS:
        raise ValueError(f"the clips together are longer than {config.MAX_EDIT_SECONDS} seconds")
    audio_id, output = audio_store.new_file(config.AUDIO_DIR, f".{fmt}")
    audio_edit.run(paths, output, start, end, gain_db, fmt)
    try:
        duration = audio_edit.probe_duration(output)
    except ValueError:
        output.unlink(missing_ok=True)
        raise ValueError("The selected range contains no audio")
    meta = {"source": "edit", "inputs": audio_ids, "start": start, "end": end, "gain_db": gain_db, "format": fmt}
    audio_store.write_meta(config.AUDIO_DIR, audio_id, meta)
    return {"audio_id": audio_id, "format": fmt, "duration": duration}
