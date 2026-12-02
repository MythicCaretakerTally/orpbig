# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Fiat FX quotes — Radar /api/ops/fx first, then frankfurter.dev (+ NBRB for BYN/RUB)."""

from __future__ import annotations

import html
import re
from decimal import Decimal, InvalidOperation
from typing import Any

import httpx

from market_ping.radar_client import fetch_fx

FX_MICROS = 1_000_000
_CCY_RE = re.compile(r"^[A-Z]{3}$")
_NBRB_ONLY = frozenset({"BYN", "RUB"})

# Popular board pairs (amount=1)
BOARD_PAIRS: tuple[tuple[str, str], ...] = (
    ("USD", "EUR"),
    ("USD", "GBP"),
    ("USD", "BYN"),
    ("USD", "RUB"),
    ("EUR", "USD"),
    ("EUR", "BYN"),
    ("GBP", "USD"),
    ("USDT", "USD"),  # soft: treat USDT≈USD if radar/fallback has no USDT
)


def validate_ccy(raw: str) -> str:
    s = str(raw or "").strip().upper()
    if not _CCY_RE.fullmatch(s):
        raise ValueError("currency must be 3-letter ISO")
    return s


def parse_amount_to_micros(raw: str) -> int:
    s = str(raw or "").strip().replace(",", ".")
    if not s or len(s) > 24:
        raise ValueError("bad amount")
    try:
        d = Decimal(s)
    except InvalidOperation as exc:
        raise ValueError("bad amount") from exc
    if d <= 0 or d > Decimal("1000000000"):
        raise ValueError("amount out of range")
    micros = int((d * Decimal(FX_MICROS)).to_integral_value())
    if micros <= 0:
        raise ValueError("amount too small")
    return micros


def _fmt_micros(micros: int, scale: int = FX_MICROS) -> str:
    whole = micros // scale
    frac = abs(micros) % scale
    return f"{whole}.{frac:06d}".rstrip("0").rstrip(".")


def _rate_to_micros(v: Any) -> int | None:
    try:
        d = Decimal(str(v))
    except (InvalidOperation, ValueError):
        return None
    if d <= 0:
        return None
    return int((d * Decimal(FX_MICROS)).to_integral_value())


def _fetch_frankfurter(base: str) -> dict[str, int]:
    url = "https://api.frankfurter.dev/v1/latest"
    with httpx.Client(timeout=15.0, follow_redirects=True) as client:
        r = client.get(url, params={"from": base}, headers={"User-Agent": "dup-market-ping/0.6"})
        r.raise_for_status()
        data = r.json()
    rates = data.get("rates") if isinstance(data, dict) else None
    if not isinstance(rates, dict):
        raise RuntimeError("frankfurter rates missing")
    out: dict[str, int] = {base: FX_MICROS}
    for k, v in rates.items():
        ccy = str(k).upper()
        if not _CCY_RE.fullmatch(ccy):
            continue
        ri = _rate_to_micros(v)
        if ri is not None:
            out[ccy] = ri
    return out


def _fetch_nbrb() -> dict[str, int]:
    """Return ccy -> BYN micros per 1 unit (official NBRB)."""
    url = "https://www.nbrb.by/api/exrates/rates?periodicity=0"
    with httpx.Client(timeout=15.0, follow_redirects=True) as client:
        r = client.get(url, headers={"User-Agent": "dup-market-ping/0.6"})
        r.raise_for_status()
        data = r.json()
    if not isinstance(data, list):
        raise RuntimeError("nbrb bad payload")
    out: dict[str, int] = {"BYN": FX_MICROS}
    for row in data:
        if not isinstance(row, dict):
            continue
        ccy = str(row.get("Cur_Abbreviation") or "").upper()
        if not _CCY_RE.fullmatch(ccy):
            continue
        try:
            scale = int(row.get("Cur_Scale") or 1)
            official = Decimal(str(row.get("Cur_OfficialRate")))
        except (InvalidOperation, TypeError, ValueError):
            continue
        if scale <= 0 or official <= 0:
            continue
        # BYN per 1 unit of ccy
        per_unit = official / Decimal(scale)
        ri = _rate_to_micros(per_unit)
        if ri is not None:
            out[ccy] = ri
    return out


def _convert_local(amount_micros: int, src: str, dst: str) -> dict[str, Any]:
    src, dst = validate_ccy(src), validate_ccy(dst)
    if src == "USDT":
        src = "USD"
    if dst == "USDT":
        dst = "USD"
    if src == dst:
        return {
            "ok": True,
            "from": src,
            "to": dst,
            "amount_in_micros": amount_micros,
            "amount_out_micros": amount_micros,
            "rate_micros": FX_MICROS,
            "scale": FX_MICROS,
            "source": "identity",
        }

    # NBRB path when BYN/RUB involved
    if src in _NBRB_ONLY or dst in _NBRB_ONLY:
        book = _fetch_nbrb()
        # book: ccy -> BYN micros per 1 ccy
        if src == "BYN":
            byn_in = amount_micros
        else:
            rate_src = book.get(src)
            if rate_src is None:
                raise RuntimeError(f"NBRB missing {src}")
            byn_in = (amount_micros * rate_src) // FX_MICROS
        if dst == "BYN":
            out = byn_in
            rate = (out * FX_MICROS) // amount_micros if amount_micros else 0
            source = "nbrb"
        else:
            rate_dst = book.get(dst)
            if rate_dst is None:
                raise RuntimeError(f"NBRB missing {dst}")
            out = (byn_in * FX_MICROS) // rate_dst
            rate = (out * FX_MICROS) // amount_micros if amount_micros else 0
            source = "nbrb"
        return {
            "ok": True,
            "from": src,
            "to": dst,
            "amount_in_micros": amount_micros,
            "amount_out_micros": int(out),
            "rate_micros": int(rate),
            "scale": FX_MICROS,
            "source": source,
        }

    rates = _fetch_frankfurter(src)
    rate_i = rates.get(dst)
    if rate_i is None:
        usd = _fetch_frankfurter("USD")
        if src not in usd or dst not in usd:
            raise RuntimeError(f"pair {src}/{dst} unavailable")
        usd_micros = (amount_micros * FX_MICROS) // usd[src]
        out = (usd_micros * usd[dst]) // FX_MICROS
        rate_i = (out * FX_MICROS) // amount_micros if amount_micros else 0
        return {
            "ok": True,
            "from": src,
            "to": dst,
            "amount_in_micros": amount_micros,
            "amount_out_micros": int(out),
            "rate_micros": int(rate_i),
            "scale": FX_MICROS,
            "source": "frankfurter.dev/USD-cross",
        }
    out = (amount_micros * rate_i) // FX_MICROS
    return {
        "ok": True,
        "from": src,
        "to": dst,
        "amount_in_micros": amount_micros,
        "amount_out_micros": int(out),
        "rate_micros": int(rate_i),
        "scale": FX_MICROS,
        "source": "frankfurter.dev",
    }


def _norm_ccy(raw: str) -> str:
    s = str(raw or "").strip().upper()
    if s == "USDT":
        return "USDT"
    return validate_ccy(s)


def convert_fx(amount: str, from_ccy: str, to_ccy: str) -> dict[str, Any]:
    """Radar first; on failure local frankfurter/NBRB."""
    src = _norm_ccy(from_ccy)
    dst = _norm_ccy(to_ccy)
    # normalize USDT≈USD for radar too
    radar_src = "USD" if src == "USDT" else src
    radar_dst = "USD" if dst == "USDT" else dst
    data = fetch_fx(amount=str(amount).strip(), from_ccy=radar_src, to_ccy=radar_dst)
    if data.get("ok") is True and "amount_out_micros" in data:
        data = dict(data)
        if src == "USDT":
            data["from"] = "USDT"
        if dst == "USDT":
            data["to"] = "USDT"
        data["via"] = "radar"
        return data
    try:
        micros = parse_amount_to_micros(amount)
        out = _convert_local(micros, src, dst)
        out["via"] = "direct"
        out["radar_error"] = data.get("error") or data.get("detail")
        return out
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "error": str(exc)[:300],
            "radar_error": data.get("error") or data.get("detail"),
        }


def format_fx_html(result: dict[str, Any], *, lang: str = "ru") -> str:
    title = "FX" if str(lang).startswith("en") else "Курс"
    if result.get("ok") is False or result.get("error"):
        err = html.escape(str(result.get("error") or "ok=false"))
        return f"<b>{title}</b>\n<code>{err}</code>"
    scale = int(result.get("scale") or FX_MICROS)
    ain = int(result["amount_in_micros"])
    aout = int(result["amount_out_micros"])
    rate = int(result["rate_micros"])
    src = html.escape(str(result.get("source") or ""))
    via = html.escape(str(result.get("via") or ""))
    foot = (
        "ECB mid / NBRB · not financial advice"
        if str(lang).startswith("en")
        else "ECB mid / НБРБ · не финсовет"
    )
    return (
        f"<b>{title}</b>\n"
        f"<code>{_fmt_micros(ain, scale)} {html.escape(str(result.get('from')))}</code> → "
        f"<code>{_fmt_micros(aout, scale)} {html.escape(str(result.get('to')))}</code>\n"
        f"rate=<code>{_fmt_micros(rate, scale)}</code> · src={src}"
        + (f" · via={via}" if via else "")
        + f"\n<i>{foot}</i>"
    )


def format_fx_board_html(*, lang: str = "ru") -> str:
    title = "FX board" if str(lang).startswith("en") else "Курсы валют"
    lines = [f"<b>{title}</b> · 1 unit"]
    for src, dst in BOARD_PAIRS:
        try:
            res = convert_fx("1", src, dst)
            if res.get("ok") is False:
                lines.append(f"<code>{src}/{dst}</code> —")
                continue
            scale = int(res.get("scale") or FX_MICROS)
            out = _fmt_micros(int(res["amount_out_micros"]), scale)
            lines.append(f"<code>{src}/{dst}</code> {html.escape(out)}")
        except Exception:  # noqa: BLE001
            lines.append(f"<code>{src}/{dst}</code> —")
    hint = (
        "Convert: send <code>100 USD EUR</code>"
        if str(lang).startswith("en")
        else "Конвертер: пришли <code>100 USD EUR</code>"
    )
    foot = (
        "ECB mid / NBRB · not advice"
        if str(lang).startswith("en")
        else "ECB mid / НБРБ · не совет"
    )
    lines.append(hint)
    lines.append(f"<i>{foot}</i>")
    return "\n".join(lines)


def parse_fx_line(text: str) -> tuple[str, str, str]:
    """Parse '100 USD EUR' or 'USD EUR' (amount defaults to 1)."""
    parts = (text or "").strip().split()
    if len(parts) == 2:
        return "1", parts[0], parts[1]
    if len(parts) >= 3:
        return parts[0], parts[1], parts[2]
    raise ValueError("format: 100 USD EUR")
