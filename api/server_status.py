"""Read-only facts about this server, shown on the Config screen."""
from api import config, library, providers
from api.mcp_tools import TOOLS

VERSION = "0.6.0"


def get_status():
    return {
        "version": VERSION,
        "providers": providers.health(),
        "capabilities": {"cloning": providers.can_clone()},
        "library": library.storage_info(),
        "export": {"public_url_configured": bool(config.PUBLIC_BASE_URL), "link_seconds": config.DOWNLOAD_LINK_SECONDS},
        "limits": {
            "rate_limit_per_minute": config.RATE_LIMIT_PER_MINUTE,
            "max_text_chars": config.MAX_TEXT_CHARS,
            "max_upload_bytes": config.MAX_UPLOAD_BYTES,
            "max_audio_seconds": config.MAX_AUDIO_SECONDS,
            "max_edit_seconds": config.MAX_EDIT_SECONDS,
            "audio_ttl_seconds": config.AUDIO_TTL_SECONDS,
        },
        "mcp": {"path": "/mcp", "tools": [tool["name"] for tool in TOOLS]},
    }
