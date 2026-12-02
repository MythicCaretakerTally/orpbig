"""Public market context — Fear&Greed, BTC.D, L/S, OI stress. Fail-closed."""

from __future__ import annotations

import html
from typing import Any

import httpx

_UA = "dup-market-ping/0.8.2-extras"
_TIMEOUT = 12.0


def _client() -> httpx.Client:
    return httpx.Client(
        timeout=_TIMEOUT,
        headers={"User-Agent": _UA, "Accept": "application/json"},
        follow_redirects=True,
    )


def fetch_fear_greed() -> dict[str, Any]:
    from market_ping.cg_cache import TTL_GLOBAL, cached_call

    def _pull() -> dict[str, Any]:
        with _client() as c:
            r = c.get("https://api.alternative.me/fng/", params={"limit": 1})
            if r.status_code >= 400:
                return {"ok": False, "error": f"http_{r.status_code}"}
            d = r.json()
        row = (d.get("data") or [None])[0] if isinstance(d, dict) else None
        if not isinstance(row, dict):
            return {"ok": False, "error": "empty"}
        return {
            "ok": True,
            "value": int(row.get("value") or 0),
            "label": str(row.get("value_classification") or ""),
            "source": "alternative.me",
        }

    return cached_call("fng:latest", TTL_GLOBAL, _pull)


def fetch_btc_dominance() -> dict[str, Any]:
    """BTC.D via CoinGecko /global — TTL 10m, 429 → stale cache."""
    from market_ping.cg_cache import TTL_GLOBAL, cg_get_json

    wrapped = cg_get_json(
        "https://api.coingecko.com/api/v3/global",
        cache_key="cg:global",
        ttl=TTL_GLOBAL,
    )
    if not wrapped.get("ok"):
        return {
            "ok": False,
            "error": str(wrapped.get("error") or "fail"),
            "_cache": wrapped.get("_cache"),
        }
    d = wrapped.get("data")
    data = d.get("data") if isinstance(d, dict) else None
    md = (data or {}).get("market_cap_percentage") if isinstance(data, dict) else None
    if not isinstance(md, dict) or md.get("btc") is None:
        return {"ok": False, "error": "empty", "_cache": wrapped.get("_cache")}
    return {
        "ok": True,
        "btc_d": float(md["btc"]),
        "eth_d": float(md.get("eth") or 0),
        "source": "coingecko",
        "_cache": wrapped.get("_cache"),
        "_stale": bool(wrapped.get("_stale")),
    }


def fetch_long_short(symbol: str = "BTCUSDT") -> dict[str, Any]:
    """Binance futures global long/short account ratio — watch only."""
    sym = (symbol or "BTCUSDT").upper().replace("-", "")
    try:
        with _client() as c:
            r = c.get(
                "https://fapi.binance.com/futures/data/globalLongShortAccountRatio",
                params={"symbol": sym, "period": "1h", "limit": 1},
            )
            if r.status_code >= 400:
                return {"ok": False, "error": f"http_{r.status_code}", "symbol": sym}
            raw = r.json()
        row = raw[0] if isinstance(raw, list) and raw else None
        if not isinstance(row, dict):
            return {"ok": False, "error": "empty", "symbol": sym}
        long_r = float(row.get("longAccount") or 0)
        short_r = float(row.get("shortAccount") or 0)
        ratio = float(row.get("longShortRatio") or 0)
        return {
            "ok": True,
            "symbol": sym,
            "long_pct": long_r * 100.0,
            "short_pct": short_r * 100.0,
            "ratio": ratio,
            "source": "binance_futures",
        }
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)[:120], "symbol": sym}


def fetch_oi_change(symbol: str = "BTCUSDT") -> dict[str, Any]:
    """Binance OI hist 1h — stress proxy (not liquidation dollars)."""
    sym = (symbol or "BTCUSDT").upper().replace("-", "")
    try:
        with _client() as c:
            r = c.get(
                "https://fapi.binance.com/futures/data/openInterestHist",
                params={"symbol": sym, "period": "1h", "limit": 3},
            )
            if r.status_code >= 400:
                return {"ok": False, "error": f"http_{r.status_code}", "symbol": sym}
            raw = r.json()
        if not isinstance(raw, list) or len(raw) < 2:
            return {"ok": False, "error": "need_2", "symbol": sym}
        a = float(raw[-2].get("sumOpenInterestValue") or raw[-2].get("sumOpenInterest") or 0)
        b = float(raw[-1].get("sumOpenInterestValue") or raw[-1].get("sumOpenInterest") or 0)
        if a <= 0:
            return {"ok": False, "error": "bad_oi", "symbol": sym}
        chg = ((b / a) - 1.0) * 100.0
        return {
            "ok": True,
            "symbol": sym,
            "oi_now": b,
            "oi_chg_pct_1h": chg,
            "source": "binance_futures",
            "note": "OI change · not liquidation USD",
        }
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)[:120], "symbol": sym}


def fetch_market_mood() -> dict[str, Any]:
    fg = fetch_fear_greed()
    dom = fetch_btc_dominance()
    return {"ok": fg.get("ok") or dom.get("ok"), "fear_greed": fg, "dominance": dom}


def format_mood_line(*, lang: str = "ru") -> str:
    mood = fetch_market_mood()
    bits: list[str] = []
    fg = mood.get("fear_greed") or {}
    if fg.get("ok"):
        bits.append(f"F&G {int(fg['value'])} ({html.escape(str(fg.get('label') or ''))})")
    dom = mood.get("dominance") or {}
    if dom.get("ok"):
        bits.append(f"BTC.D {float(dom['btc_d']):.1f}%")
    if not bits:
        return ""
    prefix = "Mood" if str(lang).startswith("en") else "Настроение"
    return f"{prefix}: " + " · ".join(bits)


def format_stress_html(*, lang: str = "ru") -> str:
    """L/S + OI 1h for majors — watch only, not liquidation cascade feed."""
    en = str(lang).startswith("en")
    lines = [
        "<b>Market stress · watch</b>" if en else "<b>Стресс рынка · watch</b>",
        (
            "Long/Short accounts + OI 1h (Binance futures public)."
            if en
            else "Long/Short счетов + OI 1ч (публичный Binance futures)."
        ),
        (
            "<b>Not liquidation USD · not a signal · no futures auto</b>"
            if en
            else "<b>Не USD ликвидаций · не сигнал · фьючерсы без авто</b>"
        ),
        "",
    ]
    for sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
        ls = fetch_long_short(sym)
        oi = fetch_oi_change(sym)
        parts = [f"<code>{sym}</code>"]
        if ls.get("ok"):
            parts.append(
                f"L/S {float(ls['ratio']):.2f} "
                f"(L {float(ls['long_pct']):.0f}% / S {float(ls['short_pct']):.0f}%)"
            )
        else:
            parts.append("L/S —")
        if oi.get("ok"):
            parts.append(f"OI1h {float(oi['oi_chg_pct_1h']):+.2f}%")
        else:
            parts.append("OI1h —")
        lines.append(" · ".join(parts))
    lines.append(
        "<i>True cascade/liq feed not wired — OI/LS crowding only.</i>"
        if en
        else "<i>Каскад ликвидаций не подключён — только crowding OI/L/S.</i>"
    )
    return "\n".join(lines)


def fetch_ath(symbol: str) -> dict[str, Any]:
    """ATH/ATL — CoinGecko cached 30m; live price prefer Binance if possible."""
    from market_ping.cg_cache import TTL_COIN, cg_get_json
    from market_ping.venues import _CG_IDS, _base_asset, fetch_binance

    base = _base_asset(symbol)
    cg_id = _CG_IDS.get(base)
    if not cg_id:
        return {"ok": False, "error": "unknown_id", "symbol": base}

    # live mark from Binance first (no CG)
    live_px = None
    try:
        bn = fetch_binance(f"{base}USDT" if not str(symbol).upper().endswith("USDT") else symbol)
        if bn.get("ok") and bn.get("last"):
            live_px = float(bn["last"])
    except Exception:  # noqa: BLE001
        pass

    wrapped = cg_get_json(
        f"https://api.coingecko.com/api/v3/coins/{cg_id}",
        params={
            "localization": "false",
            "tickers": "false",
            "market_data": "true",
            "community_data": "false",
            "developer_data": "false",
        },
        cache_key=f"cg:coin:{cg_id}",
        ttl=TTL_COIN,
    )
    if not wrapped.get("ok"):
        return {
            "ok": False,
            "error": str(wrapped.get("error") or "fail"),
            "symbol": base,
            "price": live_px,
            "_cache": wrapped.get("_cache"),
        }
    d = wrapped.get("data")
    md = d.get("market_data") if isinstance(d, dict) else None
    if not isinstance(md, dict):
        return {"ok": False, "error": "empty", "symbol": base, "price": live_px}
    ath = (md.get("ath") or {}).get("usd")
    atl = (md.get("atl") or {}).get("usd")
    price_cg = (md.get("current_price") or {}).get("usd")
    ath_chg = (md.get("ath_change_percentage") or {}).get("usd")
    price = live_px if live_px is not None else (
        float(price_cg) if price_cg is not None else None
    )
    return {
        "ok": True,
        "symbol": base,
        "price": price,
        "ath": float(ath) if ath is not None else None,
        "atl": float(atl) if atl is not None else None,
        "ath_chg_pct": float(ath_chg) if ath_chg is not None else None,
        "source": "binance+coingecko" if live_px is not None else "coingecko",
        "_cache": wrapped.get("_cache"),
        "_stale": bool(wrapped.get("_stale")),
    }


def format_ath_html(data: dict[str, Any], *, lang: str = "ru") -> str:
    en = str(lang).startswith("en")
    sym = html.escape(str(data.get("symbol") or "?"))
    if not data.get("ok"):
        return (
            f"<b>ATH/ATL · {sym}</b>\n<code>{html.escape(str(data.get('error')))}</code>"
        )
    title = f"<b>ATH/ATL · {sym}</b>"
    stale = " · stale cache" if data.get("_stale") else ""
    src = html.escape(str(data.get("source") or "coingecko"))
    lines = [
        title,
        f"now {_fmt(data.get('price'))}",
        f"ATH {_fmt(data.get('ath'))}"
        + (
            f" ({float(data['ath_chg_pct']):+.1f}%)"
            if data.get("ath_chg_pct") is not None
            else ""
        ),
        f"ATL {_fmt(data.get('atl'))}",
        (
            f"<i>{src}{stale} · not advice</i>"
            if en
            else f"<i>{src}{stale} · не совет</i>"
        ),
    ]
    return "\n".join(lines)


def _fmt(v: Any) -> str:
    if v is None:
        return "—"
    try:
        x = float(v)
    except (TypeError, ValueError):
        return "—"
    if x >= 1000:
        return f"{x:,.2f}"
    if x >= 1:
        return f"{x:.4g}"
    return f"{x:.8g}"


def calc_position(line: str) -> dict[str, Any]:
    """Parse: 0.5 BTC 64000  or  1000 USDT 64000 BTC → notional / size."""
    parts = (line or "").strip().split()
    if len(parts) < 2:
        raise ValueError("формат: 0.5 BTC 64000  |  1000 USDT 64000")
    try:
        a = float(parts[0].replace(",", ""))
        b = float(parts[2].replace(",", "")) if len(parts) >= 3 else float(parts[1].replace(",", ""))
    except ValueError as exc:
        raise ValueError("числа?") from exc
    unit = parts[1].upper() if len(parts) >= 3 else "UNITS"
    if unit in {"USDT", "USD", "USDC"}:
        # budget / price = size
        if b <= 0:
            raise ValueError("price <= 0")
        size = a / b
        return {
            "ok": True,
            "mode": "budget",
            "budget": a,
            "price": b,
            "size": size,
            "notional": a,
        }
    # size * price = notional
    return {
        "ok": True,
        "mode": "size",
        "size": a,
        "unit": unit,
        "price": b if len(parts) >= 3 else float(parts[1]),
        "notional": a * (b if len(parts) >= 3 else float(parts[1])),
    }


def format_calc_html(data: dict[str, Any], *, lang: str = "ru") -> str:
    en = str(lang).startswith("en")
    if data.get("mode") == "budget":
        body = (
            f"budget {_fmt(data.get('budget'))} @ {_fmt(data.get('price'))}\n"
            f"size ≈ {_fmt(data.get('size'))}"
        )
    else:
        body = (
            f"size {_fmt(data.get('size'))} {html.escape(str(data.get('unit') or ''))} "
            f"@ {_fmt(data.get('price'))}\n"
            f"notional ≈ {_fmt(data.get('notional'))}"
        )
    foot = "<i>Calculator only · not advice</i>" if en else "<i>Калькулятор · не совет</i>"
    title = "<b>Calc</b>" if en else "<b>Калькулятор</b>"
    return f"{title}\n{body}\n{foot}"
