FROM python:3.11-slim
WORKDIR /app

# Voices first: they rarely change, so this layer stays cached.
ADD https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/low/en_US-lessac-low.onnx /voices/
ADD https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/low/en_US-lessac-low.onnx.json /voices/
ADD https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/low/en_US-ryan-low.onnx /voices/
ADD https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/low/en_US-ryan-low.onnx.json /voices/

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY api api
COPY engine engine
COPY web web

CMD ["sh", "-c", "uvicorn api.server:app --host 0.0.0.0 --port ${PORT:-10000}"]
