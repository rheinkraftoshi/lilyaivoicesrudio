import os


def _required(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


STUDIO_API_KEY = _required("STUDIO_API_KEY")
VOICES_DIR = os.environ.get("VOICES_DIR", "/voices")
AUDIO_DIR = os.environ.get("AUDIO_DIR", "/tmp/audio")
MAX_LOADED_VOICES = int(os.environ.get("MAX_LOADED_VOICES", "1"))
MAX_TEXT_CHARS = int(os.environ.get("MAX_TEXT_CHARS", "2000"))
AUDIO_TTL_SECONDS = int(os.environ.get("AUDIO_TTL_SECONDS", "3600"))
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "tiny")
WHISPER_DIR = os.environ.get("WHISPER_DIR", "/whisper")
WHISPER_LANGUAGE = os.environ.get("WHISPER_LANGUAGE", "").strip().lower()
MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_BYTES", "5000000"))
MAX_AUDIO_SECONDS = int(os.environ.get("MAX_AUDIO_SECONDS", "120"))
MAX_EDIT_SECONDS = int(os.environ.get("MAX_EDIT_SECONDS", "600"))
MAX_EDIT_INPUTS = int(os.environ.get("MAX_EDIT_INPUTS", "10"))
RATE_LIMIT_PER_MINUTE = int(os.environ.get("RATE_LIMIT_PER_MINUTE", "20"))
