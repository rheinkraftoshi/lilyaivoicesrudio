"""Kokoro-82M provider: Japanese voices rendered through ONNX Runtime."""
from engine import kokoro_engine


class KokoroProvider:
    name = "kokoro"

    def __init__(self, kokoro_dir, audio_dir):
        self.kokoro_dir = kokoro_dir
        self.audio_dir = audio_dir

    def voices(self):
        return [
            kokoro_engine.voice_details(self.kokoro_dir, voice_id, info)
            for voice_id, info in kokoro_engine.JAPANESE_VOICES.items()
        ]

    def synthesize(self, text, voice_id, speed):
        return kokoro_engine.synthesize(text, voice_id, speed, self.kokoro_dir, self.audio_dir)

    def health(self):
        return kokoro_engine.health(self.kokoro_dir)
