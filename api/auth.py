import hmac

from fastapi import Header, HTTPException

from api import config


def require_key(authorization: str = Header(default="")):
    token = authorization.removeprefix("Bearer ")
    if not hmac.compare_digest(token.encode(), config.STUDIO_API_KEY.encode()):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
