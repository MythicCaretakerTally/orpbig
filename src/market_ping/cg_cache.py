"""CoinGecko request gate — TTL cache + 429 cooldown. Fail-closed / stale-ok."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable

import httpx

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PACKAGE_ROOT / "data"
CACHE_PATH = DATA_DIR / "coingecko_cache.json"

# default TTLs (seconds)
TTL_PRICE = 600       # 10 min — simple/price
TTL_GLOBAL = 600      # 10 min — /global
TTL_COIN = 1800       # 30 min — /coins/{id} ATH etc.
COOLDOWN_429 = 900    # 15 min after any 429

_UA = "dup-market-ping/0.8.2-cg"
_mem: dict[str, Any] = {"entries": {}, "cooldown_until": 0.0}


def _load_disk() -> None:
    if _mem.get("_disk_loaded"):
        return
    _mem["_disk_loaded"] = True
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not CACHE_PATH.is_file():
        return
    try:
        data = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            if isinstance(data.get("entries"), dict):
                _mem["entries"] = data["entries"]
            _mem["cooldown_until"] = float(data.get("cooldown_until") or 0)
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        pass


def _save_disk() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    # prune expired beyond 2x TTL window to keep file small
    now = time.time()
    entries = {}
    for k, row in (_mem.get("entries") or {}).items():
        if not isinstance(row, dict):
            continue
        exp = float(row.get("expires_at") or 0)
        if exp + 3600 >= now:  # keep stale up to +1h for 429 fallback
            entries[k] = row
    payload = {
        "entries": entries,
        "cooldown_until": float(_mem.get("cooldown_until") or 0),
        "updated_at": int(now),
    }
    _mem["entries"] = entries
    try:
        CACHE_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass


def _get_entry(key: str) -> dict[str, Any] | None:
    _load_disk()
    row = (_mem.get("entries") or {}).get(key)
    return row if isinstance(row, dict) else None


def _put_entry(key: str, value: Any, ttl: float) -> None:
    _load_disk()
    now = time.time()
    _mem.setdefault("entries", {})[key] = {
        "value": value,
        "expires_at": now + ttl,
        "cached_at": now,
    }
    _save_disk()


def in_cooldown() -> bool:
    _load_disk()
    return time.time() < float(_mem.get("cooldown_until") or 0)


def mark_429() -> None:
    _load_disk()
    _mem["cooldown_until"] = time.time() + COOLDOWN_429
    _save_disk()


def get_cached(key: str, *, allow_stale: bool = False) -> tuple[Any | None, bool]:
    """Return (value, stale). value None if miss."""
    row = _get_entry(key)
    if not row:
        return None, False
    now = time.time()
    exp = float(row.get("expires_at") or 0)
    val = row.get("value")
    if now <= exp:
        return val, False
    if allow_stale:
        return val, True
    return None, False


def cg_get_json(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    cache_key: str,
    ttl: float,
    timeout: float = 12.0,
) -> dict[str, Any]:
    """GET CoinGecko with TTL cache. On 429: cooldown + return stale if any."""
    fresh, _ = get_cached(cache_key, allow_stale=False)
    if isinstance(fresh, dict):
        out = dict(fresh)
        out["_cache"] = "hit"
        return out

    if in_cooldown():
        stale, _ = get_cached(cache_key, allow_stale=True)
        if isinstance(stale, dict):
            out = dict(stale)
            out["_cache"] = "stale_cooldown"
            out["_stale"] = True
            return out
        return {"ok": False, "error": "coingecko_cooldown", "_cache": "miss"}

    try:
        with httpx.Client(
            timeout=timeout,
            headers={"User-Agent": _UA, "Accept": "application/json"},
            follow_redirects=True,
        ) as c:
            r = c.get(url, params=params or {})
            if r.status_code == 429:
                mark_429()
                stale, _ = get_cached(cache_key, allow_stale=True)
                if isinstance(stale, dict):
                    out = dict(stale)
                    out["_cache"] = "stale_429"
                    out["_stale"] = True
                    return out
                return {"ok": False, "error": "http_429", "_cache": "miss"}
            if r.status_code >= 400:
                stale, _ = get_cached(cache_key, allow_stale=True)
                if isinstance(stale, dict):
                    out = dict(stale)
                    out["_cache"] = "stale_http"
                    out["_stale"] = True
                    return out
                return {"ok": False, "error": f"http_{r.status_code}", "_cache": "miss"}
            data = r.json()
    except Exception as exc:  # noqa: BLE001
        stale, _ = get_cached(cache_key, allow_stale=True)
        if isinstance(stale, dict):
            out = dict(stale)
            out["_cache"] = "stale_err"
            out["_stale"] = True
            return out
        return {"ok": False, "error": str(exc)[:120], "_cache": "miss"}

    wrapped = {"ok": True, "data": data}
    _put_entry(cache_key, wrapped, ttl)
    wrapped = dict(wrapped)
    wrapped["_cache"] = "miss_store"
    return wrapped


def cached_call(
    key: str,
    ttl: float,
    fn: Callable[[], dict[str, Any]],
) -> dict[str, Any]:
    """Generic TTL wrapper for non-CG fetchers if needed."""
    fresh, _ = get_cached(key, allow_stale=False)
    if isinstance(fresh, dict):
        out = dict(fresh)
        out["_cache"] = "hit"
        return out
    try:
        val = fn()
    except Exception as exc:  # noqa: BLE001
        stale, _ = get_cached(key, allow_stale=True)
        if isinstance(stale, dict):
            out = dict(stale)
            out["_cache"] = "stale_err"
            out["_stale"] = True
            return out
        return {"ok": False, "error": str(exc)[:120]}
    if isinstance(val, dict) and val.get("ok"):
        _put_entry(key, val, ttl)
    out = dict(val) if isinstance(val, dict) else {"ok": False, "error": "bad"}
    out["_cache"] = "miss_store"
    return out
