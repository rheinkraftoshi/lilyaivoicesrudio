import logging
import threading

logger = logging.getLogger(__name__)

_model = None
_model_lock = threading.Lock()
# shortcut: one transcription at a time, fine for a free instance; raise it when there is CPU to spare
_run_lock = threading.Lock()


def _get_model(model_name, model_dir):
    # shortcut: the model stays in RAM after first use, unload it if memory gets tight
    global _model
    with _model_lock:
        if _model is None:
            from faster_whisper import WhisperModel

            _model = WhisperModel(model_name, device="cpu", compute_type="int8", download_root=model_dir)
        return _model


def transcribe(audio_file, language, model_name, model_dir, max_seconds):
    """Transcribe a file path or binary file object. Raises ValueError for bad input."""
    model = _get_model(model_name, model_dir)
    try:
        with _run_lock:
            segments, info = model.transcribe(audio_file, language=language, beam_size=1)
            if info.duration > max_seconds:
                raise ValueError(f"audio is longer than {max_seconds} seconds")
            parts = [
                {"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
                for s in segments
            ]
    except ValueError:
        raise
    except Exception as error:
        logger.exception("Transcription failed")
        raise ValueError("Could not transcribe this audio (unsupported or corrupt file)") from error
    return {
        "language": info.language,
        "duration": round(info.duration, 2),
        "text": " ".join(part["text"] for part in parts),
        "segments": parts,
    }
