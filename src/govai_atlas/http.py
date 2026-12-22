"""A small, polite HTTP client: identifies itself, waits between requests, never hammers a server."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from . import __version__

USER_AGENT = f"govai-atlas/{__version__} (+https://github.com/aryan17o6/govai-atlas)"


class FetchError(RuntimeError):
    pass


class Http:
    def __init__(self, timeout: float = 60, delay: float = 1.0):
        self.timeout = timeout
        self.delay = delay
        self._last = 0.0

    def get(self, url: str, accept: str = "*/*") -> bytes:
        wait = self.delay - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:  # noqa: S310 - fixed public sources
                return r.read()
        except urllib.error.HTTPError as e:
            raise FetchError(f"{url}: HTTP {e.code}") from e
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise FetchError(f"{url}: {e}") from e
        finally:
            self._last = time.monotonic()

    def json(self, url: str):
        return json.loads(self.get(url, accept="application/json").decode("utf-8"))
