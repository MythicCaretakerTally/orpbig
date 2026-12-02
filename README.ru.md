[English](README.md) · **Русский**

<p align="center">
  <a href="https://github.com/Gruver87">
    <img src="https://raw.githubusercontent.com/Gruver87/Gruver87/main/assets/card-dup-market-ping.png" alt="dup-market-ping — Instant Telegram Signal Relay" width="880" />
  </a>
</p>

# DUP Market Ping

Честный Telegram-слой поверх **dup-market-radar**.  
Не сигналы. Не авто-фьючерсы. Не финансовый совет.

## Панель (v0.6)

`/start` → карточка с разделами:

| Раздел | Кнопки |
|--------|--------|
| **Рынок** | Дайджест 1ч, Funding, Listings, Memes, OI, Whales, Bubbles ~6m, Котировка |
| **Слежение** | список с ценами, добавить/очистить |
| **Алерты** | цена absolute / ±% (скан ~45с) |
| **Система** | Статус Radar (live ≠ soak), часы, Stars, пост в канал |

Паттерны как у топ utility-ботов (Santala / NexuAlpha / Coinfuty): digest + quote + watchlist + price alerts + funding/OI watch — **без** копитрейда и futures auto.

## Оплата

`MARKET_PING_STARS_PRICE` (по умолч. 350) / `MARKET_PING_PAID_DAYS` (30).  
Paid: безлимит дайджест-досок + выше лимиты watch/alert.

## Канал

`MARKET_PING_CHANNEL_ID` + час UTC → 1 пост/день. Владелец: кнопка «Пост в канал».

## Запуск

```powershell
cd C:\Users\vovun\Desktop\dup-market-ping
$env:PYTHONPATH = "$PWD\src"
python -m market_ping
```

Radar на `:8787` обязателен.

## Honesty

- Radar down → отказ, цифры не выдумываем.  
- Статус = live health, **не** `go_ready` и **не** 48h soak.  
- Futures / OI / whales / funding — только наблюдение.


---

📡 free trading signals — daily picks → [https://194-242-56-10.sslip.io/m/gh](https://194-242-56-10.sslip.io/m/gh)
