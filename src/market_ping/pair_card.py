"""Unified pair card — quote + venues + funding/OI + jumps. Not a signal."""

from __future__ import annotations

import html
from typing import Any

from market_ping.boards import find_symbol_rows, norm_symbol
from market_ping.digest import (
    _bps_1h,
    _fmt_bps,
    _fmt_price,
    _price_i,
    funding_display_bps,
)
from market_ping.venues import fetch_multi_venue


def _metric(row: dict[str, Any], key: str) -> Any:
    m = row.get("metrics") if isinstance(row.get("metrics"), dict) else {}
    if key in m:
        return m.get(key)
    return row.get(key)


def _bps_tf(row: dict[str, Any], key: str) -> int | None:
    m = row.get("metrics") if isinstance(row.get("metrics"), dict) else {}
    v = m.get(key)
    if v is None:
        v = row.get(key)
    try:
        return int(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def format_pair_card_html(snap: dict[str, Any], symbol: str, *, lang: str = "ru") -> str:
    en = str(lang).startswith("en")
    sym = norm_symbol(symbol)
    title = f"<b>Pair card · {html.escape(sym)}</b>"
    if snap.get("ok") is False:
        return f"{title}\n<code>{html.escape(str(snap.get('error')))}</code>"

    rows = find_symbol_rows(snap, sym)
    lines = [
        title,
        (
            "Radar + multi-venue · observation only"
            if en
            else "Radar + биржи · только наблюдение"
        ),
    ]
    if rows:
        row = rows[0]
        lines.append(
            f"mark {_fmt_price(_price_i(row))} · "
            f"sector <code>{html.escape(str(row.get('_sector') or row.get('sector') or '?'))}</code>"
        )
        for label, key in (("15m", "change_bps_15m"), ("1h", "change_bps_1h"), ("4h", "change_bps_4h")):
            bps = _bps_tf(row, key) if key != "change_bps_1h" else _bps_1h(row)
            if bps is not None:
                lines.append(f"{label} {html.escape(_fmt_bps(int(bps)))}")
        fr = _metric(row, "funding_rate_i")
        try:
            if fr is not None:
                lines.append(f"funding {_fmt_bps(funding_display_bps(int(fr)))} · watch")
        except (TypeError, ValueError):
            pass
        oi = _metric(row, "open_interest_i")
        try:
            if oi is not None:
                lines.append(f"OI {int(oi) / 1_000_000:.2f} (quote scale)")
        except (TypeError, ValueError):
            pass
    else:
        lines.append("Radar: no row" if en else "Radar: нет строки")

    venues = fetch_multi_venue(sym, include_agg=False)
    ok_v = [v for v in (venues.get("venues") or []) if v.get("ok") and v.get("kind") != "agg"]
    if ok_v:
        lasts = [float(v["last"]) for v in ok_v if v.get("last")]
        mid = sorted(lasts)[len(lasts) // 2] if lasts else None
        spread = None
        if len(lasts) >= 2:
            spread = int(
                round((max(lasts) - min(lasts)) / ((max(lasts) + min(lasts)) / 2) * 10_000)
            )
        lines.append(
            f"venues ok={len(ok_v)}/{venues.get('venue_count')} · "
            f"mid {_fmt_price_float(mid)}"
            + (f" · spread ~{spread} bps" if spread is not None else "")
        )
        for v in ok_v[:6]:
            lines.append(
                f"  <code>{html.escape(str(v.get('venue')))}</code> "
                f"{_fmt_price_float(v.get('last'))}"
            )

    lines.append(
        "<i>Not advice · not a signal · no futures auto</i>"
        if en
        else "<i>Не совет · не сигнал · фьючерсы без авто</i>"
    )
    return "\n".join(lines)


def _fmt_price_float(p: float | None) -> str:
    if p is None:
        return "—"
    try:
        x = float(p)
    except (TypeError, ValueError):
        return "—"
    if x >= 1000:
        return f"{x:,.2f}"
    if x >= 1:
        return f"{x:.4g}"
    return f"{x:.8g}"
