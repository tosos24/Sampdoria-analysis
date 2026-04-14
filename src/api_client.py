"""
api_client.py
-------------
Thin wrapper around the API-Football v3 REST API.

Features
--------
- Disk caching: every response is saved as JSON in data/raw/.
  Re-running fetch_data.py costs zero requests as long as the cache exists.
- Rate-limit guard: enforces a minimum 1.1-second gap between live calls
  so you never hit the per-minute cap on the free plan.
- Clean interface: .get() always returns the `response` list directly.

Usage
-----
    from src.api_client import FootballAPI
    api = FootballAPI(api_key="YOUR_KEY")
    data = api.get("fixtures", league=135, season=2024, team=511)
"""

import time
import json
import hashlib
import requests
from pathlib import Path

BASE_URL  = "https://v3.football.api-sports.io"
CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


class FootballAPI:

    def __init__(self, api_key: str, min_interval: float = 7):
        self.api_key      = api_key
        self.min_interval = min_interval
        self._last_call   = 0.0
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # ── Public ─────────────────────────────────────────────────────────────

    def get(self, endpoint: str, force_refresh: bool = False, **params) -> list:
        """
        Fetch `endpoint` with query params. Returns the `response` list.
        Reads from disk cache unless force_refresh=True.
        """
        cache_path = self._cache_path(endpoint, params)

        if not force_refresh and cache_path.exists():
            print(f"  [cache]  {endpoint}  {params}")
            return json.loads(cache_path.read_text())

        self._throttle()
        headers = {"x-apisports-key": self.api_key}
        print(f"  [live]   GET /{endpoint}  params={params}")

        resp = requests.get(f"{BASE_URL}/{endpoint}",
                            headers=headers, params=params, timeout=15)
        resp.raise_for_status()

        payload = resp.json()
        if payload.get("errors"):
            raise RuntimeError(f"API error: {payload['errors']}")

        data = payload.get("response", [])
        cache_path.write_text(json.dumps(data, indent=2))
        self._last_call = time.time()
        return data

    def remaining_requests(self) -> None:
        """Print how many daily requests remain (costs 1 request)."""
        resp = requests.get(
            f"{BASE_URL}/status",
            headers={"x-apisports-key": self.api_key},
            timeout=10
        )
        resp.raise_for_status()
        acc = resp.json().get("response", {}).get("requests", {})
        limit   = acc.get("limit_day", "?")
        current = acc.get("current", "?")
        remaining = (limit - current) if isinstance(limit, int) else "?"
        print(f"  Requests today: {current}/{limit}  |  remaining: {remaining}")

    # ── Internal ───────────────────────────────────────────────────────────

    def _throttle(self):
        elapsed = time.time() - self._last_call
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)

    @staticmethod
    def _cache_path(endpoint: str, params: dict) -> Path:
        key    = json.dumps({"ep": endpoint, "p": params}, sort_keys=True)
        digest = hashlib.md5(key.encode()).hexdigest()[:10]
        safe   = endpoint.replace("/", "_")
        return CACHE_DIR / f"{safe}_{digest}.json"
