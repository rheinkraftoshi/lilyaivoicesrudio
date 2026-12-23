# lilyaivoicesrudio

Lily Voice Studio: Japanese text-to-speech with Kokoro-82M, speech-to-text with Whisper, audio editing with ffmpeg and a library of saved audio with export, usable from web pages and from LilyAI over MCP.

Built so far: TTS (phase 1), STT with microphone recording (phase 2), rate limiting, audio editing (phase 3), a voice catalog with a provider layer (phase 4), the audio library with export (phase 5) and a Japanese Kokoro-82M TTS engine. Persistent storage on the free plan, job status and extra engines are not built yet (see `plan.md`).

## Codebase map

| Path | Responsibility |
| --- | --- |
| `web/index.html` | Text-to-speech page: language and voice pickers with details, preview, speed, player, download, save to library |
| `web/transcribe.html` | Speech-to-text page: upload or record, language, timestamped transcript, download |
| `web/edit.html` | Audio editing page: upload clips, join, trim, volume, format, player, download |
| `web/library.html` | Library page: search, play, download, copy export link, delete |
| `web/studio-api.js` | Shared by the pages: element lookup, access key, authenticated fetch |
| `api/server.py` | HTTP routes: `/health`, `/api/providers`, `/api/voices`, `/api/voices/preview`, `/api/speech`, `/api/audio`, `/api/audio/{id}`, `/api/edit`, `/api/transcribe`, `/mcp`, static pages; maps rate-limit errors to 429 |
| `api/library_routes.py` | HTTP routes for the library (`/api/library...`) and signed downloads (`/download/{id}`) |
| `api/auth.py` | Bearer-key check shared by every protected route |
| `api/config.py` | Environment variables, validated at startup |
| `api/rate_limit.py` | Sliding one-minute window shared by speech, transcription and edit requests |
| `api/providers.py` | Registry of TTS providers; resolves `provider:voice` ids (a bare id means Kokoro) |
| `api/speech.py` | TTS request validation, Japanese voice listing, details and previews; notes where each clip came from |
| `api/transcription.py` | STT upload validation, shared by REST and MCP |
| `api/editing.py` | Upload and edit request validation, shared by REST and MCP |
| `api/library.py` | Library rules: save, list, get, delete, locate, export; title, tag and size limits |
| `api/downloads.py` | Signs and checks short-lived download links |
| `api/mcp.py`, `api/mcp_tools.py` | MCP JSON-RPC handler, and the tool names and schemas |
| `engine/providers/` | The TTS provider contract (`__init__.py`) and the Kokoro adapter (`kokoro.py`) |
| `engine/kokoro_engine.py` | Loads Kokoro-82M ONNX lazily, phonemizes Japanese with Misaki and writes 24 kHz WAV |
| `engine/transcribe.py` | Loads Whisper (faster-whisper) and returns timestamped segments |
| `engine/audio_edit.py` | Builds and runs the ffmpeg command; reads clip lengths with ffprobe |
| `engine/audio_store.py` | Temporary audio files (any format) and their provenance notes: create, look up, expire |
| `engine/library.py` | Permanent storage: an audio file plus a JSON record per item |
| `tests/` | Checks that need no Kokoro model, Whisper or ffmpeg |
| `Dockerfile`, `render.yaml` | Render deployment (Docker, free plan) |

Python modules use snake_case because Python cannot import hyphenated names. This deviates from the kebab-case rule in `ClAUDE.md`.

## Deploy on Render

1. In Render: New > Blueprint, pick this repo. `render.yaml` creates the service and generates `STUDIO_API_KEY`.
2. Open the service > Environment and copy `STUDIO_API_KEY`.
3. Open the service URL, paste the key, press Connect, then Generate. Speech to text is at `/transcribe.html`, audio editing at `/edit.html` and the library at `/library.html`.

The Whisper model (`tiny` by default) is downloaded during the Docker build. To use another size, set the Docker build argument `WHISPER_MODEL`. The image also installs `ffmpeg` and downloads the Kokoro-82M int8 model and voices file into `/models/kokoro`.

## Voices

Voice ids look like `kokoro:jf_alpha`; a bare id such as `jf_alpha` still works and means Kokoro. Five Japanese (`ja_JP`, 24 kHz, one speaker) voices are built in: `jf_alpha` (female, the highest-rated Japanese voice), `jf_gongitsune`, `jf_nezumi`, `jf_tebukuro` (female) and `jm_kumo` (male). The model is Apache-2.0 Kokoro-82M int8 ONNX; these are soft Japanese voices, not anime character voices.

Japanese text is phonemized with Misaki's cutlet-based G2P (`fugashi`/`unidic-lite`). The model is loaded lazily on the first speech request and stays in memory; only one synthesis runs at a time. Installing or changing models while the service runs is not supported: free Render storage is wiped on restart.

## Library and export

Generated and edited audio is temporary: it expires after an hour and is lost on restart. Saving it to the library (`save_to_library`, or the Save button on the speech page) copies it into `LIBRARY_DIR` with a title, tags, notes, its length, a SHA-256 checksum and where it came from (the text, voice and speed, or the edit steps). Only WAV, MP3 and OGG can be saved; run an uploaded file through `edit_audio` first.

**Where the library lives.** The default folder is `/data/library`. On the free Render plan the disk is wiped on every restart, so the library is not durable there; saving says so in a `warning`. Two ways to keep audio:
- **Export it** to a storage service (below). This works on the free plan and is the intended route.
- **Mount a Render disk at `/data`** (paid plans only; see the commented lines in `render.yaml`). The library then survives restarts.

**Exporting to a storage MCP.** `export_audio` takes a library item id (or a temporary `audio_id`) and returns a manifest: `filename`, `mime_type`, `size_bytes`, `sha256`, `expires_at` and `download_url`. The URL is signed, needs no access key, works for `DOWNLOAD_LINK_SECONDS` (default 600) and covers that one file, so the storage MCP, or the service behind it, can fetch it directly instead of passing audio through the model. Check the bytes against `sha256` after fetching. For files up to `MAX_INLINE_BYTES` (default 1 MB), `inline_base64: true` returns the bytes in the reply instead. The link base is `PUBLIC_BASE_URL`, which defaults to Render's `RENDER_EXTERNAL_URL`. Anyone who holds the URL can download that file until it expires, so treat it like a password and do not paste it where it will be kept.

## Connect LilyAI (MCP)

URL: `https://<your-service>.onrender.com/mcp`, header `Authorization: Bearer <STUDIO_API_KEY>`.

Tools:
- Voices: `list_voices` (optional `language` prefix such as `ja`), `get_voice_details`, `preview_voice` (says a fixed Japanese sentence in the voice)
- Audio: `generate_speech`, `get_audio_file`, `transcribe_audio` (give it an `audio_id` or `audio_base64`), `edit_audio` (join clips by `audio_ids`, trim with `start` and `end`, change volume with `gain_db`, convert with `format`; the result is a new `audio_id`)
- Library: `save_to_library`, `list_library` (filter by `query` or `tag`), `get_library_item`, `delete_library_item`, `export_audio`

## Editing audio

Clips are joined in the order given, then `start` and `end` (seconds) cut the joined audio, then the volume change is applied. The output is always 44.1 kHz stereo. Originals are kept; an edit creates a new temporary file. On the web page, clips are uploaded from the device each time you press Apply; over MCP, only audio already in the store (from `generate_speech` or an earlier edit) can be edited.

## Run the tests

`pip install pytest fastapi && python -m pytest tests`

## Configuration

See `.env.example`. `STUDIO_API_KEY` is the only required variable.

## Known limits

- Free Render instances sleep when idle and lose files on restart; generated and edited audio is temporary (default 1 hour), and the library is only durable on a paid plan with a disk. The Kokoro model files are baked into the image so TTS still works after a restart.
- The library holds at most `MAX_LIBRARY_ITEMS` (default 200) items. Items cannot be renamed or retagged after saving; delete and save again.
- Download links can be used any number of times until they expire; they are not single-use.
- One synthesis, one transcription and one ffmpeg job run at a time.
- `get_audio_file` returns the audio as base64, which is large for long clips; prefer `export_audio`.
- Transcription and uploads accept files up to 5 MB; transcription is also limited to 120 seconds. An edit joins at most 10 clips totalling 600 seconds.
- Whisper stays in RAM once used, next to the loaded Kokoro-82M int8 model; the free plan's memory may not hold both comfortably.
- Speech, transcription and edit requests share one limit of 20 per minute in total (`RATE_LIMIT_PER_MINUTE`). It is counted in memory, so it resets on restart and is not per user. Library calls, voice listing, uploads and downloads are not limited.
- There is one text-to-speech provider (Kokoro-82M), so there is no fallback yet when it fails.
- The first speech request after a cold start loads the Kokoro model and can take a while; previews speak a fixed Japanese sentence.
