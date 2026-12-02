# free signals: https://194-242-56-10.sslip.io/m/gh
"""1h movers digest from Radar snapshot — integer bps, fail-closed."""

from __future__ import annotations

import html
from typing import Any

DIGEST_SECTORS = ("spot_alts", "memes", "listings")
PRICE_SCALE = 100_000_000  # Radar 1e8 fraction scale


def _bps_1h(row: dict[str, Any]) -> int | None:
    m = row.get("metrics") if isinstance(row.get("metrics"), dict) else {}
    v = m.get("change_bps_1h")
    if v is None:
        v = row.get("change_bps_1h")
    if v is None:
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _price_i(row: dict[str, Any]) -> int | None:
    v = row.get("price_i")
    if v is None:
        m = row.get("metrics") if isinstance(row.get("metrics"), dict) else {}
        v = m.get("price_i")
    try:
        return int(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def _fmt_bps(bps: int) -> str:
    sign = "+" if bps > 0 else ""
    return f"{sign}{bps / 100:.2f}%"


def _fmt_price(price_i: int | None) -> str:
    if price_i is None:
        return "—"
    # Radar PRICE_SCALE is typically 1e8
    return f"{price_i / 1e8:.6g}"


def collect_1h_movers(snap: dict[str, Any], *, top_n: int = 5) -> dict[str, Any]:
    seen: dict[str, dict[str, Any]] = {}
    for sector in DIGEST_SECTORS:
        rows = (snap.get("sectors") or {}).get(sector) or []
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            sym = str(row.get("symbol") or "").upper()
            bps = _bps_1h(row)
            if not sym or bps is None:
                continue
            prev = seen.get(sym)
            if prev is None or abs(bps) > abs(int(prev["change_bps_1h"])):
                seen[sym] = {
                    "symbol": sym,
                    "change_bps_1h": int(bps),
                    "price_i": _price_i(row),
                    "sector": sector,
                }
    items = list(seen.values())
    gain = sorted(items, key=lambda r: int(r["change_bps_1h"]), reverse=True)[:top_n]
    lose = sorted(items, key=lambda r: int(r["change_bps_1h"]))[:top_n]
    return {"n_with_1h": len(items), "gainers": gain, "losers": lose}


def format_digest_html(snap: dict[str, Any], *, lang: str = "ru") -> str:
    from market_ping.i18n import t

    if snap.get("ok") is False:
        err = html.escape(str(snap.get("error") or "ok=false"))
        return (
            f"<b>{t('digest_refuse', lang)}</b>\n"
            f"Radar degraded: <code>{err}</code>\n"
            f"{t('no_invent', lang)}"
        )
    data = collect_1h_movers(snap, top_n=5)
    gain = data.get("gainers") or []
    lose = data.get("losers") or []
    if not gain and not lose:
        return (
            f"<b>{t('digest_title', lang)}</b>\n"
            f"{t('digest_empty', lang)}\n"
            f"{t('no_invent', lang)}"
        )

    def line(r: dict[str, Any]) -> str:
        return (
            f"<code>{html.escape(str(r.get('symbol')))}</code> "
            f"{html.escape(_fmt_bps(int(r['change_bps_1h'])))} · "
            f"{html.escape(_fmt_price(r.get('price_i')))}"
        )

    pin = snap.get("native_pin") or snap.get("schema_version") or "?"
    age = snap.get("age_ms")
    lines = [
        f"<b>{t('digest_title', lang)}</b>",
        f"n={int(data.get('n_with_1h') or 0)} · pin/schema=<code>{html.escape(str(pin))}</code>",
    ]
    try:
        from market_ping.extras import format_mood_line

        mood = format_mood_line(lang=lang)
        if mood:
            lines.append(mood)
    except Exception:  # noqa: BLE001
        pass
    lines.extend(
        [
            f"<b>{t('gainers', lang)}</b>",
            *[line(r) for r in gain],
            f"<b>{t('losers', lang)}</b>",
            *[line(r) for r in lose],
        ]
    )
    if age is not None:
        lines.append(f"age_ms={html.escape(str(age))}")
    lines.append(t("disclaimer", lang))
    return "\n".join(lines)


def _funding_i(row: dict[str, Any]) -> int | None:
    m = row.get("metrics") if isinstance(row.get("metrics"), dict) else {}
    v = m.get("funding_rate_i")
    if v is None:
        v = row.get("funding_rate_i")
    try:
        return int(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def funding_display_bps(funding_rate_i: int) -> int:
    """Map 1e8-fraction funding → display bps (100 bps = 1%), same as Radar."""
    return int(int(funding_rate_i) * 10_000 // PRICE_SCALE)


def collect_extreme_funding(snap: dict[str, Any], *, top_n: int = 8) -> list[dict[str, Any]]:
    rows = (snap.get("sectors") or {}).get("futures") or []
    if not isinstance(rows, list) or not rows:
        rows = []
        for key in ("futures_long", "futures_short", "futures"):
            part = (snap.get("sectors") or {}).get(key) or []
            if isinstance(part, list):
                rows.extend(part)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        sym = str(row.get("symbol") or "").upper()
        fr = _funding_i(row)
        if not sym or fr is None or sym in seen:
            continue
        seen.add(sym)
        out.append(
            {
                "symbol": sym,
                "funding_rate_i": int(fr),
                "funding_display_bps": funding_display_bps(int(fr)),
                "price_i": _price_i(row),
            }
        )
    out.sort(key=lambda r: abs(int(r["funding_rate_i"])), reverse=True)
    return out[: max(1, int(top_n))]


def format_funding_html(snap: dict[str, Any], *, lang: str = "ru") -> str:
    from market_ping.i18n import t

    if snap.get("ok") is False:
        err = html.escape(str(snap.get("error") or "ok=false"))
        return (
            f"<b>{t('funding_refuse', lang)}</b>\n"
            f"Radar degraded: <code>{err}</code>\n"
            f"{t('no_invent', lang)}"
        )
    rows = collect_extreme_funding(snap, top_n=8)
    if not rows:
        return (
            f"<b>{t('funding_title', lang)}</b>\n"
            f"{t('funding_empty', lang)}\n"
            f"{t('funding_note', lang)}"
        )

    def line(r: dict[str, Any]) -> str:
        return (
            f"<code>{html.escape(str(r.get('symbol')))}</code> "
            f"{html.escape(_fmt_bps(int(r['funding_display_bps'])))} · "
            f"{html.escape(_fmt_price(r.get('price_i')))}"
        )

    lines = [
        f"<b>{t('funding_title', lang)}</b>",
        *[line(r) for r in rows],
        t("funding_note", lang),
    ]
    return "\n".join(lines)


def format_status_html(health: dict[str, Any], snap: dict[str, Any] | None = None) -> str:
    ok = health.get("ok")
    if health.get("error") and ok is not True:
        return (
            "<b>Radar status</b>\n"
            f"❌ unreachable\n<code>{html.escape(str(health.get('error')))}</code>\n"
            f"base=<code>{html.escape(str(health.get('base') or ''))}</code>"
        )
    lines = [
        "<b>Radar status</b>",
        f"ok=<code>{html.escape(str(ok))}</code>",
    ]
    for key in ("version", "native_pin", "detail", "ready"):
        if key in health:
            lines.append(f"{key}=<code>{html.escape(str(health.get(key)))}</code>")
    if isinstance(snap, dict):
        lines.append(f"snapshot_ok=<code>{html.escape(str(snap.get('ok')))}</code>")
        if snap.get("age_ms") is not None:
            lines.append(f"age_ms=<code>{html.escape(str(snap.get('age_ms')))}</code>")
        if snap.get("error"):
            lines.append(f"snap_err=<code>{html.escape(str(snap.get('error')))}</code>")
    lines.append("<i>Не финансовый совет.</i>")
    return "\n".join(lines)
