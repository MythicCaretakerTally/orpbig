# Smoke-check Market Ping modules (no Telegram send).
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:PYTHONPATH = (Join-Path (Get-Location) "src")

Write-Host "python check_all.py ..."
python (Join-Path $PSScriptRoot "check_all.py")
exit $LASTEXITCODE
