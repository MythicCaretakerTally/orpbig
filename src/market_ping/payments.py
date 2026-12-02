# free signals: https://194-242-56-10.sslip.io/m/gh
"""Telegram Stars (XTR) — one invoice → 30 days paid access. Not a market signal."""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PACKAGE_ROOT / "data"
SUBS_PATH = DATA_DIR / "subscriptions.json"
PAYLOAD_PREFIX = "mping_month_v1"


def stars_price() -> int:
    try:
        return max(1, int(os.environ.get("MARKET_PING_STARS_PRICE") or "350"))
    except ValueError:
        return 350


def paid_days() -> int:
    try:
        return max(1, int(os.environ.get("MARKET_PING_PAID_DAYS") or "30"))
    except ValueError:
        return 30


def stars_enabled() -> bool:
    raw = (os.environ.get("MARKET_PING_STARS_ENABLED") or "1").strip().lower()
    return raw not in {"0", "false", "no", "off"}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _load_subs() -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not SUBS_PATH.is_file():
        return {"users": {}}
    try:
        data = json.loads(SUBS_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"users": {}}
        if not isinstance(data.get("users"), dict):
            data["users"] = {}
        return data
    except (OSError, json.JSONDecodeError):
        return {"users": {}}


def _save_subs(data: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SUBS_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def subscription_expires_at(user_id: int) -> datetime | None:
    data = _load_subs()
    row = data["users"].get(str(int(user_id)))
    if not isinstance(row, dict):
        return None
    raw = row.get("expires_at")
    if not raw:
        return None
    try:
        exp = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        return exp
    except ValueError:
        return None


def has_active_subscription(user_id: int) -> bool:
    exp = subscription_expires_at(user_id)
    return exp is not None and exp > _utc_now()


def grant_subscription(
    user_id: int,
    *,
    days: int | None = None,
    charge_id: str | None = None,
    stars: int | None = None,
) -> datetime:
    """Extend from max(now, current_expiry) by days. Returns new expiry UTC."""
    days = int(days if days is not None else paid_days())
    now = _utc_now()
    cur = subscription_expires_at(user_id)
    base = cur if cur and cur > now else now
    exp = base + timedelta(days=days)
    data = _load_subs()
    key = str(int(user_id))
    prev = data["users"].get(key) if isinstance(data["users"].get(key), dict) else {}
    charges = list(prev.get("charges") or [])
    if charge_id:
        charges.append(
            {
                "id": charge_id,
                "at": now.isoformat(),
                "stars": stars,
                "days": days,
            }
        )
        charges = charges[-20:]
    data["users"][key] = {
        "expires_at": exp.isoformat(),
        "updated_at": now.isoformat(),
        "charges": charges,
    }
    _save_subs(data)
    return exp


def invoice_payload(user_id: int) -> str:
    return f"{PAYLOAD_PREFIX}:{int(user_id)}"


def parse_invoice_payload(payload: str) -> int | None:
    raw = (payload or "").strip()
    if not raw.startswith(PAYLOAD_PREFIX + ":"):
        return None
    tail = raw.split(":", 1)[1]
    try:
        return int(tail)
    except ValueError:
        return None


def build_invoice_kwargs(chat_id: int, user_id: int) -> dict[str, Any]:
    price = stars_price()
    days = paid_days()
    return {
        "chat_id": chat_id,
        "title": "DUP Market Ping",
        "description": (
            f"Безлимитный /digest на {days} дн. "
            "Не сигналы, не авто-торговля, не финсовет."
        )[:255],
        "payload": invoice_payload(user_id),
        "provider_token": "",
        "currency": "XTR",
        "prices": [{"label": f"{days} дней доступа", "amount": price}],
    }
