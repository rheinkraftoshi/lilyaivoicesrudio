import threading
import wave

from engine import audio_store
from engine.voices import load_voice

# shortcut: one synthesis at a time, fine for a free instance; raise it when there is CPU to spare
_synth_lock = threading.Lock()


def synthesize(text, voice_id, speed, voices_dir, audio_dir, max_loaded):
    voice = load_voice(voices_dir, voice_id, max_loaded)
    audio_id, path = audio_store.new_file(audio_dir)
    try:
        with _synth_lock, wave.open(str(path), "wb") as wav_file:
            voice.synthesize(text, wav_file, length_scale=1.0 / speed)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return audio_id
