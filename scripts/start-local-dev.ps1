param([string]$Node = 'node', [switch]$Open)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$state = Join-Path $root '.local'
$marker = Join-Path $state 'localhost-dev.json'
$python = Join-Path $root '.venv\Scripts\python.exe'
$vite = Join-Path $root 'frontend\node_modules\vite\bin\vite.js'
if (!(Test-Path -LiteralPath $python) -or !(Test-Path -LiteralPath $vite)) {
    throw 'Install the Python and frontend dependencies before starting development.'
}
$nodePath = (Get-Command $Node -CommandType Application -ErrorAction Stop).Source
foreach ($port in @(8767, 5173)) {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $port)
    try { $listener.Start() }
    catch { throw "Local development port $port is already in use." }
    finally { $listener.Stop() }
}
New-Item -ItemType Directory -Path $state -Force | Out-Null
$token = [guid]::NewGuid().ToString('N')
$stopFile = Join-Path $state "$token.stop"
$old = @{}
foreach ($name in @('ATLAS_DATA','ATLAS_TEST_MODE','ATLAS_SCENES','PYTHONPATH','PYTHONUTF8')) {
    $old[$name] = [Environment]::GetEnvironmentVariable($name, 'Process')
}
$backend = $null
$frontend = $null
try {
    # Always use the separate sandbox, even if the caller has another data root set.
    $env:ATLAS_DATA = Join-Path $env:LOCALAPPDATA 'OblivionAtlasSandbox'
    $env:ATLAS_TEST_MODE = '1'
    $env:ATLAS_SCENES = Join-Path $env:ATLAS_DATA 'assets\scenes'
    $env:PYTHONPATH = Join-Path $root 'backend'
    $env:PYTHONUTF8 = '1'
    $backend = Start-Process -FilePath $python -ArgumentList @(
        '-m','uvicorn','atlas.api:app','--host','127.0.0.1','--port','8767',
        '--reload','--reload-dir',("`"{0}`"" -f (Join-Path $root 'backend'))
    ) -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $state 'backend.out.log') -RedirectStandardError (Join-Path $state 'backend.err.log')
    $frontend = Start-Process -FilePath $nodePath -ArgumentList @(
        ("`"{0}`"" -f $vite), '--host','127.0.0.1','--port','5173','--strictPort'
    ) -WorkingDirectory (Join-Path $root 'frontend') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $state 'frontend.out.log') -RedirectStandardError (Join-Path $state 'frontend.err.log')
    @{ pid = $PID; token = $token } | ConvertTo-Json | Set-Content -LiteralPath $marker -Encoding utf8
    Write-Host 'Local development is starting at http://127.0.0.1:5173/'
    if ($Open) { Start-Process 'http://127.0.0.1:5173/' }
    while (!(Test-Path -LiteralPath $stopFile)) {
        Start-Sleep -Milliseconds 500
        $backend.Refresh()
        $frontend.Refresh()
        if ($backend.HasExited -or $frontend.HasExited) {
            throw "A development server exited. Check the logs in $state."
        }
    }
}
finally {
    foreach ($process in @($frontend, $backend)) {
        if ($null -ne $process) {
            $process.Refresh()
            if (!$process.HasExited) {
                # Stop only the process trees created by this launcher.
                & taskkill.exe /PID $process.Id /T /F 2>$null | Out-Null
            }
        }
    }
    if (Test-Path -LiteralPath $marker) {
        $record = Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
        if ($record.token -eq $token) { Remove-Item -LiteralPath $marker -Force }
    }
    if (Test-Path -LiteralPath $stopFile) { Remove-Item -LiteralPath $stopFile -Force }
    foreach ($name in $old.Keys) {
        [Environment]::SetEnvironmentVariable($name, $old[$name], 'Process')
    }
}
