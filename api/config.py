import os


def _required(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


STUDIO_API_KEY = _required("STUDIO_API_KEY")
VOICES_DIR = os.environ.get("VOICES_DIR", "/voices")
AUDIO_DIR = os.environ.get("AUDIO_DIR", "/tmp/audio")
MAX_TEXT_CHARS = int(os.environ.get("MAX_TEXT_CHARS", "2000"))
AUDIO_TTL_SECONDS = int(os.environ.get("AUDIO_TTL_SECONDS", "3600"))
