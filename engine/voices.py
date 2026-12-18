import threading
from pathlib import Path

_loaded = {}
_load_lock = threading.Lock()


def list_voice_ids(voices_dir):
    return sorted(path.stem for path in Path(voices_dir).glob("*.onnx"))


def load_voice(voices_dir, voice_id):
    # shortcut: every loaded voice stays in RAM, unload when voices outgrow the instance
    if voice_id not in list_voice_ids(voices_dir):
        raise ValueError(f"Unknown voice: {voice_id}")
    with _load_lock:
        if voice_id not in _loaded:
            from piper.voice import PiperVoice

            model = Path(voices_dir) / f"{voice_id}.onnx"
            _loaded[voice_id] = PiperVoice.load(str(model), config_path=f"{model}.json")
        return _loaded[voice_id]
