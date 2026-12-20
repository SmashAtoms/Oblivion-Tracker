$ErrorActionPreference = 'Stop'
$state = Join-Path (Split-Path -Parent $PSScriptRoot) '.local'
$marker = Join-Path $state 'localhost-dev.json'
if (!(Test-Path -LiteralPath $marker)) { throw 'No local development launcher is registered.' }
$record = Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
if ($record.token -notmatch '^[a-f0-9]{32}$') { throw 'Invalid launcher marker.' }
New-Item -ItemType File -Path (Join-Path $state "$($record.token).stop") -Force | Out-Null
Write-Host 'Local development stop requested.'
