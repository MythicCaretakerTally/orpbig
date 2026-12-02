$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:PYTHONPATH = (Join-Path (Get-Location) "src")
if (-not (Test-Path ".env")) {
  Write-Host "Copy .env.example to .env and set TELEGRAM_BOT_TOKEN"
  exit 2
}
python -m market_ping
