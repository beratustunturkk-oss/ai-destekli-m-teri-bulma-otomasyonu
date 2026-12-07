$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { throw 'Python 3.12+ kurulmalı.' }
python scripts\setup_local.py
if ($LASTEXITCODE -ne 0) { throw 'Kurulum tamamlanamadı. Yukarıdaki hata mesajını kontrol edin.' }
Write-Host 'Uygulama: http://127.0.0.1:8000 • Durdurmak için Ctrl+C'
& .\.venv\Scripts\python.exe scripts\run.py
