"""Per-user symbol watchlist — persist, caps by paid/free."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from market_ping.access import is_paid
from market_ping.boards import norm_symbol

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PACKAGE_ROOT / "data"
PATH = DATA_DIR / "watches.json"

FREE_MAX = 5
PAID_MAX = 40


def _load() -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not PATH.is_file():
        return {"users": {}}
    try:
        data = json.loads(PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"users": {}}
        if not isinstance(data.get("users"), dict):
            data["users"] = {}
        return data
    except (OSError, json.JSONDecodeError):
        return {"users": {}}


def _save(data: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def max_watches(user_id: int) -> int:
    return PAID_MAX if is_paid(user_id) else FREE_MAX


def list_watches(user_id: int) -> list[str]:
    data = _load()
    row = data["users"].get(str(int(user_id)))
    if not isinstance(row, dict):
        return []
    syms = row.get("symbols") or []
    if not isinstance(syms, list):
        return []
    return [str(s) for s in syms if s]


def add_watch(user_id: int, symbol: str) -> tuple[bool, str]:
    sym = norm_symbol(symbol)
    if not sym or len(sym) < 2:
        return False, "нужен символ, напр. BTCUSDT"
    data = _load()
    key = str(int(user_id))
    row = data["users"].get(key) if isinstance(data["users"].get(key), dict) else {}
    syms = [str(s) for s in (row.get("symbols") or []) if s]
    if sym in syms:
        return True, f"уже в списке: {sym}"
    cap = max_watches(user_id)
    if len(syms) >= cap:
        return False, f"лимит слежения {cap} — /subscribe или убери лишнее"
    syms.append(sym)
    data["users"][key] = {"symbols": syms, "updated_at": int(time.time())}
    _save(data)
    return True, f"добавлено: {sym} ({len(syms)}/{cap})"


def remove_watch(user_id: int, symbol: str) -> tuple[bool, str]:
    sym = norm_symbol(symbol)
    data = _load()
    key = str(int(user_id))
    row = data["users"].get(key) if isinstance(data["users"].get(key), dict) else {}
    syms = [str(s) for s in (row.get("symbols") or []) if s]
    if sym not in syms:
        return False, f"нет в списке: {sym}"
    syms = [s for s in syms if s != sym]
    data["users"][key] = {"symbols": syms, "updated_at": int(time.time())}
    _save(data)
    return True, f"убрано: {sym} ({len(syms)}/{max_watches(user_id)})"


def clear_watches(user_id: int) -> None:
    data = _load()
    data["users"][str(int(user_id))] = {"symbols": [], "updated_at": int(time.time())}
    _save(data)
