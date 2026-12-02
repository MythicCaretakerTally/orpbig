"""15m / short-TF movers from Radar snapshot — fail-closed."""

from __future__ import annotations

import html
from typing import Any

from market_ping.digest import DIGEST_SECTORS, _fmt_bps, _fmt_price, _price_i


def _bps_15m(row: dict[str, Any]) -> int | None:
    m = row.get("metrics") if isinstance(row.get("metrics"), dict) else {}
    v = m.get("change_bps_15m")
    if v is None:
        v = row.get("change_bps_15m")
    try:
        return int(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def collect_15m_movers(snap: dict[str, Any], *, top_n: int = 5) -> dict[str, Any]:
    seen: dict[str, dict[str, Any]] = {}
    for sector in DIGEST_SECTORS:
        rows = (snap.get("sectors") or {}).get(sector) or []
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            sym = str(row.get("symbol") or "").upper()
            bps = _bps_15m(row)
            if not sym or bps is None:
                continue
            prev = seen.get(sym)
            if prev is None or abs(bps) > abs(int(prev["change_bps_15m"])):
                seen[sym] = {
                    "symbol": sym,
                    "change_bps_15m": int(bps),
                    "price_i": _price_i(row),
                    "sector": sector,
                }
    items = list(seen.values())
    gain = sorted(items, key=lambda r: int(r["change_bps_15m"]), reverse=True)[:top_n]
    lose = sorted(items, key=lambda r: int(r["change_bps_15m"]))[:top_n]
    return {"n": len(items), "gainers": gain, "losers": lose}


def format_15m_html(snap: dict[str, Any], *, lang: str = "ru") -> str:
    en = str(lang).startswith("en")
    if snap.get("ok") is False:
        return (
            f"<b>{'15m refused' if en else '15м отказ'}</b>\n"
            f"<code>{html.escape(str(snap.get('error')))}</code>"
        )
    data = collect_15m_movers(snap, top_n=5)
    title = "<b>DUP Market Ping · 15m movers</b>"
    if not data["gainers"] and not data["losers"]:
        return (
            f"{title}\n"
            + (
                "no 15m metrics on snapshot (Radar short-window sample)"
                if en
                else "нет метрик 15м на снимке (выборка short-window Radar)"
            )
            + "\n"
            + (
                "<i>Not advice · not a signal</i>"
                if en
                else "<i>Не совет · не сигнал</i>"
            )
        )

    def line(r: dict[str, Any]) -> str:
        return (
            f"<code>{html.escape(str(r.get('symbol')))}</code> "
            f"{html.escape(_fmt_bps(int(r['change_bps_15m'])))} · "
            f"{html.escape(_fmt_price(r.get('price_i')))}"
        )

    lines = [
        title,
        f"n={int(data.get('n') or 0)}",
        f"<b>{'Gainers' if en else 'Рост'}</b>",
        *[line(r) for r in data["gainers"]],
        f"<b>{'Losers' if en else 'Падение'}</b>",
        *[line(r) for r in data["losers"]],
        (
            "<i>Short TF · observation only · not a chase signal</i>"
            if en
            else "<i>Короткий TF · только наблюдение · не сигнал догона</i>"
        ),
    ]
    return "\n".join(lines)
