"""Text-to-speech providers.

A provider is any object with this contract; api/providers.py registers them by name.

    name: str                                   short id, used as the prefix in voice ids ("piper:en_US-lessac-low")
    voices() -> list[dict]                      each dict has id (local to the provider), name, language, quality, ...
    synthesize(text, voice_id, speed) -> str    writes audio into the audio store and returns its audio_id;
                                                raises ValueError for an unknown voice or unusable input
    health() -> dict                            {"ok": bool, "detail": str, "voices": int}

Adding an engine means adding one file here and one line in api/providers.py.
"""
