from api import config, rate_limit
from engine import audio_store, voices
from engine.synthesize import synthesize

MIN_SPEED = 0.5
MAX_SPEED = 2.0


def list_voices():
    result = []
    for voice_id in voices.list_voice_ids(config.VOICES_DIR):
        language, name, quality = (voice_id.split("-") + ["", ""])[:3]
        result.append({"id": voice_id, "language": language, "name": name, "quality": quality})
    return result


def create_speech(text, voice, speed=1.0):
    """Validate the request, then synthesize. Shared by the REST API and MCP."""
    text = (text or "").strip()
    if not text:
        raise ValueError("text is empty")
    if len(text) > config.MAX_TEXT_CHARS:
        raise ValueError(f"text is longer than {config.MAX_TEXT_CHARS} characters")
    try:
        speed = float(speed)
    except (TypeError, ValueError):
        raise ValueError("speed must be a number")
    if not MIN_SPEED <= speed <= MAX_SPEED:
        raise ValueError(f"speed must be between {MIN_SPEED} and {MAX_SPEED}")
    rate_limit.check()
    audio_store.delete_expired(config.AUDIO_DIR, config.AUDIO_TTL_SECONDS)
    audio_id = synthesize(text, voice, speed, config.VOICES_DIR, config.AUDIO_DIR)
    return {"audio_id": audio_id, "voice": voice}
