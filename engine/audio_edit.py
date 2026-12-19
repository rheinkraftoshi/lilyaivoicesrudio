import logging
import subprocess
import threading

logger = logging.getLogger(__name__)

# shortcut: one ffmpeg job at a time, fine for a free instance; raise it when there is CPU to spare
_lock = threading.Lock()

_ENCODERS = {
    "wav": ["-c:a", "pcm_s16le"],
    "mp3": ["-c:a", "libmp3lame", "-q:a", "4"],
    "ogg": ["-c:a", "libvorbis", "-q:a", "4"],
}


def probe_duration(path):
    """Length in seconds. Raises ValueError when ffprobe cannot read the file as audio."""
    command = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        raise ValueError("Reading the audio took too long")
    try:
        duration = float(result.stdout.strip())
    except ValueError:
        raise ValueError("Not a readable audio file")
    if not duration > 0:
        raise ValueError("Not a readable audio file")
    return round(duration, 2)


def build_command(inputs, output, start, end, gain_db, fmt):
    """One ffmpeg call: normalize each clip, join them, then trim, then volume, then encode."""
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
    for path in inputs:
        command += ["-i", str(path)]
    count = len(inputs)
    # Same rate, sample format and layout on every clip, or concat refuses to join them.
    graph = [
        f"[{i}:a]aformat=sample_rates=44100:sample_fmts=fltp:channel_layouts=stereo[n{i}]"
        for i in range(count)
    ]
    chain = ["".join(f"[n{i}]" for i in range(count)) + f"concat=n={count}:v=0:a=1"]
    if start is not None or end is not None:
        bounds = []
        if start is not None:
            bounds.append(f"start={start:.3f}")
        if end is not None:
            bounds.append(f"end={end:.3f}")
        chain += ["atrim=" + ":".join(bounds), "asetpts=PTS-STARTPTS"]
    if gain_db:
        chain.append(f"volume={gain_db:.3f}dB")
    graph.append(",".join(chain) + "[out]")
    return command + ["-filter_complex", ";".join(graph), "-map", "[out]", *_ENCODERS[fmt], str(output)]


def run(inputs, output, start, end, gain_db, fmt):
    """Write the edited audio to output. Raises ValueError when ffmpeg cannot do it."""
    command = build_command(inputs, output, start, end, gain_db, fmt)
    try:
        with _lock:
            result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        output.unlink(missing_ok=True)
        raise ValueError("Editing took too long")
    if result.returncode != 0:
        output.unlink(missing_ok=True)
        logger.error("ffmpeg failed: %s", result.stderr.strip()[-500:])
        raise ValueError("Could not edit this audio (unsupported or corrupt input)")
