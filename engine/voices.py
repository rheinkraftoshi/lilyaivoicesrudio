import json
import logging
import threading
from collections import OrderedDict
from pathlib import Path

logger = logging.getLogger(__name__)

# shortcut: evicts by count, not by memory; set MAX_LOADED_VOICES to what the instance can hold
_loaded = OrderedDict()
_load_lock = threading.Lock()


def list_voice_ids(voices_dir):
    return sorted(path.stem for path in Path(voices_dir).glob("*.onnx"))


def _read_config(model):
    try:
        config = json.loads(Path(f"{model}.json").read_text())
    except (OSError, ValueError):
        logger.warning("No readable config for %s; using its file name only", model.stem)
        return {}
    return config if isinstance(config, dict) else {}


def voice_details(voices_dir, voice_id):
    """Describe one installed voice from its config file, falling back to its file name."""
    model = Path(voices_dir) / f"{voice_id}.onnx"
    config = _read_config(model)
    language_info = config.get("language") if isinstance(config.get("language"), dict) else {}
    audio = config.get("audio") if isinstance(config.get("audio"), dict) else {}
    language, name, quality = (voice_id.split("-") + ["", ""])[:3]
    return {
        "id": voice_id,
        "name": name,
        "language": language_info.get("code") or language,
        "language_name": language_info.get("name_english", ""),
        "quality": audio.get("quality") or quality,
        "sample_rate": audio.get("sample_rate"),
        "speakers": config.get("num_speakers", 1),
        "size_mb": round(model.stat().st_size / 1_000_000, 1),
        "loaded": voice_id in _loaded,
    }


def load_voice(voices_dir, voice_id, max_loaded):
    if voice_id not in list_voice_ids(voices_dir):
        raise ValueError(f"Unknown voice: {voice_id}")
    with _load_lock:
        if voice_id in _loaded:
            _loaded.move_to_end(voice_id)
        else:
            from piper.voice import PiperVoice

            # Make room first so two voices are never in memory at once beyond the limit.
            while len(_loaded) >= max_loaded:
                _loaded.popitem(last=False)
            model = Path(voices_dir) / f"{voice_id}.onnx"
            _loaded[voice_id] = PiperVoice.load(str(model), config_path=f"{model}.json")
        return _loaded[voice_id]
