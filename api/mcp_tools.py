"""MCP tool definitions: names, descriptions and input schemas."""
from api import editing


def _tool(name, description, properties=None, required=(), **extra):
    schema = {"type": "object", "properties": properties or {}}
    if required:
        schema["required"] = list(required)
    return {"name": name, "description": description, "inputSchema": schema, **extra}


_TEXT = {"type": "string"}
_VOICE = {"type": "string", "description": "Voice id from list_voices, such as piper:en_US-lessac-low"}
_ITEM = {"type": "string", "description": "Library item id"}
_TAGS = {"type": "array", "items": _TEXT}

TOOLS = [
    _tool(
        "list_voices",
        "List the available text-to-speech voices with their language, quality and size.",
        {"language": {"type": "string", "description": "Optional language code prefix such as en or en_GB"}},
    ),
    _tool(
        "get_voice_details",
        "Describe one voice: provider, language, quality, sample rate, size and whether it is loaded.",
        {"voice": _VOICE},
        ["voice"],
    ),
    _tool(
        "preview_voice",
        "Say a short fixed English sentence in a voice. Returns an audio_id.",
        {"voice": _VOICE},
        ["voice"],
    ),
    _tool(
        "generate_speech",
        "Turn text into a WAV file. Returns an audio_id, which is temporary: it expires after about an hour.",
        {"text": _TEXT, "voice": _VOICE, "speed": {"type": "number", "minimum": 0.5, "maximum": 2.0, "default": 1.0}},
        ["text", "voice"],
    ),
    _tool(
        "get_audio_file",
        "Fetch temporary audio as base64. For large files or for other services, use export_audio instead.",
        {"audio_id": _TEXT},
        ["audio_id"],
    ),
    _tool(
        "transcribe_audio",
        (
            "Transcribe speech to text with timestamps. Give audio_id (from generate_speech) "
            "or audio_base64 (WAV, MP3, M4A, WebM and similar). Limited in size and length."
        ),
        {
            "audio_id": _TEXT,
            "audio_base64": _TEXT,
            "language": {"type": "string", "description": "Optional code such as en; auto-detected if omitted"},
        },
    ),
    _tool(
        "edit_audio",
        (
            "Join, trim, change the volume of and convert audio. The clips in audio_ids (temporary audio ids or "
            "library item ids) are joined in order, then start and end (seconds) cut the joined audio, then "
            "gain_db changes the volume. Returns a new audio_id; the originals are kept."
        ),
        {
            "audio_ids": {"type": "array", "items": _TEXT, "minItems": 1},
            "start": {"type": "number", "minimum": 0},
            "end": {"type": "number", "minimum": 0},
            "gain_db": {"type": "number", "minimum": -editing.MAX_GAIN_DB, "maximum": editing.MAX_GAIN_DB, "default": 0},
            "format": {"type": "string", "enum": list(editing.FORMATS), "default": "wav"},
        },
        ["audio_ids"],
    ),
    _tool(
        "save_to_library",
        (
            "Save generated or edited audio (by audio_id) to the library with a title, tags and notes. "
            "Keeps the text and voice it was made from. Returns the library item; a warning says when "
            "the server has no persistent disk, in which case export the audio to keep it."
        ),
        {"audio_id": _TEXT, "title": _TEXT, "tags": _TAGS, "notes": _TEXT},
        ["audio_id"],
    ),
    _tool(
        "list_library",
        "List saved library items, newest first. Filter by text (title, notes, tags, spoken text) or by tag.",
        {"query": _TEXT, "tag": _TEXT, "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50}},
    ),
    _tool("get_library_item", "Full details of one library item, including the text it was made from.", {"item_id": _ITEM}, ["item_id"]),
    _tool(
        "update_library_item",
        "Change the title, tags or notes of a library item. Fields you leave out stay as they are; tags replace the old list.",
        {"item_id": _ITEM, "title": _TEXT, "tags": _TAGS, "notes": _TEXT},
        ["item_id"],
    ),
    _tool(
        "delete_library_item",
        "Permanently delete one library item and its audio.",
        {"item_id": _ITEM},
        ["item_id"],
        annotations={"destructiveHint": True},
    ),
    _tool(
        "export_audio",
        (
            "Hand audio to another service, such as a storage MCP. Takes a library item id or a temporary audio_id. "
            "Returns filename, mime_type, size_bytes, sha256 and a short-lived download_url that needs no key. "
            "Set inline_base64 for small files to get the bytes in the reply instead."
        ),
        {"id": {"type": "string", "description": "Library item id or audio_id"}, "inline_base64": {"type": "boolean", "default": False}},
        ["id"],
    ),
]
TOOL_NAMES = {tool["name"] for tool in TOOLS}
