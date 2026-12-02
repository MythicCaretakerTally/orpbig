# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""Extra Radar boards for Market Ping — watch-only, fail-closed."""

from __future__ import annotations

import html
from typing import Any

from market_ping.digest import (
    PRICE_SCALE,
    _bps_1h,
    _fmt_bps,
    _fmt_price,
    _price_i,
    funding_display_bps,
)

QUOTE_SCALE = 1_000_000  # USDT micros


def norm_symbol(symbol: str) -> str:
    s = (symbol or "").upper().replace("-", "").replace("/", "").replace("_", "").strip()
    return s[:32]


def _fmt_usdt(quote_i: int | None) -> str:
    if quote_i is None:
        return "—"
    try:
        v = int(quote_i) / QUOTE_SCALE
    except (TypeError, ValueError):
        return "—"
    if v >= 1_000_000:
        return f"{v / 1_000_000:.2f}M"
    if v >= 1_000:
        return f"{v / 1_000:.1f}k"
    return f"{v:.2f}"


def _metric(row: dict[str, Any], key: str) -> Any:
    m = row.get("metrics") if isinstance(row.get("metrics"), dict) else {}
    if key in m:
        return m.get(key)
    return row.get(key)


def find_symbol_rows(snap: dict[str, Any], symbol: str) -> list[dict[str, Any]]:
    want = norm_symbol(symbol)
    if not want:
        return []
    out: list[dict[str, Any]] = []
    for sector, rows in (snap.get("sectors") or {}).items():
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            sym = norm_symbol(str(row.get("symbol") or ""))
            if not sym:
                continue
            if sym == want or sym.startswith(want) or want in sym:
                item = dict(row)
                item["_sector"] = sector
                out.append(item)
    # prefer exact
    exact = [r for r in out if norm_symbol(str(r.get("symbol"))) == want]
    return exact or out[:8]


def format_quote_html(snap: dict[str, Any], symbol: str, *, lang: str = "ru") -> str:
    from market_ping.i18n import t

    if snap.get("ok") is False:
        err = html.escape(str(snap.get("error") or "ok=false"))
        return f"<b>{t('quote_title', lang)}</b>\n<code>{err}</code>"
    rows = find_symbol_rows(snap, symbol)
    if not rows:
        return (
            f"<b>{t('quote_title', lang)}</b>\n"
            + t("quote_miss", lang, sym=html.escape(norm_symbol(symbol) or "?"))
        )
    lines = [f"<b>{t('quote_title', lang)} · {html.escape(norm_symbol(symbol))}</b>"]
    seen: set[str] = set()
    for row in rows[:6]:
        sym = str(row.get("symbol") or "")
        sec = str(row.get("_sector") or row.get("sector") or "")
        key = f"{sym}:{sec}"
        if key in seen:
            continue
        seen.add(key)
        bps = _bps_1h(row)
        fr = _metric(row, "funding_rate_i")
        oi = _metric(row, "open_interest_i")
        parts = [
            f"<code>{html.escape(sym)}</code>",
            f"{html.escape(str(sec))}",
            f"{html.escape(_fmt_price(_price_i(row)))}",
        ]
        if bps is not None:
            parts.append(f"1h {html.escape(_fmt_bps(int(bps)))}")
        try:
            if fr is not None:
                parts.append(f"fund {html.escape(_fmt_bps(funding_display_bps(int(fr))))}")
        except (TypeError, ValueError):
            pass
        try:
            if oi is not None:
                parts.append(f"OI {_fmt_usdt(int(oi))}")
        except (TypeError, ValueError):
            pass
        lines.append(" · ".join(parts))
    lines.append(t("disclaimer", lang))
    return "\n".join(lines)


def _sector_top(
    snap: dict[str, Any],
    sector: str,
    *,
    sort_key: str,
    top_n: int = 6,
    reverse: bool = True,
) -> list[dict[str, Any]]:
    rows = (snap.get("sectors") or {}).get(sector) or []
    if not isinstance(rows, list):
        return []
    scored: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        sym = str(row.get("symbol") or "")
        if not sym:
            continue
        raw = _metric(row, sort_key)
        if raw is None and sort_key == "change_bps_1h":
            raw = _bps_1h(row)
        if raw is None:
            continue
        try:
            val = int(raw)
        except (TypeError, ValueError):
            continue
        scored.append(
            {
                "symbol": sym,
                "value": val,
                "price_i": _price_i(row),
                "sector": sector,
            }
        )
    scored.sort(key=lambda r: abs(int(r["value"])) if not reverse else int(r["value"]), reverse=reverse)
    if sort_key.startswith("change"):
        # show both gain and lose if reverse True was for gainers — caller handles
        pass
    return scored[:top_n]


def format_listings_html(snap: dict[str, Any]) -> str:
    if snap.get("ok") is False:
        return f"<b>Listings отказ</b>\n<code>{html.escape(str(snap.get('error')))}</code>"
    rows = (snap.get("sectors") or {}).get("listings") or []
    if not isinstance(rows, list) or not rows:
        return "<b>Listings</b>\nпусто на снимке"
    lines = ["<b>Listings · топ снимка</b>"]
    for row in rows[:8]:
        if not isinstance(row, dict):
            continue
        sym = html.escape(str(row.get("symbol") or ""))
        bps = _bps_1h(row)
        age = _metric(row, "age_hours")
        age_s = f"age={html.escape(str(age))}h" if age is not None else ""
        bps_s = _fmt_bps(int(bps)) if bps is not None else "—"
        lines.append(
            f"<code>{sym}</code> {html.escape(bps_s)} · {_fmt_price(_price_i(row))} {age_s}".strip()
        )
    lines.append("<i>Не листинг-сигнал · не совет</i>")
    return "\n".join(lines)


def format_memes_html(snap: dict[str, Any]) -> str:
    if snap.get("ok") is False:
        return f"<b>Memes отказ</b>\n<code>{html.escape(str(snap.get('error')))}</code>"
    rows = (snap.get("sectors") or {}).get("memes") or []
    if not isinstance(rows, list) or not rows:
        return "<b>Memes</b>\nпусто на снимке"
    items: list[tuple[int, dict[str, Any]]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        bps = _bps_1h(row)
        if bps is None:
            continue
        items.append((int(bps), row))
    if not items:
        return "<b>Memes</b>\nнет 1h метрик"
    gain = sorted(items, key=lambda x: x[0], reverse=True)[:5]
    lose = sorted(items, key=lambda x: x[0])[:5]
    lines = ["<b>Memes · 1ч</b>", "<b>Рост</b>"]
    for bps, row in gain:
        lines.append(
            f"<code>{html.escape(str(row.get('symbol')))}</code> "
            f"{html.escape(_fmt_bps(bps))} · {_fmt_price(_price_i(row))}"
        )
    lines.append("<b>Падение</b>")
    for bps, row in lose:
        lines.append(
            f"<code>{html.escape(str(row.get('symbol')))}</code> "
            f"{html.escape(_fmt_bps(bps))} · {_fmt_price(_price_i(row))}"
        )
    lines.append("<i>Тонкий рынок · не совет</i>")
    return "\n".join(lines)


def format_oi_html(snap: dict[str, Any]) -> str:
    if snap.get("ok") is False:
        return f"<b>OI отказ</b>\n<code>{html.escape(str(snap.get('error')))}</code>"
    rows = (snap.get("sectors") or {}).get("futures") or []
    if not isinstance(rows, list):
        rows = []
    scored: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        sym = str(row.get("symbol") or "").upper()
        oi = _metric(row, "open_interest_i")
        if not sym or oi is None or sym in seen:
            continue
        try:
            oi_i = int(oi)
        except (TypeError, ValueError):
            continue
        seen.add(sym)
        scored.append({"symbol": sym, "oi": oi_i, "price_i": _price_i(row)})
    scored.sort(key=lambda r: int(r["oi"]), reverse=True)
    if not scored:
        return "<b>Open interest</b>\nнет OI в снимке"
    lines = ["<b>Open interest · топ (watch)</b>"]
    for r in scored[:8]:
        lines.append(
            f"<code>{html.escape(r['symbol'])}</code> "
            f"OI {_fmt_usdt(int(r['oi']))} · {_fmt_price(r.get('price_i'))}"
        )
    lines.append("<i>Не плечо · не авто-фьючерсы · не совет</i>")
    return "\n".join(lines)


def format_whales_html(snap: dict[str, Any]) -> str:
    if snap.get("ok") is False:
        return f"<b>Whales отказ</b>\n<code>{html.escape(str(snap.get('error')))}</code>"
    rows = (snap.get("sectors") or {}).get("whales") or []
    if not isinstance(rows, list) or not rows:
        return "<b>Whales</b>\nпусто на снимке"
    lines = ["<b>Whales · срез Radar (watch)</b>"]
    for row in rows[:8]:
        if not isinstance(row, dict):
            continue
        sym = html.escape(str(row.get("symbol") or ""))
        side = html.escape(str(_metric(row, "side") or row.get("setup") or "—"))
        notion = _metric(row, "notional_i")
        try:
            notion_s = _fmt_usdt(int(notion)) if notion is not None else "—"
        except (TypeError, ValueError):
            notion_s = "—"
        bps = _bps_1h(row)
        bps_s = _fmt_bps(int(bps)) if bps is not None else "—"
        lines.append(
            f"<code>{sym}</code> {side} · notional {notion_s} · 1h {html.escape(bps_s)}"
        )
    lines.append("<i>Наблюдение · не копировать сделки</i>")
    return "\n".join(lines)


def format_bubbles_html(data: dict[str, Any]) -> str:
    if data.get("ok") is False or data.get("error"):
        err = html.escape(str(data.get("error") or data.get("detail") or "ok=false"))
        return f"<b>Bubbles отказ</b>\n<code>{err}</code>"
    coins = [
        c
        for c in (data.get("coins") or [])
        if isinstance(c, dict) and c.get("change_6m_bps") is not None
    ]
    title = f"Bubbles · {html.escape(str(data.get('period_label') or '~6m'))}"
    if not coins:
        return f"<b>{title}</b>\nпусто"
    gain = sorted(coins, key=lambda c: int(c["change_6m_bps"]), reverse=True)[:5]
    lose = sorted(coins, key=lambda c: int(c["change_6m_bps"]))[:5]

    def line(c: dict[str, Any]) -> str:
        bps = int(c["change_6m_bps"])
        return (
            f"<code>{html.escape(str(c.get('symbol')))}</code> "
            f"{html.escape(_fmt_bps(bps))}"
        )

    lines = [f"<b>{title}</b>", "<b>Рост</b>", *[line(c) for c in gain], "<b>Падение</b>", *[line(c) for c in lose]]
    src = data.get("source")
    if src:
        lines.append(f"source=<code>{html.escape(str(src))}</code>")
    lines.append("<i>Не совет</i>")
    return "\n".join(lines)


def format_worldtime_html(data: dict[str, Any], *, lang: str = "ru") -> str:
    title = "World clocks" if str(lang).startswith("en") else "Мировые часы"
    if data.get("ok") is False:
        return f"<b>{title}</b>\n<code>{html.escape(str(data.get('error')))}</code>"
    lines = [
        f"<b>{title}</b>",
        f"UTC <code>{html.escape(str(data.get('utc_iso') or ''))}</code>",
    ]
    for city in (data.get("cities") or [])[:12]:
        if not isinstance(city, dict):
            continue
        name = str(city.get("label") or city.get("name") or city.get("id") or "?")
        hhmm = str(city.get("hhmmss") or city.get("local") or city.get("time") or "")
        ymd = str(city.get("ymd") or "")
        if not hhmm:
            continue
        clock = f"{ymd} {hhmm}".strip() if ymd else hhmm
        off = city.get("utc_offset_min")
        try:
            omin = int(off)
            sign = "+" if omin >= 0 else "-"
            oh, om = divmod(abs(omin), 60)
            off_s = f"UTC{sign}{oh:02d}:{om:02d}"
        except (TypeError, ValueError):
            off_s = ""
        tail = f" · {off_s}" if off_s else ""
        lines.append(
            f"{html.escape(name)} <code>{html.escape(clock)}</code>{html.escape(tail)}"
        )
    if data.get("note"):
        lines.append(f"<i>{html.escape(str(data.get('note')))}</i>")
    return "\n".join(lines)


WATCH_SECTORS = ("spot_alts", "memes", "listings")


def collect_watch10(snap: dict[str, Any], *, top_n: int = 10) -> list[dict[str, Any]]:
    """Top Radar-ranked spot/meme/listing rows for observation — not a forecast."""
    if snap.get("ok") is False:
        return []
    scored: list[dict[str, Any]] = []
    seen: set[str] = set()
    for sector in WATCH_SECTORS:
        rows = (snap.get("sectors") or {}).get(sector) or []
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            sym = str(row.get("symbol") or "").upper()
            if not sym or sym in seen:
                continue
            try:
                score = int(row.get("score_centi") or 0)
            except (TypeError, ValueError):
                score = 0
            bps = _bps_1h(row)
            setup = str(row.get("setup") or "")
            flags = row.get("risk_flags") if isinstance(row.get("risk_flags"), list) else []
            # Prefer buy-watch / positive 1h for "upside watch" column, still not a call
            bias = 0
            if "buy" in setup.lower() or "listing" in setup.lower():
                bias += 500
            if bps is not None and bps > 0:
                bias += min(int(bps) // 10, 400)
            if bps is not None and bps < 0:
                bias -= min(abs(int(bps)) // 10, 200)
            scored.append(
                {
                    "symbol": sym,
                    "sector": sector,
                    "score_centi": score,
                    "rank": score + bias,
                    "change_bps_1h": bps,
                    "setup": setup,
                    "price_i": _price_i(row),
                    "risk_flags": [str(f) for f in flags[:4]],
                }
            )
            seen.add(sym)
    scored.sort(key=lambda r: int(r["rank"]), reverse=True)
    return scored[: max(1, int(top_n))]


def format_watch10_html(snap: dict[str, Any], *, lang: str = "ru") -> str:
    """Observation column — heavy disclaimer, never a buy signal."""
    if snap.get("ok") is False:
        err = html.escape(str(snap.get("error") or "ok=false"))
        title = "Watch 10 refused" if str(lang).startswith("en") else "Наблюдение 10 · отказ"
        return f"<b>{title}</b>\n<code>{err}</code>"

    rows = collect_watch10(snap, top_n=10)
    if str(lang).startswith("en"):
        head = (
            "<b>Watch 10 · observation only</b>\n"
            "Radar-ranked spot/meme/listing names (score + setup).\n"
            "<b>NOT a forecast. NOT a signal. NOT financial advice.</b>\n"
            "Any trade/decision is <b>your risk alone</b> — "
            "DUP Market Ping / author take <b>no responsibility</b> for losses.\n"
        )
        empty = "no rows on snapshot"
        col = "pair · setup · 1h · score"
        foot = (
            "<i>If you act — you accept 100% of the risk. "
            "We only show scanner output.</i>"
        )
    else:
        head = (
            "<b>Наблюдение 10</b>\n"
            "Пары из Radar (spot/memes/listings) по score + setup.\n"
            "Здесь может казаться «возможен интерес вверх» — но это "
            "<b>НЕ прогноз роста</b>, <b>НЕ сигнал</b> и <b>НЕ совет</b>.\n"
            "Любое действие на рынке — <b>только ваш риск</b>. "
            "Автор и бот <b>ни за что не отвечают</b>.\n"
        )
        empty = "пусто на снимке"
        col = "пара · setup · 1ч · score"
        foot = (
            "<i>Решили что-то сделать — все риски на вас. "
            "Мы только показываем срез сканера.</i>"
        )
    if not rows:
        return head + empty + "\n" + foot

    lines = [head, f"<i>{html.escape(col)}</i>"]
    for i, r in enumerate(rows, 1):
        sym = html.escape(str(r["symbol"]))
        setup = html.escape(str(r.get("setup") or "—"))
        bps = r.get("change_bps_1h")
        bps_s = html.escape(_fmt_bps(int(bps))) if bps is not None else "—"
        score = int(r.get("score_centi") or 0)
        lines.append(
            f"{i}. <code>{sym}</code> · {setup} · {bps_s} · {score}"
        )
    lines.append(foot)
    return "\n".join(lines)


def mark_price_i(snap: dict[str, Any], symbol: str) -> int | None:
    rows = find_symbol_rows(snap, symbol)
    for row in rows:
        p = _price_i(row)
        if p is not None and p > 0:
            return int(p)
    return None
