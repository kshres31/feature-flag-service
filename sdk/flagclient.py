"""Tiny client for feature-flag-service. Stdlib only so it can be copied into any project."""
import json
import time
import urllib.request


class FlagClient:
    def __init__(self, base_url, ttl=30, timeout=2):
        self.base_url = base_url.rstrip("/")
        self.ttl = ttl
        self.timeout = timeout
        self._cache = {}  # user id -> (fetched_at, flags)

    def _fetch(self, user):
        req = urllib.request.Request(
            f"{self.base_url}/evaluate",
            data=json.dumps({"user": user}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as res:
            return json.load(res)

    def all_flags(self, user):
        cache_key = json.dumps(user, sort_keys=True)
        cached = self._cache.get(cache_key)
        if cached and time.monotonic() - cached[0] < self.ttl:
            return cached[1]
        try:
            flags = self._fetch(user)
        except OSError:
            # service down: keep serving stale values rather than flipping everything off
            return cached[1] if cached else {}
        self._cache[cache_key] = (time.monotonic(), flags)
        return flags

    def is_enabled(self, key, user, default=False):
        return self.all_flags(user).get(key, default)
