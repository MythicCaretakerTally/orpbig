"""RU/EN strings for Market Ping UI."""

from __future__ import annotations

from typing import Any

# key -> {ru, en}
_T: dict[str, dict[str, str]] = {
    "role_owner": {"ru": "владелец", "en": "owner"},
    "role_user": {"ru": "пользователь", "en": "user"},
    "nav_market": {"ru": "Рынок", "en": "Market"},
    "nav_watch": {"ru": "Слежение", "en": "Watch"},
    "nav_alerts": {"ru": "Алерты", "en": "Alerts"},
    "nav_sys": {"ru": "Система", "en": "System"},
    "btn_digest": {"ru": "Дайджест 1ч · рост / падение", "en": "1h digest · gainers / losers"},
    "btn_digest_short": {"ru": "Дайджест 1ч", "en": "1h digest"},
    "btn_funding": {"ru": "Funding · только наблюдение", "en": "Funding · watch only"},
    "btn_funding_short": {"ru": "Funding", "en": "Funding"},
    "btn_quote": {"ru": "Котировка · ввести символ", "en": "Quote · enter symbol"},
    "btn_quote_short": {"ru": "Котировка", "en": "Quote"},
    "btn_sub": {"ru": "Подписка Stars", "en": "Stars subscription"},
    "btn_channel": {"ru": "Пост в канал · сейчас", "en": "Post to channel · now"},
    "btn_channel_short": {"ru": "Пост в канал", "en": "Post to channel"},
    "btn_refresh": {"ru": "Обновить", "en": "Refresh"},
    "btn_back": {"ru": "← Назад", "en": "← Back"},
    "btn_forward": {"ru": "Вперёд →", "en": "Forward →"},
    "btn_home": {"ru": "Домой", "en": "Home"},
    "nav_empty_back": {
        "ru": "Некуда назад — это первый экран.",
        "en": "Nothing to go back to — first screen.",
    },
    "nav_empty_fwd": {
        "ru": "Некуда вперёд — конец истории.",
        "en": "Nothing forward — end of history.",
    },
    "nav_refreshed": {"ru": "Обновлено", "en": "Refreshed"},
    "btn_listings": {"ru": "Listings", "en": "Listings"},
    "btn_memes": {"ru": "Memes", "en": "Memes"},
    "btn_oi": {"ru": "OI (watch)", "en": "OI (watch)"},
    "btn_whales": {"ru": "Whales", "en": "Whales"},
    "btn_bubbles": {"ru": "Bubbles ~6m", "en": "Bubbles ~6m"},
    "btn_fx": {"ru": "Курсы валют", "en": "FX rates"},
    "btn_fx_convert": {"ru": "Конвертер FX", "en": "FX convert"},
    "btn_mkt_chart": {"ru": "График рынка", "en": "Market chart"},
    "btn_pair_chart": {"ru": "График пары", "en": "Pair chart"},
    "btn_watch10": {
        "ru": "Наблюдение 10 · не сигнал",
        "en": "Watch 10 · not a signal",
    },
    "btn_venues": {"ru": "Доска бирж", "en": "Venues board"},
    "btn_venue_pair": {"ru": "Биржи пары", "en": "Pair venues"},
    "btn_strategies": {
        "ru": "Стратегии · плейбуки",
        "en": "Strategies · playbooks",
    },
    "btn_movers15": {"ru": "Movers 15м", "en": "Movers 15m"},
    "btn_heatmap": {"ru": "Heatmap 1ч", "en": "Heatmap 1h"},
    "btn_stress": {"ru": "Стресс L/S·OI", "en": "Stress L/S·OI"},
    "btn_pair_card": {"ru": "Карточка пары", "en": "Pair card"},
    "btn_ath": {"ru": "ATH/ATL", "en": "ATH/ATL"},
    "btn_calc": {"ru": "Калькулятор", "en": "Calculator"},
    "btn_prefs": {"ru": "Уведомления", "en": "Notify prefs"},
    "btn_digest_sched": {"ru": "Дайджест по часу UTC", "en": "Digest at UTC hour"},
    "btn_digest_off": {"ru": "Выкл. расписание", "en": "Schedule off"},
    "btn_quiet_on": {"ru": "Тихие часы 22–07 UTC", "en": "Quiet 22–07 UTC"},
    "btn_quiet_off": {"ru": "Выкл. тихие часы", "en": "Quiet hours off"},
    "btn_list_push_on": {"ru": "Пуш листингов Binance", "en": "Binance listing push"},
    "btn_list_push_off": {"ru": "Выкл. пуш листингов", "en": "Listing push off"},
    "btn_fund_cal": {"ru": "Календарь funding", "en": "Funding calendar"},
    "pair_card_prompt": {
        "ru": "<b>Карточка пары</b>\nПришли символ: <code>BTCUSDT</code>",
        "en": "<b>Pair card</b>\nSend a symbol: <code>BTCUSDT</code>",
    },
    "ath_prompt": {
        "ru": "<b>ATH/ATL</b>\nПришли символ: <code>BTC</code> / <code>ETHUSDT</code>",
        "en": "<b>ATH/ATL</b>\nSend a symbol: <code>BTC</code> / <code>ETHUSDT</code>",
    },
    "calc_prompt": {
        "ru": (
            "<b>Калькулятор</b>\n"
            "<code>0.5 BTC 64000</code> — размер × цена\n"
            "<code>1000 USDT 64000</code> — бюджет / цена"
        ),
        "en": (
            "<b>Calculator</b>\n"
            "<code>0.5 BTC 64000</code> — size × price\n"
            "<code>1000 USDT 64000</code> — budget / price"
        ),
    },
    "digest_hour_prompt": {
        "ru": (
            "<b>Расписание дайджеста</b>\n"
            "Пришли час UTC 0–23, например <code>8</code>\n"
            "<i>Один снимок в сутки · не сигнал</i>"
        ),
        "en": (
            "<b>Digest schedule</b>\n"
            "Send UTC hour 0–23, e.g. <code>8</code>\n"
            "<i>One snapshot per day · not a signal</i>"
        ),
    },
    "venues_prompt": {
        "ru": (
            "<b>Биржи пары</b>\nПришли символ: <code>BTCUSDT</code>\n"
            "Сверим Binance / Bybit / KuCoin / MEXC / Gate / OKX / Bitget / HTX + CoinGecko.\n"
            "<i>Не совет · цены могут отличаться</i>"
        ),
        "en": (
            "<b>Pair venues</b>\nSend a symbol: <code>BTCUSDT</code>\n"
            "Compare Binance / Bybit / KuCoin / MEXC / Gate / OKX / Bitget / HTX + CoinGecko.\n"
            "<i>Not advice · prices may differ</i>"
        ),
    },
    "chart_prompt": {
        "ru": (
            "<b>График пары</b>\nПришли символ: <code>BTCUSDT</code>\n"
            "или нажми кнопку под дайджестом.\n"
            "<i>Свечи KuCoin · не совет</i>"
        ),
        "en": (
            "<b>Pair chart</b>\nSend a symbol: <code>BTCUSDT</code>\n"
            "or tap a button under the digest.\n"
            "<i>KuCoin candles · not advice</i>"
        ),
    },
    "chart_fail": {
        "ru": "<b>График отказ</b>\n<code>{err}</code>\nНет свечей KuCoin для этой пары.",
        "en": "<b>Chart refused</b>\n<code>{err}</code>\nNo KuCoin candles for this pair.",
    },
    "chart_tap": {
        "ru": "Нажми пару — откроется график торгов:",
        "en": "Tap a pair to open its trade chart:",
    },
    "btn_watch_list": {"ru": "Мой список · с ценами", "en": "My list · with prices"},
    "btn_watch_add": {"ru": "Добавить символ", "en": "Add symbol"},
    "btn_watch_clear": {"ru": "Очистить список", "en": "Clear list"},
    "btn_alert_list": {"ru": "Мои алерты", "en": "My alerts"},
    "btn_alert_add": {"ru": "Новый алерт цены", "en": "New price alert"},
    "btn_status": {"ru": "Статус Radar · live", "en": "Radar status · live"},
    "btn_whoami": {"ru": "Мой id", "en": "My id"},
    "btn_time": {"ru": "Часы UTC", "en": "UTC clocks"},
    "btn_lang_ru": {"ru": "RU ✓", "en": "RU"},
    "btn_lang_en": {"ru": "EN", "en": "EN ✓"},
    "panel_below": {"ru": "Панель ниже.", "en": "Panel below."},
    "home_body": {
        "ru": (
            "<b>DUP Market Ping</b> · v{ver}\n"
            "Доступ: <code>{access}</code> · {role}\n"
            "Язык: <code>{lang_code}</code>\n\n"
            "<b>Что внутри</b> (utility, без сигналов):\n"
            "· дайджест / funding / listings / memes\n"
            "· OI и whales — только watch\n"
            "· котировка · курсы валют (ECB/НБРБ)\n"
            "· слежение · алерты цены\n"
            "· стратегии-плейбуки · биржи · графики\n"
            "· bubbles ~6m · статус Radar\n\n"
            "Подписка: {stars} Stars / {days} дн → безлимит дайджеста\n\n"
            "Выбери раздел кнопками.\n"
            "<i>Не финсовет · не сигналы · фьючерсы без авто</i>"
        ),
        "en": (
            "<b>DUP Market Ping</b> · v{ver}\n"
            "Access: <code>{access}</code> · {role}\n"
            "Language: <code>{lang_code}</code>\n\n"
            "<b>Inside</b> (utility, no signals):\n"
            "· digest / funding / listings / memes\n"
            "· OI & whales — watch only\n"
            "· quote · FX rates (ECB/NBRB)\n"
            "· watchlist · price alerts\n"
            "· strategy playbooks · venues · charts\n"
            "· bubbles ~6m · Radar status\n\n"
            "Sub: {stars} Stars / {days}d → unlimited digests\n\n"
            "Pick a section with the buttons.\n"
            "<i>Not financial advice · no signals · no futures auto</i>"
        ),
    },
    "page_mkt": {
        "ru": "<b>Рынок</b>\nСрезы из живого Radar snapshot + bubbles.\nЖми кнопку.",
        "en": "<b>Market</b>\nLive Radar snapshot boards + bubbles.\nTap a button.",
    },
    "page_watch": {
        "ru": (
            "<b>Слежение</b>\nЛичный список символов с ценой снимка.\n"
            "Добавление: кнопка → пришли <code>BTCUSDT</code>."
        ),
        "en": (
            "<b>Watchlist</b>\nYour symbols with snapshot prices.\n"
            "Add: tap button → send <code>BTCUSDT</code>."
        ),
    },
    "page_sys": {
        "ru": (
            "<b>Система</b>\nLive health Radar (не soak / не go_ready).\n"
            "Язык RU/EN · Stars · пост в канал."
        ),
        "en": (
            "<b>System</b>\nLive Radar health (not soak / not go_ready).\n"
            "Language RU/EN · Stars · channel post."
        ),
    },
    "lang_set": {
        "ru": "Язык: <b>русский</b>",
        "en": "Language: <b>English</b>",
    },
    "stale_btn": {
        "ru": "Кнопка устарела — /start",
        "en": "Stale button — /start",
    },
    "owner_only": {"ru": "Только владелец.", "en": "Owner only."},
    "access_title": {"ru": "<b>Доступ</b>", "en": "<b>Access</b>"},
    "sub_on": {
        "ru": (
            "<b>Подписка</b>\n"
            "Безлимит дайджеста + больше слежений/алертов · "
            "<b>{price}</b> Stars / <b>{days}</b> дн.\n"
            "Дальше — кнопка оплаты.\n"
            "<i>Оплата ≠ доход на рынке · не сигналы</i>"
        ),
        "en": (
            "<b>Subscription</b>\n"
            "Unlimited digests + higher watch/alert caps · "
            "<b>{price}</b> Stars / <b>{days}</b> d.\n"
            "Next — pay button.\n"
            "<i>Payment ≠ market returns · no signals</i>"
        ),
    },
    "sub_off": {
        "ru": (
            "<b>Подписка</b>\nStars выкл. Напиши владельцу свой id.\n"
            "Ориентир {price} Stars / {days} дн."
        ),
        "en": (
            "<b>Subscription</b>\nStars off. Send your id to the owner.\n"
            "Guide price {price} Stars / {days} d."
        ),
    },
    "invoice_fail": {
        "ru": "Инвойс ошибка:\n<code>{err}</code>",
        "en": "Invoice error:\n<code>{err}</code>",
    },
    "status_note": {
        "ru": "\n<i>Live only — не go_ready / не 48h soak.</i>",
        "en": "\n<i>Live only — not go_ready / not 48h soak.</i>",
    },
    "quote_prompt": {
        "ru": (
            "<b>Котировка</b>\nПришли символ сообщением:\n"
            "<code>BTCUSDT</code> · <code>ETH</code> · <code>SOLUSDT</code>"
        ),
        "en": (
            "<b>Quote</b>\nSend a symbol:\n"
            "<code>BTCUSDT</code> · <code>ETH</code> · <code>SOLUSDT</code>"
        ),
    },
    "watch_add_prompt": {
        "ru": "<b>Добавить в слежение</b>\nПришли символ: <code>BTCUSDT</code>",
        "en": "<b>Add to watchlist</b>\nSend a symbol: <code>BTCUSDT</code>",
    },
    "watch_cleared": {
        "ru": "Список слежения очищен.",
        "en": "Watchlist cleared.",
    },
    "alert_add_prompt": {
        "ru": (
            "<b>Новый алерт</b>\nПришли одной строкой:\n"
            "<code>BTCUSDT 95000</code>\n"
            "<code>ETHUSDT +5%</code>\n"
            "<code>SOLUSDT below 100</code>\n"
            "<code>fund BTCUSDT &gt; 0.05</code> — funding watch\n"
            "<code>spread BTCUSDT 15</code> — разброс бирж (bps)\n"
            "<code>wl 3%</code> — движение всего watchlist\n"
            "<i>Тихие часы / листинги — в Уведомлениях</i>"
        ),
        "en": (
            "<b>New alert</b>\nSend one line:\n"
            "<code>BTCUSDT 95000</code>\n"
            "<code>ETHUSDT +5%</code>\n"
            "<code>SOLUSDT below 100</code>\n"
            "<code>fund BTCUSDT &gt; 0.05</code> — funding watch\n"
            "<code>spread BTCUSDT 15</code> — venue spread (bps)\n"
            "<code>wl 3%</code> — any watchlist move\n"
            "<i>Quiet hours / listings — in Notify prefs</i>"
        ),
    },
    "page_alert": {
        "ru": (
            "<b>Алерты</b>\n"
            "Цена · % · funding watch · venue spread\n"
            "Удалить: <code>del ID</code>\n"
            "<i>Сработка ≠ сигнал · тихие часы в Уведомлениях</i>"
        ),
        "en": (
            "<b>Alerts</b>\n"
            "Price · % · funding watch · venue spread\n"
            "Remove: <code>del ID</code>\n"
            "<i>Trigger ≠ signal · quiet hours in Notify prefs</i>"
        ),
    },
    "whoami": {
        "ru": (
            "<b>Мой id</b>\n"
            "user=<code>{uid}</code>\n"
            "access=<code>{access}</code>\n"
            "role=<code>{role}</code>\n"
            "lang=<code>{lang_code}</code>\n"
            "watches={w}/{wmax} · alerts={a}"
        ),
        "en": (
            "<b>My id</b>\n"
            "user=<code>{uid}</code>\n"
            "access=<code>{access}</code>\n"
            "role=<code>{role}</code>\n"
            "lang=<code>{lang_code}</code>\n"
            "watches={w}/{wmax} · alerts={a}"
        ),
    },
    "pay_ok": {
        "ru": (
            "<b>Оплата принята</b>\n"
            "До <code>{until}</code> · Stars <code>{stars}</code>\n"
            "<i>Не финансовый совет.</i>"
        ),
        "en": (
            "<b>Payment received</b>\n"
            "Until <code>{until}</code> · Stars <code>{stars}</code>\n"
            "<i>Not financial advice.</i>"
        ),
    },
    "channel_ok": {
        "ru": "Канал: пост · day=<code>{day}</code>",
        "en": "Channel: posted · day=<code>{day}</code>",
    },
    "channel_fail": {
        "ru": "Канал: нет\n<code>{result}</code>",
        "en": "Channel: failed\n<code>{result}</code>",
    },
    "disclaimer": {
        "ru": "<i>Не финсовет · не сигналы · фьючерсы без авто</i>",
        "en": "<i>Not advice · no signals · no futures auto</i>",
    },
    "gainers": {"ru": "Рост", "en": "Gainers"},
    "losers": {"ru": "Падение", "en": "Losers"},
    "digest_title": {"ru": "DUP Market Ping · дайджест 1ч", "en": "DUP Market Ping · 1h digest"},
    "digest_refuse": {"ru": "Дайджест отказ", "en": "Digest refused"},
    "digest_empty": {"ru": "нет метрик 1ч на снимке", "en": "no 1h metrics on snapshot"},
    "funding_title": {"ru": "DUP Market Ping · funding (watch)", "en": "DUP Market Ping · funding (watch)"},
    "funding_refuse": {"ru": "Funding отказ", "en": "Funding refused"},
    "funding_empty": {"ru": "нет funding в снимке", "en": "no funding rows on snapshot"},
    "funding_note": {
        "ru": "<i>ставка % нотионала / период · не совет · фьючерсы без авто</i>",
        "en": "<i>rate % of notional / period · not advice · no futures auto</i>",
    },
    "no_invent": {
        "ru": "<i>Не финансовый совет. Цены не выдумываем.</i>",
        "en": "<i>Not financial advice. We do not invent prices.</i>",
    },
    "quote_title": {"ru": "Котировка", "en": "Quote"},
    "quote_miss": {
        "ru": "Не найдено: <code>{sym}</code>\nПришли символ: <code>BTCUSDT</code> / <code>SOL</code>",
        "en": "Not found: <code>{sym}</code>\nSend: <code>BTCUSDT</code> / <code>SOL</code>",
    },
    "watch_title": {"ru": "Слежение", "en": "Watchlist"},
    "watch_empty": {
        "ru": "пусто\nКнопка «Добавить символ» → <code>BTCUSDT</code>",
        "en": "empty\nTap «Add symbol» → <code>BTCUSDT</code>",
    },
    "watch_unwatch": {
        "ru": "Убрать: <code>unwatch BTCUSDT</code>",
        "en": "Remove: <code>unwatch BTCUSDT</code>",
    },
    "alerts_title": {"ru": "Алерты", "en": "Alerts"},
    "alerts_empty": {
        "ru": "пусто\nДобавь: <code>BTCUSDT 95000</code> или <code>ETHUSDT +5%</code>",
        "en": "empty\nAdd: <code>BTCUSDT 95000</code> or <code>ETHUSDT +5%</code>",
    },
    "alerts_del": {
        "ru": "Удалить: <code>del ALERT_ID</code>",
        "en": "Delete: <code>del ALERT_ID</code>",
    },
    "alert_fire": {
        "ru": (
            "<b>Алерт цены</b>\n"
            "<code>{sym}</code> mark {mark}\n"
            "цель {direction} {target}\n"
            "id=<code>{aid}</code>\n"
            "<i>Не совет · не авто-сделка</i>"
        ),
        "en": (
            "<b>Price alert</b>\n"
            "<code>{sym}</code> mark {mark}\n"
            "target {direction} {target}\n"
            "id=<code>{aid}</code>\n"
            "<i>Not advice · not an auto-trade</i>"
        ),
    },
    "not_advice": {"ru": "<i>Не совет</i>", "en": "<i>Not advice</i>"},
    "fx_prompt": {
        "ru": (
            "<b>Конвертер FX</b>\nПришли: <code>100 USD EUR</code>\n"
            "или <code>USD BYN</code> (сумма = 1)\n"
            "Пары: USD EUR GBP BYN RUB (+ USDT≈USD)"
        ),
        "en": (
            "<b>FX convert</b>\nSend: <code>100 USD EUR</code>\n"
            "or <code>USD BYN</code> (amount = 1)\n"
            "Pairs: USD EUR GBP BYN RUB (+ USDT≈USD)"
        ),
    },
}


def t(key: str, lang: str = "ru", **kwargs: Any) -> str:
    block = _T.get(key) or {}
    lang = "en" if str(lang).lower().startswith("en") else "ru"
    text = block.get(lang) or block.get("ru") or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, ValueError):
            return text
    return text
