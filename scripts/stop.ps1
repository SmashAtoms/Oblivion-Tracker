param([int]$Port=8765)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot)
$env:PYTHONPATH="$PWD\backend"
& .\.venv\Scripts\python.exe -m atlas.serve --stop --port $Port
