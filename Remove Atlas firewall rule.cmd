@echo off
setlocal
title Oblivion Atlas - Remove private network rule
echo Removes only the optional Oblivion Atlas Second PC firewall rule.
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -Command "$ErrorActionPreference='Stop';$name='OblivionAtlas-SecondPC-8766'; $rule=Get-NetFirewallRule -Name $name; if($rule.DisplayName -ne 'Oblivion Atlas - Second PC'){throw 'No matching Atlas rule.'}; Remove-NetFirewallRule -Name $name; Write-Host 'Atlas firewall rule removed.'"
pause
