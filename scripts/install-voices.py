"""Download extra Piper voices into a directory at image build time.

Usage: python install-voices.py <directory> <voice id>...
A voice id looks like en_US-amy-low. One that cannot be downloaded is skipped with a warning.
"""
import sys
import urllib.request
from pathlib import Path

BASE_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/main"
SUFFIXES = (".onnx", ".onnx.json")


def url_for(voice_id, suffix):
    language, name, quality = voice_id.split("-")
    family = language.split("_")[0]
    return f"{BASE_URL}/{family}/{language}/{name}/{quality}/{voice_id}{suffix}"


def install(directory, voice_id):
    for suffix in SUFFIXES:
        target = directory / f"{voice_id}{suffix}"
        if not target.exists():
            urllib.request.urlretrieve(url_for(voice_id, suffix), target)


def main():
    directory = Path(sys.argv[1])
    directory.mkdir(parents=True, exist_ok=True)
    for voice_id in sys.argv[2:]:
        try:
            install(directory, voice_id)
            print(f"installed {voice_id}")
        except (ValueError, OSError) as error:
            print(f"WARNING: skipped voice {voice_id}: {error}")
            for suffix in SUFFIXES:
                (directory / f"{voice_id}{suffix}").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
