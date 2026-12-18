import io
import re

from api import config
from engine import transcribe

_LANGUAGE_CODE = re.compile(r"^[a-z]{2,3}$")


def transcribe_audio(data, language=None):
    """Validate the upload, then transcribe. Shared by the REST API and MCP."""
    if not data:
        raise ValueError("audio is empty")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise ValueError(f"audio is larger than {config.MAX_UPLOAD_BYTES} bytes")
    language = (language or "").strip().lower() or None
    if language and not _LANGUAGE_CODE.match(language):
        raise ValueError("language must be a short code such as 'en'")
    return transcribe.transcribe(
        io.BytesIO(data), language, config.WHISPER_MODEL, config.WHISPER_DIR, config.MAX_AUDIO_SECONDS
    )
