# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Inline multi-page dashboard — RU/EN labeled buttons."""

from __future__ import annotations

from typing import Any

from market_ping.i18n import t

CB_HOME = "mp:home"
CB_BACK = "mp:back"
CB_FORWARD = "mp:forward"
CB_REFRESH = "mp:refresh"
CB_MKT = "mp:page:mkt"
CB_WATCH = "mp:page:watch"
CB_ALERT = "mp:page:alert"
CB_SYS = "mp:page:sys"

CB_DIGEST = "mp:digest"
CB_FUNDING = "mp:funding"
CB_LISTINGS = "mp:listings"
CB_MEMES = "mp:memes"
CB_OI = "mp:oi"
CB_WHALES = "mp:whales"
CB_BUBBLES = "mp:bubbles"
CB_FX = "mp:fx"
CB_FX_CONVERT = "mp:fx_convert"
CB_QUOTE = "mp:quote"
CB_MKT_CHART = "mp:mkt_chart"
CB_PAIR_CHART = "mp:pair_chart"
CB_WATCH10 = "mp:watch10"
CB_VENUES = "mp:venues"
CB_VENUE_PAIR = "mp:venue_pair"
CB_STRATEGIES = "mp:strategies"
CB_MOVERS_15M = "mp:movers15"
CB_STRESS = "mp:stress"
CB_HEATMAP = "mp:heatmap"
CB_PAIR_CARD = "mp:pair_card"
CB_ATH = "mp:ath"
CB_CALC = "mp:calc"
CB_PREFS = "mp:prefs"
CB_DIGEST_ON = "mp:digest_on"
CB_DIGEST_OFF = "mp:digest_off"
CB_QUIET_ON = "mp:quiet_on"
CB_QUIET_OFF = "mp:quiet_off"
CB_LISTINGS_PUSH_ON = "mp:list_push_on"
CB_LISTINGS_PUSH_OFF = "mp:list_push_off"
CB_FUND_CAL = "mp:fund_cal"

CB_WATCH_LIST = "mp:watch_list"
CB_WATCH_ADD = "mp:watch_add"
CB_WATCH_CLEAR = "mp:watch_clear"
CB_ALERT_LIST = "mp:alert_list"
CB_ALERT_ADD = "mp:alert_add"

CB_STATUS = "mp:status"
CB_SUB = "mp:sub"
CB_WHOAMI = "mp:whoami"
CB_TIME = "mp:time"
CB_CHANNEL = "mp:channel"
CB_LANG_RU = "mp:lang:ru"
CB_LANG_EN = "mp:lang:en"

PENDING_QUOTE = "quote"
PENDING_WATCH_ADD = "watch_add"
PENDING_ALERT_ADD = "alert_add"
PENDING_FX = "fx_convert"
PENDING_CHART = "chart_symbol"
PENDING_VENUES = "venues_symbol"
PENDING_PAIR_CARD = "pair_card_symbol"
PENDING_ATH = "ath_symbol"
PENDING_CALC = "calc_line"
PENDING_DIGEST_HOUR = "digest_hour"


def remove_reply_keyboard() -> dict[str, Any]:
    return {"remove_keyboard": True}


def _lang_row(lang: str) -> list[dict[str, str]]:
    # mark active language
    ru = "RU ✓" if lang == "ru" else "RU"
    en = "EN ✓" if lang == "en" else "EN"
    return [
        {"text": ru, "callback_data": CB_LANG_RU},
        {"text": en, "callback_data": CB_LANG_EN},
    ]


def _nav_row(lang: str) -> list[dict[str, str]]:
    return [
        {"text": t("nav_market", lang), "callback_data": CB_MKT},
        {"text": t("nav_watch", lang), "callback_data": CB_WATCH},
        {"text": t("nav_alerts", lang), "callback_data": CB_ALERT},
        {"text": t("nav_sys", lang), "callback_data": CB_SYS},
    ]


def trail_row(lang: str) -> list[dict[str, str]]:
    """Back / Refresh / Forward — step history, not jump-home."""
    return [
        {"text": t("btn_back", lang), "callback_data": CB_BACK},
        {"text": t("btn_refresh", lang), "callback_data": CB_REFRESH},
        {"text": t("btn_forward", lang), "callback_data": CB_FORWARD},
    ]


def home_row(lang: str) -> list[dict[str, str]]:
    return [{"text": t("btn_home", lang), "callback_data": CB_HOME}]


def home_inline(*, owner: bool = False, lang: str = "ru") -> dict[str, Any]:
    rows = [
        _lang_row(lang),
        _nav_row(lang),
        [{"text": t("btn_digest", lang), "callback_data": CB_DIGEST}],
        [{"text": t("btn_funding", lang), "callback_data": CB_FUNDING}],
        [{"text": t("btn_quote", lang), "callback_data": CB_QUOTE}],
        [{"text": t("btn_fx", lang), "callback_data": CB_FX}],
        [{"text": t("btn_watch10", lang), "callback_data": CB_WATCH10}],
        [{"text": t("btn_strategies", lang), "callback_data": CB_STRATEGIES}],
        [
            {"text": t("btn_venues", lang), "callback_data": CB_VENUES},
            {"text": t("btn_pair_card", lang), "callback_data": CB_PAIR_CARD},
        ],
        [
            {"text": t("btn_heatmap", lang), "callback_data": CB_HEATMAP},
            {"text": t("btn_prefs", lang), "callback_data": CB_PREFS},
        ],
        [{"text": t("btn_mkt_chart", lang), "callback_data": CB_MKT_CHART}],
        [{"text": t("btn_sub", lang), "callback_data": CB_SUB}],
    ]
    if owner:
        rows.append([{"text": t("btn_channel", lang), "callback_data": CB_CHANNEL}])
    rows.append(trail_row(lang))
    return {"inline_keyboard": rows}


def market_inline(*, lang: str = "ru") -> dict[str, Any]:
    return {
        "inline_keyboard": [
            _nav_row(lang),
            [{"text": t("btn_digest_short", lang), "callback_data": CB_DIGEST}],
            [
                {"text": t("btn_movers15", lang), "callback_data": CB_MOVERS_15M},
                {"text": t("btn_heatmap", lang), "callback_data": CB_HEATMAP},
            ],
            [
                {"text": t("btn_funding_short", lang), "callback_data": CB_FUNDING},
                {"text": t("btn_fund_cal", lang), "callback_data": CB_FUND_CAL},
            ],
            [
                {"text": t("btn_stress", lang), "callback_data": CB_STRESS},
                {"text": t("btn_pair_card", lang), "callback_data": CB_PAIR_CARD},
            ],
            [
                {"text": t("btn_listings", lang), "callback_data": CB_LISTINGS},
                {"text": t("btn_memes", lang), "callback_data": CB_MEMES},
            ],
            [
                {"text": t("btn_oi", lang), "callback_data": CB_OI},
                {"text": t("btn_whales", lang), "callback_data": CB_WHALES},
            ],
            [
                {"text": t("btn_bubbles", lang), "callback_data": CB_BUBBLES},
                {"text": t("btn_quote_short", lang), "callback_data": CB_QUOTE},
            ],
            [
                {"text": t("btn_ath", lang), "callback_data": CB_ATH},
                {"text": t("btn_calc", lang), "callback_data": CB_CALC},
            ],
            [
                {"text": t("btn_fx", lang), "callback_data": CB_FX},
                {"text": t("btn_fx_convert", lang), "callback_data": CB_FX_CONVERT},
            ],
            [
                {"text": t("btn_mkt_chart", lang), "callback_data": CB_MKT_CHART},
                {"text": t("btn_pair_chart", lang), "callback_data": CB_PAIR_CHART},
            ],
            [{"text": t("btn_watch10", lang), "callback_data": CB_WATCH10}],
            [{"text": t("btn_strategies", lang), "callback_data": CB_STRATEGIES}],
            [
                {"text": t("btn_venues", lang), "callback_data": CB_VENUES},
                {"text": t("btn_venue_pair", lang), "callback_data": CB_VENUE_PAIR},
            ],
            trail_row(lang),
            home_row(lang),
        ]
    }


def watch_inline(*, lang: str = "ru") -> dict[str, Any]:
    return {
        "inline_keyboard": [
            _nav_row(lang),
            [{"text": t("btn_watch_list", lang), "callback_data": CB_WATCH_LIST}],
            [{"text": t("btn_watch_add", lang), "callback_data": CB_WATCH_ADD}],
            [{"text": t("btn_watch_clear", lang), "callback_data": CB_WATCH_CLEAR}],
            trail_row(lang),
            home_row(lang),
        ]
    }


def alert_inline(*, lang: str = "ru") -> dict[str, Any]:
    return {
        "inline_keyboard": [
            _nav_row(lang),
            [{"text": t("btn_alert_list", lang), "callback_data": CB_ALERT_LIST}],
            [{"text": t("btn_alert_add", lang), "callback_data": CB_ALERT_ADD}],
            [{"text": t("btn_prefs", lang), "callback_data": CB_PREFS}],
            trail_row(lang),
            home_row(lang),
        ]
    }


def prefs_inline(*, lang: str = "ru") -> dict[str, Any]:
    return {
        "inline_keyboard": [
            [{"text": t("btn_digest_sched", lang), "callback_data": CB_DIGEST_ON}],
            [{"text": t("btn_digest_off", lang), "callback_data": CB_DIGEST_OFF}],
            [{"text": t("btn_quiet_on", lang), "callback_data": CB_QUIET_ON}],
            [{"text": t("btn_quiet_off", lang), "callback_data": CB_QUIET_OFF}],
            [{"text": t("btn_list_push_on", lang), "callback_data": CB_LISTINGS_PUSH_ON}],
            [{"text": t("btn_list_push_off", lang), "callback_data": CB_LISTINGS_PUSH_OFF}],
            trail_row(lang),
            home_row(lang),
        ]
    }


def system_inline(*, owner: bool = False, lang: str = "ru") -> dict[str, Any]:
    rows = [
        _lang_row(lang),
        _nav_row(lang),
        [{"text": t("btn_status", lang), "callback_data": CB_STATUS}],
        [
            {"text": t("btn_whoami", lang), "callback_data": CB_WHOAMI},
            {"text": t("btn_time", lang), "callback_data": CB_TIME},
        ],
        [{"text": t("btn_sub", lang), "callback_data": CB_SUB}],
        [{"text": t("btn_prefs", lang), "callback_data": CB_PREFS}],
    ]
    if owner:
        rows.append([{"text": t("btn_channel_short", lang), "callback_data": CB_CHANNEL}])
    rows.append(trail_row(lang))
    rows.append(home_row(lang))
    return {"inline_keyboard": rows}


def result_inline(*, lang: str = "ru") -> dict[str, Any]:
    return {
        "inline_keyboard": [
            [
                {"text": t("btn_digest_short", lang), "callback_data": CB_DIGEST},
                {"text": t("btn_funding_short", lang), "callback_data": CB_FUNDING},
                {"text": t("btn_quote_short", lang), "callback_data": CB_QUOTE},
            ],
            _nav_row(lang),
            trail_row(lang),
            home_row(lang),
        ]
    }


def home_text(
    ver: str,
    *,
    access: str,
    owner: bool,
    stars: int,
    days: int,
    lang: str = "ru",
) -> str:
    role = t("role_owner", lang) if owner else t("role_user", lang)
    return t(
        "home_body",
        lang,
        ver=ver,
        access=access,
        role=role,
        lang_code=lang.upper(),
        stars=stars,
        days=days,
    )


def page_text(page: str, lang: str = "ru") -> str:
    key = {
        "mkt": "page_mkt",
        "watch": "page_watch",
        "alert": "page_alert",
        "sys": "page_sys",
    }.get(page, "page_sys")
    return t(key, lang)


def callback_to_action(data: str) -> str | None:
    raw = (data or "").strip()
    if raw == CB_LANG_RU:
        return "lang_ru"
    if raw == CB_LANG_EN:
        return "lang_en"
    mapping = {
        CB_HOME: "home",
        CB_BACK: "back",
        CB_FORWARD: "forward",
        CB_REFRESH: "refresh",
        CB_MKT: "page_mkt",
        CB_WATCH: "page_watch",
        CB_ALERT: "page_alert",
        CB_SYS: "page_sys",
        CB_DIGEST: "digest",
        CB_FUNDING: "funding",
        CB_LISTINGS: "listings",
        CB_MEMES: "memes",
        CB_OI: "oi",
        CB_WHALES: "whales",
        CB_BUBBLES: "bubbles",
        CB_FX: "fx_board",
        CB_FX_CONVERT: "fx_prompt",
        CB_QUOTE: "quote_prompt",
        CB_MKT_CHART: "mkt_chart",
        CB_PAIR_CHART: "chart_prompt",
        CB_WATCH10: "watch10",
        CB_VENUES: "venues_board",
        CB_VENUE_PAIR: "venues_prompt",
        CB_STRATEGIES: "strategies",
        CB_MOVERS_15M: "movers15",
        CB_STRESS: "stress",
        CB_HEATMAP: "heatmap",
        CB_PAIR_CARD: "pair_card_prompt",
        CB_ATH: "ath_prompt",
        CB_CALC: "calc_prompt",
        CB_PREFS: "prefs",
        CB_DIGEST_ON: "digest_sched_prompt",
        CB_DIGEST_OFF: "digest_sched_off",
        CB_QUIET_ON: "quiet_on",
        CB_QUIET_OFF: "quiet_off",
        CB_LISTINGS_PUSH_ON: "listings_push_on",
        CB_LISTINGS_PUSH_OFF: "listings_push_off",
        CB_FUND_CAL: "fund_cal",
        CB_WATCH_LIST: "watch_list",
        CB_WATCH_ADD: "watch_add_prompt",
        CB_WATCH_CLEAR: "watch_clear",
        CB_ALERT_LIST: "alert_list",
        CB_ALERT_ADD: "alert_add_prompt",
        CB_STATUS: "status",
        CB_SUB: "subscribe",
        CB_WHOAMI: "whoami",
        CB_TIME: "time",
        CB_CHANNEL: "post_channel",
    }
    return mapping.get(raw)
