import threading
import time
from collections import deque

from api import config


class RateLimitError(Exception):
    pass


# shortcut: one global window held in this process's memory, so it resets on restart and is not
# shared between workers or per client; upgrade when more than one instance or user is added
_hits = deque()
_lock = threading.Lock()


def check():
    """Count one expensive request, or raise RateLimitError when the last minute is full."""
    now = time.monotonic()
    with _lock:
        while _hits and now - _hits[0] > 60:
            _hits.popleft()
        if len(_hits) >= config.RATE_LIMIT_PER_MINUTE:
            raise RateLimitError("Too many requests, try again in a minute")
        _hits.append(now)
