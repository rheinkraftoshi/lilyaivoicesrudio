"""Minimal MCP server over HTTP: JSON-RPC 2.0, tools only, no streaming."""
import base64
import json

from api import config, speech
from engine import audio_store

PROTOCOL_VERSION = "2025-03-26"

TOOLS = [
    {
        "name": "list_voices",
        "description": "List the available text-to-speech voices.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "generate_speech",
        "description": "Turn text into a WAV file. Returns an audio_id for get_audio_file.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "voice": {"type": "string", "description": "Voice id from list_voices"},
                "speed": {"type": "number", "minimum": 0.5, "maximum": 2.0, "default": 1.0},
            },
            "required": ["text", "voice"],
        },
    },
    {
        "name": "get_audio_file",
        "description": "Fetch a generated WAV as base64. Files expire after about an hour.",
        "inputSchema": {
            "type": "object",
            "properties": {"audio_id": {"type": "string"}},
            "required": ["audio_id"],
        },
    },
]
TOOL_NAMES = {tool["name"] for tool in TOOLS}


def _call_tool(name, args):
    if name == "list_voices":
        return speech.list_voices()
    if name == "generate_speech":
        return speech.create_speech(args.get("text"), args.get("voice"), args.get("speed", 1.0))
    path = audio_store.path_for(config.AUDIO_DIR, args.get("audio_id", ""))
    return {"mime_type": "audio/wav", "base64": base64.b64encode(path.read_bytes()).decode()}


def _error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def _tool_result(params):
    name = params.get("name")
    if name not in TOOL_NAMES:
        return None
    try:
        data = _call_tool(name, params.get("arguments") or {})
        return {"content": [{"type": "text", "text": json.dumps(data)}]}
    except (ValueError, FileNotFoundError) as error:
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
            "serverInfo": {"name": "lily-voice-studio", "version": "0.1.0"},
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
