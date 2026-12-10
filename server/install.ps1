# PC Remote - Installation (fuer PC und Laptop)
$ErrorActionPreference = 'Stop'
$Src = Split-Path -Parent $MyInvocation.MyCommand.Path
$Dst = Join-Path $env:LOCALAPPDATA 'PCRemote'
Write-Host ''
Write-Host '=== PC Remote wird installiert ===' -ForegroundColor Cyan

function Find-Python {
  $cands = @()
  foreach ($n in 'py','python') { $c = Get-Command $n -ErrorAction SilentlyContinue; if ($c) { $cands += $c.Source } }
  $cands += Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | ForEach-Object FullName
  $cands += Get-ChildItem "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue | ForEach-Object FullName
  foreach ($c in $cands) {
    if ($c -like '*WindowsApps*') { continue }
    try {
      $exe = & $c -c "import sys; print(sys.executable) if sys.version_info >= (3,9) else None" 2>$null
      if ($LASTEXITCODE -eq 0 -and $exe) { return $exe.Trim() }
    } catch {}
  }
  return $null
}

# 1) Python
$py = Find-Python
if (-not $py) {
  Write-Host '[1/5] Python fehlt - wird installiert (dauert 1-2 Minuten)...' -ForegroundColor Yellow
  winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Host
  $py = Find-Python
  if (-not $py) { Write-Host 'Python konnte nicht installiert werden. Bitte von python.org installieren und install.bat erneut starten.' -ForegroundColor Red; exit 1 }
} else { Write-Host "[1/5] Python gefunden: $py" }
$pyw = Join-Path (Split-Path $py) 'pythonw.exe'

# 2) Laufende Instanz stoppen und Dateien kopieren
Stop-ScheduledTask -TaskName 'PC Remote' -ErrorAction SilentlyContinue
Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -like '*PCRemote*server.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Write-Host "[2/5] Kopiere Programm nach $Dst"
New-Item -ItemType Directory -Force -Path $Dst | Out-Null
Copy-Item -Recurse -Force (Join-Path $Src 'web') $Dst
Copy-Item -Force (Join-Path $Src 'server.py'), (Join-Path $Src 'requirements.txt'), (Join-Path $Src 'VERSION') $Dst -ErrorAction SilentlyContinue
$apk = Join-Path $Src 'PCRemote.apk'; if (Test-Path $apk) { Copy-Item -Force $apk $Dst }

# 3) Pakete
Write-Host '[3/5] Installiere Python-Pakete...'
& $py -m pip install --disable-pip-version-check -q -r (Join-Path $Dst 'requirements.txt')
if ($LASTEXITCODE -ne 0) { Write-Host 'Paketinstallation fehlgeschlagen (Internet?).' -ForegroundColor Red; exit 1 }

# 4) Admin-Teil: Firewall (nur Heimnetz) + Autostart mit vollen Rechten
Write-Host '[4/5] Sicherheit & Autostart einrichten (bitte Admin-Abfrage mit JA bestaetigen)...'
$me = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$adm = Join-Path $env:TEMP 'pcremote-admin.ps1'
@"
`$ErrorActionPreference = 'Continue'
Get-NetFirewallRule -DisplayName 'PC Remote*' -ErrorAction SilentlyContinue | Remove-NetFirewallRule
New-NetFirewallRule -DisplayName 'PC Remote (nur Heimnetz)' -Direction Inbound -Protocol TCP -LocalPort 8765 -RemoteAddress LocalSubnet -Action Allow -Profile Any | Out-Null
New-NetFirewallRule -DisplayName 'PC Remote (pythonw)' -Direction Inbound -Program '$pyw' -RemoteAddress LocalSubnet -Action Allow -Profile Any | Out-Null
New-NetFirewallRule -DisplayName 'PC Remote (python)' -Direction Inbound -Program '$py' -RemoteAddress LocalSubnet -Action Allow -Profile Any | Out-Null
`$act = New-ScheduledTaskAction -Execute '$pyw' -Argument '"$Dst\server.py"' -WorkingDirectory '$Dst'
`$trg = New-ScheduledTaskTrigger -AtLogOn -User '$me'
`$prn = New-ScheduledTaskPrincipal -UserId '$me' -LogonType Interactive -RunLevel Highest
`$set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Seconds 0) -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName 'PC Remote' -Action `$act -Trigger `$trg -Principal `$prn -Settings `$set -Force | Out-Null
'ok' | Set-Content (Join-Path '$Dst' 'admin.ok')
"@ | Set-Content -Encoding UTF8 $adm
Remove-Item (Join-Path $Dst 'admin.ok') -ErrorAction SilentlyContinue
try { Start-Process powershell -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',$adm } catch {}
Remove-Item $adm -ErrorAction SilentlyContinue
$admin = Test-Path (Join-Path $Dst 'admin.ok')

# 5) Starten + Startmenue-Eintraege
Write-Host '[5/5] Starte PC Remote...'
$startup = Join-Path ([Environment]::GetFolderPath('Startup')) 'PC Remote.lnk'
$ws = New-Object -ComObject WScript.Shell
if ($admin) {
  Remove-Item $startup -ErrorAction SilentlyContinue
  Start-ScheduledTask -TaskName 'PC Remote'
} else {
  Write-Host 'Ohne Admin-Rechte: einige Schalter (Kamera ganz aus, Firewall) sind eingeschraenkt.' -ForegroundColor Yellow
  $s = $ws.CreateShortcut($startup); $s.TargetPath = $pyw; $s.Arguments = '"' + (Join-Path $Dst 'server.py') + '"'; $s.WorkingDirectory = $Dst; $s.Save()
  Start-Process -FilePath $pyw -ArgumentList ('"' + (Join-Path $Dst 'server.py') + '"') -WorkingDirectory $Dst
}
$menu = Join-Path ([Environment]::GetFolderPath('Programs')) 'PC Remote koppeln.lnk'
$s = $ws.CreateShortcut($menu); $s.TargetPath = 'http://localhost:8766/setup'; $s.Save()
Start-Sleep 4
Start-Process 'http://localhost:8766/setup'

Write-Host ''
Write-Host 'Fertig! Im Browser oeffnet sich gleich die Einrichtungsseite mit QR-Code und PIN.' -ForegroundColor Green
Write-Host 'Neues Handy koppeln: Startmenue -> "PC Remote koppeln" (Kopplung ist dann 10 Minuten offen).'
Write-Host ''
