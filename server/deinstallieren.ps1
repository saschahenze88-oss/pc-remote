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
Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path ([Environment]::GetFolderPath('Startup')) 'PC Remote.lnk'), (Join-Path ([Environment]::GetFolderPath('Programs')) 'PC Remote koppeln.lnk')
Start-Sleep 1
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue (Join-Path $env:LOCALAPPDATA 'PCRemote')
Write-Host 'PC Remote wurde vollstaendig entfernt. Alle gekoppelten Handys haben keinen Zugriff mehr.' -ForegroundColor Green
Read-Host 'Enter zum Schliessen'
