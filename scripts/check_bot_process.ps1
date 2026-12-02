# Is Market Ping python process running? Print cmdline + version import.
$ErrorActionPreference = "Continue"
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:PYTHONPATH = (Join-Path (Get-Location) "src")

$procs = Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
  Where-Object { $_.CommandLine -match 'market_ping' }

if (-not $procs) {
  Write-Host "NO market_ping process"
  exit 1
}

foreach ($p in $procs) {
  Write-Host "PID=$($p.ProcessId)  $($p.CommandLine)"
}

python -c "from market_ping import __version__; print('package_version', __version__)"
exit 0
