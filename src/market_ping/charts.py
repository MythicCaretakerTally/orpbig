# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Candlestick charts for Telegram — KuCoin OHLC, TradingView-ish layout."""

from __future__ import annotations

import io
import re
from datetime import datetime, timezone
from typing import Any

import httpx
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from market_ping.boards import norm_symbol

_UA = "dup-market-ping/0.7.3-charts"
_INTERVALS = {
    "1h": ("1hour", "1h", 72),
    "4h": ("4hour", "4h", 72),
    "1d": ("1day", "1d", 90),
}

# TradingView-like palette
_BG = "#131722"
_PANEL = "#131722"
_GRID = "#1e222d"
_TEXT = "#d1d4dc"
_MUTED = "#787b86"
_UP = "#26a69a"
_DOWN = "#ef5350"
_EMA20 = "#f5c542"
_EMA50 = "#42a5f5"
_LAST = "#9598a1"


def to_kucoin_symbol(symbol: str) -> str | None:
    s = norm_symbol(symbol)
    if not s:
        return None
    raw = (symbol or "").upper().replace("_", "-")
    if "-" in raw or "/" in raw:
        return raw.replace("/", "-")
    for quote in ("USDT", "USDC", "BTC", "ETH", "SOL"):
        if s.endswith(quote) and len(s) > len(quote):
            return f"{s[: -len(quote)]}-{quote}"
    return None


_BINANCE_IV = {"1h": "1h", "4h": "4h", "1d": "1d"}
_BYBIT_IV = {"1h": "60", "4h": "240", "1d": "D"}
_OKX_IV = {"1h": "1H", "4h": "4H", "1d": "1D"}


def _rows_from_kucoin(raw: list[Any], n: int) -> list[dict[str, float]]:
    # [time, open, close, high, low, volume, amount] newest first
    rows: list[dict[str, float]] = []
    for item in raw[:n]:
        if not isinstance(item, (list, tuple)) or len(item) < 5:
            continue
        try:
            t = int(float(item[0]))
            o = float(item[1])
            c = float(item[2])
            h = float(item[3])
            lo = float(item[4])
            v = float(item[5]) if len(item) > 5 else 0.0
        except (TypeError, ValueError):
            continue
        rows.append({"t": t, "o": o, "h": h, "l": lo, "c": c, "v": v})
    rows.sort(key=lambda x: int(x["t"]))
    return rows


def _rows_binance_style(raw: list[Any], n: int) -> list[dict[str, float]]:
    # [openTime, o, h, l, c, volume, ...]
    rows: list[dict[str, float]] = []
    for item in raw[-n:]:
        if not isinstance(item, (list, tuple)) or len(item) < 6:
            continue
        try:
            t = int(float(item[0])) // 1000
            o = float(item[1])
            h = float(item[2])
            lo = float(item[3])
            c = float(item[4])
            v = float(item[5])
        except (TypeError, ValueError):
            continue
        rows.append({"t": t, "o": o, "h": h, "l": lo, "c": c, "v": v})
    rows.sort(key=lambda x: int(x["t"]))
    return rows


def fetch_candles(
    symbol: str,
    *,
    interval: str = "1h",
    limit: int | None = None,
) -> dict[str, Any]:
    """Candles with venue fallback: KuCoin → Binance → Bybit → OKX."""
    compact = norm_symbol(symbol)
    kc = to_kucoin_symbol(symbol)
    if not compact:
        return {"ok": False, "error": "bad_symbol", "symbol": symbol}
    key = interval if interval in _INTERVALS else "1h"
    kc_type, label, default_n = _INTERVALS[key]
    n = int(limit or default_n)
    errors: list[str] = []

    # 1) KuCoin
    if kc:
        try:
            with httpx.Client(timeout=20.0) as client:
                r = client.get(
                    "https://api.kucoin.com/api/v1/market/candles",
                    params={"type": kc_type, "symbol": kc},
                    headers={"User-Agent": _UA, "Accept": "application/json"},
                )
                payload = r.json() if r.status_code < 400 else {}
            if (
                isinstance(payload, dict)
                and str(payload.get("code")) == "200000"
                and isinstance(payload.get("data"), list)
            ):
                rows = _rows_from_kucoin(payload["data"], n)
                if len(rows) >= 3:
                    return {
                        "ok": True,
                        "symbol": kc,
                        "interval": label,
                        "rows": rows,
                        "source": "kucoin",
                    }
            errors.append("kucoin_miss")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"kucoin:{exc}"[:80])

    # 2) Binance
    try:
        with httpx.Client(timeout=20.0) as client:
            r = client.get(
                "https://api.binance.com/api/v3/klines",
                params={
                    "symbol": compact,
                    "interval": _BINANCE_IV[key],
                    "limit": n,
                },
                headers={"User-Agent": _UA},
            )
            raw = r.json() if r.status_code < 400 else []
        if isinstance(raw, list) and raw:
            rows = _rows_binance_style(raw, n)
            if len(rows) >= 3:
                return {
                    "ok": True,
                    "symbol": compact,
                    "interval": label,
                    "rows": rows,
                    "source": "binance",
                }
        errors.append("binance_miss")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"binance:{exc}"[:80])

    # 3) Bybit spot
    try:
        with httpx.Client(timeout=20.0) as client:
            r = client.get(
                "https://api.bybit.com/v5/market/kline",
                params={
                    "category": "spot",
                    "symbol": compact,
                    "interval": _BYBIT_IV[key],
                    "limit": n,
                },
                headers={"User-Agent": _UA},
            )
            payload = r.json() if r.status_code < 400 else {}
        lst = ((payload.get("result") or {}).get("list") or []) if isinstance(payload, dict) else []
        # Bybit: [start, open, high, low, close, volume, turnover] newest first
        raw_b: list[Any] = []
        for item in lst:
            if not isinstance(item, (list, tuple)) or len(item) < 6:
                continue
            raw_b.append(
                [int(float(item[0])), item[1], item[2], item[3], item[4], item[5]]
            )
        raw_b.reverse()
        rows = _rows_binance_style(raw_b, n)
        if len(rows) >= 3:
            return {
                "ok": True,
                "symbol": compact,
                "interval": label,
                "rows": rows,
                "source": "bybit",
            }
        errors.append("bybit_miss")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"bybit:{exc}"[:80])

    # 4) OKX
    try:
        inst = kc or compact
        if "-" not in inst:
            for q in ("USDT", "USDC"):
                if compact.endswith(q) and len(compact) > len(q):
                    inst = f"{compact[: -len(q)]}-{q}"
                    break
        with httpx.Client(timeout=20.0) as client:
            r = client.get(
                "https://www.okx.com/api/v5/market/candles",
                params={"instId": inst, "bar": _OKX_IV[key], "limit": str(n)},
                headers={"User-Agent": _UA},
            )
            payload = r.json() if r.status_code < 400 else {}
        lst = payload.get("data") if isinstance(payload, dict) else []
        # OKX: [ts, o, h, l, c, vol, ...] newest first
        raw_o: list[Any] = []
        for item in lst or []:
            if not isinstance(item, (list, tuple)) or len(item) < 6:
                continue
            raw_o.append([int(float(item[0])), item[1], item[2], item[3], item[4], item[5]])
        raw_o.reverse()
        rows = _rows_binance_style(raw_o, n)
        if len(rows) >= 3:
            return {
                "ok": True,
                "symbol": inst,
                "interval": label,
                "rows": rows,
                "source": "okx",
            }
        errors.append("okx_miss")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"okx:{exc}"[:80])

    return {
        "ok": False,
        "error": "no_candles:" + ",".join(errors[:4]),
        "symbol": compact,
    }


def _ema(values: list[float], period: int) -> list[float | None]:
    if period <= 1 or len(values) < period:
        return [None] * len(values)
    k = 2.0 / (period + 1)
    out: list[float | None] = [None] * (period - 1)
    seed = sum(values[:period]) / period
    out.append(seed)
    prev = seed
    for v in values[period:]:
        prev = v * k + prev * (1.0 - k)
        out.append(prev)
    return out


def _fmt_price(p: float) -> str:
    ap = abs(p)
    if ap >= 1000:
        return f"{p:,.2f}"
    if ap >= 1:
        return f"{p:.4g}"
    if ap >= 0.01:
        return f"{p:.6g}"
    return f"{p:.8g}"


def _style_ax(ax: Any) -> None:
    ax.set_facecolor(_PANEL)
    ax.tick_params(colors=_MUTED, labelsize=8, length=3)
    for spine in ax.spines.values():
        spine.set_color(_GRID)
    ax.grid(True, color=_GRID, linewidth=0.7, linestyle="-")
    ax.set_axisbelow(True)


def _draw_tv_candles(ax: Any, rows: list[dict[str, float]]) -> None:
    for i, r in enumerate(rows):
        o, c, h, lo = r["o"], r["c"], r["h"], r["l"]
        up = c >= o
        color = _UP if up else _DOWN
        ax.vlines(i, lo, h, color=color, linewidth=1.15, zorder=2)
        body_lo = min(o, c)
        height = abs(c - o)
        if height <= 0:
            height = max((h - lo) * 0.0015, 1e-12)
        ax.add_patch(
            Rectangle(
                (i - 0.32, body_lo),
                0.64,
                height,
                facecolor=color,
                edgecolor=color,
                linewidth=0.0,
                zorder=3,
                alpha=0.95,
            )
        )


def _x_tick_labels(rows: list[dict[str, float]], interval: str) -> tuple[list[int], list[str]]:
    n = len(rows)
    if n <= 1:
        return [0], [""]
    # ~6 labels across
    step = max(1, n // 6)
    idxs = list(range(0, n, step))
    if idxs[-1] != n - 1:
        idxs.append(n - 1)
    labels: list[str] = []
    for i in idxs:
        ts = int(rows[i]["t"])
        dt = datetime.fromtimestamp(ts, tz=timezone.utc)
        if interval == "1d":
            labels.append(dt.strftime("%m-%d"))
        else:
            labels.append(dt.strftime("%m-%d %H:%M"))
    return idxs, labels


def render_pair_chart_png(
    symbol: str,
    *,
    interval: str = "1h",
    lang: str = "ru",
) -> dict[str, Any]:
    """TradingView-ish candlestick + volume + EMA20/50."""
    data = fetch_candles(symbol, interval=interval)
    if not data.get("ok"):
        return data
    rows = data["rows"]
    title_sym = str(data.get("symbol") or symbol)
    iv = str(data.get("interval") or interval)
    note = "not advice · watch only" if str(lang).startswith("en") else "не совет · только watch"

    closes = [float(r["c"]) for r in rows]
    ema20 = _ema(closes, 20)
    ema50 = _ema(closes, 50)
    last = closes[-1]
    first = closes[0]
    chg = ((last / first) - 1.0) * 100.0 if first else 0.0
    hi = max(float(r["h"]) for r in rows)
    lo = min(float(r["l"]) for r in rows)

    fig = plt.figure(figsize=(11.2, 6.4), dpi=140)
    fig.patch.set_facecolor(_BG)
    # Price 72% / volume 28%
    gs = fig.add_gridspec(2, 1, height_ratios=[3.05, 1.0], hspace=0.04)
    ax = fig.add_subplot(gs[0, 0])
    ax_vol = fig.add_subplot(gs[1, 0], sharex=ax)
    _style_ax(ax)
    _style_ax(ax_vol)

    _draw_tv_candles(ax, rows)

    xs = list(range(len(rows)))
    ax.plot(
        xs,
        [v if v is not None else float("nan") for v in ema20],
        color=_EMA20,
        linewidth=1.15,
        label="EMA 20",
        zorder=4,
    )
    ax.plot(
        xs,
        [v if v is not None else float("nan") for v in ema50],
        color=_EMA50,
        linewidth=1.15,
        label="EMA 50",
        zorder=4,
    )

    # Last price line + right label
    ax.axhline(last, color=_LAST, linewidth=0.9, linestyle="--", zorder=5, alpha=0.85)
    ax.text(
        len(rows) - 0.5,
        last,
        f" {_fmt_price(last)} ",
        color="#131722",
        fontsize=8,
        va="center",
        ha="left",
        bbox={
            "boxstyle": "round,pad=0.18",
            "facecolor": _UP if chg >= 0 else _DOWN,
            "edgecolor": "none",
        },
        zorder=6,
        clip_on=False,
    )

    # Visible high / low tags
    hi_i = max(range(len(rows)), key=lambda i: rows[i]["h"])
    lo_i = min(range(len(rows)), key=lambda i: rows[i]["l"])
    ax.annotate(
        _fmt_price(hi),
        xy=(hi_i, hi),
        xytext=(0, 8),
        textcoords="offset points",
        color=_MUTED,
        fontsize=7,
        ha="center",
    )
    ax.annotate(
        _fmt_price(lo),
        xy=(lo_i, lo),
        xytext=(0, -10),
        textcoords="offset points",
        color=_MUTED,
        fontsize=7,
        ha="center",
    )

    pad = (hi - lo) * 0.08 or 1e-9
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-0.8, len(rows) + 3.5)
    ax.yaxis.tick_right()
    ax.yaxis.set_label_position("right")
    ax.set_ylabel("")
    plt.setp(ax.get_xticklabels(), visible=False)

    chg_color = _UP if chg >= 0 else _DOWN
    ax.set_title(
        f"{title_sym}   ·   {iv}   ·   OHLCV + EMA",
        color=_TEXT,
        fontsize=12,
        loc="left",
        pad=8,
        fontweight="medium",
    )
    ax.text(
        0.99,
        1.02,
        f"{_fmt_price(last)}  ({chg:+.2f}%)",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        color=chg_color,
        fontsize=11,
        fontweight="bold",
    )
    ax.legend(
        loc="upper left",
        fontsize=7,
        frameon=True,
        facecolor=_BG,
        edgecolor=_GRID,
        labelcolor=_TEXT,
        ncols=2,
    )

    # Volume
    vmax = max((float(r["v"]) for r in rows), default=1.0) or 1.0
    for i, r in enumerate(rows):
        up = r["c"] >= r["o"]
        color = _UP if up else _DOWN
        ax_vol.bar(
            i,
            r["v"],
            width=0.7,
            color=color,
            alpha=0.45,
            linewidth=0,
            zorder=2,
        )
    ax_vol.set_ylim(0, vmax * 1.25)
    ax_vol.set_ylabel("Vol", color=_MUTED, fontsize=8)
    ax_vol.yaxis.tick_right()
    ax_vol.yaxis.set_label_position("right")
    ax_vol.tick_params(axis="y", labelsize=7)

    idxs, labels = _x_tick_labels(rows, iv)
    ax_vol.set_xticks(idxs)
    ax_vol.set_xticklabels(labels, rotation=0, ha="center")
    ax_vol.text(
        0.01,
        0.92,
        f"{data.get('source') or 'spot'} · {note}",
        transform=ax_vol.transAxes,
        color=_MUTED,
        fontsize=7,
        va="top",
    )

    fig.subplots_adjust(left=0.04, right=0.92, top=0.92, bottom=0.08)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return {
        "ok": True,
        "symbol": title_sym,
        "interval": iv,
        "png": buf.getvalue(),
        "caption": (
            f"{title_sym} · {iv} · last {_fmt_price(last)} · Δ {chg:+.2f}% · "
            f"H {_fmt_price(hi)} L {_fmt_price(lo)} · {note}"
        ),
        "source": data.get("source"),
    }


def render_market_overview_png(
    symbols: list[str] | None = None,
    *,
    interval: str = "1h",
    lang: str = "ru",
) -> dict[str, Any]:
    """Normalized close index (start=100) for majors — market pulse chart."""
    syms = symbols or ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
    series: list[tuple[str, list[float], list[int]]] = []
    for sym in syms[:5]:
        data = fetch_candles(sym, interval=interval)
        if not data.get("ok"):
            continue
        closes = [float(r["c"]) for r in data["rows"]]
        times = [int(r["t"]) for r in data["rows"]]
        if len(closes) < 3 or closes[0] == 0:
            continue
        norm = [100.0 * (c / closes[0]) for c in closes]
        series.append((str(data.get("symbol") or sym), norm, times))
    if not series:
        return {"ok": False, "error": "no_market_series"}

    title = "Market pulse" if str(lang).startswith("en") else "Пульс рынка"
    note = "indexed 100 · not advice" if str(lang).startswith("en") else "индекс 100 · не совет"
    colors = [_EMA50, _UP, _EMA20, _DOWN, "#ab47bc"]

    fig, ax = plt.subplots(figsize=(11.2, 5.8), dpi=140)
    fig.patch.set_facecolor(_BG)
    _style_ax(ax)
    for i, (name, vals, _times) in enumerate(series):
        ax.plot(vals, label=name, color=colors[i % len(colors)], linewidth=2.0)
        ax.scatter(
            [len(vals) - 1],
            [vals[-1]],
            color=colors[i % len(colors)],
            s=18,
            zorder=5,
        )
        ax.text(
            len(vals) - 1 + 0.4,
            vals[-1],
            f" {name.split('-')[0]} {vals[-1]:.2f}",
            color=colors[i % len(colors)],
            fontsize=8,
            va="center",
        )
    ax.axhline(100.0, color=_MUTED, linewidth=0.9, linestyle="--", alpha=0.7)
    ax.set_title(f"{title} · {interval}", color=_TEXT, fontsize=12, loc="left", pad=8)
    ax.yaxis.tick_right()
    ax.legend(
        loc="upper left",
        fontsize=8,
        frameon=True,
        facecolor=_BG,
        edgecolor=_GRID,
        labelcolor=_TEXT,
    )
    ax.text(0.01, 0.02, note, transform=ax.transAxes, color=_MUTED, fontsize=8)
    # x labels from first series times
    base_times = series[0][2]
    fake_rows = [{"t": t, "o": 0, "h": 0, "l": 0, "c": 0, "v": 0} for t in base_times]
    idxs, labels = _x_tick_labels(fake_rows, interval if interval in _INTERVALS else "1h")
    ax.set_xticks(idxs)
    ax.set_xticklabels(labels)
    fig.subplots_adjust(left=0.04, right=0.88, top=0.90, bottom=0.10)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    names = ", ".join(n for n, _, _ in series)
    return {
        "ok": True,
        "png": buf.getvalue(),
        "caption": f"{title}: {names} · {interval} · {note}",
        "symbols": [n for n, _, _ in series],
    }


def chart_symbol_buttons(
    symbols: list[str],
    *,
    lang: str = "ru",
    interval: str = "1h",
) -> dict[str, Any]:
    """Inline keyboard: tap a pair → chart."""
    label_prefix = "Chart" if str(lang).startswith("en") else "График"
    rows: list[list[dict[str, str]]] = []
    row: list[dict[str, str]] = []
    seen: set[str] = set()
    for raw in symbols:
        sym = norm_symbol(raw)
        if not sym or sym in seen:
            continue
        if not re.fullmatch(r"[A-Z0-9]{2,20}", sym):
            continue
        seen.add(sym)
        cb = f"mp:chart:{sym}:{interval}"
        if len(cb) > 64:
            continue
        row.append({"text": f"{label_prefix} {sym}", "callback_data": cb})
        if len(row) >= 2:
            rows.append(row)
            row = []
        if len(seen) >= 8:
            break
    if row:
        rows.append(row)
    rows.append(
        [
            {"text": "1h", "callback_data": "mp:chart_iv:1h"},
            {"text": "4h", "callback_data": "mp:chart_iv:4h"},
            {"text": "1d", "callback_data": "mp:chart_iv:1d"},
        ]
    )
    return {"inline_keyboard": rows}


def parse_chart_callback(data: str) -> tuple[str, str] | None:
    """mp:chart:BTCUSDT:1h → (BTCUSDT, 1h)."""
    parts = (data or "").strip().split(":")
    if len(parts) >= 3 and parts[0] == "mp" and parts[1] == "chart":
        sym = parts[2]
        iv = parts[3] if len(parts) > 3 else "1h"
        if iv not in _INTERVALS:
            iv = "1h"
        return sym, iv
    return None
