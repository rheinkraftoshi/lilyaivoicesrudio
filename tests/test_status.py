import json
import os

os.environ.setdefault("STUDIO_API_KEY", "test-key")

from api import config, server_status  # noqa: E402


def test_status_describes_the_server(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "LIBRARY_DIR", str(tmp_path / "library"))
    status = server_status.get_status()
    json.dumps(status)
    assert status["capabilities"] == {"cloning": False}
    assert status["providers"][0]["name"] == "piper"
    assert status["library"]["items"] == 0 and status["library"]["max_items"] == config.MAX_LIBRARY_ITEMS
    assert isinstance(status["library"]["persistent"], bool)
    assert status["limits"]["rate_limit_per_minute"] == config.RATE_LIMIT_PER_MINUTE
    assert status["export"]["public_url_configured"] == bool(config.PUBLIC_BASE_URL)
    assert status["mcp"]["path"] == "/mcp" and "export_audio" in status["mcp"]["tools"]
