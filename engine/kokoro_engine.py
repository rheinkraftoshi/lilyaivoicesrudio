"""Kokoro-82M ONNX inference: load lazily, phonemize Japanese and write WAV audio."""
import importlib.util
import threading
import wave
from pathlib import Path

from engine import audio_store

MODEL_FILENAME = "kokoro-v1.0.int8.onnx"
VOICES_FILENAME = "voices-v1.0.bin"
SAMPLE_RATE = 24000

JAPANESE_VOICES = {
    "jf_alpha": {"name": "alpha", "gender": "female"},
    "jf_gongitsune": {"name": "gongitsune", "gender": "female"},
    "jf_nezumi": {"name": "nezumi", "gender": "female"},
    "jf_tebukuro": {"name": "tebukuro", "gender": "female"},
    "jm_kumo": {"name": "kumo", "gender": "male"},
}

_lock = threading.Lock()
_kokoro = None
_japanese_g2p = None


def model_path(kokoro_dir):
    return Path(kokoro_dir) / MODEL_FILENAME


def voices_path(kokoro_dir):
    return Path(kokoro_dir) / VOICES_FILENAME


def files_present(kokoro_dir):
    return model_path(kokoro_dir).is_file() and voices_path(kokoro_dir).is_file()


def is_loaded():
    return _kokoro is not None


def voice_details(kokoro_dir, voice_id, info):
    """Describe one Japanese Kokoro voice; its size is the shared model file."""
    model = model_path(kokoro_dir)
    size_mb = round(model.stat().st_size / 1_000_000, 1) if model.is_file() else 0.0
    return {
        "id": voice_id,
        "name": info["name"],
        "gender": info["gender"],
        "language": "ja_JP",
        "language_name": "Japanese",
        "quality": "82m",
        "sample_rate": SAMPLE_RATE,
        "speakers": 1,
        "size_mb": size_mb,
        "loaded": is_loaded(),
    }


def health(kokoro_dir):
    count = len(JAPANESE_VOICES)
    for module, label in (("kokoro_onnx", "kokoro-onnx"), ("misaki", "misaki")):
        if importlib.util.find_spec(module) is None:
            return {"ok": False, "detail": f"{label} package is not installed", "voices": count}
    if not files_present(kokoro_dir):
        return {"ok": False, "detail": "Kokoro model files are missing", "voices": count}
    return {"ok": True, "detail": "ready", "voices": count}


def _load(kokoro_dir):
    global _kokoro
    if _kokoro is not None:
        return _kokoro
    if not files_present(kokoro_dir):
        raise ValueError("Kokoro model files are missing; check KOKORO_DIR")
    from kokoro_onnx import Kokoro

    _kokoro = Kokoro(str(model_path(kokoro_dir)), str(voices_path(kokoro_dir)))
    return _kokoro


def _phonemize(text):
    global _japanese_g2p
    if _japanese_g2p is None:
        from misaki import ja

        _japanese_g2p = ja.JAG2P()
    phonemes, _ = _japanese_g2p(text)
    if not phonemes or not phonemes.strip():
        raise ValueError("text produced no Japanese phonemes")
    return phonemes.strip()


def _write_wav(path, audio, sample_rate):
    import numpy as np

    samples = np.asarray(audio, dtype=np.float32).reshape(-1)
    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm.tobytes())


def synthesize(text, voice_id, speed, kokoro_dir, audio_dir):
    if voice_id not in JAPANESE_VOICES:
        raise ValueError(f"Unknown voice: {voice_id}")
    audio_id, path = audio_store.new_file(audio_dir)
    try:
        with _lock:
            model = _load(kokoro_dir)
            phonemes = _phonemize(text)
            audio, sample_rate = model.create(
                phonemes, voice=voice_id, speed=speed, is_phonemes=True
            )
            _write_wav(path, audio, sample_rate)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return audio_id
