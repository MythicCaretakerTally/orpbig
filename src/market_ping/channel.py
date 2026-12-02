# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""Day-2 public channel: one free digest per UTC day + bot CTA. Fail-closed."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from market_ping.digest import format_digest_html
from market_ping.radar_client import fetch_snapshot

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PACKAGE_ROOT / "data"
STATE_PATH = DATA_DIR / "channel_posts.json"


def channel_chat_id() -> str | None:
    raw = (os.environ.get("MARKET_PING_CHANNEL_ID") or "").strip()
    return raw or None


def channel_hour_utc() -> int:
    try:
        h = int(os.environ.get("MARKET_PING_CHANNEL_HOUR_UTC") or "12")
    except ValueError:
        h = 12
    return max(0, min(23, h))


def owner_user_ids() -> set[int]:
    raw = (os.environ.get("MARKET_PING_OWNER_IDS") or "").strip()
    out: set[int] = set()
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            out.add(int(part))
        except ValueError:
            continue
    return out


def is_owner(user_id: int) -> bool:
    return int(user_id) in owner_user_ids()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _utc_day(dt: datetime | None = None) -> str:
    return (dt or _utc_now()).strftime("%Y-%m-%d")


def _load_state() -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not STATE_PATH.is_file():
        return {"last_post_day": None, "last_ok": None, "last_error": None}
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"last_post_day": None, "last_ok": None, "last_error": None}
        return data
    except (OSError, json.JSONDecodeError):
        return {"last_post_day": None, "last_ok": None, "last_error": None}


def _save_state(data: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def already_posted_today() -> bool:
    return _load_state().get("last_post_day") == _utc_day()


def bot_deeplink(username: str | None) -> str:
    uname = (username or "").lstrip("@").strip()
    if not uname:
        return "(открой бота из профиля канала)"
    return f"https://t.me/{uname}"


def channel_footer_html(bot_username: str | None) -> str:
    link = bot_deeplink(bot_username)
    uname = (bot_username or "").lstrip("@") or "бот"
    return (
        "\n\n———\n"
        f"Личный дайджест в боте: <a href=\"{link}\">@{uname}</a>\n"
        "Бесплатно — лимит /digest в сутки · платный доступ — /subscribe\n"
        "<i>Не финансовый совет · не торговый сигнал · фьючерсы только watch</i>"
    )


def build_channel_post(bot_username: str | None) -> tuple[str, bool]:
    """Return (html, radar_usable). usable=False → do not burn daily slot."""
    snap = fetch_snapshot()
    if snap.get("error") and snap.get("ok") is not True:
        # unreachable / http error — retry later
        return (
            "<b>Дайджест отказ</b>\n"
            f"Radar: <code>{snap.get('error')}</code>\n"
            "<i>Пост не засчитан — повторим позже.</i>",
            False,
        )
    body = format_digest_html(snap)
    body += channel_footer_html(bot_username)
    # ok=false from radar (degraded) still posts once as honest refuse
    return body, True


SendFn = Callable[[str | int, str], None]


def try_auto_post(
    *,
    send_html: SendFn,
    bot_username: str | None,
    force: bool = False,
) -> dict[str, Any]:
    """Post one digest to channel if due. Returns status dict for logs."""
    chat = channel_chat_id()
    if not chat:
        return {"posted": False, "reason": "channel_not_configured"}

    now = _utc_now()
    if not force:
        if already_posted_today():
            return {"posted": False, "reason": "already_today", "day": _utc_day(now)}
        if now.hour < channel_hour_utc():
            return {
                "posted": False,
                "reason": "before_hour",
                "hour_utc": channel_hour_utc(),
                "now_hour": now.hour,
            }

    text, usable = build_channel_post(bot_username)
    if not usable and not force:
        state = _load_state()
        state["last_error"] = "radar_unusable"
        state["last_ok"] = False
        _save_state(state)
        return {"posted": False, "reason": "radar_unusable"}

    try:
        send_html(chat, text)
    except Exception as exc:  # noqa: BLE001
        state = _load_state()
        state["last_error"] = str(exc)[:400]
        state["last_ok"] = False
        _save_state(state)
        return {"posted": False, "reason": "telegram_send_failed", "error": str(exc)[:200]}

    state = _load_state()
    if usable or force:
        state["last_post_day"] = _utc_day(now)
    state["last_ok"] = True
    state["last_error"] = None
    state["last_force"] = bool(force)
    _save_state(state)
    return {"posted": True, "day": state["last_post_day"], "force": bool(force)}
