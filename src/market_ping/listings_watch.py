"""Binance spot listing / delist diff — push opt-in, observation only."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import httpx

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PACKAGE_ROOT / "data"
STATE_PATH = DATA_DIR / "binance_spot_symbols.json"
_UA = "dup-market-ping/0.8.1-listings"
_TIMEOUT = 20.0


def _load_state() -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not STATE_PATH.is_file():
        return {"symbols": [], "updated_at": 0}
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"symbols": [], "updated_at": 0}
        if not isinstance(data.get("symbols"), list):
            data["symbols"] = []
        return data
    except (OSError, json.JSONDecodeError):
        return {"symbols": [], "updated_at": 0}


def _save_state(data: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def fetch_binance_usdt_symbols() -> dict[str, Any]:
    try:
        with httpx.Client(
            timeout=_TIMEOUT,
            headers={"User-Agent": _UA, "Accept": "application/json"},
            follow_redirects=True,
        ) as c:
            r = c.get("https://api.binance.com/api/v3/exchangeInfo")
            if r.status_code >= 400:
                return {"ok": False, "error": f"http_{r.status_code}"}
            d = r.json()
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)[:120]}
    syms: set[str] = set()
    for row in d.get("symbols") or []:
        if not isinstance(row, dict):
            continue
        if row.get("status") != "TRADING":
            continue
        if row.get("quoteAsset") != "USDT":
            continue
        if row.get("isSpotTradingAllowed") is False:
            continue
        s = str(row.get("symbol") or "")
        if s:
            syms.add(s)
    if not syms:
        return {"ok": False, "error": "empty"}
    return {"ok": True, "symbols": sorted(syms), "n": len(syms)}


def diff_listings() -> dict[str, Any]:
    """Compare live Binance USDT spot set vs last snapshot.

    First successful fetch only seeds state (no spam). Later diffs return added/removed.
    """
    live = fetch_binance_usdt_symbols()
    if not live.get("ok"):
        return {"ok": False, "error": live.get("error"), "added": [], "removed": []}
    new_set = set(live["symbols"])
    state = _load_state()
    old = [str(s) for s in (state.get("symbols") or []) if s]
    if not old:
        _save_state(
            {
                "symbols": sorted(new_set),
                "updated_at": int(time.time()),
                "seeded": True,
            }
        )
        return {
            "ok": True,
            "seeded": True,
            "added": [],
            "removed": [],
            "n": len(new_set),
        }
    old_set = set(old)
    added = sorted(new_set - old_set)
    removed = sorted(old_set - new_set)
    if added or removed:
        _save_state(
            {
                "symbols": sorted(new_set),
                "updated_at": int(time.time()),
                "seeded": True,
            }
        )
    else:
        state["updated_at"] = int(time.time())
        _save_state(state)
    return {
        "ok": True,
        "seeded": False,
        "added": added[:40],
        "removed": removed[:40],
        "n": len(new_set),
        "added_n": len(added),
        "removed_n": len(removed),
    }


def format_listings_diff_html(diff: dict[str, Any], *, lang: str = "ru") -> str:
    en = str(lang).startswith("en")
    if not diff.get("ok"):
        return (
            f"<b>{'Listings watch' if en else 'Листинги watch'}</b>\n"
            f"<code>{diff.get('error')}</code>"
        )
    if diff.get("seeded"):
        return (
            f"<b>{'Listings watch seeded' if en else 'Листинги: база записана'}</b>\n"
            f"n={diff.get('n')} Binance USDT spot\n"
            f"<i>{'Next diffs will notify subscribers' if en else 'Дальше — пуш подписчикам при изменениях'}</i>"
        )
    lines = [
        f"<b>{'Binance listings diff' if en else 'Binance · листинги / делистинги'}</b>",
        f"n={diff.get('n')} · +{diff.get('added_n', 0)} / −{diff.get('removed_n', 0)}",
    ]
    added = diff.get("added") or []
    removed = diff.get("removed") or []
    if added:
        lines.append("<b>+</b> " + ", ".join(f"<code>{s}</code>" for s in added[:15]))
        if len(added) > 15:
            lines.append(f"… +{len(added) - 15}")
    if removed:
        lines.append("<b>−</b> " + ", ".join(f"<code>{s}</code>" for s in removed[:15]))
        if len(removed) > 15:
            lines.append(f"… −{len(removed) - 15}")
    if not added and not removed:
        lines.append("no change" if en else "без изменений")
    lines.append(
        "<i>Not a listing signal · your risk</i>"
        if en
        else "<i>Не листинг-сигнал · риск на вас</i>"
    )
    return "\n".join(lines)
