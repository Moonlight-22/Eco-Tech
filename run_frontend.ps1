$ErrorActionPreference = "Stop"
$frontend = Join-Path $PSScriptRoot "ecotech_frontend"
Set-Location $frontend
npm.cmd run dev -- --host 127.0.0.1 --port 5173
