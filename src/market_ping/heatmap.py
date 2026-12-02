"""1h movers heatmap PNG — observation visual, not a signal."""

from __future__ import annotations

import io
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from market_ping.digest import collect_1h_movers


def render_movers_heatmap_png(snap: dict[str, Any], *, lang: str = "ru") -> dict[str, Any]:
    if snap.get("ok") is False:
        return {"ok": False, "error": snap.get("error") or "snap_fail"}
    data = collect_1h_movers(snap, top_n=8)
    rows = list(data.get("gainers") or []) + list(reversed(data.get("losers") or []))
    # unique preserve order
    seen: set[str] = set()
    items: list[dict[str, Any]] = []
    for r in rows:
        sym = str(r.get("symbol") or "")
        if not sym or sym in seen:
            continue
        seen.add(sym)
        items.append(r)
    if len(items) < 2:
        return {"ok": False, "error": "too_few_movers"}

    labels = [str(r["symbol"]) for r in items]
    vals = [int(r["change_bps_1h"]) / 100.0 for r in items]
    colors = ["#26a69a" if v >= 0 else "#ef5350" for v in vals]

    fig, ax = plt.subplots(figsize=(8, max(3.2, 0.38 * len(items) + 1.2)), dpi=140)
    fig.patch.set_facecolor("#131722")
    ax.set_facecolor("#131722")
    y = list(range(len(items)))
    ax.barh(y, vals, color=colors, height=0.7)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, color="#d1d4dc", fontsize=9)
    ax.invert_yaxis()
    ax.axvline(0, color="#787b86", linewidth=0.8)
    ax.tick_params(colors="#787b86")
    for spine in ax.spines.values():
        spine.set_color("#1e222d")
    title = "1h movers · observation" if str(lang).startswith("en") else "1ч movers · наблюдение"
    ax.set_title(title, color="#d1d4dc", fontsize=11, pad=8)
    ax.set_xlabel("% 1h", color="#787b86", fontsize=8)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return {
        "ok": True,
        "png": buf.read(),
        "caption": title + " · not advice",
        "symbols": labels,
    }
