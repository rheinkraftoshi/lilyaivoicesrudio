import os

os.environ.setdefault("STUDIO_API_KEY", "test-key")

from api.mcp import handle_rpc  # noqa: E402


def rpc(method, params=None, request_id=1):
    return handle_rpc({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}})


def test_tools_list_has_the_seven_tools():
    names = {tool["name"] for tool in rpc("tools/list")["result"]["tools"]}
    assert names == {
        "list_voices",
        "get_voice_details",
        "preview_voice",
        "generate_speech",
        "get_audio_file",
        "transcribe_audio",
        "edit_audio",
    }


def test_notification_gets_no_reply():
    assert handle_rpc({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None


def test_unknown_tool_is_a_protocol_error():
    assert rpc("tools/call", {"name": "nope"})["error"]["code"] == -32602


def test_empty_text_is_a_tool_error():
    reply = rpc("tools/call", {"name": "generate_speech", "arguments": {"text": " ", "voice": "x"}})
    assert reply["result"]["isError"] is True


def test_speed_out_of_range_is_a_tool_error():
    args = {"text": "hi", "voice": "x", "speed": 9}
    assert rpc("tools/call", {"name": "generate_speech", "arguments": args})["result"]["isError"] is True


def test_bad_audio_id_is_a_tool_error():
    reply = rpc("tools/call", {"name": "get_audio_file", "arguments": {"audio_id": "../etc/passwd"}})
    assert reply["result"]["isError"] is True


def test_edit_without_clips_is_a_tool_error():
    reply = rpc("tools/call", {"name": "edit_audio", "arguments": {"audio_ids": []}})
    assert reply["result"]["isError"] is True


def test_unknown_voice_details_is_a_tool_error():
    reply = rpc("tools/call", {"name": "get_voice_details", "arguments": {"voice": "piper:nope"}})
    assert reply["result"]["isError"] is True
