import io
import re

from api import config, rate_limit
from engine import transcribe

_LANGUAGE_CODE = re.compile(r"^[a-z]{2,3}$")


def transcribe_audio(data, language=None):
    """Validate the upload, then transcribe. Shared by the REST API and MCP."""
    if not data:
        raise ValueError("audio is empty")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise ValueError(f"audio is larger than {config.MAX_UPLOAD_BYTES} bytes")
    # An explicit language wins; otherwise the server default; otherwise Whisper detects it.
    language = (language or "").strip().lower() or config.WHISPER_LANGUAGE or None
    if language and not _LANGUAGE_CODE.match(language):
        raise ValueError("language must be a short code such as 'en'")
    rate_limit.check()
    return transcribe.transcribe(
        io.BytesIO(data), language, config.WHISPER_MODEL, config.WHISPER_DIR, config.MAX_AUDIO_SECONDS
    )
