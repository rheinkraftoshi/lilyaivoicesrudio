import os

os.environ.setdefault("STUDIO_API_KEY", "test-key")

from api.mcp import handle_rpc  # noqa: E402


def rpc(method, params=None, request_id=1):
    return handle_rpc({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}})


def call(name, arguments):
    return rpc("tools/call", {"name": name, "arguments": arguments})["result"]


def test_tools_list_has_the_thirteen_tools():
    names = {tool["name"] for tool in rpc("tools/list")["result"]["tools"]}
    assert names == {
        "list_voices",
        "get_voice_details",
        "preview_voice",
        "generate_speech",
        "get_audio_file",
        "transcribe_audio",
        "edit_audio",
        "save_to_library",
        "list_library",
        "get_library_item",
        "update_library_item",
        "delete_library_item",
        "export_audio",
    }


def test_notification_gets_no_reply():
    assert handle_rpc({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None


def test_unknown_tool_is_a_protocol_error():
    assert rpc("tools/call", {"name": "nope"})["error"]["code"] == -32602


def test_empty_text_is_a_tool_error():
    assert call("generate_speech", {"text": " ", "voice": "x"})["isError"] is True


def test_speed_out_of_range_is_a_tool_error():
    assert call("generate_speech", {"text": "hi", "voice": "x", "speed": 9})["isError"] is True


def test_bad_audio_id_is_a_tool_error():
    assert call("get_audio_file", {"audio_id": "../etc/passwd"})["isError"] is True


def test_edit_without_clips_is_a_tool_error():
    assert call("edit_audio", {"audio_ids": []})["isError"] is True


def test_unknown_voice_details_is_a_tool_error():
    assert call("get_voice_details", {"voice": "piper:nope"})["isError"] is True


def test_library_tools_reject_missing_or_unknown_ids():
    assert call("save_to_library", {})["isError"] is True
    assert call("get_library_item", {"item_id": "a" * 32})["isError"] is True
    assert call("update_library_item", {})["isError"] is True
    assert call("update_library_item", {"item_id": "a" * 32, "title": "New"})["isError"] is True
    assert call("delete_library_item", {})["isError"] is True
    assert call("export_audio", {"id": "a" * 32})["isError"] is True
    assert call("export_audio", {})["isError"] is True
