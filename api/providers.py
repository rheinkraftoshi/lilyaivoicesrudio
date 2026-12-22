"""Registry of text-to-speech providers. A voice is addressed as "provider:voice"."""
from api import config
from engine.providers.piper import PiperProvider

DEFAULT_PROVIDER = "piper"

_providers = {
    "piper": PiperProvider(config.VOICES_DIR, config.AUDIO_DIR, config.MAX_LOADED_VOICES),
}


def resolve(voice):
    """Split a voice id into (provider, voice id). A bare id means the default provider."""
    name, separator, voice_id = (voice or "").partition(":")
    if not separator:
        name, voice_id = DEFAULT_PROVIDER, voice or ""
    provider = _providers.get(name)
    if provider is None:
        raise ValueError(f"Unknown provider: {name}")
    return provider, voice_id


def all_voices():
    voices = []
    for name, provider in _providers.items():
        for voice in provider.voices():
            voices.append({**voice, "id": f"{name}:{voice['id']}", "provider": name})
    return voices


def health():
    return [{"name": name, **provider.health()} for name, provider in _providers.items()]


def can_clone():
    """True when a provider can make a new voice from a sample. None can yet."""
    return any(hasattr(provider, "clone") for provider in _providers.values())
