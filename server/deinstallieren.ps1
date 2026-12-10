# PC Remote vollstaendig entfernen
$id = [Security.Principal.WindowsIdentity]::GetCurrent()
if (-not ([Security.Principal.WindowsPrincipal]$id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
  Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',"`"$PSCommandPath`""
  exit
}
Stop-ScheduledTask -TaskName 'PC Remote' -ErrorAction SilentlyContinue
Unregister-ScheduledTask -TaskName 'PC Remote' -Confirm:$false -ErrorAction SilentlyContinue
Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -like '*PCRemote*server.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Get-NetFirewallRule -DisplayName 'PC Remote*' -ErrorAction SilentlyContinue | Remove-NetFirewallRule
Unregister-ScheduledTask -TaskName 'PC Remote Umzug' -Confirm:$false -ErrorAction SilentlyContinue
Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path ([Environment]::GetFolderPath('Startup')) 'PC Remote.lnk'), (Join-Path ([Environment]::GetFolderPath('Programs')) 'PC Remote koppeln.lnk')
$menu = Join-Path $env:ProgramData 'Microsoft\Windows\Start Menu\Programs'
Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $menu 'PC Remote koppeln.url'), (Join-Path $menu 'PC Remote Protokoll.url')
Start-Sleep 1
$pf = $env:ProgramW6432; if (-not $pf) { $pf = $env:ProgramFiles }
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue (Join-Path $env:LOCALAPPDATA 'PCRemote'), (Join-Path $pf 'PCRemote'), (Join-Path $pf 'PCRemote-Setup'), (Join-Path $env:ProgramData 'PCRemote')
Write-Host 'PC Remote wurde vollstaendig entfernt. Alle gekoppelten Handys haben keinen Zugriff mehr.' -ForegroundColor Green
Read-Host 'Enter zum Schliessen'
