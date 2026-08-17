$ErrorActionPreference = "Stop"
$backend = Join-Path $PSScriptRoot "ecotech_backend"
Set-Location $backend
$env:ECOTECH_DB_DRIVER = "sqlite"
$env:ECOTECH_SQLITE_PATH = "dev_preview.sqlite3"
python app.py
