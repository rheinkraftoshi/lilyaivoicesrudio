import importlib.util

from engine import voices as voice_files
from engine.synthesize import synthesize


class PiperProvider:
    name = "piper"

    def __init__(self, voices_dir, audio_dir, max_loaded):
        self.voices_dir = voices_dir
        self.audio_dir = audio_dir
        self.max_loaded = max_loaded

    def voices(self):
        return [
            voice_files.voice_details(self.voices_dir, voice_id)
            for voice_id in voice_files.list_voice_ids(self.voices_dir)
        ]

    def synthesize(self, text, voice_id, speed):
        return synthesize(text, voice_id, speed, self.voices_dir, self.audio_dir, self.max_loaded)

    def health(self):
        count = len(voice_files.list_voice_ids(self.voices_dir))
        if importlib.util.find_spec("piper") is None:
            return {"ok": False, "detail": "piper package is not installed", "voices": count}
        if count == 0:
            return {"ok": False, "detail": "no voice models found", "voices": 0}
        return {"ok": True, "detail": "ready", "voices": count}
