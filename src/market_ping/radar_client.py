# free signals: https://194-242-56-10.sslip.io/m/gh
"""HTTP client for dup-market-radar — fail-closed, no invented prices."""

from __future__ import annotations

import os
from typing import Any

import httpx

DEFAULT_BASE = "http://127.0.0.1:8787"


def radar_base_url() -> str:
    return (os.environ.get("RADAR_BASE_URL") or DEFAULT_BASE).rstrip("/")


def radar_api_key() -> str | None:
    key = (os.environ.get("RADAR_API_KEY") or "").strip()
    return key or None


def _headers() -> dict[str, str]:
    h = {"Accept": "application/json", "User-Agent": "dup-market-ping/0.6"}
    key = radar_api_key()
    if key:
        h["X-API-Key"] = key
    return h


def _get_json(path: str, *, timeout: float) -> dict[str, Any]:
    url = f"{radar_base_url()}{path}"
    try:
        with httpx.Client(timeout=timeout) as client:
            r = client.get(url, headers=_headers())
            if r.status_code >= 400:
                return {"ok": False, "error": f"http_{r.status_code}", "body": r.text[:300]}
            data = r.json()
            if not isinstance(data, dict):
                return {"ok": False, "error": "response_not_object"}
            return data
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"radar_unreachable: {exc}"}


def fetch_health(timeout: float = 8.0) -> dict[str, Any]:
    return _get_json("/api/health", timeout=timeout)


def fetch_snapshot(timeout: float = 20.0) -> dict[str, Any]:
    return _get_json("/api/snapshot", timeout=timeout)


def fetch_bubbles(timeout: float = 12.0) -> dict[str, Any]:
    return _get_json("/api/ops/bubbles", timeout=timeout)


def fetch_worldtime(timeout: float = 8.0) -> dict[str, Any]:
    return _get_json("/api/ops/worldtime", timeout=timeout)


def fetch_fx(
    *,
    amount: str = "1",
    from_ccy: str = "USD",
    to_ccy: str = "EUR",
    timeout: float = 15.0,
) -> dict[str, Any]:
    from urllib.parse import urlencode

    q = urlencode(
        {
            "amount": str(amount)[:24],
            "from_ccy": str(from_ccy)[:8],
            "to_ccy": str(to_ccy)[:8],
        }
    )
    return _get_json(f"/api/ops/fx?{q}", timeout=timeout)
