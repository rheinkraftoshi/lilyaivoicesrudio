FROM python:3.11-slim
WORKDIR /app

# ffmpeg powers the audio editing tools.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

# Voices first: they rarely change, so this layer stays cached.
ADD https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/low/en_US-lessac-low.onnx /voices/
ADD https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/low/en_US-lessac-low.onnx.json /voices/
ADD https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/low/en_US-ryan-low.onnx /voices/
ADD https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/low/en_US-ryan-low.onnx.json /voices/

# Extra voices, space separated ids. A voice that cannot be downloaded is skipped with a warning.
ARG EXTRA_VOICES="en_US-amy-low en_GB-alan-low"
COPY scripts scripts
RUN python scripts/install-voices.py /voices ${EXTRA_VOICES}

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Bake the Whisper model into the image so the first transcription does not download it.
ARG WHISPER_MODEL=tiny
ENV WHISPER_MODEL=${WHISPER_MODEL}
RUN python -c "from faster_whisper import WhisperModel; WhisperModel('${WHISPER_MODEL}', device='cpu', compute_type='int8', download_root='/whisper')"

COPY api api
COPY engine engine
COPY web web

CMD ["sh", "-c", "uvicorn api.server:app --host 0.0.0.0 --port ${PORT:-10000}"]
