"""Signed download links. The signature is the credential, so a link works without the access key."""
import hashlib
import hmac
import time

from api import config

# A separate key derived from the access key, so a link signature never equals the access key itself.
_KEY = hashlib.sha256(b"download-link:" + config.STUDIO_API_KEY.encode()).digest()


def _signature(ref, expires):
    return hmac.new(_KEY, f"{ref}.{expires}".encode(), hashlib.sha256).hexdigest()


def make_link(ref):
    """Return (url or None, expiry as epoch seconds). The url is None without a public base URL."""
    expires = int(time.time()) + config.DOWNLOAD_LINK_SECONDS
    if not config.PUBLIC_BASE_URL:
        return None, expires
    return f"{config.PUBLIC_BASE_URL}/download/{ref}?expires={expires}&sig={_signature(ref, expires)}", expires


def verify(ref, expires, signature):
    if expires < time.time():
        return False
    return hmac.compare_digest(signature.encode(), _signature(ref, expires).encode())
