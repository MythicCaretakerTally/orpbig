# Quick Radar liveness — health + snapshot sector counts.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:PYTHONPATH = (Join-Path (Get-Location) "src")

$base = if ($env:RADAR_BASE_URL) { $env:RADAR_BASE_URL.TrimEnd('/') } else { "http://127.0.0.1:8787" }
Write-Host "Radar base: $base"

python -c @"
from market_ping.radar_client import fetch_health, fetch_snapshot, radar_base_url
print('client_base', radar_base_url())
h = fetch_health(timeout=8.0)
print('health', {k: h.get(k) for k in list(h)[:8]})
s = fetch_snapshot(timeout=20.0)
err = s.get('error')
sectors = s.get('sectors') or {}
print('snapshot_ok', s.get('ok') is not False and not err, 'sectors', len(sectors), 'age_ms', s.get('age_ms'), 'err', err)
if err or s.get('ok') is False:
    raise SystemExit(1)
"@
exit $LASTEXITCODE
