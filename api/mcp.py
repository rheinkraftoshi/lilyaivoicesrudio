"""Minimal MCP server over HTTP: JSON-RPC 2.0, tools only, no streaming."""
import base64
import json

from api import config, editing, library, rate_limit, speech, transcription
from api.mcp_tools import TOOL_NAMES, TOOLS
from engine import audio_store

PROTOCOL_VERSION = "2025-03-26"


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
    if name == "save_to_library":
        return library.save_item(args.get("audio_id"), args.get("title"), args.get("tags"), args.get("notes"))
    if name == "list_library":
        return library.list_items(args.get("query"), args.get("tag"), args.get("limit", 50))
    if name == "get_library_item":
        return library.get_item(args.get("item_id"))
    if name == "update_library_item":
        return library.update_item(args.get("item_id"), args.get("title"), args.get("tags"), args.get("notes"))
    if name == "delete_library_item":
        return library.delete_item(args.get("item_id"))
    if name == "export_audio":
        return library.export_audio(args.get("id"), bool(args.get("inline_base64", False)))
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
            "serverInfo": {"name": "lily-voice-studio", "version": "0.6.0"},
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
