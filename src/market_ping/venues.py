"""Multi-venue spot quotes — Binance / Bybit / KuCoin / MEXC / Gate / OKX.

Public market data only. Not advice. Fail-closed per venue.
"""

from __future__ import annotations

import html
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable

import httpx

from market_ping.boards import norm_symbol
from market_ping.charts import to_kucoin_symbol

_UA = "dup-market-ping/0.8.2-venues"
_TIMEOUT = 10.0

# Majors for market board
BOARD_SYMBOLS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT")


def _client() -> httpx.Client:
    return httpx.Client(
        timeout=_TIMEOUT,
        headers={"User-Agent": _UA, "Accept": "application/json"},
        follow_redirects=True,
    )


def _sym_forms(symbol: str) -> dict[str, str]:
    s = norm_symbol(symbol)
    kc = to_kucoin_symbol(s) or s
    base_quote = kc.replace("-", "_") if "-" in kc else s
    # Gate uses BTC_USDT
    gate = base_quote if "_" in base_quote else None
    if gate is None:
        for q in ("USDT", "USDC", "BTC", "ETH"):
            if s.endswith(q) and len(s) > len(q):
                gate = f"{s[: -len(q)]}_{q}"
                break
    okx = kc  # BTC-USDT
    return {
        "raw": s,
        "compact": s,  # BTCUSDT
        "kucoin": kc,  # BTC-USDT
        "gate": gate or s,
        "okx": okx,
    }


def _pct(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _f(v: Any) -> float | None:
    try:
        x = float(v)
        if x <= 0:
            return None
        return x
    except (TypeError, ValueError):
        return None


def fetch_binance(symbol: str) -> dict[str, Any]:
    forms = _sym_forms(symbol)
    with _client() as c:
        r = c.get(
            "https://api.binance.com/api/v3/ticker/24hr",
            params={"symbol": forms["compact"]},
        )
        if r.status_code >= 400:
            return {"venue": "binance", "ok": False, "error": f"http_{r.status_code}"}
        d = r.json()
    last = _f(d.get("lastPrice"))
    chg = _pct(d.get("priceChangePercent"))
    if last is None:
        return {"venue": "binance", "ok": False, "error": "no_price"}
    return {
        "venue": "binance",
        "ok": True,
        "symbol": forms["compact"],
        "last": last,
        "change_pct_24h": chg,
        "quote_vol": _f(d.get("quoteVolume")),
    }


def fetch_bybit(symbol: str) -> dict[str, Any]:
    forms = _sym_forms(symbol)
    with _client() as c:
        r = c.get(
            "https://api.bybit.com/v5/market/tickers",
            params={"category": "spot", "symbol": forms["compact"]},
        )
        if r.status_code >= 400:
            return {"venue": "bybit", "ok": False, "error": f"http_{r.status_code}"}
        d = r.json()
    lst = ((d.get("result") or {}).get("list") or [])
    if not lst or not isinstance(lst[0], dict):
        return {"venue": "bybit", "ok": False, "error": "empty"}
    row = lst[0]
    last = _f(row.get("lastPrice"))
    chg = _pct(row.get("price24hPcnt"))
    if chg is not None and abs(chg) < 1:  # fraction → %
        chg = chg * 100.0
    if last is None:
        return {"venue": "bybit", "ok": False, "error": "no_price"}
    return {
        "venue": "bybit",
        "ok": True,
        "symbol": forms["compact"],
        "last": last,
        "change_pct_24h": chg,
        "quote_vol": _f(row.get("turnover24h")),
    }


def fetch_kucoin(symbol: str) -> dict[str, Any]:
    forms = _sym_forms(symbol)
    with _client() as c:
        r = c.get(
            "https://api.kucoin.com/api/v1/market/stats",
            params={"symbol": forms["kucoin"]},
        )
        if r.status_code >= 400:
            return {"venue": "kucoin", "ok": False, "error": f"http_{r.status_code}"}
        d = r.json()
    data = d.get("data") if isinstance(d, dict) else None
    if not isinstance(data, dict):
        return {"venue": "kucoin", "ok": False, "error": "bad"}
    last = _f(data.get("last"))
    chg = _pct(data.get("changeRate"))
    if chg is not None and abs(chg) <= 1:
        chg = chg * 100.0
    if last is None:
        return {"venue": "kucoin", "ok": False, "error": "no_price"}
    return {
        "venue": "kucoin",
        "ok": True,
        "symbol": forms["kucoin"],
        "last": last,
        "change_pct_24h": chg,
        "quote_vol": _f(data.get("volValue")),
    }


def fetch_mexc(symbol: str) -> dict[str, Any]:
    forms = _sym_forms(symbol)
    with _client() as c:
        r = c.get(
            "https://api.mexc.com/api/v3/ticker/24hr",
            params={"symbol": forms["compact"]},
        )
        if r.status_code >= 400:
            return {"venue": "mexc", "ok": False, "error": f"http_{r.status_code}"}
        d = r.json()
    last = _f(d.get("lastPrice"))
    chg = _pct(d.get("priceChangePercent"))
    if chg is not None and abs(chg) <= 1:
        chg = chg * 100.0
    if last is None:
        return {"venue": "mexc", "ok": False, "error": "no_price"}
    return {
        "venue": "mexc",
        "ok": True,
        "symbol": forms["compact"],
        "last": last,
        "change_pct_24h": chg,
        "quote_vol": _f(d.get("quoteVolume")),
    }


def fetch_gate(symbol: str) -> dict[str, Any]:
    forms = _sym_forms(symbol)
    pair = forms["gate"]
    with _client() as c:
        r = c.get(
            "https://api.gateio.ws/api/v4/spot/tickers",
            params={"currency_pair": pair},
        )
        if r.status_code >= 400:
            return {"venue": "gate", "ok": False, "error": f"http_{r.status_code}"}
        d = r.json()
    row = d[0] if isinstance(d, list) and d and isinstance(d[0], dict) else None
    if not row:
        return {"venue": "gate", "ok": False, "error": "empty"}
    last = _f(row.get("last"))
    chg = _pct(row.get("change_percentage"))
    if last is None:
        return {"venue": "gate", "ok": False, "error": "no_price"}
    return {
        "venue": "gate",
        "ok": True,
        "symbol": pair,
        "last": last,
        "change_pct_24h": chg,
        "quote_vol": _f(row.get("quote_volume")),
    }


def fetch_okx(symbol: str) -> dict[str, Any]:
    forms = _sym_forms(symbol)
    with _client() as c:
        r = c.get(
            "https://www.okx.com/api/v5/market/ticker",
            params={"instId": forms["okx"]},
        )
        if r.status_code >= 400:
            return {"venue": "okx", "ok": False, "error": f"http_{r.status_code}"}
        d = r.json()
    lst = d.get("data") if isinstance(d, dict) else None
    row = lst[0] if isinstance(lst, list) and lst and isinstance(lst[0], dict) else None
    if not row:
        return {"venue": "okx", "ok": False, "error": "empty"}
    last = _f(row.get("last"))
    # OKX open24h → approx change
    open24 = _f(row.get("open24h"))
    chg = None
    if last is not None and open24:
        chg = ((last / open24) - 1.0) * 100.0
    if last is None:
        return {"venue": "okx", "ok": False, "error": "no_price"}
    return {
        "venue": "okx",
        "ok": True,
        "symbol": forms["okx"],
        "last": last,
        "change_pct_24h": chg,
        "quote_vol": _f(row.get("volCcy24h")),
    }


def fetch_bitget(symbol: str) -> dict[str, Any]:
    forms = _sym_forms(symbol)
    with _client() as c:
        r = c.get(
            "https://api.bitget.com/api/v2/spot/market/tickers",
            params={"symbol": forms["compact"]},
        )
        if r.status_code >= 400:
            return {"venue": "bitget", "ok": False, "error": f"http_{r.status_code}"}
        d = r.json()
    lst = d.get("data") if isinstance(d, dict) else None
    row = lst[0] if isinstance(lst, list) and lst and isinstance(lst[0], dict) else None
    if not row:
        return {"venue": "bitget", "ok": False, "error": "empty"}
    last = _f(row.get("lastPr") or row.get("close"))
    chg = _pct(row.get("change24h") or row.get("changeUtc24h"))
    if chg is not None and abs(chg) <= 1:
        chg = chg * 100.0
    if last is None:
        return {"venue": "bitget", "ok": False, "error": "no_price"}
    return {
        "venue": "bitget",
        "ok": True,
        "symbol": forms["compact"],
        "last": last,
        "change_pct_24h": chg,
        "quote_vol": _f(row.get("quoteVolume") or row.get("usdtVolume")),
    }


def fetch_htx(symbol: str) -> dict[str, Any]:
    """HTX (Huobi) spot detail merged ticker."""
    forms = _sym_forms(symbol)
    pair = forms["compact"].lower()
    with _client() as c:
        r = c.get(
            "https://api.huobi.pro/market/detail/merged",
            params={"symbol": pair},
        )
        if r.status_code >= 400:
            return {"venue": "htx", "ok": False, "error": f"http_{r.status_code}"}
        d = r.json()
    tick = d.get("tick") if isinstance(d, dict) else None
    if not isinstance(tick, dict):
        return {"venue": "htx", "ok": False, "error": "empty"}
    last = _f(tick.get("close"))
    open_p = _f(tick.get("open"))
    chg = None
    if last is not None and open_p:
        chg = ((last / open_p) - 1.0) * 100.0
    if last is None:
        return {"venue": "htx", "ok": False, "error": "no_price"}
    return {
        "venue": "htx",
        "ok": True,
        "symbol": pair,
        "last": last,
        "change_pct_24h": chg,
        "quote_vol": _f(tick.get("vol")),
    }


# CoinGecko id hints for majors (aggregator · not an exchange)
_CG_IDS: dict[str, str] = {
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "SOL": "solana",
    "BNB": "binancecoin",
    "XRP": "ripple",
    "DOGE": "dogecoin",
    "ADA": "cardano",
    "AVAX": "avalanche-2",
    "LINK": "chainlink",
    "DOT": "polkadot",
    "TON": "the-open-network",
    "TRX": "tron",
    "MATIC": "matic-network",
    "POL": "polygon-ecosystem-token",
}


def _base_asset(compact: str) -> str:
    s = norm_symbol(compact)
    for q in ("USDT", "USDC", "USD", "BTC", "ETH"):
        if s.endswith(q) and len(s) > len(q):
            return s[: -len(q)]
    return s


def fetch_coingecko(symbol: str) -> dict[str, Any]:
    """CoinGecko simple price — cached 10m, 429 → stale/cooldown (not a venue)."""
    from market_ping.cg_cache import TTL_PRICE, cg_get_json

    forms = _sym_forms(symbol)
    base = _base_asset(forms["compact"])
    cg_id = _CG_IDS.get(base)
    if not cg_id:
        return {"venue": "coingecko", "ok": False, "error": "unknown_id", "kind": "agg"}
    wrapped = cg_get_json(
        "https://api.coingecko.com/api/v3/simple/price",
        params={
            "ids": cg_id,
            "vs_currencies": "usd",
            "include_24hr_change": "true",
        },
        cache_key=f"cg:price:{cg_id}",
        ttl=TTL_PRICE,
    )
    if not wrapped.get("ok"):
        return {
            "venue": "coingecko",
            "ok": False,
            "error": str(wrapped.get("error") or "fail"),
            "kind": "agg",
            "_cache": wrapped.get("_cache"),
        }
    d = wrapped.get("data")
    row = d.get(cg_id) if isinstance(d, dict) else None
    if not isinstance(row, dict):
        return {"venue": "coingecko", "ok": False, "error": "empty", "kind": "agg"}
    last = _f(row.get("usd"))
    chg = _pct(row.get("usd_24h_change"))
    if last is None:
        return {"venue": "coingecko", "ok": False, "error": "no_price", "kind": "agg"}
    return {
        "venue": "coingecko",
        "ok": True,
        "symbol": base,
        "last": last,
        "change_pct_24h": chg,
        "quote_vol": None,
        "kind": "agg",
        "_cache": wrapped.get("_cache"),
        "_stale": bool(wrapped.get("_stale")),
    }


_FETCHERS: list[Callable[[str], dict[str, Any]]] = [
    fetch_binance,
    fetch_bybit,
    fetch_kucoin,
    fetch_mexc,
    fetch_gate,
    fetch_okx,
    fetch_bitget,
    fetch_htx,
]

_FETCHERS_WITH_AGG = [*_FETCHERS, fetch_coingecko]


def fetch_multi_venue(
    symbol: str,
    *,
    include_agg: bool = True,
) -> dict[str, Any]:
    """Parallel venue snapshot. CoinGecko agg only when include_agg (cached)."""
    sym = norm_symbol(symbol)
    if not sym:
        return {"ok": False, "error": "bad_symbol", "venues": []}
    fetchers = _FETCHERS_WITH_AGG if include_agg else _FETCHERS
    venues: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=len(fetchers)) as pool:
        futs = {pool.submit(fn, sym): fn for fn in fetchers}
        for fut in as_completed(futs):
            try:
                venues.append(fut.result())
            except Exception as exc:  # noqa: BLE001
                venues.append({"venue": "?", "ok": False, "error": str(exc)[:120]})
    venues.sort(key=lambda v: str(v.get("venue") or ""))
    ok_n = sum(1 for v in venues if v.get("ok"))
    return {
        "ok": ok_n > 0,
        "symbol": sym,
        "venues": venues,
        "ok_count": ok_n,
        "venue_count": len(venues),
    }


def _fmt_px(p: float | None) -> str:
    if p is None:
        return "—"
    if p >= 1000:
        return f"{p:,.2f}"
    if p >= 1:
        return f"{p:.4g}"
    return f"{p:.8g}"


def _fmt_chg(p: float | None) -> str:
    if p is None:
        return "—"
    return f"{p:+.2f}%"


def format_venues_html(data: dict[str, Any], *, lang: str = "ru") -> str:
    sym = html.escape(str(data.get("symbol") or "?"))
    if str(lang).startswith("en"):
        title = f"<b>Venues · {sym}</b>"
        foot = (
            "<i>Public spot tickers · not advice · not a signal · "
            "prices may differ by venue</i>"
        )
        miss = "no venue answered"
    else:
        title = f"<b>Биржи · {sym}</b>"
        foot = (
            "<i>Публичные spot-тикеры · не совет · не сигнал · "
            "цены на биржах могут отличаться</i>"
        )
        miss = "ни одна биржа не ответила"
    if not data.get("ok"):
        return f"{title}\n{miss}\n{foot}"
    lines = [
        title,
        f"ok={int(data.get('ok_count') or 0)}/{int(data.get('venue_count') or 0)}",
    ]
    for v in data.get("venues") or []:
        name = html.escape(str(v.get("venue") or "?"))
        if not v.get("ok"):
            lines.append(f"<code>{name}</code> —")
            continue
        tag = " · agg" if v.get("kind") == "agg" else ""
        lines.append(
            f"<code>{name}</code> {_fmt_px(v.get('last'))} · "
            f"{html.escape(_fmt_chg(v.get('change_pct_24h')))}{tag}"
        )
    # spread hint (exchanges only — skip aggregator)
    lasts = [
        float(v["last"])
        for v in (data.get("venues") or [])
        if v.get("ok") and v.get("last") and v.get("kind") != "agg"
    ]
    if len(lasts) >= 2:
        spread_bps = int(round((max(lasts) - min(lasts)) / ((max(lasts) + min(lasts)) / 2) * 10_000))
        label = "cross-venue spread" if str(lang).startswith("en") else "разброс между биржами"
        lines.append(f"{label}: ~{spread_bps} bps")
    lines.append(foot)
    return "\n".join(lines)


def format_venues_board_html(*, lang: str = "ru") -> str:
    """Majors × venues — compact market board."""
    if str(lang).startswith("en"):
        lines = [
            "<b>Top venues board</b>",
            "Binance · Bybit · KuCoin · MEXC · Gate · OKX · Bitget · HTX",
        ]
        foot = "<i>Spot public · CG only on pair detail (cached) · not advice</i>"
    else:
        lines = [
            "<b>Доска бирж</b>",
            "Binance · Bybit · KuCoin · MEXC · Gate · OKX · Bitget · HTX",
        ]
        foot = "<i>Публичный spot · CG только в паре (кэш) · не совет</i>"

    for sym in BOARD_SYMBOLS:
        # Board: exchanges only — skip CoinGecko (5× CG → 429)
        data = fetch_multi_venue(sym, include_agg=False)
        ok_rows = [v for v in (data.get("venues") or []) if v.get("ok")]
        if not ok_rows:
            lines.append(f"<code>{sym}</code> —")
            continue
        # median-ish: middle by last
        ok_rows.sort(key=lambda v: float(v["last"]))
        mid = ok_rows[len(ok_rows) // 2]
        lines.append(
            f"<code>{sym}</code> {_fmt_px(mid.get('last'))} · "
            f"{html.escape(_fmt_chg(mid.get('change_pct_24h')))} · "
            f"n={len(ok_rows)}"
        )
    lines.append(
        "Пара подробно: кнопка «Биржи пары» или пришли <code>BTCUSDT</code> после неё."
        if not str(lang).startswith("en")
        else "Pair detail: tap «Pair venues» or send <code>BTCUSDT</code> after it."
    )
    lines.append(foot)
    return "\n".join(lines)
