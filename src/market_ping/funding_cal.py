# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Funding settlement calendar — Binance nextFundingTime. Watch only."""

from __future__ import annotations

import html
from datetime import datetime, timezone
from typing import Any

import httpx

_UA = "dup-market-ping/0.8.1-fundcal"
_MAJORS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT")


def fetch_premium_index(symbols: tuple[str, ...] = _MAJORS) -> dict[str, Any]:
    try:
        with httpx.Client(
            timeout=15.0,
            headers={"User-Agent": _UA, "Accept": "application/json"},
            follow_redirects=True,
        ) as c:
            # one call returns all; filter locally
            r = c.get("https://fapi.binance.com/fapi/v1/premiumIndex")
            if r.status_code >= 400:
                return {"ok": False, "error": f"http_{r.status_code}"}
            raw = r.json()
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)[:120]}
    if not isinstance(raw, list):
        return {"ok": False, "error": "bad"}
    want = {s.upper() for s in symbols}
    rows: list[dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        sym = str(item.get("symbol") or "").upper()
        if sym not in want:
            continue
        try:
            rate = float(item.get("lastFundingRate") or 0)
            nxt = int(item.get("nextFundingTime") or 0)
            mark = float(item.get("markPrice") or 0)
        except (TypeError, ValueError):
            continue
        rows.append(
            {
                "symbol": sym,
                "funding_rate": rate,
                "funding_pct": rate * 100.0,
                "next_ms": nxt,
                "mark": mark,
            }
        )
    rows.sort(key=lambda r: str(r["symbol"]))
    return {"ok": bool(rows), "rows": rows, "error": None if rows else "empty"}


def _eta(ms: int) -> str:
    if ms <= 0:
        return "—"
    now = datetime.now(timezone.utc)
    tgt = datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc)
    delta = int((tgt - now).total_seconds())
    if delta < 0:
        return "due"
    h, rem = divmod(delta, 3600)
    m, _ = divmod(rem, 60)
    clock = tgt.strftime("%H:%M")
    return f"{clock} UTC · in {h}h{m:02d}m"


def format_funding_calendar_html(*, lang: str = "ru") -> str:
    en = str(lang).startswith("en")
    data = fetch_premium_index()
    title = (
        "<b>Funding calendar · watch</b>"
        if en
        else "<b>Календарь funding · watch</b>"
    )
    if not data.get("ok"):
        return f"{title}\n<code>{html.escape(str(data.get('error')))}</code>"
    lines = [
        title,
        (
            "Binance USDT-M next settlement · not advice · no auto"
            if en
            else "Binance USDT-M следующая отсечка · не совет · без авто"
        ),
        "",
    ]
    for row in data.get("rows") or []:
        lines.append(
            f"<code>{html.escape(str(row['symbol']))}</code> "
            f"{float(row['funding_pct']):+.4f}% · "
            f"{html.escape(_eta(int(row['next_ms'])))}"
        )
    lines.append(
        "<i>Observation only · futures watch, no bot leverage</i>"
        if en
        else "<i>Только наблюдение · фьючерсы watch, без плеча бота</i>"
    )
    return "\n".join(lines)
