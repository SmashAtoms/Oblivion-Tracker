param([int]$Port=8765)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot)
$env:PYTHONPATH="$PWD\backend"
if (!$env:ATLAS_DATA) { $env:ATLAS_DATA=Join-Path $env:LOCALAPPDATA 'OblivionAtlasDev' }
& .\.venv\Scripts\python.exe -m atlas.serve --stop --port $Port
