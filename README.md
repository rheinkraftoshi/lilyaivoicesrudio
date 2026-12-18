# lilyaivoicesrudio

Lily Voice Studio: text-to-speech with Piper and speech-to-text with Whisper, usable from web pages and from LilyAI over MCP.

Built so far: TTS (phase 1) and STT with microphone recording (phase 2). Audio editing, the voice library and extra engines are not built yet (see `plan.md`).

## Codebase map

| Path | Responsibility |
| --- | --- |
| `web/index.html` | Text-to-speech page: key, text, voice, speed, player, download |
| `web/transcribe.html` | Speech-to-text page: upload or record, language, timestamped transcript, download |
| `web/studio-api.js` | Shared by both pages: element lookup, access key, authenticated fetch |
| `api/server.py` | HTTP routes: `/health`, `/api/voices`, `/api/speech`, `/api/audio/{id}`, `/api/transcribe`, `/mcp`, static pages |
| `api/auth.py` | Bearer-key check shared by every protected route |
| `api/config.py` | Environment variables, validated at startup |
| `api/speech.py` | TTS request validation and voice listing, shared by REST and MCP |
| `api/transcription.py` | STT upload validation, shared by REST and MCP |
| `api/mcp.py` | MCP JSON-RPC handler: `list_voices`, `generate_speech`, `get_audio_file`, `transcribe_audio` |
| `engine/voices.py` | Finds and loads Piper voice models |
| `engine/synthesize.py` | Runs Piper and writes a WAV |
| `engine/transcribe.py` | Loads Whisper (faster-whisper) and returns timestamped segments |
| `engine/audio_store.py` | Temporary WAV files: create, look up, expire |
| `tests/` | Checks that need no Piper or Whisper model |
| `Dockerfile`, `render.yaml` | Render deployment (Docker, free plan) |

Python modules use snake_case because Python cannot import hyphenated names. This deviates from the kebab-case rule in `ClAUDE.md`.

## Deploy on Render

1. In Render: New > Blueprint, pick this repo. `render.yaml` creates the service and generates `STUDIO_API_KEY`.
2. Open the service > Environment and copy `STUDIO_API_KEY`.
3. Open the service URL, paste the key, press Connect, then Generate. The speech-to-text page is at `/transcribe.html`.

The Whisper model (`tiny` by default) is downloaded during the Docker build. To use another size, set the Docker build argument `WHISPER_MODEL`.

## Connect LilyAI (MCP)

URL: `https://<your-service>.onrender.com/mcp`, header `Authorization: Bearer <STUDIO_API_KEY>`.

Tools: `list_voices`, `generate_speech`, `get_audio_file`, `transcribe_audio` (give it an `audio_id` from `generate_speech` or `audio_base64`).

## Run the tests

`pip install pytest fastapi && python -m pytest tests`

## Configuration

See `.env.example`. `STUDIO_API_KEY` is the only required variable.

## Known limits

- Free Render instances sleep when idle and lose files on restart; generated audio is temporary (default 1 hour).
- One synthesis and one transcription run at a time.
- `get_audio_file` returns the WAV as base64, which is large for long texts.
- Transcription accepts files up to 5 MB and 120 seconds by default; a long file on a free instance can be slow.
- Piper and Whisper both stay in RAM once used; the free plan's memory may not hold both comfortably.
- No rate limiting yet; the shared key and the size limits are the only protection.
