# lilyaivoicesrudio

Lily Voice Studio: text-to-speech with Piper, speech-to-text with Whisper and audio editing with ffmpeg, usable from web pages and from LilyAI over MCP.

Built so far: TTS (phase 1), STT with microphone recording (phase 2), rate limiting, audio editing (phase 3) and a voice library with a provider layer (phase 4). Persistent storage, projects, job status and extra engines are not built yet (see `plan.md`).

## Codebase map

| Path | Responsibility |
| --- | --- |
| `web/index.html` | Text-to-speech page: language and voice pickers with details, preview, speed, player, download |
| `web/transcribe.html` | Speech-to-text page: upload or record, language, timestamped transcript, download |
| `web/edit.html` | Audio editing page: upload clips, join, trim, volume, format, player, download |
| `web/studio-api.js` | Shared by the pages: element lookup, access key, authenticated fetch |
| `api/server.py` | HTTP routes: `/health`, `/api/providers`, `/api/voices`, `/api/voices/preview`, `/api/speech`, `/api/audio`, `/api/audio/{id}`, `/api/edit`, `/api/transcribe`, `/mcp`, static pages; maps rate-limit errors to 429 |
| `api/auth.py` | Bearer-key check shared by every protected route |
| `api/config.py` | Environment variables, validated at startup |
| `api/rate_limit.py` | Sliding one-minute window shared by speech, transcription and edit requests |
| `api/providers.py` | Registry of TTS providers; resolves `provider:voice` ids (a bare id means Piper) |
| `api/speech.py` | TTS request validation, voice listing, voice details and previews, shared by REST and MCP |
| `api/transcription.py` | STT upload validation, shared by REST and MCP |
| `api/editing.py` | Upload and edit request validation, shared by REST and MCP |
| `api/mcp.py` | MCP JSON-RPC handler, see the tools below |
| `engine/providers/` | The TTS provider contract (`__init__.py`) and the Piper adapter (`piper.py`) |
| `engine/voices.py` | Finds Piper voices, reads their details, loads them and unloads the least recently used |
| `engine/synthesize.py` | Runs Piper and writes a WAV |
| `engine/transcribe.py` | Loads Whisper (faster-whisper) and returns timestamped segments |
| `engine/audio_edit.py` | Builds and runs the ffmpeg command; reads clip lengths with ffprobe |
| `engine/audio_store.py` | Temporary audio files (any format): create, look up, expire |
| `scripts/install-voices.py` | Build-time download of extra Piper voices |
| `tests/` | Checks that need no Piper, Whisper or ffmpeg |
| `Dockerfile`, `render.yaml` | Render deployment (Docker, free plan) |

Python modules use snake_case because Python cannot import hyphenated names. This deviates from the kebab-case rule in `ClAUDE.md`.

## Deploy on Render

1. In Render: New > Blueprint, pick this repo. `render.yaml` creates the service and generates `STUDIO_API_KEY`.
2. Open the service > Environment and copy `STUDIO_API_KEY`.
3. Open the service URL, paste the key, press Connect, then Generate. Speech to text is at `/transcribe.html` and audio editing at `/edit.html`.

The Whisper model (`tiny` by default) is downloaded during the Docker build. To use another size, set the Docker build argument `WHISPER_MODEL`. The image also installs `ffmpeg`.

## Voices

Voice ids look like `piper:en_US-lessac-low`; a bare id such as `en_US-lessac-low` still works and means Piper. Two voices are always installed (`lessac` and `ryan`, both English US, low quality). The Dockerfile build argument `EXTRA_VOICES` lists more (default: `en_US-amy-low en_GB-alan-low`); any voice from the `rhasspy/piper-voices` collection can be named by its id. A voice that cannot be downloaded is skipped with a warning in the build log, so check the log if one is missing from the list.

Only `MAX_LOADED_VOICES` voices (default 1) stay in memory. Using a different voice unloads the previous one, so switching voices costs a moment of loading. Installing or removing voices while the service runs is not supported: free Render storage is wiped on restart.

## Connect LilyAI (MCP)

URL: `https://<your-service>.onrender.com/mcp`, header `Authorization: Bearer <STUDIO_API_KEY>`.

Tools:
- `list_voices` (optional `language` prefix such as `en` or `en_GB`), `get_voice_details`, `preview_voice` (says a fixed English sentence in the voice)
- `generate_speech`, `get_audio_file`
- `transcribe_audio` (give it an `audio_id` from `generate_speech` or `audio_base64`)
- `edit_audio` (join clips by `audio_ids`, trim with `start` and `end`, change volume with `gain_db`, convert with `format`; the result is a new `audio_id`)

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
- Whisper stays in RAM once used, next to the loaded Piper voices; the free plan's memory may not hold both comfortably.
- Speech, transcription and edit requests share one limit of 20 per minute in total (`RATE_LIMIT_PER_MINUTE`). It is counted in memory, so it resets on restart and is not per user. Listing voices, uploads and fetching audio are not limited.
- There is one text-to-speech provider (Piper), so there is no fallback yet when it fails.
- Voice previews are always an English sentence, even for voices in other languages.
