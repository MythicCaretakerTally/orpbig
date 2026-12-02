# Multi-venue BTCUSDT smoke.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:PYTHONPATH = (Join-Path (Get-Location) "src")
$sym = if ($args[0]) { $args[0] } else { "BTCUSDT" }

python -c @"
from market_ping.venues import fetch_multi_venue, format_venues_html
sym = '$sym'
d = fetch_multi_venue(sym)
print('ok', d.get('ok'), d.get('ok_count'), '/', d.get('venue_count'))
for v in d.get('venues') or []:
    print(f\"  {v.get('venue'):10} ok={v.get('ok')} last={v.get('last')} err={v.get('error')}\")
print('---')
print(format_venues_html(d, lang='ru'))
if not d.get('ok'):
    raise SystemExit(1)
"@
exit $LASTEXITCODE
