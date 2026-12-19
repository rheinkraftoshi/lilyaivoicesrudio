"""Minimal MCP server over HTTP: JSON-RPC 2.0, tools only, no streaming."""
import base64
import json

from api import config, editing, rate_limit, speech, transcription
from engine import audio_store

PROTOCOL_VERSION = "2025-03-26"

TOOLS = [
    {
        "name": "list_voices",
        "description": "List the available text-to-speech voices with their language, quality and size.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "language": {"type": "string", "description": "Optional language code prefix such as en or en_GB"}
            },
        },
    },
    {
        "name": "get_voice_details",
        "description": "Describe one voice: provider, language, quality, sample rate, size and whether it is loaded.",
        "inputSchema": {
            "type": "object",
            "properties": {"voice": {"type": "string", "description": "Voice id from list_voices"}},
            "required": ["voice"],
        },
    },
    {
        "name": "preview_voice",
        "description": "Say a short fixed English sentence in a voice. Returns an audio_id for get_audio_file.",
        "inputSchema": {
            "type": "object",
            "properties": {"voice": {"type": "string", "description": "Voice id from list_voices"}},
            "required": ["voice"],
        },
    },
    {
        "name": "generate_speech",
        "description": "Turn text into a WAV file. Returns an audio_id for get_audio_file.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "voice": {"type": "string", "description": "Voice id from list_voices, such as piper:en_US-lessac-low"},
                "speed": {"type": "number", "minimum": 0.5, "maximum": 2.0, "default": 1.0},
            },
            "required": ["text", "voice"],
        },
    },
    {
        "name": "get_audio_file",
        "description": "Fetch stored audio (generated or edited) as base64. Files expire after about an hour.",
        "inputSchema": {
            "type": "object",
            "properties": {"audio_id": {"type": "string"}},
            "required": ["audio_id"],
        },
    },
    {
        "name": "transcribe_audio",
        "description": (
            "Transcribe speech to text with timestamps. Give audio_id (from generate_speech) "
            "or audio_base64 (WAV, MP3, M4A, WebM and similar). Limited in size and length."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "audio_id": {"type": "string"},
                "audio_base64": {"type": "string"},
                "language": {"type": "string", "description": "Optional code such as en; auto-detected if omitted"},
            },
        },
    },
    {
        "name": "edit_audio",
        "description": (
            "Join, trim, change the volume of and convert stored audio. The clips in audio_ids are joined "
            "in order, then start and end (seconds) cut the joined audio, then gain_db changes the volume. "
            "Returns a new audio_id; the originals are kept."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "audio_ids": {"type": "array", "items": {"type": "string"}, "minItems": 1},
                "start": {"type": "number", "minimum": 0},
                "end": {"type": "number", "minimum": 0},
                "gain_db": {
                    "type": "number",
                    "minimum": -editing.MAX_GAIN_DB,
                    "maximum": editing.MAX_GAIN_DB,
                    "default": 0,
                },
                "format": {"type": "string", "enum": list(editing.FORMATS), "default": "wav"},
            },
            "required": ["audio_ids"],
        },
    },
]
TOOL_NAMES = {tool["name"] for tool in TOOLS}


def _audio_bytes(args):
    if args.get("audio_id"):
        return audio_store.path_for(config.AUDIO_DIR, args["audio_id"]).read_bytes()
    if args.get("audio_base64"):
        return base64.b64decode(args["audio_base64"], validate=True)
    raise ValueError("Provide audio_id or audio_base64")


def _call_tool(name, args):
    if name == "list_voices":
        return speech.list_voices(args.get("language"))
    if name == "get_voice_details":
        return speech.get_voice(args.get("voice"))
    if name == "preview_voice":
        return speech.preview_voice(args.get("voice"))
    if name == "generate_speech":
        return speech.create_speech(args.get("text"), args.get("voice"), args.get("speed", 1.0))
    if name == "transcribe_audio":
        return transcription.transcribe_audio(_audio_bytes(args), args.get("language"))
    if name == "edit_audio":
        return editing.edit_audio(
            args.get("audio_ids"), args.get("start"), args.get("end"), args.get("gain_db", 0), args.get("format", "wav")
        )
    path = audio_store.path_for(config.AUDIO_DIR, args.get("audio_id", ""))
    return {"mime_type": audio_store.media_type(path), "base64": base64.b64encode(path.read_bytes()).decode()}


def _error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def _tool_result(params):
    name = params.get("name")
    if name not in TOOL_NAMES:
        return None
    try:
        data = _call_tool(name, params.get("arguments") or {})
        return {"content": [{"type": "text", "text": json.dumps(data)}]}
    except (ValueError, FileNotFoundError, rate_limit.RateLimitError) as error:
        return {"content": [{"type": "text", "text": str(error)}], "isError": True}


def handle_rpc(message):
    """Return the JSON-RPC response, or None for notifications."""
    request_id = message.get("id")
    if request_id is None:
        return None
    method = message.get("method")
    if method == "initialize":
        result = {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "lily-voice-studio", "version": "0.4.0"},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        result = _tool_result(message.get("params") or {})
        if result is None:
            return _error(request_id, -32602, "Unknown tool")
    else:
        return _error(request_id, -32601, f"Method not found: {method}")
    return {"jsonrpc": "2.0", "id": request_id, "result": result}
