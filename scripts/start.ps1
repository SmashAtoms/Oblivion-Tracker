param([int]$Port=8765,[switch]$Open)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot)
$env:PYTHONPATH="$PWD\backend"
$env:PYTHONUTF8="1"
if (!$env:ATLAS_DATA) { $env:ATLAS_DATA=Join-Path $env:LOCALAPPDATA 'OblivionAtlasDev' }
if (!(Test-Path .venv\Scripts\python.exe)) {throw 'Run scripts\setup.ps1 first.'}
$options=@('--port',"$Port")
if($Open){$options+='--open'}
& .\.venv\Scripts\python.exe -m atlas.serve @options
