$ErrorActionPreference = "Stop"
$backend = Join-Path $PSScriptRoot "ecotech_backend"
Set-Location $backend
python app.py
