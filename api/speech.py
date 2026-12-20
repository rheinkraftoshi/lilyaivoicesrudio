from api import config, providers, rate_limit
from engine import audio_store

MIN_SPEED = 0.5
MAX_SPEED = 2.0


def list_voices(language=None):
    """All voices, optionally only those whose language code starts with the given text."""
    voices = providers.all_voices()
    prefix = (language or "").strip().lower()
    if prefix:
        voices = [voice for voice in voices if voice["language"].lower().startswith(prefix)]
    return voices


def get_voice(voice):
    provider, voice_id = providers.resolve(voice)
    full_id = f"{provider.name}:{voice_id}"
    for details in providers.all_voices():
        if details["id"] == full_id:
            return details
    raise ValueError(f"Unknown voice: {voice}")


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
    provider, voice_id = providers.resolve(voice)
    rate_limit.check()
    audio_store.delete_expired(config.AUDIO_DIR, config.AUDIO_TTL_SECONDS)
    audio_id = provider.synthesize(text, voice_id, speed)
    full_id = f"{provider.name}:{voice_id}"
    audio_store.write_meta(config.AUDIO_DIR, audio_id, {"source": "speech", "voice": full_id, "speed": speed, "text": text})
    return {"audio_id": audio_id, "voice": full_id}


def preview_voice(voice):
    """A short fixed sentence in the given voice. The sentence is English whatever the voice's language."""
    details = get_voice(voice)
    return create_speech(f"Hello, this is the {details['name'].replace('_', ' ')} voice.", details["id"])
