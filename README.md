# lilyaivoicesrudio

Lily Voice Studio: text-to-speech with Piper, speech-to-text with Whisper and audio editing with ffmpeg, usable from web pages and from LilyAI over MCP.

Built so far: TTS (phase 1), STT with microphone recording (phase 2), rate limiting, and audio editing (phase 3: join, trim, volume, convert). The voice library and extra engines are not built yet (see `plan.md`).

## Codebase map

| Path | Responsibility |
| --- | --- |
| `web/index.html` | Text-to-speech page: key, text, voice, speed, player, download |
| `web/transcribe.html` | Speech-to-text page: upload or record, language, timestamped transcript, download |
| `web/edit.html` | Audio editing page: upload clips, join, trim, volume, format, player, download |
| `web/studio-api.js` | Shared by the pages: element lookup, access key, authenticated fetch |
| `api/server.py` | HTTP routes: `/health`, `/api/voices`, `/api/speech`, `/api/audio`, `/api/audio/{id}`, `/api/edit`, `/api/transcribe`, `/mcp`, static pages; maps rate-limit errors to 429 |
| `api/auth.py` | Bearer-key check shared by every protected route |
| `api/config.py` | Environment variables, validated at startup |
| `api/rate_limit.py` | Sliding one-minute window shared by speech, transcription and edit requests |
| `api/speech.py` | TTS request validation and voice listing, shared by REST and MCP |
| `api/transcription.py` | STT upload validation, shared by REST and MCP |
| `api/editing.py` | Upload and edit request validation, shared by REST and MCP |
| `api/mcp.py` | MCP JSON-RPC handler: `list_voices`, `generate_speech`, `get_audio_file`, `transcribe_audio`, `edit_audio` |
| `engine/voices.py` | Finds and loads Piper voice models |
| `engine/synthesize.py` | Runs Piper and writes a WAV |
| `engine/transcribe.py` | Loads Whisper (faster-whisper) and returns timestamped segments |
| `engine/audio_edit.py` | Builds and runs the ffmpeg command; reads clip lengths with ffprobe |
| `engine/audio_store.py` | Temporary audio files (any format): create, look up, expire |
| `tests/` | Checks that need no Piper, Whisper or ffmpeg |
| `Dockerfile`, `render.yaml` | Render deployment (Docker, free plan) |

Python modules use snake_case because Python cannot import hyphenated names. This deviates from the kebab-case rule in `ClAUDE.md`.

## Deploy on Render

1. In Render: New > Blueprint, pick this repo. `render.yaml` creates the service and generates `STUDIO_API_KEY`.
2. Open the service > Environment and copy `STUDIO_API_KEY`.
3. Open the service URL, paste the key, press Connect, then Generate. Speech to text is at `/transcribe.html` and audio editing at `/edit.html`.

The Whisper model (`tiny` by default) is downloaded during the Docker build. To use another size, set the Docker build argument `WHISPER_MODEL`. The image also installs `ffmpeg`.

## Connect LilyAI (MCP)

URL: `https://<your-service>.onrender.com/mcp`, header `Authorization: Bearer <STUDIO_API_KEY>`.

Tools: `list_voices`, `generate_speech`, `get_audio_file`, `transcribe_audio` (give it an `audio_id` from `generate_speech` or `audio_base64`), `edit_audio` (join clips by `audio_ids`, trim with `start` and `end`, change volume with `gain_db`, convert with `format`; the result is a new `audio_id`).

## Editing audio

Clips are joined in the order given, then `start` and `end` (seconds) cut the joined audio, then the volume change is applied. The output is always 44.1 kHz stereo. Originals are kept; an edit creates a new temporary file. On the web page, clips are uploaded from the device each time you press Apply; over MCP, only audio already in the store (from `generate_speech` or an earlier edit) can be edited.

## Run the tests

`pip install pytest fastapi && python -m pytest tests`

## Configuration

See `.env.example`. `STUDIO_API_KEY` is the only required variable.

## Known limits

- Free Render instances sleep when idle and lose files on restart; generated and edited audio is temporary (default 1 hour).
- One synthesis, one transcription and one ffmpeg job run at a time.
- `get_audio_file` returns the audio as base64, which is large for long clips.
- Transcription and uploads accept files up to 5 MB; transcription is also limited to 120 seconds. An edit joins at most 10 clips totalling 600 seconds.
- Piper and Whisper both stay in RAM once used; the free plan's memory may not hold both comfortably.
- Speech, transcription and edit requests share one limit of 20 per minute in total (`RATE_LIMIT_PER_MINUTE`). It is counted in memory, so it resets on restart and is not per user. Listing voices, uploads and fetching audio are not limited.
