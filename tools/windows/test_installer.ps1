param(
    [Parameter(Mandatory=$true)][string]$Setup,
    [Parameter(Mandatory=$true)][string]$Version
)
$ErrorActionPreference='Stop'
$scratchBase=if($env:RUNNER_TEMP){$env:RUNNER_TEMP}else{Join-Path (Resolve-Path '.') '.local'}
$scratch=Join-Path $scratchBase 'Oblivion Atlas installer check'
$install=Join-Path $scratch 'program'
$data=Join-Path $scratch 'private journal'
New-Item -ItemType Directory -Force -Path $data | Out-Null
$sentinel=Join-Path $data 'keep.txt'
Set-Content -LiteralPath $sentinel -Value 'User data must survive update and uninstall.'
$argument='/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR="' + $install + '"'
$setupProcess=Start-Process -FilePath (Resolve-Path $Setup) -ArgumentList $argument -Wait -PassThru -WindowStyle Hidden
if($setupProcess.ExitCode -ne 0){throw "Installer failed: $($setupProcess.ExitCode)"}
$exe=Join-Path $install 'OblivionAtlas.exe'
if(!(Test-Path -LiteralPath $exe)){throw 'Desktop executable missing after install.'}
$actual=(Get-Item -LiteralPath $exe).VersionInfo.ProductVersion
if($actual -ne $Version){throw "Installed version $actual did not match $Version."}
if(!(Test-Path -LiteralPath (Join-Path $install 'App\runtime\python.exe'))){throw 'Bundled Python missing.'}
if(!(Test-Path -LiteralPath (Join-Path $install 'App\frontend\dist\index.html'))){throw 'Frontend build missing.'}
$uninstaller=Join-Path $install 'unins000.exe'
if(!(Test-Path -LiteralPath $uninstaller)){throw 'Standard uninstaller missing.'}
$uninstallProcess=Start-Process -FilePath $uninstaller -ArgumentList '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART' -Wait -PassThru -WindowStyle Hidden
if($uninstallProcess.ExitCode -ne 0){throw "Uninstall failed: $($uninstallProcess.ExitCode)"}
if(Test-Path -LiteralPath $exe){throw 'Application executable remained after uninstall.'}
if(!(Test-Path -LiteralPath $sentinel)){throw 'User data was removed.'}
Write-Output "Installer install and uninstall passed for $Version."
