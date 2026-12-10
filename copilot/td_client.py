"""Minimal Twelve Data REST client used for live diagnostics.

Only the cheap endpoints a support agent needs are wrapped (1 credit each):
`/api_usage` and `/symbol_search`. The key is sent in the recommended
`Authorization: apikey ...` header, never in the URL, so it can't leak into logs.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://api.twelvedata.com"


class TwelveDataError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class TwelveDataClient:
    def __init__(self, api_key: str | None = None, timeout: float = 10.0):
        self.api_key = api_key or os.environ.get("TWELVE_DATA_API_KEY")
        if not self.api_key:
            raise ValueError("Set TWELVE_DATA_API_KEY to use live diagnostics.")
        self.timeout = timeout

    def _get(self, path: str, **params) -> dict:
        query = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
        url = f"{BASE_URL}{path}" + (f"?{query}" if query else "")
        req = urllib.request.Request(url, headers={"Authorization": f"apikey {self.api_key}"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            try:
                data = json.loads(e.read().decode("utf-8"))
            except Exception:
                raise TwelveDataError(e.code, e.reason) from None
        # Twelve Data reports errors as {"code": ..., "message": ..., "status": "error"}
        if isinstance(data, dict) and data.get("status") == "error":
            raise TwelveDataError(int(data.get("code", 0)), str(data.get("message", "")))
        return data

    def api_usage(self) -> dict:
        return self._get("/api_usage")

    def symbol_search(self, symbol: str, outputsize: int = 5, show_plan: bool = True) -> list[dict]:
        data = self._get("/symbol_search", symbol=symbol, outputsize=outputsize,
                         show_plan=str(show_plan).lower())
        return data.get("data", [])


class MockTwelveDataClient:
    """Offline stand-in with realistic responses, for demos and tests."""

    def api_usage(self) -> dict:
        return {"timestamp": "2026-12-10 09:00:00", "current_usage": 8, "plan_limit": 8,
                "daily_usage": 742, "plan_daily_limit": 800, "plan_category": "basic"}

    def symbol_search(self, symbol: str, outputsize: int = 5, show_plan: bool = True) -> list[dict]:
        known = {
            "AAPL": [{"symbol": "AAPL", "instrument_name": "Apple Inc.", "exchange": "NASDAQ",
                      "instrument_type": "Common Stock", "country": "United States",
                      "currency": "USD", "access": {"global": "Basic", "plan": "Basic"}}],
            "BTC/USD": [{"symbol": "BTC/USD", "instrument_name": "Bitcoin US Dollar",
                         "exchange": "Coinbase Pro", "instrument_type": "Digital Currency",
                         "currency": "USD", "access": {"global": "Basic", "plan": "Basic"}}],
        }
        return known.get(symbol.upper(), [])[:outputsize]
