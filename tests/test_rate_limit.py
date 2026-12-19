import os

os.environ.setdefault("STUDIO_API_KEY", "test-key")

import pytest  # noqa: E402

from api import config, rate_limit  # noqa: E402
from api.mcp import handle_rpc  # noqa: E402


@pytest.fixture(autouse=True)
def small_empty_window(monkeypatch):
    rate_limit._hits.clear()
    monkeypatch.setattr(config, "RATE_LIMIT_PER_MINUTE", 2)


def test_blocks_requests_over_the_limit():
    rate_limit.check()
    rate_limit.check()
    with pytest.raises(rate_limit.RateLimitError):
        rate_limit.check()


def test_old_requests_stop_counting_after_a_minute(monkeypatch):
    rate_limit.check()
    rate_limit.check()
    later = rate_limit.time.monotonic() + 61
    monkeypatch.setattr(rate_limit.time, "monotonic", lambda: later)
    rate_limit.check()


def test_mcp_reports_the_limit_as_a_tool_error():
    rate_limit.check()
    rate_limit.check()
    message = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "generate_speech", "arguments": {"text": "hi", "voice": "x"}},
    }
    result = handle_rpc(message)["result"]
    assert result["isError"] is True
    assert "Too many requests" in result["content"][0]["text"]
