# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Price-level alerts (absolute or ±%) — scan against Radar snapshot marks."""

from __future__ import annotations

import json
import time
import uuid
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from market_ping.access import is_paid
from market_ping.boards import mark_price_i, norm_symbol
from market_ping.digest import PRICE_SCALE, _fmt_price

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PACKAGE_ROOT / "data"
PATH = DATA_DIR / "price_alerts.json"

FREE_MAX = 3
PAID_MAX = 25
COOLDOWN_SEC = 300


def _load() -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not PATH.is_file():
        return {"alerts": {}}
    try:
        data = json.loads(PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"alerts": {}}
        if not isinstance(data.get("alerts"), dict):
            data["alerts"] = {}
        return data
    except (OSError, json.JSONDecodeError):
        return {"alerts": {}}


def _save(data: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def max_alerts(user_id: int) -> int:
    return PAID_MAX if is_paid(user_id) else FREE_MAX


def list_alerts(user_id: int) -> list[dict[str, Any]]:
    data = _load()
    out = []
    for aid, row in data["alerts"].items():
        if not isinstance(row, dict):
            continue
        if int(row.get("user_id") or 0) != int(user_id):
            continue
        item = dict(row)
        item["id"] = aid
        out.append(item)
    out.sort(key=lambda r: str(r.get("id")))
    return out


def _price_i_from_human(raw: str) -> int:
    s = (raw or "").strip().replace(",", "")
    try:
        d = Decimal(s)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("bad price") from exc
    # PRICE_SCALE 1e8
    return int((d * Decimal(PRICE_SCALE)).to_integral_value())


def parse_alert_line(line: str, *, mark_i: int | None) -> dict[str, Any]:
    """Parse price / funding / spread alerts.

    Price: BTCUSDT 95000 | BTCUSDT +5% | BTCUSDT below 100
    Funding watch: fund BTCUSDT > 0.05   (percent per period, abs)
    Venue spread: spread BTCUSDT 15     (cross-venue bps)
    """
    raw_line = (line or "").strip()
    low = raw_line.lower()
    parts = raw_line.split()
    if len(parts) < 2:
        raise ValueError(
            "формат: BTCUSDT 95000 | BTCUSDT +5% | fund BTCUSDT > 0.05 | spread BTCUSDT 15"
        )

    # funding: fund SYMBOL > 0.05  OR  funding SYMBOL 0.05
    if parts[0].lower() in {"fund", "funding"}:
        if len(parts) < 3:
            raise ValueError("fund BTCUSDT > 0.05")
        sym = norm_symbol(parts[1])
        thr_s = parts[-1].replace("%", "")
        try:
            thr_pct = float(thr_s)
        except ValueError as exc:
            raise ValueError("funding threshold?") from exc
        if thr_pct <= 0 or thr_pct > 5:
            raise ValueError("funding % в (0, 5]")
        # store as display bps (0.05% → 5 bps display? Wait: funding_display_bps:
        # 0.01% of notional = 1 bps display typically. User says 0.05 meaning 0.05%.
        # funding_display_bps = rate_i * 10000 / 1e8 → for 0.0005 rate → 5 bps
        # So 0.05% = 0.0005 fraction → 5 display bps. User "0.05" = 0.05% → thr_display_bps = 0.05 * 100 = 5
        thr_display_bps = int(round(thr_pct * 100))
        if thr_display_bps < 1:
            thr_display_bps = 1
        return {
            "symbol": sym,
            "kind": "funding",
            "direction": "abs",
            "funding_thr_bps": thr_display_bps,
            "target_price_i": 0,
            "raw": raw_line,
        }

    # spread: spread SYMBOL 15
    if parts[0].lower() in {"spread", "venue"}:
        if len(parts) < 3:
            raise ValueError("spread BTCUSDT 15")
        sym = norm_symbol(parts[1])
        try:
            bps = int(float(parts[2]))
        except ValueError as exc:
            raise ValueError("spread bps?") from exc
        if bps < 1 or bps > 5000:
            raise ValueError("spread bps в [1, 5000]")
        return {
            "symbol": sym,
            "kind": "spread",
            "direction": "above",
            "spread_thr_bps": bps,
            "target_price_i": 0,
            "raw": raw_line,
        }

    # watchlist %: wl 3%  |  watch +3%
    if parts[0].lower() in {"wl", "watch", "watchlist"}:
        body = parts[1].replace("%", "").strip()
        if body.startswith("+"):
            body = body[1:]
        try:
            pct = float(body)
        except ValueError as exc:
            raise ValueError("wl 3%") from exc
        pct_bps = int(round(pct * 100))
        if pct_bps < 50 or pct_bps > 50_000:
            raise ValueError("wl % в [0.5, 500]")
        return {
            "symbol": "*",
            "kind": "wl_pct",
            "direction": "abs",
            "pct_bps": pct_bps,
            "target_price_i": 0,
            "baselines": {},
            "raw": raw_line,
        }

    sym = norm_symbol(parts[0])
    if not sym:
        raise ValueError("символ?")
    rest = " ".join(parts[1:]).strip()
    direction = "above"
    if rest.lower().startswith("above "):
        rest = rest[6:].strip()
        direction = "above"
    elif rest.lower().startswith("below "):
        rest = rest[6:].strip()
        direction = "below"

    if rest.endswith("%"):
        if mark_i is None or mark_i <= 0:
            raise ValueError("нет текущей цены для % — попробуй абсолют")
        body = rest[:-1].strip()
        sign = 1
        if body.startswith("+"):
            body = body[1:]
            sign = 1
            direction = "above"
        elif body.startswith("-"):
            body = body[1:]
            sign = -1
            direction = "below"
        try:
            pct = Decimal(body)
        except (InvalidOperation, ValueError) as exc:
            raise ValueError("bad %") from exc
        pct_bps = int((pct * Decimal(100)).to_integral_value())
        if pct_bps <= 0 or pct_bps > 50_000:
            raise ValueError("% в (0, 500]")
        delta = int(mark_i) * pct_bps * sign // 10_000
        target = int(mark_i) + delta
        if target <= 0:
            raise ValueError("target <= 0")
        return {
            "symbol": sym,
            "target_price_i": target,
            "direction": direction,
            "kind": "pct",
            "raw": rest,
            "baseline_price_i": int(mark_i),
            "pct_bps": pct_bps,
        }

    target = _price_i_from_human(rest)
    if mark_i and mark_i > 0:
        direction = "above" if target >= mark_i else "below"
    return {
        "symbol": sym,
        "target_price_i": target,
        "direction": direction,
        "kind": "abs",
        "raw": rest,
    }


def add_alert(user_id: int, chat_id: int, spec: dict[str, Any]) -> tuple[bool, str]:
    existing = list_alerts(user_id)
    cap = max_alerts(user_id)
    if len(existing) >= cap:
        return False, f"лимит алертов {cap} — подписка или удали"
    data = _load()
    aid = uuid.uuid4().hex[:8]
    kind = str(spec.get("kind") or "abs")
    row: dict[str, Any] = {
        "user_id": int(user_id),
        "chat_id": int(chat_id),
        "symbol": spec["symbol"],
        "target_price_i": int(spec.get("target_price_i") or 0),
        "direction": spec.get("direction") or "above",
        "kind": kind,
        "raw": spec.get("raw") or "",
        "created_at": int(time.time()),
        "last_fired_at": 0,
    }
    if kind == "funding":
        row["funding_thr_bps"] = int(spec.get("funding_thr_bps") or 0)
    if kind == "spread":
        row["spread_thr_bps"] = int(spec.get("spread_thr_bps") or 0)
    if kind == "pct":
        row["baseline_price_i"] = int(spec.get("baseline_price_i") or 0)
        row["pct_bps"] = int(spec.get("pct_bps") or 0)
    if kind == "wl_pct":
        row["pct_bps"] = int(spec.get("pct_bps") or 0)
        row["baselines"] = {}
    data["alerts"][aid] = row
    _save(data)
    if kind == "funding":
        detail = f"fund |thr|≥{row['funding_thr_bps']}bps"
    elif kind == "spread":
        detail = f"spread ≥{row['spread_thr_bps']}bps"
    elif kind == "wl_pct":
        detail = f"watchlist ±{row['pct_bps'] / 100:.2f}%"
    elif kind == "pct":
        detail = f"{spec.get('direction')} {_fmt_price(spec['target_price_i'])} ({spec.get('raw')})"
    else:
        detail = f"{spec.get('direction')} {_fmt_price(spec.get('target_price_i'))}"
    return True, f"alert {aid}: {spec['symbol']} {detail}"


def remove_alert(user_id: int, alert_id: str) -> tuple[bool, str]:
    data = _load()
    row = data["alerts"].get(alert_id)
    if not isinstance(row, dict) or int(row.get("user_id") or 0) != int(user_id):
        return False, "не найден"
    del data["alerts"][alert_id]
    _save(data)
    return True, f"удалён {alert_id}"


def format_alerts_html(user_id: int, *, lang: str = "ru") -> str:
    from market_ping.i18n import t

    rows = list_alerts(user_id)
    if not rows:
        return f"<b>{t('alerts_title', lang)}</b>\n{t('alerts_empty', lang)}"
    lines = [f"<b>{t('alerts_title', lang)}</b> · {len(rows)}/{max_alerts(user_id)}"]
    for r in rows:
        kind = str(r.get("kind") or "abs")
        if kind == "funding":
            detail = f"fund |thr|≥{r.get('funding_thr_bps')}bps"
        elif kind == "spread":
            detail = f"spread ≥{r.get('spread_thr_bps')}bps"
        elif kind == "wl_pct":
            detail = f"wl ±{int(r.get('pct_bps') or 0) / 100:.2f}%"
        else:
            detail = f"{r.get('direction')} {_fmt_price(r.get('target_price_i'))}"
        lines.append(f"<code>{r.get('id')}</code> {r.get('symbol')} {detail}")
    lines.append(t("alerts_del", lang))
    lines.append(t("not_advice", lang))
    return "\n".join(lines)


def _sym_match(want: str, have: str) -> bool:
    a, b = norm_symbol(want), norm_symbol(have)
    if not a or not b:
        return False
    return a == b or a.startswith(b) or b.startswith(a)


def _funding_thr_hit(snap: dict[str, Any], sym: str, thr_bps: int) -> tuple[bool, str]:
    from market_ping.digest import collect_extreme_funding, funding_display_bps

    for row in collect_extreme_funding(snap, top_n=80):
        if not _sym_match(sym, str(row.get("symbol") or "")):
            continue
        disp = abs(
            int(
                row.get("funding_display_bps")
                or funding_display_bps(int(row["funding_rate_i"]))
            )
        )
        if disp >= int(thr_bps):
            return True, f"{disp}bps"
    for key in ("futures", "futures_long", "futures_short"):
        for row in (snap.get("sectors") or {}).get(key) or []:
            if not isinstance(row, dict):
                continue
            if not _sym_match(sym, str(row.get("symbol") or "")):
                continue
            m = row.get("metrics") if isinstance(row.get("metrics"), dict) else {}
            fr = m.get("funding_rate_i", row.get("funding_rate_i"))
            try:
                disp = abs(funding_display_bps(int(fr)))
            except (TypeError, ValueError):
                continue
            if disp >= int(thr_bps):
                return True, f"{disp}bps"
    return False, ""


def _spread_thr_hit(sym: str, thr_bps: int) -> tuple[bool, str]:
    from market_ping.venues import fetch_multi_venue

    data = fetch_multi_venue(sym)
    lasts = [
        float(v["last"])
        for v in (data.get("venues") or [])
        if v.get("ok") and v.get("last") and v.get("kind") != "agg"
    ]
    if len(lasts) < 2:
        return False, ""
    mid = (max(lasts) + min(lasts)) / 2.0
    if mid <= 0:
        return False, ""
    spread = int(round((max(lasts) - min(lasts)) / mid * 10_000))
    if spread >= int(thr_bps):
        return True, f"{spread}bps"
    return False, ""


def scan_alerts(snap: dict[str, Any]) -> list[dict[str, Any]]:
    """Return fired alerts with message text; update last_fired_at."""
    from market_ping.i18n import t
    from market_ping.prefs import get_lang, in_quiet_hours

    if snap.get("ok") is False or snap.get("error"):
        return []
    data = _load()
    now = int(time.time())
    fired: list[dict[str, Any]] = []
    dirty = False
    for aid, row in list(data["alerts"].items()):
        if not isinstance(row, dict):
            continue
        uid = int(row.get("user_id") or 0)
        if in_quiet_hours(uid, now_ts=now):
            continue
        sym = str(row.get("symbol") or "")
        kind = str(row.get("kind") or "abs")
        last = int(row.get("last_fired_at") or 0)
        if now - last < COOLDOWN_SEC:
            continue

        text = ""
        lang = get_lang(uid)
        if kind == "funding":
            hit, detail = _funding_thr_hit(snap, sym, int(row.get("funding_thr_bps") or 0))
            if not hit:
                continue
            text = (
                f"<b>Funding alert</b> · watch\n"
                f"<code>{sym}</code> |rate| {detail} ≥ {row.get('funding_thr_bps')}bps\n"
                f"id=<code>{aid}</code>\n"
                f"<i>Not a signal · no futures auto</i>"
            )
        elif kind == "spread":
            hit, detail = _spread_thr_hit(sym, int(row.get("spread_thr_bps") or 0))
            if not hit:
                continue
            text = (
                f"<b>Venue spread alert</b> · watch\n"
                f"<code>{sym}</code> spread {detail} ≥ {row.get('spread_thr_bps')}bps\n"
                f"id=<code>{aid}</code>\n"
                f"<i>Not arb advice · fees/latency matter</i>"
            )
        elif kind == "wl_pct":
            from market_ping.watches import list_watches

            thr = int(row.get("pct_bps") or 0)
            baselines = row.get("baselines") if isinstance(row.get("baselines"), dict) else {}
            hits: list[str] = []
            for wsym in list_watches(uid):
                mark = mark_price_i(snap, wsym)
                if mark is None or mark <= 0:
                    continue
                base = baselines.get(wsym)
                try:
                    base_i = int(base) if base is not None else 0
                except (TypeError, ValueError):
                    base_i = 0
                if base_i <= 0:
                    baselines[wsym] = int(mark)
                    continue
                move_bps = abs(int(mark) - base_i) * 10_000 // base_i
                if move_bps >= thr:
                    sign = "+" if mark >= base_i else "-"
                    hits.append(
                        f"<code>{wsym}</code> {sign}{move_bps / 100:.2f}% "
                        f"→ {_fmt_price(mark)}"
                    )
                    baselines[wsym] = int(mark)
            row["baselines"] = baselines
            if not hits:
                data["alerts"][aid] = row
                dirty = True
                continue
            text = (
                f"<b>Watchlist % alert</b> · thr {thr / 100:.2f}%\n"
                + "\n".join(hits[:12])
                + f"\nid=<code>{aid}</code>\n"
                f"<i>Not a signal · thresholds you set</i>"
            )
        else:
            target = int(row.get("target_price_i") or 0)
            direction = str(row.get("direction") or "above")
            mark = mark_price_i(snap, sym)
            if mark is None or target <= 0:
                continue
            hit = (direction == "above" and mark >= target) or (
                direction == "below" and mark <= target
            )
            if not hit:
                continue
            text = t(
                "alert_fire",
                lang,
                sym=sym,
                mark=_fmt_price(mark),
                direction=direction,
                target=_fmt_price(target),
                aid=aid,
            )

        row["last_fired_at"] = now
        data["alerts"][aid] = row
        dirty = True
        fired.append(
            {
                "id": aid,
                "chat_id": int(row.get("chat_id") or 0),
                "user_id": uid,
                "text": text,
            }
        )
    if dirty:
        _save(data)
    return fired
