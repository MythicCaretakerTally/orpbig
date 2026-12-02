# Parse alert DSL lines (no fire / no Telegram).
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:PYTHONPATH = (Join-Path (Get-Location) "src")

python -c @"
from market_ping.alerts import parse_alert_line
from market_ping.digest import PRICE_SCALE

mark = int(64000 * PRICE_SCALE)
cases = [
    'BTCUSDT 70000',
    'ETHUSDT +5%',
    'SOLUSDT below 100',
    'fund BTCUSDT > 0.05',
    'spread BTCUSDT 15',
    'wl 3%',
]
for line in cases:
    spec = parse_alert_line(line, mark_i=mark)
    print(line, '->', {k: spec[k] for k in spec if k != 'baselines'})
print('OK')
"@
exit $LASTEXITCODE
