$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

# Remove terminal-level overrides that can force HTTPS behavior.
Remove-Item Env:DEBUG -ErrorAction SilentlyContinue
Remove-Item Env:SECURE_SSL_REDIRECT -ErrorAction SilentlyContinue
Remove-Item Env:SECURE_HSTS_SECONDS -ErrorAction SilentlyContinue
Remove-Item Env:SECURE_HSTS_INCLUDE_SUBDOMAINS -ErrorAction SilentlyContinue
Remove-Item Env:SECURE_HSTS_PRELOAD -ErrorAction SilentlyContinue

Write-Host "Starting Django local server on http://127.0.0.1:8000/" -ForegroundColor Green
Start-Process "http://127.0.0.1:8000/"

python manage.py runserver 127.0.0.1:8000
