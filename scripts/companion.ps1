param([switch]$Stop,[switch]$Build)
$ErrorActionPreference='Stop'
$project=Split-Path -Parent $PSScriptRoot
if($Stop){
    Set-Content -LiteralPath "$project\.local\ai-stop" -Value 'stop'
    return
}
# The location archive is kept outside Git in the existing compiled site.
# Validate before publishing. Run on startup as well as builds.
$photoSource=Join-Path $project 'frontend\dist\location-art'
if(Test-Path -LiteralPath "$photoSource\index.json"){
    $catalog=Get-Content -LiteralPath "$photoSource\index.json" -Raw | ConvertFrom-Json
    foreach($entry in $catalog.entries.PSObject.Properties.Value){
        if(!$entry.image){continue}
        $hash=$entry.image.sha256
        if($hash -notmatch '^[a-f0-9]{64}$'){throw 'Invalid location photo hash'}
        $photo=Join-Path $photoSource "$hash.jpg"
        if((Get-FileHash -LiteralPath $photo -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){
            throw 'Location photo checksum mismatch'
        }
    }
    $photoTarget=Join-Path $project '.local\ai-dist\location-art'
    New-Item -ItemType Directory -Force -Path $photoTarget | Out-Null
    Copy-Item -Path "$photoSource\*.jpg" -Destination $photoTarget -Force
    Copy-Item -LiteralPath "$photoSource\index.json" -Destination "$photoTarget\index.json" -Force
}
if($Build){
    Push-Location "$project\frontend"
    try{
        node node_modules/typescript/bin/tsc --noEmit
        if($LASTEXITCODE){throw 'Typecheck failed'}
        # Publish only after both compiler steps succeed. Retain old hashed bundles for open tabs.
        $stage=Join-Path $project '.local\ai-next'
        $destination=Join-Path $project '.local\ai-dist'
        node node_modules/vite/bin/vite.js build --outDir $stage
        if($LASTEXITCODE -or !(Test-Path -LiteralPath "$stage\index.html")){throw 'Build failed'}
        New-Item -ItemType Directory -Force -Path "$destination\assets" | Out-Null
        if(!(Test-Path "$destination\index.html")){
            Copy-Item -Path "$stage\*" -Destination $destination -Recurse -Force
        }else{
            Get-ChildItem -LiteralPath "$stage\assets" -File | ForEach-Object {
                $file=Join-Path "$destination\assets" $_.Name
                if(!(Test-Path -LiteralPath $file)){
                    Copy-Item -LiteralPath $_.FullName -Destination $file
                }
            }
            Copy-Item -LiteralPath "$stage\index.html" -Destination "$destination\next.html" -Force
            [IO.File]::Replace("$destination\next.html","$destination\index.html","$project\.local\ai-previous.html")
        }
    }finally{Pop-Location}
}
if(!(Test-Path "$project\.local\ai-dist\index.html")){throw 'Use -Build first.'}
if(!(Get-NetTCPConnection -LocalPort 5183 -State Listen -ErrorAction SilentlyContinue)){
    $python=(Resolve-Path "$project\..\..\.venv\Scripts\python.exe").Path
    $env:ATLAS_DATA=Join-Path $env:LOCALAPPDATA 'OblivionAtlasSandbox'
    $env:ATLAS_SCENES=Join-Path $env:ATLAS_DATA 'assets\scenes'
    $env:ATLAS_TEST_MODE='1'
    $env:PYTHONPATH=Join-Path $project 'backend'
    if(Test-Path -LiteralPath "$project\.local\ai-runtime"){
        $env:PYTHONPATH += ";$project\.local\ai-runtime"
    }
    $env:PYTHONUTF8='1'
    Start-Process -FilePath $python -ArgumentList '-m atlas.companion.preview' -WorkingDirectory $project -WindowStyle Hidden -RedirectStandardError "$project\.local\ai-preview.log"
}
Write-Host 'http://127.0.0.1:5183/#atlas-ai'
