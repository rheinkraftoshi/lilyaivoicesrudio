import os

os.environ.setdefault("STUDIO_API_KEY", "test-key")

import pytest  # noqa: E402

from api import config, transcription  # noqa: E402
from api.mcp import handle_rpc  # noqa: E402


def call_transcribe_tool(arguments):
    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "transcribe_audio", "arguments": arguments}}
    return handle_rpc(message)["result"]


def test_empty_audio_is_rejected():
    with pytest.raises(ValueError):
        transcription.transcribe_audio(b"")


def test_oversized_audio_is_rejected():
    with pytest.raises(ValueError):
        transcription.transcribe_audio(b"x" * (config.MAX_UPLOAD_BYTES + 1))


def test_malformed_language_is_rejected():
    with pytest.raises(ValueError):
        transcription.transcribe_audio(b"x", "english!")


def test_default_language_applies_only_when_none_is_given(monkeypatch):
    seen = {}
    monkeypatch.setattr(
        transcription.transcribe, "transcribe", lambda audio, language, *rest: seen.update(language=language) or {}
    )
    monkeypatch.setattr(config, "WHISPER_LANGUAGE", "en")
    transcription.transcribe_audio(b"x")
    assert seen["language"] == "en"
    transcription.transcribe_audio(b"x", "pt")
    assert seen["language"] == "pt"


def test_no_default_means_auto_detect(monkeypatch):
    seen = {}
    monkeypatch.setattr(
        transcription.transcribe, "transcribe", lambda audio, language, *rest: seen.update(language=language) or {}
    )
    monkeypatch.setattr(config, "WHISPER_LANGUAGE", "")
    transcription.transcribe_audio(b"x")
    assert seen["language"] is None


def test_tool_needs_an_audio_source():
    assert call_transcribe_tool({})["isError"] is True


def test_tool_rejects_bad_base64():
    assert call_transcribe_tool({"audio_base64": "%%%"})["isError"] is True


def test_tool_rejects_unknown_audio_id():
    assert call_transcribe_tool({"audio_id": "0" * 32})["isError"] is True
