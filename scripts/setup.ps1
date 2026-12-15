param([string]$Python="",[string]$Node="")
$ErrorActionPreference="Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
if(!$Python){$Python="python"}
if(!$Node){$Node="node"}
& $Python -c "import sys;assert sys.version_info>=(3,12)"
if($LASTEXITCODE){throw 'Python 3.12 or later is required.'}
if(!(Test-Path '.venv\Scripts\python.exe')){
    & $Python -m venv .venv
    if($LASTEXITCODE){throw 'Virtual environment creation failed.'}
}
& .\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -r requirements.lock
if($LASTEXITCODE){throw 'Python dependency installation failed.'}
& $Node -e "if(+process.versions.node.split('.')[0]<22) process.exit(1)"
if($LASTEXITCODE){throw 'Use Node 22.12+ or 24.'}
$env:PATH="$(Split-Path (Get-Command $Node).Source);$env:PATH"
$local=Join-Path $PWD '.local'
$cli="$local\npm\bin\npm-cli.js"
if(!(Test-Path $cli)){
    New-Item -Force -ItemType Directory "$local\npm" | Out-Null
    Invoke-WebRequest -UseBasicParsing -Uri 'https://registry.npmjs.org/npm/-/npm-11.6.2.tgz' -OutFile "$local\npm.tgz"
    if((Get-FileHash -Algorithm SHA256 "$local\npm.tgz").Hash -ne '585F95094EE5CB2788EE11D90F2A518A7C9EF6E083FA141D0B63CA3383675A20'){throw 'npm hash mismatch.'}
    tar.exe -xf "$local\npm.tgz" -C "$local\npm" --strip-components=1
    if($LASTEXITCODE){throw 'npm unpack failed.'}
}
Push-Location frontend
try {
    & $Node $cli ci --no-audit --no-fund
    if($LASTEXITCODE){throw 'npm ci failed.'}
    & $Node $cli run build
    if($LASTEXITCODE){throw 'Build failed.'}
} finally {Pop-Location}
Write-Output 'Ready. Run scripts\start.ps1 -Open'
