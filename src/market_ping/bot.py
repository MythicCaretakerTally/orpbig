# free signals: https://194-242-56-10.sslip.io/m/gh
"""Market Ping bot — dashboard + RU/EN + Radar boards. No futures auto."""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

from market_ping import __version__
from market_ping.access import (
    access_label,
    can_digest,
    grant_paid_file,
    record_digest,
    revoke_paid_file,
)
from market_ping.alerts import (
    add_alert,
    format_alerts_html,
    list_alerts,
    parse_alert_line,
    remove_alert,
    scan_alerts,
)
from market_ping.boards import (
    collect_watch10,
    format_bubbles_html,
    format_listings_html,
    format_memes_html,
    format_oi_html,
    format_quote_html,
    format_watch10_html,
    format_whales_html,
    format_worldtime_html,
    mark_price_i,
    norm_symbol,
)  # norm_symbol used by charts send paths
from market_ping.channel import is_owner, owner_user_ids, try_auto_post
from market_ping.charts import (
    chart_symbol_buttons,
    parse_chart_callback,
    render_market_overview_png,
    render_pair_chart_png,
)
from market_ping.digest import (
    _fmt_price,
    collect_1h_movers,
    format_digest_html,
    format_funding_html,
    format_status_html,
)
from market_ping.fx import (
    convert_fx,
    format_fx_board_html,
    format_fx_html,
    parse_fx_line,
)
from market_ping.i18n import t
from market_ping.menu import (
    PENDING_ALERT_ADD,
    PENDING_ATH,
    PENDING_CALC,
    PENDING_CHART,
    PENDING_DIGEST_HOUR,
    PENDING_FX,
    PENDING_PAIR_CARD,
    PENDING_QUOTE,
    PENDING_VENUES,
    PENDING_WATCH_ADD,
    alert_inline,
    callback_to_action,
    home_inline,
    home_row,
    home_text,
    market_inline,
    page_text,
    prefs_inline,
    remove_reply_keyboard,
    result_inline,
    system_inline,
    trail_row,
    watch_inline,
)
from market_ping.strategies import (
    format_strategies_board_html,
    format_strategy_detail_html,
    strategies_list_inline,
    strategy_detail_inline,
)
from market_ping.venues import (
    fetch_multi_venue,
    format_venues_board_html,
    format_venues_html,
)
from market_ping.payments import (
    build_invoice_kwargs,
    grant_subscription,
    paid_days,
    parse_invoice_payload,
    stars_enabled,
    stars_price,
)
from market_ping.extras import (
    calc_position,
    fetch_ath,
    format_ath_html,
    format_calc_html,
    format_stress_html,
)
from market_ping.funding_cal import format_funding_calendar_html
from market_ping.heatmap import render_movers_heatmap_png
from market_ping.listings_watch import diff_listings, format_listings_diff_html
from market_ping.movers import format_15m_html
from market_ping.pair_card import format_pair_card_html
from market_ping.prefs import (
    format_prefs_html,
    get_lang,
    in_quiet_hours,
    list_listings_push_users,
    list_scheduled_digest_users,
    set_digest_hour,
    set_lang,
    set_last_digest_day,
    set_listings_push,
    set_quiet_hours,
    touch_chat,
)
from market_ping.radar_client import (
    fetch_bubbles,
    fetch_health,
    fetch_snapshot,
    fetch_worldtime,
    radar_base_url,
)
from market_ping.watches import (
    add_watch,
    clear_watches,
    list_watches,
    max_watches,
    remove_watch,
)

BOT_COMMANDS = [
    {"command": "start", "description": "Open panel / Открыть панель"},
    {"command": "menu", "description": "Panel / Панель"},
    {"command": "lang", "description": "Language RU|EN / Язык"},
]


def _token() -> str:
    root = Path(__file__).resolve().parents[2]
    load_dotenv(root / ".env")
    load_dotenv()
    tok = (os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip()
    if not tok:
        raise SystemExit("TELEGRAM_BOT_TOKEN missing — set in .env")
    return tok


def _watchlist_html(user_id: int, snap: dict[str, Any], lang: str) -> str:
    syms = list_watches(user_id)
    if not syms:
        return (
            f"<b>{t('watch_title', lang)}</b> 0/{max_watches(user_id)}\n"
            f"{t('watch_empty', lang)}"
        )
    lines = [f"<b>{t('watch_title', lang)}</b> {len(syms)}/{max_watches(user_id)}"]
    for sym in syms:
        mark = mark_price_i(snap, sym) if snap.get("ok") is not False else None
        price_s = _fmt_price(mark) if mark else "—"
        lines.append(f"<code>{sym}</code> · {price_s}")
    lines.append(t("watch_unwatch", lang))
    lines.append(t("not_advice", lang))
    return "\n".join(lines)


class MarketPingBot:
    def __init__(self, token: str) -> None:
        self.token = token
        self.api = f"https://api.telegram.org/bot{token}"
        self.offset = 0
        self.bot_username: str | None = None
        self._last_channel_check = 0.0
        self._last_alert_scan = 0.0
        self._last_schedule_check = 0.0
        self._last_listings_check = 0.0
        self._pending: dict[int, str] = {}
        self._chart_iv: dict[int, str] = {}
        self._last_chart_syms: dict[int, list[str]] = {}
        # Step history: back / forward / refresh current screen
        self._nav_cur: dict[int, str] = {}
        self._nav_back: dict[int, list[str]] = {}
        self._nav_fwd: dict[int, list[str]] = {}

    _NAV_SKIP = frozenset(
        {
            "back",
            "forward",
            "refresh",
            "lang_ru",
            "lang_en",
            "grant",
            "revoke",
            "post_channel",
        }
    )
    _NAV_MAX = 40

    def _lang(self, user_id: int) -> str:
        return get_lang(user_id)

    @staticmethod
    def _nav_norm(action: str) -> str:
        if action in {"start", "help", "menu"}:
            return "home"
        return action

    def _nav_push(self, user_id: int, action: str) -> None:
        key = self._nav_norm(action)
        if key in self._NAV_SKIP or not key:
            return
        cur = self._nav_cur.get(user_id)
        if cur == key:
            return
        if cur:
            stack = self._nav_back.setdefault(user_id, [])
            stack.append(cur)
            if len(stack) > self._NAV_MAX:
                del stack[: len(stack) - self._NAV_MAX]
            self._nav_fwd[user_id] = []
        self._nav_cur[user_id] = key

    def _nav_go_back(self, user_id: int) -> str | None:
        stack = self._nav_back.setdefault(user_id, [])
        if not stack:
            return None
        cur = self._nav_cur.get(user_id)
        prev = stack.pop()
        if cur:
            self._nav_fwd.setdefault(user_id, []).append(cur)
        self._nav_cur[user_id] = prev
        return prev

    def _nav_go_forward(self, user_id: int) -> str | None:
        stack = self._nav_fwd.setdefault(user_id, [])
        if not stack:
            return None
        cur = self._nav_cur.get(user_id)
        nxt = stack.pop()
        if cur:
            self._nav_back.setdefault(user_id, []).append(cur)
        self._nav_cur[user_id] = nxt
        return nxt

    def _call(self, method: str, **payload: Any) -> dict[str, Any]:
        with httpx.Client(timeout=60.0) as client:
            r = client.post(f"{self.api}/{method}", json=payload)
            data = r.json()
            if not data.get("ok"):
                raise RuntimeError(f"telegram {method}: {data}")
            return data

    def send_html(
        self,
        chat_id: int | str,
        text: str,
        *,
        reply_markup: dict[str, Any] | None = None,
    ) -> None:
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        self._call("sendMessage", **payload)

    def edit_html(
        self,
        chat_id: int | str,
        message_id: int,
        text: str,
        *,
        reply_markup: dict[str, Any] | None = None,
    ) -> bool:
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "message_id": message_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        try:
            self._call("editMessageText", **payload)
            return True
        except Exception as exc:  # noqa: BLE001
            print(f"editMessageText: {exc}")
            return False

    def send_stars_invoice(self, chat_id: int, user_id: int) -> None:
        self._call("sendInvoice", **build_invoice_kwargs(chat_id, user_id))

    def send_photo(
        self,
        chat_id: int | str,
        png: bytes,
        *,
        caption: str = "",
        reply_markup: dict[str, Any] | None = None,
        filename: str = "chart.png",
    ) -> None:
        data: dict[str, Any] = {"chat_id": str(chat_id), "caption": caption[:1024]}
        if reply_markup is not None:
            import json

            data["reply_markup"] = json.dumps(reply_markup)
        with httpx.Client(timeout=60.0) as client:
            r = client.post(
                f"{self.api}/sendPhoto",
                data=data,
                files={"photo": (filename, png, "image/png")},
            )
            payload = r.json()
            if not payload.get("ok"):
                raise RuntimeError(f"telegram sendPhoto: {payload}")

    def send_pair_chart(
        self,
        chat_id: int,
        user_id: int,
        symbol: str,
        *,
        interval: str | None = None,
    ) -> None:
        lang = self._lang(user_id)
        iv = interval or self._chart_iv.get(user_id) or "1h"
        self._chart_iv[user_id] = iv
        result = render_pair_chart_png(symbol, interval=iv, lang=lang)
        if not result.get("ok"):
            self.send_html(
                chat_id,
                t("chart_fail", lang, err=result.get("error") or "fail"),
                reply_markup=result_inline(lang=lang),
            )
            return
        syms = self._last_chart_syms.get(user_id) or [symbol]
        if norm_symbol(symbol) not in {norm_symbol(s) for s in syms}:
            syms = [symbol, *syms][:8]
            self._last_chart_syms[user_id] = syms
        markup = chart_symbol_buttons(syms, lang=lang, interval=iv)
        rows = list(markup.get("inline_keyboard") or [])
        rows.append(
            [{"text": t("btn_mkt_chart", lang), "callback_data": "mp:mkt_chart"}]
        )
        rows.append(trail_row(lang))
        rows.append(home_row(lang))
        self.send_photo(
            chat_id,
            result["png"],
            caption=str(result.get("caption") or symbol),
            reply_markup={"inline_keyboard": rows},
            filename=f"{norm_symbol(symbol)}_{iv}.png",
        )

    def send_market_chart(self, chat_id: int, user_id: int) -> None:
        lang = self._lang(user_id)
        iv = self._chart_iv.get(user_id) or "1h"
        result = render_market_overview_png(interval=iv, lang=lang)
        if not result.get("ok"):
            self.send_html(
                chat_id,
                t("chart_fail", lang, err=result.get("error") or "fail"),
                reply_markup=result_inline(lang=lang),
            )
            return
        syms = list(result.get("symbols") or ["BTC-USDT", "ETH-USDT", "SOL-USDT"])
        self._last_chart_syms[user_id] = [norm_symbol(s) for s in syms]
        markup = chart_symbol_buttons(syms, lang=lang, interval=iv)
        rows = list(markup.get("inline_keyboard") or [])
        rows.append(trail_row(lang))
        rows.append(home_row(lang))
        self.send_photo(
            chat_id,
            result["png"],
            caption=str(result.get("caption") or "market"),
            reply_markup={"inline_keyboard": rows},
            filename=f"market_{iv}.png",
        )

    def send_home(
        self,
        chat_id: int,
        user_id: int,
        *,
        edit_message_id: int | None = None,
        strip_bottom: bool = False,
    ) -> None:
        lang = self._lang(user_id)
        text = home_text(
            __version__,
            access=access_label(user_id),
            owner=is_owner(user_id),
            stars=stars_price(),
            days=paid_days(),
            lang=lang,
        )
        markup = home_inline(owner=is_owner(user_id), lang=lang)
        if edit_message_id is not None and self.edit_html(
            chat_id, edit_message_id, text, reply_markup=markup
        ):
            return
        if strip_bottom:
            self.send_html(
                chat_id,
                t("panel_below", lang),
                reply_markup=remove_reply_keyboard(),
            )
        self.send_html(chat_id, text, reply_markup=markup)

    def send_page(
        self,
        chat_id: int,
        user_id: int,
        page: str,
        *,
        edit_message_id: int | None = None,
    ) -> None:
        lang = self._lang(user_id)
        if page == "mkt":
            text, markup = page_text("mkt", lang), market_inline(lang=lang)
        elif page == "watch":
            text, markup = page_text("watch", lang), watch_inline(lang=lang)
        elif page == "alert":
            text, markup = page_text("alert", lang), alert_inline(lang=lang)
        else:
            text, markup = (
                page_text("sys", lang),
                system_inline(owner=is_owner(user_id), lang=lang),
            )
        if edit_message_id is not None and self.edit_html(
            chat_id, edit_message_id, text, reply_markup=markup
        ):
            return
        self.send_html(chat_id, text, reply_markup=markup)

    def maybe_channel_post(self, *, force: bool = False) -> dict[str, Any]:
        result = try_auto_post(
            send_html=self.send_html,
            bot_username=self.bot_username,
            force=force,
        )
        if result.get("posted") or result.get("reason") not in {
            "already_today",
            "before_hour",
            "channel_not_configured",
        }:
            print(f"channel: {result}")
        return result

    def scan_and_notify_alerts(self) -> None:
        snap = fetch_snapshot()
        for item in scan_alerts(snap):
            chat_id = item.get("chat_id")
            uid = int(item.get("user_id") or 0)
            if not chat_id:
                continue
            try:
                self.send_html(
                    int(chat_id),
                    str(item.get("text") or ""),
                    reply_markup=result_inline(lang=self._lang(uid)),
                )
            except Exception as exc:  # noqa: BLE001
                print(f"alert notify: {exc}")

    def push_scheduled_digests(self) -> None:
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        day = now.strftime("%Y-%m-%d")
        hour = now.hour
        users = [
            u
            for u in list_scheduled_digest_users()
            if int(u["hour"]) == hour and str(u.get("last_digest_day") or "") != day
        ]
        if not users:
            return
        snap = fetch_snapshot()
        body_cache: dict[str, str] = {}
        for u in users:
            uid = int(u["user_id"])
            lang = str(u.get("lang") or "ru")
            if lang not in body_cache:
                body_cache[lang] = format_digest_html(snap, lang=lang)
            try:
                self.send_html(
                    int(u["chat_id"]),
                    body_cache[lang]
                    + (
                        "\n<i>scheduled digest · not a signal</i>"
                        if lang.startswith("en")
                        else "\n<i>дайджест по расписанию · не сигнал</i>"
                    ),
                    reply_markup=result_inline(lang=lang),
                )
                set_last_digest_day(uid, day)
            except Exception as exc:  # noqa: BLE001
                print(f"sched digest {uid}: {exc}")

    def scan_listings_push(self) -> None:
        diff = diff_listings()
        if not diff.get("ok"):
            return
        if diff.get("seeded"):
            print(f"listings seed n={diff.get('n')}")
            return
        added = diff.get("added") or []
        removed = diff.get("removed") or []
        if not added and not removed:
            return
        for u in list_listings_push_users():
            uid = int(u["user_id"])
            if in_quiet_hours(uid):
                continue
            lang = str(u.get("lang") or "ru")
            try:
                self.send_html(
                    int(u["chat_id"]),
                    format_listings_diff_html(diff, lang=lang),
                    reply_markup=result_inline(lang=lang),
                )
            except Exception as exc:  # noqa: BLE001
                print(f"listings push {uid}: {exc}")

    def handle_pre_checkout(self, query: dict[str, Any]) -> None:
        qid = query.get("id")
        if not qid:
            return
        ok = (
            stars_enabled()
            and str(query.get("currency") or "") == "XTR"
            and int(query.get("total_amount") or 0) == stars_price()
            and parse_invoice_payload(str(query.get("invoice_payload") or "")) is not None
        )
        self._call(
            "answerPreCheckoutQuery",
            pre_checkout_query_id=qid,
            ok=ok,
            **({} if ok else {"error_message": "Bad invoice — open Subscribe again"}),
        )

    def handle_successful_payment(self, msg: dict[str, Any]) -> None:
        chat_id = (msg.get("chat") or {}).get("id")
        user_id = int((msg.get("from") or {}).get("id") or 0)
        lang = self._lang(user_id)
        pay = msg.get("successful_payment") or {}
        expected = parse_invoice_payload(str(pay.get("invoice_payload") or ""))
        if expected is None or expected != user_id:
            if chat_id:
                self.send_html(chat_id, "Payment payload mismatch. Contact owner.")
            return
        stars = int(pay.get("total_amount") or 0)
        exp = grant_subscription(
            user_id,
            charge_id=str(pay.get("telegram_payment_charge_id") or "") or None,
            stars=stars,
        )
        if chat_id:
            self.send_html(
                chat_id,
                t(
                    "pay_ok",
                    lang,
                    until=exp.strftime("%Y-%m-%d %H:%M") + " UTC",
                    stars=stars,
                ),
                reply_markup=result_inline(lang=lang),
            )
        for oid in owner_user_ids():
            if oid == user_id:
                continue
            try:
                self.send_html(
                    oid,
                    f"<b>Stars</b> user=<code>{user_id}</code> · {stars} · until {exp.date()}",
                )
            except Exception as exc:  # noqa: BLE001
                print(f"owner notify: {exc}")

    def _gate_digest(self, chat_id: int, user_id: int, lang: str) -> tuple[bool, str]:
        ok, reason = can_digest(user_id)
        if not ok:
            self.send_html(
                chat_id,
                f"{t('access_title', lang)}\n{reason}",
                reply_markup=result_inline(lang=lang),
            )
        return ok, reason

    def run_action(
        self,
        action: str,
        chat_id: int,
        user_id: int,
        *,
        raw: str = "",
        edit_message_id: int | None = None,
        from_start: bool = False,
        record_history: bool = True,
    ) -> None:
        lang = self._lang(user_id)
        nav = result_inline(lang=lang)

        if action == "back":
            prev = self._nav_go_back(user_id)
            if not prev:
                self.send_html(
                    chat_id,
                    t("nav_empty_back", lang),
                    reply_markup=nav,
                )
                return
            self.run_action(
                prev,
                chat_id,
                user_id,
                edit_message_id=edit_message_id,
                record_history=False,
            )
            return

        if action == "forward":
            nxt = self._nav_go_forward(user_id)
            if not nxt:
                self.send_html(
                    chat_id,
                    t("nav_empty_fwd", lang),
                    reply_markup=nav,
                )
                return
            self.run_action(
                nxt,
                chat_id,
                user_id,
                edit_message_id=edit_message_id,
                record_history=False,
            )
            return

        if action == "refresh":
            cur = self._nav_cur.get(user_id) or "home"
            self.run_action(
                cur,
                chat_id,
                user_id,
                edit_message_id=edit_message_id,
                record_history=False,
            )
            return

        if action in {"lang_ru", "lang_en"}:
            new_lang = set_lang(user_id, "ru" if action == "lang_ru" else "en")
            # refresh home in new language
            self.send_home(chat_id, user_id, edit_message_id=edit_message_id)
            # also confirm if edit failed / no message
            if edit_message_id is None:
                self.send_html(
                    chat_id,
                    t("lang_set", new_lang),
                    reply_markup=home_inline(owner=is_owner(user_id), lang=new_lang),
                )
            return

        if record_history:
            self._nav_push(user_id, action)

        # restore parameterized screens from history keys
        if action.startswith("quote:"):
            sym = action.split(":", 1)[1]
            snap = fetch_snapshot()
            self.send_html(
                chat_id,
                format_quote_html(snap, sym, lang=lang),
                reply_markup=nav,
            )
            return
        if action.startswith("venues:"):
            sym = action.split(":", 1)[1]
            data = fetch_multi_venue(sym)
            self.send_html(
                chat_id,
                format_venues_html(data, lang=lang),
                reply_markup=nav,
            )
            return
        if action.startswith("chart:"):
            parts = action.split(":")
            sym = parts[1] if len(parts) > 1 else "BTCUSDT"
            iv = parts[2] if len(parts) > 2 else (self._chart_iv.get(user_id) or "1h")
            self._chart_iv[user_id] = iv
            self.send_pair_chart(chat_id, user_id, sym, interval=iv)
            return

        if action in {"home", "start", "help", "menu"}:
            self.send_home(
                chat_id,
                user_id,
                edit_message_id=edit_message_id,
                strip_bottom=from_start or action == "start",
            )
            return
        if action == "page_mkt":
            self.send_page(chat_id, user_id, "mkt", edit_message_id=edit_message_id)
            return
        if action == "page_watch":
            self.send_page(chat_id, user_id, "watch", edit_message_id=edit_message_id)
            return
        if action == "page_alert":
            self.send_page(chat_id, user_id, "alert", edit_message_id=edit_message_id)
            return
        if action == "page_sys":
            self.send_page(chat_id, user_id, "sys", edit_message_id=edit_message_id)
            return

        if action == "whoami":
            self.send_html(
                chat_id,
                t(
                    "whoami",
                    lang,
                    uid=user_id,
                    access=access_label(user_id),
                    role="owner" if is_owner(user_id) else "user",
                    lang_code=lang,
                    w=len(list_watches(user_id)),
                    wmax=max_watches(user_id),
                    a=len(list_alerts(user_id)),
                ),
                reply_markup=nav,
            )
            return

        if action == "subscribe":
            key = "sub_on" if stars_enabled() else "sub_off"
            self.send_html(
                chat_id,
                t(key, lang, price=stars_price(), days=paid_days()),
                reply_markup=nav,
            )
            if stars_enabled():
                try:
                    self.send_stars_invoice(chat_id, user_id)
                except Exception as exc:  # noqa: BLE001
                    self.send_html(
                        chat_id,
                        t("invoice_fail", lang, err=str(exc)),
                        reply_markup=nav,
                    )
            return

        if action == "status":
            health = fetch_health()
            health["base"] = radar_base_url()
            snap = (
                fetch_snapshot()
                if health.get("ok") is True or "version" in health
                else None
            )
            body = format_status_html(health, snap) + t("status_note", lang)
            self.send_html(chat_id, body, reply_markup=nav)
            return

        if action == "time":
            self.send_html(
                chat_id,
                format_worldtime_html(fetch_worldtime(), lang=lang),
                reply_markup=nav,
            )
            return

        if action == "digest":
            ok, reason = self._gate_digest(chat_id, user_id, lang)
            if not ok:
                return
            snap = fetch_snapshot()
            body = format_digest_html(snap, lang=lang)
            if snap.get("ok") is not False and not snap.get("error"):
                record_digest(user_id)
            movers = collect_1h_movers(snap, top_n=5)
            syms = [
                str(r.get("symbol"))
                for r in (movers.get("gainers") or []) + (movers.get("losers") or [])
                if r.get("symbol")
            ]
            self._last_chart_syms[user_id] = [norm_symbol(s) for s in syms if s]
            iv = self._chart_iv.get(user_id) or "1h"
            chart_kb = chart_symbol_buttons(syms, lang=lang, interval=iv)
            rows = list(chart_kb.get("inline_keyboard") or [])
            rows.append(
                [{"text": t("btn_mkt_chart", lang), "callback_data": "mp:mkt_chart"}]
            )
            rows.append(trail_row(lang))
            rows.append(home_row(lang))
            self.send_html(
                chat_id,
                body + f"\n<code>{reason}</code>\n\n{t('chart_tap', lang)}",
                reply_markup={"inline_keyboard": rows},
            )
            return

        if action == "funding":
            ok, reason = self._gate_digest(chat_id, user_id, lang)
            if not ok:
                return
            snap = fetch_snapshot()
            body = format_funding_html(snap, lang=lang)
            if snap.get("ok") is not False and not snap.get("error"):
                record_digest(user_id)
            self.send_html(chat_id, body + f"\n<code>{reason}</code>", reply_markup=nav)
            return

        if action in {"listings", "memes", "oi", "whales", "bubbles"}:
            ok, reason = self._gate_digest(chat_id, user_id, lang)
            if not ok:
                return
            chart_syms: list[str] = []
            if action == "bubbles":
                data = fetch_bubbles()
                body = format_bubbles_html(data)
                usable = data.get("ok") is not False and not data.get("error")
                for c in (data.get("coins") or [])[:8]:
                    if isinstance(c, dict) and c.get("symbol"):
                        chart_syms.append(str(c["symbol"]) + "USDT")
            else:
                snap = fetch_snapshot()
                fn = {
                    "listings": format_listings_html,
                    "memes": format_memes_html,
                    "oi": format_oi_html,
                    "whales": format_whales_html,
                }[action]
                body = fn(snap)
                usable = snap.get("ok") is not False and not snap.get("error")
                sector = {
                    "listings": "listings",
                    "memes": "memes",
                    "oi": "futures",
                    "whales": "whales",
                }[action]
                for row in ((snap.get("sectors") or {}).get(sector) or [])[:8]:
                    if isinstance(row, dict) and row.get("symbol"):
                        chart_syms.append(str(row["symbol"]))
            if usable:
                record_digest(user_id)
            markup = nav
            if chart_syms and action in {"listings", "memes", "oi"}:
                self._last_chart_syms[user_id] = [norm_symbol(s) for s in chart_syms]
                iv = self._chart_iv.get(user_id) or "1h"
                rows = list(
                    chart_symbol_buttons(chart_syms, lang=lang, interval=iv).get(
                        "inline_keyboard"
                    )
                    or []
                )
                rows.append(trail_row(lang))
                rows.append(home_row(lang))
                markup = {"inline_keyboard": rows}
                body = body + f"\n\n{t('chart_tap', lang)}"
            self.send_html(chat_id, body + f"\n<code>{reason}</code>", reply_markup=markup)
            return

        if action == "quote_prompt":
            self._pending[user_id] = PENDING_QUOTE
            self.send_html(chat_id, t("quote_prompt", lang), reply_markup=nav)
            return

        if action == "fx_board":
            self.send_html(
                chat_id,
                format_fx_board_html(lang=lang),
                reply_markup=nav,
            )
            return

        if action == "fx_prompt":
            self._pending[user_id] = PENDING_FX
            self.send_html(chat_id, t("fx_prompt", lang), reply_markup=nav)
            return

        if action == "mkt_chart":
            self.send_market_chart(chat_id, user_id)
            return

        if action == "chart_prompt":
            self._pending[user_id] = PENDING_CHART
            self.send_html(chat_id, t("chart_prompt", lang), reply_markup=nav)
            return

        if action == "watch10":
            ok, reason = self._gate_digest(chat_id, user_id, lang)
            if not ok:
                return
            snap = fetch_snapshot()
            body = format_watch10_html(snap, lang=lang)
            if snap.get("ok") is not False and not snap.get("error"):
                record_digest(user_id)
            rows10 = collect_watch10(snap, top_n=10)
            syms = [str(r.get("symbol")) for r in rows10 if r.get("symbol")]
            self._last_chart_syms[user_id] = [norm_symbol(s) for s in syms]
            iv = self._chart_iv.get(user_id) or "1h"
            rows = list(
                chart_symbol_buttons(syms, lang=lang, interval=iv).get("inline_keyboard")
                or []
            )
            rows.append(
                [{"text": t("btn_mkt_chart", lang), "callback_data": "mp:mkt_chart"}]
            )
            rows.append(trail_row(lang))
            rows.append(home_row(lang))
            self.send_html(
                chat_id,
                body + f"\n<code>{reason}</code>\n\n{t('chart_tap', lang)}",
                reply_markup={"inline_keyboard": rows},
            )
            return

        if action == "venues_board":
            body = format_venues_board_html(lang=lang)
            self.send_html(chat_id, body, reply_markup=result_inline(lang=lang))
            return

        if action == "venues_prompt":
            self._pending[user_id] = PENDING_VENUES
            self.send_html(chat_id, t("venues_prompt", lang), reply_markup=nav)
            return

        if action == "strategies":
            self.send_html(
                chat_id,
                format_strategies_board_html(lang=lang),
                reply_markup=strategies_list_inline(lang=lang),
            )
            return

        if action.startswith("strat:"):
            sid = action.split(":", 1)[1]
            self.send_html(
                chat_id,
                format_strategy_detail_html(sid, lang=lang),
                reply_markup=strategy_detail_inline(sid, lang=lang),
            )
            return

        if action == "movers15":
            ok, reason = self._gate_digest(chat_id, user_id, lang)
            if not ok:
                return
            snap = fetch_snapshot()
            body = format_15m_html(snap, lang=lang)
            if snap.get("ok") is not False and not snap.get("error"):
                record_digest(user_id)
            self.send_html(
                chat_id,
                body + f"\n<code>{reason}</code>",
                reply_markup=nav,
            )
            return

        if action == "stress":
            self.send_html(
                chat_id,
                format_stress_html(lang=lang),
                reply_markup=nav,
            )
            return

        if action == "heatmap":
            ok, reason = self._gate_digest(chat_id, user_id, lang)
            if not ok:
                return
            snap = fetch_snapshot()
            result = render_movers_heatmap_png(snap, lang=lang)
            if not result.get("ok"):
                self.send_html(
                    chat_id,
                    f"<b>Heatmap</b>\n<code>{result.get('error')}</code>",
                    reply_markup=nav,
                )
                return
            if snap.get("ok") is not False and not snap.get("error"):
                record_digest(user_id)
            rows = [trail_row(lang), home_row(lang)]
            self.send_photo(
                chat_id,
                result["png"],
                caption=str(result.get("caption") or "heatmap") + f" · {reason}",
                reply_markup={"inline_keyboard": rows},
                filename="heatmap_1h.png",
            )
            return

        if action == "pair_card_prompt":
            self._pending[user_id] = PENDING_PAIR_CARD
            self.send_html(chat_id, t("pair_card_prompt", lang), reply_markup=nav)
            return

        if action.startswith("pair:"):
            sym = action.split(":", 1)[1]
            snap = fetch_snapshot()
            self.send_html(
                chat_id,
                format_pair_card_html(snap, sym, lang=lang),
                reply_markup=nav,
            )
            return

        if action == "ath_prompt":
            self._pending[user_id] = PENDING_ATH
            self.send_html(chat_id, t("ath_prompt", lang), reply_markup=nav)
            return

        if action == "calc_prompt":
            self._pending[user_id] = PENDING_CALC
            self.send_html(chat_id, t("calc_prompt", lang), reply_markup=nav)
            return

        if action == "prefs":
            touch_chat(user_id, chat_id)
            self.send_html(
                chat_id,
                format_prefs_html(user_id, lang=lang),
                reply_markup=prefs_inline(lang=lang),
            )
            return

        if action == "digest_sched_prompt":
            self._pending[user_id] = PENDING_DIGEST_HOUR
            touch_chat(user_id, chat_id)
            self.send_html(
                chat_id,
                t("digest_hour_prompt", lang),
                reply_markup=prefs_inline(lang=lang),
            )
            return

        if action == "digest_sched_off":
            msg = set_digest_hour(user_id, None, chat_id=chat_id)
            self.send_html(
                chat_id,
                format_prefs_html(user_id, lang=lang) + f"\n<code>{msg}</code>",
                reply_markup=prefs_inline(lang=lang),
            )
            return

        if action == "quiet_on":
            msg = set_quiet_hours(user_id, 22, 7)
            self.send_html(
                chat_id,
                format_prefs_html(user_id, lang=lang) + f"\n<code>{msg}</code>",
                reply_markup=prefs_inline(lang=lang),
            )
            return

        if action == "quiet_off":
            msg = set_quiet_hours(user_id, None, None)
            self.send_html(
                chat_id,
                format_prefs_html(user_id, lang=lang) + f"\n<code>{msg}</code>",
                reply_markup=prefs_inline(lang=lang),
            )
            return

        if action == "listings_push_on":
            msg = set_listings_push(user_id, True, chat_id=chat_id)
            # seed baseline so user isn't spammed with full universe
            diff_listings()
            self.send_html(
                chat_id,
                format_prefs_html(user_id, lang=lang) + f"\n<code>{msg}</code>",
                reply_markup=prefs_inline(lang=lang),
            )
            return

        if action == "listings_push_off":
            msg = set_listings_push(user_id, False, chat_id=chat_id)
            self.send_html(
                chat_id,
                format_prefs_html(user_id, lang=lang) + f"\n<code>{msg}</code>",
                reply_markup=prefs_inline(lang=lang),
            )
            return

        if action == "fund_cal":
            self.send_html(
                chat_id,
                format_funding_calendar_html(lang=lang),
                reply_markup=nav,
            )
            return

        if action == "watch_list":
            snap = fetch_snapshot()
            self.send_html(
                chat_id,
                _watchlist_html(user_id, snap, lang),
                reply_markup=watch_inline(lang=lang),
            )
            return

        if action == "watch_add_prompt":
            self._pending[user_id] = PENDING_WATCH_ADD
            self.send_html(
                chat_id,
                t("watch_add_prompt", lang),
                reply_markup=watch_inline(lang=lang),
            )
            return

        if action == "watch_clear":
            clear_watches(user_id)
            self.send_html(
                chat_id,
                t("watch_cleared", lang),
                reply_markup=watch_inline(lang=lang),
            )
            return

        if action == "alert_list":
            self.send_html(
                chat_id,
                format_alerts_html(user_id, lang=lang),
                reply_markup=alert_inline(lang=lang),
            )
            return

        if action == "alert_add_prompt":
            self._pending[user_id] = PENDING_ALERT_ADD
            self.send_html(
                chat_id,
                t("alert_add_prompt", lang),
                reply_markup=alert_inline(lang=lang),
            )
            return

        if action == "post_channel":
            if not is_owner(user_id):
                self.send_html(chat_id, t("owner_only", lang), reply_markup=nav)
                return
            result = self.maybe_channel_post(force=True)
            msg = (
                t("channel_ok", lang, day=result.get("day"))
                if result.get("posted")
                else t("channel_fail", lang, result=result)
            )
            self.send_html(chat_id, msg, reply_markup=nav)
            return

        if action == "grant":
            if not is_owner(user_id):
                self.send_html(chat_id, t("owner_only", lang))
                return
            parts = raw.split()
            if len(parts) < 2:
                self.send_html(chat_id, "<code>/grant USER_ID</code>")
                return
            target = int(parts[1])
            added = grant_paid_file(target)
            self.send_html(
                chat_id,
                f"{'OK' if added else 'exists'} <code>{target}</code>",
            )
            return

        if action == "revoke":
            if not is_owner(user_id):
                self.send_html(chat_id, t("owner_only", lang))
                return
            parts = raw.split()
            if len(parts) < 2:
                self.send_html(chat_id, "<code>/revoke USER_ID</code>")
                return
            target = int(parts[1])
            removed = revoke_paid_file(target)
            self.send_html(
                chat_id,
                f"{'removed' if removed else 'missing'} <code>{target}</code>",
            )
            return

        self.send_home(chat_id, user_id)

    def handle_pending_text(self, chat_id: int, user_id: int, text: str) -> bool:
        lang = self._lang(user_id)
        pending = self._pending.get(user_id)
        if not pending:
            low = text.lower().strip()
            if low.startswith("unwatch "):
                _ok, msg = remove_watch(user_id, text.split(None, 1)[1])
                self.send_html(chat_id, msg, reply_markup=watch_inline(lang=lang))
                return True
            if low.startswith("del "):
                _ok, msg = remove_alert(user_id, text.split(None, 1)[1].strip())
                self.send_html(chat_id, msg, reply_markup=alert_inline(lang=lang))
                return True
            # FX line: 100 USD EUR or USD BYN
            parts = text.split()
            if len(parts) in {2, 3} and all(p.replace(".", "", 1).replace(",", "", 1).isalnum() or p.replace(".", "", 1).isdigit() for p in parts):
                try:
                    # heuristic: last two tokens look like currencies
                    if len(parts[-1]) == 3 and parts[-1].isalpha() and len(parts[-2]) == 3 and parts[-2].isalpha():
                        amt, src, dst = parse_fx_line(text)
                        res = convert_fx(amt, src, dst)
                        self.send_html(
                            chat_id,
                            format_fx_html(res, lang=lang),
                            reply_markup=result_inline(lang=lang),
                        )
                        return True
                except Exception:  # noqa: BLE001
                    pass
            if text.isascii() and " " not in text and 2 <= len(norm_symbol(text)) <= 20:
                if any(c.isalpha() for c in text):
                    sym = norm_symbol(text)
                    self._nav_push(user_id, f"quote:{sym}")
                    snap = fetch_snapshot()
                    self.send_html(
                        chat_id,
                        format_quote_html(snap, text, lang=lang),
                        reply_markup=result_inline(lang=lang),
                    )
                    return True
            return False

        self._pending.pop(user_id, None)
        if pending == PENDING_QUOTE:
            sym = norm_symbol(text)
            self._nav_push(user_id, f"quote:{sym}")
            snap = fetch_snapshot()
            self.send_html(
                chat_id,
                format_quote_html(snap, text, lang=lang),
                reply_markup=result_inline(lang=lang),
            )
            return True
        if pending == PENDING_FX:
            try:
                amt, src, dst = parse_fx_line(text)
                res = convert_fx(amt, src, dst)
                self.send_html(
                    chat_id,
                    format_fx_html(res, lang=lang),
                    reply_markup=result_inline(lang=lang),
                )
            except Exception as exc:  # noqa: BLE001
                self.send_html(
                    chat_id,
                    f"{t('fx_prompt', lang)}\n<code>{exc}</code>",
                    reply_markup=result_inline(lang=lang),
                )
            return True
        if pending == PENDING_CHART:
            iv = self._chart_iv.get(user_id) or "1h"
            self._nav_push(user_id, f"chart:{norm_symbol(text)}:{iv}")
            self.send_pair_chart(chat_id, user_id, text)
            return True
        if pending == PENDING_VENUES:
            sym = norm_symbol(text)
            self._nav_push(user_id, f"venues:{sym}")
            data = fetch_multi_venue(text)
            self.send_html(
                chat_id,
                format_venues_html(data, lang=lang),
                reply_markup=result_inline(lang=lang),
            )
            return True
        if pending == PENDING_PAIR_CARD:
            sym = norm_symbol(text)
            self._nav_push(user_id, f"pair:{sym}")
            snap = fetch_snapshot()
            self.send_html(
                chat_id,
                format_pair_card_html(snap, text, lang=lang),
                reply_markup=result_inline(lang=lang),
            )
            return True
        if pending == PENDING_ATH:
            data = fetch_ath(text)
            self.send_html(
                chat_id,
                format_ath_html(data, lang=lang),
                reply_markup=result_inline(lang=lang),
            )
            return True
        if pending == PENDING_CALC:
            try:
                data = calc_position(text)
                self.send_html(
                    chat_id,
                    format_calc_html(data, lang=lang),
                    reply_markup=result_inline(lang=lang),
                )
            except ValueError as exc:
                self.send_html(
                    chat_id,
                    f"{t('calc_prompt', lang)}\n<code>{exc}</code>",
                    reply_markup=result_inline(lang=lang),
                )
            return True
        if pending == PENDING_DIGEST_HOUR:
            try:
                h = int(text.strip())
                if not (0 <= h <= 23):
                    raise ValueError("0–23")
                msg = set_digest_hour(user_id, h, chat_id=chat_id)
                self.send_html(
                    chat_id,
                    format_prefs_html(user_id, lang=lang) + f"\n<code>{msg}</code>",
                    reply_markup=prefs_inline(lang=lang),
                )
            except ValueError as exc:
                self.send_html(
                    chat_id,
                    f"{t('digest_hour_prompt', lang)}\n<code>{exc}</code>",
                    reply_markup=prefs_inline(lang=lang),
                )
            return True
        if pending == PENDING_WATCH_ADD:
            _ok, msg = add_watch(user_id, text)
            self.send_html(chat_id, msg, reply_markup=watch_inline(lang=lang))
            return True
        if pending == PENDING_ALERT_ADD:
            snap = fetch_snapshot()
            try:
                if text.lower().startswith("del "):
                    _ok, msg = remove_alert(user_id, text.split(None, 1)[1].strip())
                    self.send_html(chat_id, msg, reply_markup=alert_inline(lang=lang))
                    return True
                mark = None
                sym = norm_symbol(text.split()[0]) if text.split() else ""
                if sym:
                    mark = mark_price_i(snap, sym)
                spec = parse_alert_line(text, mark_i=mark)
                _ok, msg = add_alert(user_id, chat_id, spec)
                self.send_html(chat_id, msg, reply_markup=alert_inline(lang=lang))
            except ValueError as exc:
                self.send_html(
                    chat_id,
                    f"{exc}",
                    reply_markup=alert_inline(lang=lang),
                )
            return True
        return False

    def handle_callback(self, cq: dict[str, Any]) -> None:
        cq_id = cq.get("id")
        data = str(cq.get("data") or "")
        msg = cq.get("message") or {}
        chat_id = (msg.get("chat") or {}).get("id")
        message_id = msg.get("message_id")
        user_id = int((cq.get("from") or {}).get("id") or 0)
        lang = self._lang(user_id)
        action_peek = callback_to_action(data)
        toast = "…"
        if action_peek == "refresh":
            toast = t("nav_refreshed", lang)
        elif action_peek == "back":
            toast = t("btn_back", lang)
        elif action_peek == "forward":
            toast = t("btn_forward", lang)
        if cq_id:
            try:
                self._call("answerCallbackQuery", callback_query_id=cq_id, text=toast)
            except Exception as exc:  # noqa: BLE001
                print(f"answerCallbackQuery: {exc}")
        if not chat_id:
            return
        # Strategy detail: mp:strat:venue_spread
        if data.startswith("mp:strat:"):
            sid = data.split(":", 2)[-1]
            self._nav_push(user_id, f"strat:{sid}")
            self.send_html(
                int(chat_id),
                format_strategy_detail_html(sid, lang=lang),
                reply_markup=strategy_detail_inline(sid, lang=lang),
            )
            return

        # Pair chart callbacks: mp:chart:BTCUSDT:1h
        parsed = parse_chart_callback(data)
        if parsed:
            sym, iv = parsed
            self._chart_iv[user_id] = iv
            self._nav_push(user_id, f"chart:{norm_symbol(sym)}:{iv}")
            self.send_pair_chart(int(chat_id), user_id, sym, interval=iv)
            return
        if data.startswith("mp:chart_iv:"):
            iv = data.split(":", 2)[-1]
            if iv in {"1h", "4h", "1d"}:
                self._chart_iv[user_id] = iv
            syms = self._last_chart_syms.get(user_id) or ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
            rows = list(
                chart_symbol_buttons(
                    syms, lang=lang, interval=self._chart_iv.get(user_id) or "1h"
                ).get("inline_keyboard")
                or []
            )
            rows.append(trail_row(lang))
            rows.append(home_row(lang))
            self.send_html(
                int(chat_id),
                t("chart_tap", lang)
                + f"\ninterval=<code>{self._chart_iv.get(user_id, '1h')}</code>",
                reply_markup={"inline_keyboard": rows},
            )
            return

        action = action_peek
        if not action:
            self.send_html(
                int(chat_id),
                t("stale_btn", lang),
            )
            return
        edit_id = None
        if (
            action
            in {
                "home",
                "page_mkt",
                "page_watch",
                "page_alert",
                "page_sys",
                "lang_ru",
                "lang_en",
                "refresh",
                "back",
                "forward",
            }
            and message_id
        ):
            edit_id = int(message_id)
        self.run_action(action, int(chat_id), user_id, edit_message_id=edit_id)

    def handle_message(self, msg: dict[str, Any]) -> None:
        if msg.get("successful_payment"):
            self.handle_successful_payment(msg)
            return
        chat_id = (msg.get("chat") or {}).get("id")
        user_id = int((msg.get("from") or {}).get("id") or 0)
        text = str(msg.get("text") or "").strip()
        if not chat_id or not text:
            return

        touch_chat(user_id, int(chat_id))

        if self.handle_pending_text(int(chat_id), user_id, text):
            return

        if not text.startswith("/"):
            self.send_home(int(chat_id), user_id)
            return

        cmd = text.split()[0].split("@", 1)[0].lower()
        if cmd == "/lang":
            parts = text.split()
            if len(parts) >= 2:
                set_lang(user_id, parts[1])
            self.send_home(int(chat_id), user_id)
            return
        mapping = {
            "/start": "start",
            "/help": "help",
            "/menu": "menu",
            "/digest": "digest",
            "/funding": "funding",
            "/status": "status",
            "/subscribe": "subscribe",
            "/whoami": "whoami",
            "/post_channel": "post_channel",
            "/grant": "grant",
            "/revoke": "revoke",
        }
        action = mapping.get(cmd, "home")
        self.run_action(
            action,
            int(chat_id),
            user_id,
            raw=text,
            from_start=cmd == "/start",
        )

    def handle_update(self, update: dict[str, Any]) -> None:
        if update.get("pre_checkout_query"):
            self.handle_pre_checkout(update["pre_checkout_query"])
            return
        if update.get("callback_query"):
            self.handle_callback(update["callback_query"])
            return
        msg = update.get("message") or update.get("edited_message")
        if msg:
            self.handle_message(msg)

    def run_forever(self) -> None:
        me = None
        for attempt in range(1, 8):
            try:
                me = self._call("getMe")
                break
            except Exception as exc:  # noqa: BLE001
                print(f"getMe retry {attempt}/7: {exc}")
                time.sleep(min(2 * attempt, 10))
        if me is None:
            raise SystemExit("cannot reach api.telegram.org")
        self.bot_username = (me.get("result") or {}).get("username")
        print(
            f"Market Ping online @{self.bot_username} · "
            f"radar={radar_base_url()} · v{__version__} · "
            f"stars={stars_price()}XTR/{paid_days()}d · i18n=ru|en"
        )
        try:
            self._call("setMyCommands", commands=BOT_COMMANDS)
        except Exception as exc:  # noqa: BLE001
            print(f"setMyCommands: {exc}")

        while True:
            try:
                now = time.time()
                if now - self._last_channel_check >= 60:
                    self._last_channel_check = now
                    try:
                        self.maybe_channel_post(force=False)
                    except Exception as exc:  # noqa: BLE001
                        print(f"channel: {exc}")
                if now - self._last_alert_scan >= 45:
                    self._last_alert_scan = now
                    try:
                        self.scan_and_notify_alerts()
                    except Exception as exc:  # noqa: BLE001
                        print(f"alert scan: {exc}")
                if now - self._last_schedule_check >= 60:
                    self._last_schedule_check = now
                    try:
                        self.push_scheduled_digests()
                    except Exception as exc:  # noqa: BLE001
                        print(f"sched: {exc}")
                if now - self._last_listings_check >= 300:
                    self._last_listings_check = now
                    try:
                        self.scan_listings_push()
                    except Exception as exc:  # noqa: BLE001
                        print(f"listings: {exc}")

                data = self._call(
                    "getUpdates",
                    offset=self.offset,
                    timeout=50,
                    allowed_updates=["message", "callback_query", "pre_checkout_query"],
                )
                for upd in data.get("result") or []:
                    self.offset = int(upd["update_id"]) + 1
                    try:
                        self.handle_update(upd)
                    except Exception as exc:  # noqa: BLE001
                        print(f"handle: {exc}")
            except Exception as exc:  # noqa: BLE001
                print(f"poll: {exc}")
                time.sleep(3)


def main() -> None:
    MarketPingBot(_token()).run_forever()


if __name__ == "__main__":
    main()
