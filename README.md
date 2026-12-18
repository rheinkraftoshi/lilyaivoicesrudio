# lilyaivoicesrudio

Lily Voice Studio: text-to-speech with Piper, usable from a web page and from LilyAI over MCP.

Phase 1 covers TTS only. STT, recording, audio editing and the voice library are not built yet (see `plan.md`).

## Codebase map

| Path | Responsibility |
| --- | --- |
| `web/index.html` | The studio page: key, text, voice, speed, player, download |
| `api/server.py` | HTTP routes: `/health`, `/api/voices`, `/api/speech`, `/api/audio/{id}`, `/mcp`, static page |
| `api/auth.py` | Bearer-key check shared by every protected route |
| `api/config.py` | Environment variables, validated at startup |
| `api/speech.py` | Request validation and voice listing, shared by REST and MCP |
| `api/mcp.py` | MCP JSON-RPC handler: `list_voices`, `generate_speech`, `get_audio_file` |
| `engine/voices.py` | Finds and loads Piper voice models |
| `engine/synthesize.py` | Runs Piper and writes a WAV |
| `engine/audio_store.py` | Temporary WAV files: create, look up, expire |
| `tests/test_mcp.py` | Checks that need no Piper model |
| `Dockerfile`, `render.yaml` | Render deployment (Docker, free plan) |

Python modules use snake_case because Python cannot import hyphenated names. This deviates from the kebab-case rule in `ClAUDE.md`.

## Deploy on Render

1. In Render: New > Blueprint, pick this repo. `render.yaml` creates the service and generates `STUDIO_API_KEY`.
2. Open the service > Environment and copy `STUDIO_API_KEY`.
3. Open the service URL, paste the key, press Connect, then Generate.

## Connect LilyAI (MCP)

URL: `https://<your-service>.onrender.com/mcp`, header `Authorization: Bearer <STUDIO_API_KEY>`.

## Run the tests

`pip install pytest fastapi && python -m pytest tests`

## Configuration

See `.env.example`. `STUDIO_API_KEY` is the only required variable.

## Known limits

- Free Render instances sleep when idle and lose files on restart; generated audio is temporary (default 1 hour).
- One synthesis runs at a time.
- `get_audio_file` returns the WAV as base64, which is large for long texts.
- No rate limiting yet; the shared key and the 2000-character limit are the only protection.
