#!/usr/bin/env python3
"""Smoke checks for Market Ping modules — no Telegram send, fail-closed."""

from __future__ import annotations

import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

PASS = 0
FAIL = 0


def ok(name: str, detail: str = "") -> None:
    global PASS
    PASS += 1
    extra = f" · {detail}" if detail else ""
    print(f"  PASS  {name}{extra}")


def bad(name: str, detail: str) -> None:
    global FAIL
    FAIL += 1
    print(f"  FAIL  {name} · {detail}")


def section(title: str) -> None:
    print(f"\n== {title} ==")


def main() -> int:
    print("DUP Market Ping · check_all")
    print(f"root={ROOT}")

    section("imports / version")
    try:
        from market_ping import __version__
        from market_ping.menu import callback_to_action, prefs_inline, trail_row
        from market_ping.alerts import parse_alert_line
        from market_ping.prefs import set_digest_hour, get_digest_hour, set_quiet_hours

        ok("version", __version__)
        assert callback_to_action("mp:refresh") == "refresh"
        assert callback_to_action("mp:fund_cal") == "fund_cal"
        assert callback_to_action("mp:list_push_on") == "listings_push_on"
        assert callback_to_action("mp:stress") == "stress"
        assert len(trail_row("ru")) == 3
        assert len(prefs_inline(lang="ru")["inline_keyboard"]) >= 6
        ok("menu callbacks")
        fund = parse_alert_line("fund BTCUSDT > 0.05", mark_i=None)
        assert fund["kind"] == "funding"
        spread = parse_alert_line("spread BTCUSDT 15", mark_i=None)
        assert spread["kind"] == "spread"
        wl = parse_alert_line("wl 3%", mark_i=None)
        assert wl["kind"] == "wl_pct" and wl["pct_bps"] == 300
        ok("alert parsers")
        # ephemeral prefs on fake uid — cleaned later
        set_digest_hour(9_999_001, 8, chat_id=9_999_001)
        assert get_digest_hour(9_999_001) == 8
        set_quiet_hours(9_999_001, 22, 7)
        set_digest_hour(9_999_001, None)
        set_quiet_hours(9_999_001, None, None)
        ok("prefs roundtrip")
    except Exception as exc:  # noqa: BLE001
        bad("imports", f"{exc}\n{traceback.format_exc()}")

    section("Radar")
    try:
        from market_ping.radar_client import fetch_health, fetch_snapshot, radar_base_url

        print(f"  base={radar_base_url()}")
        health = fetch_health(timeout=8.0)
        if health.get("ok") is False and health.get("error"):
            bad("health", str(health.get("error")))
        else:
            ok("health", f"keys={list(health)[:6]}")
        snap = fetch_snapshot(timeout=20.0)
        if snap.get("ok") is False or snap.get("error"):
            bad("snapshot", str(snap.get("error") or "ok=false"))
        else:
            sectors = snap.get("sectors") or {}
            ok("snapshot", f"sectors={len(sectors)} age_ms={snap.get('age_ms')}")
            from market_ping.digest import format_digest_html, collect_extreme_funding
            from market_ping.movers import format_15m_html

            dig = format_digest_html(snap, lang="ru")
            assert "дайджест" in dig.lower() or "Digest" in dig or "DUP" in dig
            ok("digest html", f"len={len(dig)}")
            fund_n = len(collect_extreme_funding(snap, top_n=8))
            ok("funding rows", f"n={fund_n}")
            m15 = format_15m_html(snap, lang="ru")
            ok("15m board", f"len={len(m15)}")
    except Exception as exc:  # noqa: BLE001
        bad("radar", f"{exc}\n{traceback.format_exc()}")

    section("venues / cg cache")
    try:
        from market_ping.venues import fetch_multi_venue, format_venues_html
        from market_ping.cg_cache import in_cooldown

        board = fetch_multi_venue("BTCUSDT", include_agg=False)
        if not board.get("ok"):
            bad("venues board(no CG)", str(board.get("error")))
        else:
            names = [v.get("venue") for v in board.get("venues") or []]
            if "coingecko" in names:
                bad("venues board(no CG)", "coingecko still present")
            else:
                ok(
                    "venues board(no CG)",
                    f"{board.get('ok_count')}/{board.get('venue_count')}",
                )
        data = fetch_multi_venue("BTCUSDT", include_agg=True)
        if not data.get("ok"):
            bad("multi_venue+agg", str(data.get("error")))
        else:
            cg = next(
                (v for v in (data.get("venues") or []) if v.get("venue") == "coingecko"),
                None,
            )
            ok(
                "multi_venue+agg",
                f"{data.get('ok_count')}/{data.get('venue_count')} "
                f"cg={cg.get('ok') if cg else None} cache={cg.get('_cache') if cg else None}",
            )
            html = format_venues_html(data, lang="ru")
            assert "binance" in html.lower() or "Биржи" in html
            ok("venues html")
        ok("cg cooldown flag", f"in_cooldown={in_cooldown()}")
    except Exception as exc:  # noqa: BLE001
        bad("venues", f"{exc}")

    section("extras / mood / stress / ath / calc")
    try:
        from market_ping.extras import (
            calc_position,
            fetch_ath,
            format_mood_line,
            format_stress_html,
        )

        mood = format_mood_line(lang="ru")
        if mood:
            ok("mood", mood[:80])
        else:
            bad("mood", "empty (F&G/BTC.D unreachable?)")
        stress = format_stress_html(lang="ru")
        if "BTCUSDT" in stress:
            ok("stress board")
        else:
            bad("stress", "no BTCUSDT line")
        ath = fetch_ath("BTCUSDT")
        if ath.get("ok"):
            ok("ath BTC", f"ath={ath.get('ath')}")
        else:
            bad("ath", str(ath.get("error")))
        c = calc_position("1000 USDT 64000")
        assert abs(float(c["size"]) - 0.015625) < 1e-9
        ok("calc")
    except Exception as exc:  # noqa: BLE001
        bad("extras", f"{exc}")

    section("funding calendar")
    try:
        from market_ping.funding_cal import format_funding_calendar_html

        cal = format_funding_calendar_html(lang="ru")
        if "BTCUSDT" in cal:
            ok("fund_cal", cal.splitlines()[0])
        else:
            bad("fund_cal", cal[:200])
    except Exception as exc:  # noqa: BLE001
        bad("fund_cal", f"{exc}")

    section("listings diff")
    try:
        from market_ping.listings_watch import diff_listings

        d = diff_listings()
        if not d.get("ok"):
            bad("listings", str(d.get("error")))
        else:
            ok(
                "listings",
                f"seeded={d.get('seeded')} n={d.get('n')} "
                f"+{d.get('added_n')} -{d.get('removed_n')}",
            )
    except Exception as exc:  # noqa: BLE001
        bad("listings", f"{exc}")

    section("charts / heatmap")
    try:
        from market_ping.charts import fetch_candles
        from market_ping.heatmap import render_movers_heatmap_png
        from market_ping.radar_client import fetch_snapshot

        candles = fetch_candles("BTCUSDT", interval="1h", limit=24)
        if candles.get("ok"):
            ok("candles", f"source={candles.get('source')} n={len(candles.get('rows') or [])}")
        else:
            bad("candles", str(candles.get("error")))
        snap = fetch_snapshot(timeout=20.0)
        hm = render_movers_heatmap_png(snap, lang="ru")
        if hm.get("ok") and hm.get("png"):
            ok("heatmap png", f"bytes={len(hm['png'])}")
        else:
            bad("heatmap", str(hm.get("error")))
    except Exception as exc:  # noqa: BLE001
        bad("charts", f"{exc}")

    section("pair card / strategies")
    try:
        from market_ping.pair_card import format_pair_card_html
        from market_ping.radar_client import fetch_snapshot
        from market_ping.strategies import STRATEGIES, format_strategies_board_html

        snap = fetch_snapshot(timeout=20.0)
        card = format_pair_card_html(snap, "BTCUSDT", lang="ru")
        if "Pair card" in card or "Карточка" in card:
            ok("pair_card", f"len={len(card)}")
        else:
            bad("pair_card", card[:120])
        board = format_strategies_board_html(lang="ru")
        ok("strategies", f"n={len(STRATEGIES)} board_len={len(board)}")
    except Exception as exc:  # noqa: BLE001
        bad("pair/strat", f"{exc}")

    # cleanup smoke prefs
    try:
        import json
        from market_ping.prefs import PATH as PREFS_PATH

        if PREFS_PATH.is_file():
            data = json.loads(PREFS_PATH.read_text(encoding="utf-8"))
            users = data.get("users") or {}
            if "9999001" in users:
                del users["9999001"]
                data["users"] = users
                PREFS_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
                ok("cleanup prefs smoke uid")
    except Exception:  # noqa: BLE001
        pass

    print(f"\n== result: PASS={PASS} FAIL={FAIL} ==")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
