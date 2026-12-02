# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""Paid allowlist + Stars subscription + free digest quota."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from market_ping.payments import has_active_subscription, subscription_expires_at

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PACKAGE_ROOT / "data"
USAGE_PATH = DATA_DIR / "digest_usage.json"


def paid_user_ids() -> set[int]:
    raw = (os.environ.get("MARKET_PING_PAID_IDS") or "").strip()
    out: set[int] = set()
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            out.add(int(part))
        except ValueError:
            continue
    # optional file data/paid_ids.txt — one id per line
    paid_file = DATA_DIR / "paid_ids.txt"
    if paid_file.is_file():
        for line in paid_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                out.add(int(line))
            except ValueError:
                continue
    return out


def free_digest_limit() -> int:
    try:
        return max(0, int(os.environ.get("MARKET_PING_FREE_DIGEST_PER_DAY") or "3"))
    except ValueError:
        return 3


def is_paid(user_id: int) -> bool:
    if int(user_id) in paid_user_ids():
        return True
    return has_active_subscription(user_id)


def access_label(user_id: int) -> str:
    if int(user_id) in paid_user_ids():
        return "paid_allowlist"
    exp = subscription_expires_at(user_id)
    if exp and exp > datetime.now(timezone.utc):
        return f"paid_until_{exp.strftime('%Y-%m-%d')}"
    return "free"


def _paid_file_ids() -> list[int]:
    paid_file = DATA_DIR / "paid_ids.txt"
    if not paid_file.is_file():
        return []
    out: list[int] = []
    for line in paid_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            out.append(int(line))
        except ValueError:
            continue
    return out


def grant_paid_file(user_id: int) -> bool:
    """Append id to data/paid_ids.txt. Returns True if newly added."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    paid_file = DATA_DIR / "paid_ids.txt"
    uid = int(user_id)
    existing = set(_paid_file_ids())
    if uid in existing:
        return False
    if not paid_file.is_file():
        paid_file.write_text(
            "# One Telegram user id per line (from /whoami)\n" f"{uid}\n",
            encoding="utf-8",
        )
        return True
    with paid_file.open("a", encoding="utf-8") as fh:
        fh.write(f"{uid}\n")
    return True


def revoke_paid_file(user_id: int) -> bool:
    """Remove id from data/paid_ids.txt. Returns True if removed."""
    paid_file = DATA_DIR / "paid_ids.txt"
    if not paid_file.is_file():
        return False
    uid = int(user_id)
    lines = paid_file.read_text(encoding="utf-8").splitlines()
    kept: list[str] = []
    removed = False
    for line in lines:
        raw = line.strip()
        if raw and not raw.startswith("#"):
            try:
                if int(raw) == uid:
                    removed = True
                    continue
            except ValueError:
                pass
        kept.append(line)
    if removed:
        paid_file.write_text("\n".join(kept) + ("\n" if kept else ""), encoding="utf-8")
    return removed


def _utc_day() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _load_usage() -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not USAGE_PATH.is_file():
        return {"day": _utc_day(), "counts": {}}
    try:
        data = json.loads(USAGE_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"day": _utc_day(), "counts": {}}
        if data.get("day") != _utc_day():
            return {"day": _utc_day(), "counts": {}}
        if not isinstance(data.get("counts"), dict):
            data["counts"] = {}
        return data
    except (OSError, json.JSONDecodeError):
        return {"day": _utc_day(), "counts": {}}


def _save_usage(data: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    USAGE_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def can_digest(user_id: int) -> tuple[bool, str]:
    """Return (allowed, reason_ru)."""
    if is_paid(user_id):
        return True, "paid"
    limit = free_digest_limit()
    if limit <= 0:
        return False, "нужен платный доступ (см. /subscribe)"
    usage = _load_usage()
    key = str(int(user_id))
    used = int(usage["counts"].get(key) or 0)
    if used >= limit:
        return False, f"бесплатный лимит {limit}/день исчерпан — /subscribe"
    return True, f"free {used + 1}/{limit}"


def record_digest(user_id: int) -> None:
    if is_paid(user_id):
        return
    usage = _load_usage()
    key = str(int(user_id))
    usage["counts"][key] = int(usage["counts"].get(key) or 0) + 1
    _save_usage(usage)
