"""Observation playbooks — what you *can* do with Ping data.

Not signals. Not advice. Not auto-trade. Futures = watch only.
"""

from __future__ import annotations

import html
from typing import Any

# id -> playbook. tools = run_action names for quick jumps.
STRATEGIES: list[dict[str, Any]] = [
    {
        "id": "venue_spread",
        "emoji": "1",
        "title": {
            "ru": "Разброс между биржами",
            "en": "Cross-venue spread",
        },
        "blurb": {
            "ru": "Сравнить last на 8 биржах + CoinGecko · искать аномалии цен",
            "en": "Compare last across 8 venues + CoinGecko · spot price gaps",
        },
        "body": {
            "ru": (
                "<b>Зачем</b>\n"
                "Одна и та же пара может отличаться на десятки bps между биржами.\n"
                "Полезно видеть, где «дорого/дешево» относительно медианы — "
                "без исполнения ордеров ботом.\n\n"
                "<b>Как в боте</b>\n"
                "· Доска бирж — срез по мажорам\n"
                "· Биржи пары — ввести <code>BTCUSDT</code> и т.п.\n\n"
                "<b>Риск</b>\n"
                "Разброс ≠ арбитраж. Комиссии, вывод, блокировки, latency "
                "съедают «дыру». Это наблюдение, не сигнал входа."
            ),
            "en": (
                "<b>Why</b>\n"
                "The same pair can differ by tens of bps across venues.\n"
                "Useful to see rich/cheap vs median — bot does not place orders.\n\n"
                "<b>In the bot</b>\n"
                "· Venues board — majors snapshot\n"
                "· Pair venues — send <code>BTCUSDT</code> etc.\n\n"
                "<b>Risk</b>\n"
                "Spread ≠ arb. Fees, withdraw locks, latency eat the gap. "
                "Observation only — not an entry signal."
            ),
        },
        "tools": [
            ("venues_board", "btn_venues"),
            ("venues_prompt", "btn_venue_pair"),
        ],
    },
    {
        "id": "movers_1h",
        "emoji": "2",
        "title": {
            "ru": "Срез 1ч movers",
            "en": "1h movers scan",
        },
        "blurb": {
            "ru": "Топ рост/падение за час из Radar · контекст волатильности",
            "en": "Top 1h gainers/losers from Radar · volatility context",
        },
        "body": {
            "ru": (
                "<b>Зачем</b>\n"
                "Быстро увидеть, что уже сильно ушло за час — "
                "не чтобы «догонять», а чтобы понимать шум дня.\n\n"
                "<b>Как в боте</b>\n"
                "· Дайджест 1ч → gainers / losers\n"
                "· Тап по паре → график\n\n"
                "<b>Риск</b>\n"
                "Сильный 1ч ход часто уже отыгран. Список — срез сканера, "
                "не рекомендация купить/продать."
            ),
            "en": (
                "<b>Why</b>\n"
                "See what already moved hard in 1h — context, not chase entries.\n\n"
                "<b>In the bot</b>\n"
                "· 1h digest → gainers / losers\n"
                "· Tap pair → chart\n\n"
                "<b>Risk</b>\n"
                "Big 1h moves are often late. Scanner slice only — not a trade call."
            ),
        },
        "tools": [
            ("digest", "btn_digest_short"),
            ("mkt_chart", "btn_mkt_chart"),
        ],
    },
    {
        "id": "funding_watch",
        "emoji": "3",
        "title": {
            "ru": "Funding extremes · только watch",
            "en": "Funding extremes · watch only",
        },
        "blurb": {
            "ru": "Крайний funding на фьючерсах · без авто и без плеча от бота",
            "en": "Extreme futures funding · no auto, no bot leverage",
        },
        "body": {
            "ru": (
                "<b>Зачем</b>\n"
                "Очень высокий/низкий funding = толпа переплачивает за позу. "
                "Это фон настроения, не приказ открыть шорт/лонг.\n\n"
                "<b>Как в боте</b>\n"
                "· Funding · только наблюдение\n\n"
                "<b>Политика</b>\n"
                "Фьючерсы в DUP — <b>watch only</b>. Авто-ордера / плечо ботом "
                "не делаем и не будем."
            ),
            "en": (
                "<b>Why</b>\n"
                "Extreme funding = crowded positioning. Mood context, not a short/long order.\n\n"
                "<b>In the bot</b>\n"
                "· Funding · watch only\n\n"
                "<b>Policy</b>\n"
                "Futures in DUP are <b>watch only</b>. No auto orders / leverage from the bot."
            ),
        },
        "tools": [("funding", "btn_funding_short")],
    },
    {
        "id": "listings_watch",
        "emoji": "4",
        "title": {
            "ru": "Новые listings",
            "en": "New listings watch",
        },
        "blurb": {
            "ru": "Свежие листинги из Radar · высокая шумность",
            "en": "Fresh Radar listings · high noise",
        },
        "body": {
            "ru": (
                "<b>Зачем</b>\n"
                "Листинги часто дают всплеск объёма и хайпа — и такие же сносы.\n\n"
                "<b>Как в боте</b>\n"
                "· Listings · тап пары → график\n"
                "· Можно добавить в слежение / алерт цены\n\n"
                "<b>Риск</b>\n"
                "Не листинг-сигнал. Низкая ликвидность, манипуляции, "
                "проскальзывание — на вас."
            ),
            "en": (
                "<b>Why</b>\n"
                "Listings often spike volume/hype — and dumps.\n\n"
                "<b>In the bot</b>\n"
                "· Listings · tap pair → chart\n"
                "· Optionally watchlist / price alert\n\n"
                "<b>Risk</b>\n"
                "Not a listing signal. Thin books, manipulation, slippage — your risk."
            ),
        },
        "tools": [
            ("listings", "btn_listings"),
            ("watch_add_prompt", "btn_watch_add"),
        ],
    },
    {
        "id": "memes_bubbles",
        "emoji": "5",
        "title": {
            "ru": "Memes + bubbles ~6m",
            "en": "Memes + bubbles ~6m",
        },
        "blurb": {
            "ru": "Тепло мем-сектора и пузырьки за ~6м · только контекст",
            "en": "Meme heat + ~6m bubbles · context only",
        },
        "body": {
            "ru": (
                "<b>Зачем</b>\n"
                "Видеть, где шум максимальный — не чтобы «покупать дно хайпа».\n\n"
                "<b>Как в боте</b>\n"
                "· Memes · Bubbles ~6m\n\n"
                "<b>Риск</b>\n"
                "Мемы — зона максимального риска потери капитала. "
                "Наблюдение ≠ вход."
            ),
            "en": (
                "<b>Why</b>\n"
                "See where noise peaks — not to buy hype dips.\n\n"
                "<b>In the bot</b>\n"
                "· Memes · Bubbles ~6m\n\n"
                "<b>Risk</b>\n"
                "Memes = max capital-loss zone. Observation ≠ entry."
            ),
        },
        "tools": [
            ("memes", "btn_memes"),
            ("bubbles", "btn_bubbles"),
        ],
    },
    {
        "id": "watch_alerts",
        "emoji": "6",
        "title": {
            "ru": "Слежение + алерты цены",
            "en": "Watchlist + price alerts",
        },
        "blurb": {
            "ru": "Свой список пар и пороги · дисциплина без авто-сделок",
            "en": "Your pairs + thresholds · discipline, no auto-trades",
        },
        "body": {
            "ru": (
                "<b>Зачем</b>\n"
                "Не смотреть график 24/7: бот пингует, когда цена пересекла уровень, "
                "который <b>вы</b> задали.\n\n"
                "<b>Как в боте</b>\n"
                "· Слежение → добавить символ\n"
                "· Алерты → <code>BTCUSDT &gt; 70000</code> или ниже\n\n"
                "<b>Риск</b>\n"
                "Сработка алерта ≠ сигнал. Решение и ордер — только вы. "
                "Бот ордера не ставит."
            ),
            "en": (
                "<b>Why</b>\n"
                "Don't stare at charts 24/7: bot pings when price crosses "
                "a level <b>you</b> set.\n\n"
                "<b>In the bot</b>\n"
                "· Watch → add symbol\n"
                "· Alerts → <code>BTCUSDT &gt; 70000</code> or below\n\n"
                "<b>Risk</b>\n"
                "Alert fire ≠ signal. Decision and order are yours. Bot places none."
            ),
        },
        "tools": [
            ("watch_list", "btn_watch_list"),
            ("alert_add_prompt", "btn_alert_add"),
        ],
    },
    {
        "id": "chart_structure",
        "emoji": "7",
        "title": {
            "ru": "Структура графика (EMA/vol)",
            "en": "Chart structure (EMA/vol)",
        },
        "blurb": {
            "ru": "Свечи + EMA20/50 + объём · визуальный контекст",
            "en": "Candles + EMA20/50 + volume · visual context",
        },
        "body": {
            "ru": (
                "<b>Зачем</b>\n"
                "Увидеть тренд/флэт и всплески объёма на 1h/4h/1d — "
                "своими глазами, без «стрелок входа».\n\n"
                "<b>Как в боте</b>\n"
                "· График рынка / График пары\n"
                "· Интервал 1h · 4h · 1d под картинкой\n\n"
                "<b>Риск</b>\n"
                "EMA на истории не предсказывают будущее. Картинка — не совет."
            ),
            "en": (
                "<b>Why</b>\n"
                "See trend/range and volume spikes on 1h/4h/1d — "
                "your eyes, no entry arrows.\n\n"
                "<b>In the bot</b>\n"
                "· Market chart / Pair chart\n"
                "· 1h · 4h · 1d under the image\n\n"
                "<b>Risk</b>\n"
                "Past EMAs don't predict the future. Chart ≠ advice."
            ),
        },
        "tools": [
            ("mkt_chart", "btn_mkt_chart"),
            ("chart_prompt", "btn_pair_chart"),
        ],
    },
    {
        "id": "watch10",
        "emoji": "8",
        "title": {
            "ru": "Наблюдение 10 (Radar score)",
            "en": "Watch 10 (Radar score)",
        },
        "blurb": {
            "ru": "Топ по score/setup из spot/memes/listings · колонка наблюдения",
            "en": "Top by score/setup from spot/memes/listings · observation column",
        },
        "body": {
            "ru": (
                "<b>Зачем</b>\n"
                "Короткий список пар, которые сканер ранжировал выше — "
                "для просмотра, не для «купить топ».\n\n"
                "<b>Как в боте</b>\n"
                "· Наблюдение 10 · не сигнал\n"
                "· Тап пары → график\n\n"
                "<b>Риск</b>\n"
                "<b>НЕ прогноз роста.</b> Любое действие — 100% ваш риск. "
                "Автор/бот не отвечают за убытки."
            ),
            "en": (
                "<b>Why</b>\n"
                "Short list of scanner-ranked names — for review, not «buy the top».\n\n"
                "<b>In the bot</b>\n"
                "· Watch 10 · not a signal\n"
                "· Tap pair → chart\n\n"
                "<b>Risk</b>\n"
                "<b>NOT a growth forecast.</b> Any action = 100% your risk. "
                "Author/bot take no loss responsibility."
            ),
        },
        "tools": [("watch10", "btn_watch10")],
    },
    {
        "id": "oi_whales",
        "emoji": "9",
        "title": {
            "ru": "OI + whales · watch",
            "en": "OI + whales · watch",
        },
        "blurb": {
            "ru": "Открытый интерес и крупные потоки · фон, не вход",
            "en": "Open interest & large flows · backdrop, not entry",
        },
        "body": {
            "ru": (
                "<b>Зачем</b>\n"
                "Понять, где растёт/сжимается позиция и где шум «китов».\n\n"
                "<b>Как в боте</b>\n"
                "· OI (watch) · Whales\n\n"
                "<b>Политика</b>\n"
                "Только наблюдение. Авто по фьючерсам / плечу — запрещены."
            ),
            "en": (
                "<b>Why</b>\n"
                "See where positioning expands/contracts and whale-noise areas.\n\n"
                "<b>In the bot</b>\n"
                "· OI (watch) · Whales\n\n"
                "<b>Policy</b>\n"
                "Watch only. Futures/leverage auto — refused."
            ),
        },
        "tools": [
            ("oi", "btn_oi"),
            ("whales", "btn_whales"),
        ],
    },
    {
        "id": "fx_context",
        "emoji": "10",
        "title": {
            "ru": "FX-контекст (USDT/фиат)",
            "en": "FX context (USDT/fiat)",
        },
        "blurb": {
            "ru": "Курсы ECB/НБРБ · понять фиатную стоимость spot",
            "en": "ECB/NBRB rates · fiat cost of spot",
        },
        "body": {
            "ru": (
                "<b>Зачем</b>\n"
                "Крипта в USDT, жизнь в фиате. Курс USD/EUR/BYN меняет "
                "реальную стоимость позиции.\n\n"
                "<b>Как в боте</b>\n"
                "· Курсы валют · Конвертер FX\n"
                "· Пример: <code>100 USD BYN</code>\n\n"
                "<b>Риск</b>\n"
                "FX-доска — справочник, не торговый сигнал по валюте или крипте."
            ),
            "en": (
                "<b>Why</b>\n"
                "Crypto in USDT, life in fiat. USD/EUR/BYN moves change real cost.\n\n"
                "<b>In the bot</b>\n"
                "· FX rates · FX convert\n"
                "· Example: <code>100 USD BYN</code>\n\n"
                "<b>Risk</b>\n"
                "FX board is reference — not a FX or crypto trade signal."
            ),
        },
        "tools": [
            ("fx_board", "btn_fx"),
            ("fx_prompt", "btn_fx_convert"),
        ],
    },
    {
        "id": "fund_calendar",
        "emoji": "11",
        "title": {
            "ru": "Календарь funding",
            "en": "Funding calendar",
        },
        "blurb": {
            "ru": "Следующая отсечка Binance USDT-M · countdown",
            "en": "Next Binance USDT-M settlement · countdown",
        },
        "body": {
            "ru": (
                "<b>Зачем</b>\n"
                "Знать, когда ближайшая выплата funding — без открытия позы ботом.\n\n"
                "<b>Как в боте</b>\n"
                "· Календарь funding\n"
                "· Алерт: <code>fund BTCUSDT &gt; 0.05</code>\n\n"
                "<b>Политика</b>\n"
                "Только watch. Авто / плечо — нет."
            ),
            "en": (
                "<b>Why</b>\n"
                "Know the next funding settlement — without the bot opening a position.\n\n"
                "<b>In the bot</b>\n"
                "· Funding calendar\n"
                "· Alert: <code>fund BTCUSDT &gt; 0.05</code>\n\n"
                "<b>Policy</b>\n"
                "Watch only. No auto / leverage."
            ),
        },
        "tools": [("fund_cal", "btn_fund_cal"), ("funding", "btn_funding_short")],
    },
    {
        "id": "listings_push",
        "emoji": "12",
        "title": {
            "ru": "Пуш листинг/делист",
            "en": "Listing/delist push",
        },
        "blurb": {
            "ru": "Diff Binance USDT spot · подписка в Уведомлениях",
            "en": "Binance USDT spot diff · opt-in in Notify prefs",
        },
        "body": {
            "ru": (
                "<b>Зачем</b>\n"
                "Узнать о новых/снятых USDT-парах на Binance без ручного чека.\n\n"
                "<b>Как в боте</b>\n"
                "· Уведомления → Пуш листингов Binance\n\n"
                "<b>Риск</b>\n"
                "Не листинг-сигнал. Волатильность и манипуляции — на вас."
            ),
            "en": (
                "<b>Why</b>\n"
                "Hear about new/removed Binance USDT pairs without manual checks.\n\n"
                "<b>In the bot</b>\n"
                "· Notify prefs → Binance listing push\n\n"
                "<b>Risk</b>\n"
                "Not a listing signal. Volatility/manipulation — your risk."
            ),
        },
        "tools": [("prefs", "btn_prefs")],
    },
]


def get_strategy(sid: str) -> dict[str, Any] | None:
    key = (sid or "").strip().lower()
    for s in STRATEGIES:
        if str(s.get("id")) == key:
            return s
    return None


def _L(d: dict[str, str] | Any, lang: str) -> str:
    if not isinstance(d, dict):
        return str(d or "")
    if str(lang).startswith("en"):
        return str(d.get("en") or d.get("ru") or "")
    return str(d.get("ru") or d.get("en") or "")


def format_strategies_board_html(*, lang: str = "ru") -> str:
    en = str(lang).startswith("en")
    if en:
        lines = [
            "<b>Playbooks · what you can do</b>",
            "Observation frameworks wired to this bot.",
            "<b>NOT signals · NOT advice · NO futures auto</b>",
            "",
        ]
        foot = (
            "<i>Tap a playbook for steps. Any market action = your risk only.</i>"
        )
    else:
        lines = [
            "<b>Стратегии · что можно сделать</b>",
            "Плейбуки наблюдения, завязанные на кнопки этого бота.",
            "<b>НЕ сигналы · НЕ совет · фьючерсы без авто</b>",
            "",
        ]
        foot = (
            "<i>Жми плейбук для шагов. Любое действие на рынке — только ваш риск.</i>"
        )
    for s in STRATEGIES:
        n = html.escape(str(s.get("emoji") or ""))
        title = html.escape(_L(s.get("title") or {}, lang))
        blurb = html.escape(_L(s.get("blurb") or {}, lang))
        lines.append(f"<b>{n}. {title}</b>\n{blurb}")
    lines.append("")
    lines.append(foot)
    return "\n".join(lines)


def format_strategy_detail_html(sid: str, *, lang: str = "ru") -> str:
    s = get_strategy(sid)
    en = str(lang).startswith("en")
    if not s:
        return (
            "<b>Playbook not found</b>"
            if en
            else "<b>Плейбук не найден</b>"
        )
    title = html.escape(_L(s.get("title") or {}, lang))
    body = _L(s.get("body") or {}, lang)
    head = f"<b>{html.escape(str(s.get('emoji') or ''))}. {title}</b>\n\n"
    foot = (
        "\n\n<i>Not financial advice · not a signal · futures watch only</i>"
        if en
        else "\n\n<i>Не финсовет · не сигнал · фьючерсы только watch</i>"
    )
    return head + body + foot


def strategies_list_inline(*, lang: str = "ru") -> dict[str, Any]:
    from market_ping.menu import home_row, trail_row

    rows: list[list[dict[str, str]]] = []
    # 2 per row
    buf: list[dict[str, str]] = []
    for s in STRATEGIES:
        label = f"{s.get('emoji')}. {_L(s.get('title') or {}, lang)}"
        if len(label) > 28:
            label = label[:27] + "…"
        buf.append(
            {
                "text": label,
                "callback_data": f"mp:strat:{s.get('id')}",
            }
        )
        if len(buf) == 2:
            rows.append(buf)
            buf = []
    if buf:
        rows.append(buf)
    rows.append(trail_row(lang))
    rows.append(home_row(lang))
    return {"inline_keyboard": rows}


def strategy_detail_inline(sid: str, *, lang: str = "ru") -> dict[str, Any]:
    from market_ping.i18n import t
    from market_ping.menu import CB_STRATEGIES, home_row, trail_row

    s = get_strategy(sid)
    rows: list[list[dict[str, str]]] = []
    # map action -> callback used by menu
    action_cb = {
        "venues_board": "mp:venues",
        "venues_prompt": "mp:venue_pair",
        "digest": "mp:digest",
        "mkt_chart": "mp:mkt_chart",
        "funding": "mp:funding",
        "listings": "mp:listings",
        "watch_add_prompt": "mp:watch_add",
        "memes": "mp:memes",
        "bubbles": "mp:bubbles",
        "watch_list": "mp:watch_list",
        "alert_add_prompt": "mp:alert_add",
        "chart_prompt": "mp:pair_chart",
        "watch10": "mp:watch10",
        "oi": "mp:oi",
        "whales": "mp:whales",
        "fx_board": "mp:fx",
        "fx_prompt": "mp:fx_convert",
        "fund_cal": "mp:fund_cal",
        "prefs": "mp:prefs",
    }
    if s:
        tool_row: list[dict[str, str]] = []
        for action, btn_key in s.get("tools") or []:
            cb = action_cb.get(str(action))
            if not cb:
                continue
            tool_row.append({"text": t(str(btn_key), lang), "callback_data": cb})
            if len(tool_row) == 2:
                rows.append(tool_row)
                tool_row = []
        if tool_row:
            rows.append(tool_row)
    rows.append(
        [
            {
                "text": t("btn_strategies", lang),
                "callback_data": CB_STRATEGIES,
            }
        ]
    )
    rows.append(trail_row(lang))
    rows.append(home_row(lang))
    return {"inline_keyboard": rows}
