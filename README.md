> 📈 **free trading signals — daily picks** — [subscribe here](https://194-242-56-10.sslip.io/m/gh)

<p align="center">
  <a href="https://github.com/Gruver87">
    <img src="https://raw.githubusercontent.com/Gruver87/Gruver87/main/assets/card-dup-market-ping.png" alt="dup-market-ping — Honest Telegram layer over Market Radar" width="880" />
  </a>
</p>

# DUP Market Ping

**English** · [Русский](README.ru.md)

A transparent Telegram layer built on top of **dup-market-radar**.  
No signals. No auto-futures. No financial advice.

## Panel (v0.6)

`/start` opens a card with these sections:

| Section | Buttons |
|--------|--------|
| **Market** | 1h digest, Funding, Listings, Memes, OI, Whales, Bubbles ~6m, Quote |
| **Watch** | list with prices, add/clear |
| **Alerts** | absolute price / ±% (scan ~45s) |
| **System** | Radar status (live ≠ soak), clock, Stars, post to the channel |

The same patterns used by leading utility bots (Santala / NexuAlpha / Coinfuty): digest + quote + watchlist + price alerts + funding/OI watch — **without** copy-trade or futures auto.

## Payment

`MARKET_PING_STARS_PRICE` (default 350) / `MARKET_PING_PAID_DAYS` (30).  
Paid access includes unlimited digest boards and higher watch/alert limits.

## Channel

`MARKET_PING_CHANNEL_ID` + UTC hour → 1 post/day. Owner gets a “Post to channel” button.

## Run

```powershell
cd C:\Users\vovun\Desktop\dup-market-ping
$env:PYTHONPATH = "$PWD\src"
python -m market_ping
```

Radar on `:8787` is required.

## Honesty

- If Radar is down, it refuses; numbers are never invented.  
- Status reflects live health, **not** `go_ready` and **not** a 48h soak.  
- Futures / OI / whales / funding are watch-only.

---

### 📡 Daily signals

- free trading signals — daily picks → https://194-242-56-10.sslip.io/m/gh
- [Get the picks →](https://194-242-56-10.sslip.io/m/gh)
