$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$root=if($env:ATLAS_DATA){$env:ATLAS_DATA}else{Join-Path $env:LOCALAPPDATA 'OblivionAtlas'}
$tag=(Get-Content -Raw -LiteralPath (Join-Path $root 'current.json') | ConvertFrom-Json).snapshot
if ($tag -notmatch '^[a-z0-9]{64}$'){throw 'Missing test catalog.'}
$source=Join-Path $root "catalogs\classic\$tag"
$env:ATLAS_DATA=Join-Path $PWD ('.local\test-'+[Guid]::NewGuid().ToString('N'))
$target=Join-Path $env:ATLAS_DATA "catalogs\classic\$tag"
New-Item -Type Directory -Path $target -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $root 'current.json') -Destination $env:ATLAS_DATA
Get-ChildItem -LiteralPath $source -File | Copy-Item -Destination $target
if (Test-Path -LiteralPath (Join-Path $root 'assets/amelion.png')) {
    New-Item -Type Directory -Path (Join-Path $env:ATLAS_DATA 'assets') -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $root 'assets/amelion.png') -Destination (Join-Path $env:ATLAS_DATA 'assets')
}
$env:ATLAS_SCENES=Join-Path $root 'assets\scenes'
$env:ATLAS_TEST_MODE='1'
& "$PSScriptRoot\start.ps1" -Port 8767
