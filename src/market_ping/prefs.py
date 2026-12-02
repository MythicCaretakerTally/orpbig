"""Per-user prefs — language, scheduled digest, quiet hours."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PACKAGE_ROOT / "data"
PATH = DATA_DIR / "user_prefs.json"

DEFAULT_LANG = "ru"
VALID = frozenset({"ru", "en"})


def normalize_lang(raw: str | None) -> str:
    s = (raw or "").strip().lower().replace("_", "-")
    if s in {"ru", "rus", "russian", "ру", "рус"}:
        return "ru"
    if s in {"en", "eng", "english", "en-us", "en-gb"}:
        return "en"
    return DEFAULT_LANG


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


def _row(user_id: int) -> dict[str, Any]:
    data = _load()
    key = str(int(user_id))
    row = data["users"].get(key)
    return dict(row) if isinstance(row, dict) else {}


def _put(user_id: int, row: dict[str, Any]) -> None:
    data = _load()
    key = str(int(user_id))
    row = dict(row)
    row["updated_at"] = int(time.time())
    data["users"][key] = row
    _save(data)


def get_lang(user_id: int) -> str:
    return normalize_lang(str(_row(user_id).get("lang") or DEFAULT_LANG))


def set_lang(user_id: int, lang: str) -> str:
    lang = normalize_lang(lang)
    row = _row(user_id)
    row["lang"] = lang
    _put(user_id, row)
    return lang


def touch_chat(user_id: int, chat_id: int) -> None:
    row = _row(user_id)
    row["chat_id"] = int(chat_id)
    _put(user_id, row)


def get_digest_hour(user_id: int) -> int | None:
    row = _row(user_id)
    v = row.get("digest_hour_utc")
    if v is None or v == "" or str(v).lower() == "off":
        return None
    try:
        h = int(v)
    except (TypeError, ValueError):
        return None
    if 0 <= h <= 23:
        return h
    return None


def set_digest_hour(user_id: int, hour: int | None, *, chat_id: int | None = None) -> str:
    row = _row(user_id)
    if hour is None:
        row["digest_hour_utc"] = None
        msg = "digest schedule off"
    else:
        h = int(hour) % 24
        row["digest_hour_utc"] = h
        msg = f"digest schedule {h:02d}:00 UTC"
    if chat_id is not None:
        row["chat_id"] = int(chat_id)
    _put(user_id, row)
    return msg


def get_quiet_hours(user_id: int) -> tuple[int | None, int | None]:
    row = _row(user_id)
    try:
        a = row.get("quiet_start_utc")
        b = row.get("quiet_end_utc")
        sa = int(a) if a is not None and a != "" else None
        sb = int(b) if b is not None and b != "" else None
        if sa is not None and not (0 <= sa <= 23):
            sa = None
        if sb is not None and not (0 <= sb <= 23):
            sb = None
        return sa, sb
    except (TypeError, ValueError):
        return None, None


def set_quiet_hours(user_id: int, start: int | None, end: int | None) -> str:
    row = _row(user_id)
    if start is None or end is None:
        row["quiet_start_utc"] = None
        row["quiet_end_utc"] = None
        _put(user_id, row)
        return "quiet hours off"
    row["quiet_start_utc"] = int(start) % 24
    row["quiet_end_utc"] = int(end) % 24
    _put(user_id, row)
    return f"quiet {int(start) % 24:02d}–{int(end) % 24:02d} UTC"


def in_quiet_hours(user_id: int, *, now_ts: float | None = None) -> bool:
    start, end = get_quiet_hours(user_id)
    if start is None or end is None:
        return False
    from datetime import datetime, timezone

    hour = datetime.fromtimestamp(now_ts or time.time(), tz=timezone.utc).hour
    if start == end:
        return False
    if start < end:
        return start <= hour < end
    # wraps midnight
    return hour >= start or hour < end


def get_last_digest_day(user_id: int) -> str | None:
    v = _row(user_id).get("last_digest_day")
    return str(v) if v else None


def set_last_digest_day(user_id: int, day: str) -> None:
    row = _row(user_id)
    row["last_digest_day"] = day
    _put(user_id, row)


def list_scheduled_digest_users() -> list[dict[str, Any]]:
    """Users with digest_hour_utc set and known chat_id."""
    data = _load()
    out: list[dict[str, Any]] = []
    for key, row in (data.get("users") or {}).items():
        if not isinstance(row, dict):
            continue
        hour = row.get("digest_hour_utc")
        chat_id = row.get("chat_id")
        if hour is None or chat_id is None:
            continue
        try:
            h = int(hour)
            cid = int(chat_id)
            uid = int(key)
        except (TypeError, ValueError):
            continue
        if not (0 <= h <= 23):
            continue
        out.append(
            {
                "user_id": uid,
                "chat_id": cid,
                "hour": h,
                "lang": normalize_lang(str(row.get("lang") or DEFAULT_LANG)),
                "last_digest_day": row.get("last_digest_day"),
            }
        )
    return out


def get_listings_push(user_id: int) -> bool:
    return bool(_row(user_id).get("listings_push"))


def set_listings_push(user_id: int, on: bool, *, chat_id: int | None = None) -> str:
    row = _row(user_id)
    row["listings_push"] = bool(on)
    if chat_id is not None:
        row["chat_id"] = int(chat_id)
    _put(user_id, row)
    return "listings push on" if on else "listings push off"


def list_listings_push_users() -> list[dict[str, Any]]:
    data = _load()
    out: list[dict[str, Any]] = []
    for key, row in (data.get("users") or {}).items():
        if not isinstance(row, dict) or not row.get("listings_push"):
            continue
        chat_id = row.get("chat_id")
        if chat_id is None:
            continue
        try:
            out.append(
                {
                    "user_id": int(key),
                    "chat_id": int(chat_id),
                    "lang": normalize_lang(str(row.get("lang") or DEFAULT_LANG)),
                }
            )
        except (TypeError, ValueError):
            continue
    return out


def format_prefs_html(user_id: int, *, lang: str = "ru") -> str:
    en = str(lang).startswith("en")
    hour = get_digest_hour(user_id)
    qs, qe = get_quiet_hours(user_id)
    dig = f"{hour:02d}:00 UTC" if hour is not None else ("off" if en else "выкл")
    if qs is None or qe is None:
        quiet = "off" if en else "выкл"
    else:
        quiet = f"{qs:02d}–{qe:02d} UTC"
    listings = "on" if get_listings_push(user_id) else ("off" if en else "выкл")
    if not get_listings_push(user_id) and not en:
        listings = "выкл"
    if en:
        return (
            f"<b>Notify prefs</b>\n"
            f"Scheduled digest: <code>{dig}</code>\n"
            f"Quiet hours: <code>{quiet}</code>\n"
            f"Binance listing/delist push: <code>{listings}</code>\n"
            f"<i>Digest / listings = observation · not a signal</i>"
        )
    return (
        f"<b>Уведомления</b>\n"
        f"Дайджест по расписанию: <code>{dig}</code>\n"
        f"Тихие часы: <code>{quiet}</code>\n"
        f"Пуш листинг/делист Binance: <code>{listings}</code>\n"
        f"<i>Дайджест / листинги = наблюдение · не сигнал</i>"
    )
