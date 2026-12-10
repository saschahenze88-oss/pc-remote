# PC Remote - Installation (fuer PC und Laptop)
#
# Sicher installiert: Programm + eigenes Python in "C:\Program Files\PCRemote",
# Daten (Schluessel, gekoppelte Geraete, Protokoll) in "C:\ProgramData\PCRemote".
# Beide Ordner koennen nur Administratoren aendern - so kann kein anderes Programm
# PC Remote manipulieren und sich darueber Admin-Rechte holen.
#
#   install.bat                      -> normale Installation (fragt einmal nach Admin-Rechten)
#   install.ps1 -Migrate -From <alt> -User <Konto>   -> automatischer Umzug einer alten Installation
param([switch]$Elevated, [switch]$Migrate, [string]$From = '', [string]$User = '')
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$Src = Split-Path -Parent $MyInvocation.MyCommand.Path

$PF = $env:ProgramW6432
if (-not $PF) { $PF = $env:ProgramFiles }
$App = Join-Path $PF 'PCRemote'
$Data = Join-Path $env:ProgramData 'PCRemote'
$PyDir = Join-Path $App 'python'
$Py = Join-Path $PyDir 'python.exe'
$Pyw = Join-Path $PyDir 'pythonw.exe'
$PyVer = '3.12.10'
$PyZipUrl = "https://www.python.org/ftp/python/$PyVer/python-$PyVer-embed-amd64.zip"
$PipWhl = 'pip-26.3.1-py3-none-any.whl'
$PipUrl = 'https://files.pythonhosted.org/packages/81/58/267b69da183283de67d6f1567dca30b7725f556a5a96451a096e426097e4/pip-26.3.1-py3-none-any.whl'
$PipSha = '5A08F47025D7D2502CA1434017098BA9AD26AB253CBFDE8065AA4ACCC0D22AFB'
$CommonMenu = Join-Path $env:ProgramData 'Microsoft\Windows\Start Menu\Programs'

# ------------------------------------------------------------------ Teil 1: als normaler Benutzer
if (-not $Elevated -and -not $Migrate) {
  Write-Host ''
  Write-Host '=== PC Remote wird installiert ===' -ForegroundColor Cyan
  Write-Host 'Bitte die Admin-Abfrage gleich mit JA bestaetigen.' -ForegroundColor Yellow
  $me = [Security.Principal.WindowsIdentity]::GetCurrent().Name
  $old = Join-Path $env:LOCALAPPDATA 'PCRemote'
  $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"", '-Elevated', '-From', "`"$old`"", '-User', "`"$me`"")
  try {
    $p = Start-Process powershell -Verb RunAs -Wait -PassThru -ArgumentList $argList
  } catch {
    Write-Host 'Ohne Admin-Rechte kann PC Remote nicht sicher installiert werden. Bitte install.bat erneut starten und JA waehlen.' -ForegroundColor Red
    exit 1
  }
  if ($p.ExitCode -ne 0) {
    Write-Host "Installation fehlgeschlagen. Details stehen in $Data\install.log" -ForegroundColor Red
    exit 1
  }
  # alte Verknuepfungen des Benutzers entfernen (jetzt fuer alle Benutzer im Startmenue)
  Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path ([Environment]::GetFolderPath('Startup')) 'PC Remote.lnk')
  Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path ([Environment]::GetFolderPath('Programs')) 'PC Remote koppeln.lnk')
  Start-Process 'http://localhost:8766/setup'
  Write-Host ''
  Write-Host 'Fertig! Im Browser oeffnet sich gleich die Einrichtungsseite mit QR-Code und PIN.' -ForegroundColor Green
  Write-Host 'Neues Handy koppeln: Startmenue -> "PC Remote koppeln" (Kopplung ist dann 10 Minuten offen).'
  Write-Host 'Was gemacht wurde: Startmenue -> "PC Remote Protokoll".'
  Write-Host ''
  exit 0
}

# ------------------------------------------------------------------ Teil 2: mit Admin-Rechten
New-Item -ItemType Directory -Force -Path $Data | Out-Null
# Datenordner: nur SYSTEM und Administratoren (enthaelt den privaten Schluessel)
& icacls.exe $Data /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' | Out-Null
try { Start-Transcript -Path (Join-Path $Data 'install.log') -Force | Out-Null } catch {}

function Step($t) { Write-Host $t -ForegroundColor Cyan }

function Test-Signed($file) {
  $s = Get-AuthenticodeSignature $file
  if ($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject -notlike '*Python Software Foundation*') {
    throw "Signatur ungueltig: $file"
  }
}

function Wait-Port([int]$seconds) {
  $end = (Get-Date).AddSeconds($seconds)
  while ((Get-Date) -lt $end) {
    try {
      $c = New-Object Net.Sockets.TcpClient
      $c.Connect('127.0.0.1', 8765)
      $c.Close()
      return $true
    } catch { Start-Sleep -Seconds 2 }
  }
  return $false
}

if (-not $User) { $User = [Security.Principal.WindowsIdentity]::GetCurrent().Name }
$oldTask = $null
try { $oldTask = Export-ScheduledTask -TaskName 'PC Remote' -ErrorAction Stop } catch {}

try {
  [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

  # 1) eigenes Python im geschuetzten Programmordner
  New-Item -ItemType Directory -Force -Path $App | Out-Null
  $havePy = $false
  if (Test-Path $Py) {
    try { $havePy = ((& $Py -c "import sys, pip; print(sys.version_info >= (3, 10))" 2>$null) -eq 'True') } catch {}
  }
  if (-not $havePy) {
    Step '[1/5] Lade Python (eigene, geschuetzte Kopie)...'
    $zip = Join-Path $Data 'python.zip'
    Invoke-WebRequest -Uri $PyZipUrl -OutFile $zip -UseBasicParsing
    if (Test-Path $PyDir) { Remove-Item -Recurse -Force $PyDir }
    Expand-Archive -Path $zip -DestinationPath $PyDir -Force
    Remove-Item -Force $zip
    foreach ($f in 'python.exe', 'pythonw.exe', 'python312.dll') { Test-Signed (Join-Path $PyDir $f) }
    # Pakete erlauben (site-packages einschalten)
    $pth = Get-ChildItem $PyDir -Filter 'python3*._pth' | Select-Object -First 1
    Set-Content -Encoding ASCII -Path $pth.FullName -Value @('python312.zip', '.', 'Lib\site-packages', 'import site')
    $whl = Join-Path $Data $PipWhl
    Invoke-WebRequest -Uri $PipUrl -OutFile $whl -UseBasicParsing
    if ((Get-FileHash -Algorithm SHA256 $whl).Hash -ne $PipSha) { throw 'pip: Pruefsumme falsch' }
    # pip ist ein ZIP: direkt nach Lib\site-packages entpacken (der alte Weg "pip installiert pip" wird von neuem pip abgelehnt)
    $sp = Join-Path $PyDir 'Lib\site-packages'
    New-Item -ItemType Directory -Force -Path $sp | Out-Null
    $whlZip = Join-Path $Data 'pip.zip'
    Copy-Item -Force $whl $whlZip
    Expand-Archive -Path $whlZip -DestinationPath $sp -Force
    Remove-Item -Force $whlZip
    & $Py -m pip --version | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'pip konnte nicht eingerichtet werden' }
    Remove-Item -Force $whl
  } else { Step '[1/5] Python ist schon da' }

  # 2) alte Instanz stoppen, Programm kopieren
  Step "[2/5] Kopiere Programm nach $App"
  if (-not $Migrate) { Stop-ScheduledTask -TaskName 'PC Remote' -ErrorAction SilentlyContinue }
  Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -like '*PCRemote*server.py*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
  Start-Sleep -Seconds 1
  $skip = @('python', '_backup', '_update', '__pycache__', 'config.json', 'cert.pem', 'key.pem', 'server.log',
            'protokoll.jsonl', 'events.json', 'update_pending.json', 'update_ok', 'admin.ok')
  if ((Resolve-Path $Src).Path.TrimEnd('\') -ne $App.TrimEnd('\')) {
    if (Test-Path (Join-Path $App 'web')) { Remove-Item -Recurse -Force (Join-Path $App 'web') }
    Get-ChildItem $Src | Where-Object { $skip -notcontains $_.Name } | Copy-Item -Destination $App -Recurse -Force
  }

  # Daten der alten Installation uebernehmen (gekoppelte Handys bleiben gekoppelt)
  if ($From -and (Test-Path $From)) {
    foreach ($f in 'config.json', 'cert.pem', 'key.pem', 'protokoll.jsonl', 'events.json') {
      $s = Join-Path $From $f
      $d = Join-Path $Data $f
      if ((Test-Path $s) -and -not (Test-Path $d)) { Copy-Item -Force $s $d }
    }
  }

  # 3) Pakete (im geschuetzten Python)
  Step '[3/5] Installiere Python-Pakete (dauert einige Minuten)...'
  # Einige Pakete (pyautogui & Co.) gibt es nur als Quelltext: dafuer setuptools bereitstellen und ohne isolierte Bauumgebung installieren
  & $Py -m pip install --disable-pip-version-check --no-warn-script-location -q setuptools wheel
  if ($LASTEXITCODE -ne 0) { throw 'setuptools konnte nicht installiert werden (Internet?)' }
  & $Py -m pip install --disable-pip-version-check --no-warn-script-location --no-build-isolation -q -r (Join-Path $App 'requirements.txt')
  if ($LASTEXITCODE -ne 0) { throw 'Paketinstallation fehlgeschlagen (Internet?)' }

  # 4) Firewall (nur Heimnetz + Tailscale) und Autostart mit vollen Rechten
  Step '[4/5] Sicherheit & Autostart einrichten...'
  Get-NetFirewallRule -DisplayName 'PC Remote*' -ErrorAction SilentlyContinue | Remove-NetFirewallRule
  $remote = @('LocalSubnet', '100.64.0.0/10')
  New-NetFirewallRule -DisplayName 'PC Remote (nur Heimnetz)' -Direction Inbound -Protocol TCP -LocalPort 8765 -RemoteAddress $remote -Action Allow -Profile Any | Out-Null
  New-NetFirewallRule -DisplayName 'PC Remote (pythonw)' -Direction Inbound -Program $Pyw -RemoteAddress $remote -Action Allow -Profile Any | Out-Null
  New-NetFirewallRule -DisplayName 'PC Remote (python)' -Direction Inbound -Program $Py -RemoteAddress $remote -Action Allow -Profile Any | Out-Null
  $act = New-ScheduledTaskAction -Execute $Pyw -Argument "`"$App\server.py`" --data `"$Data`"" -WorkingDirectory $App
  $trg = New-ScheduledTaskTrigger -AtLogOn -User $User
  $prn = New-ScheduledTaskPrincipal -UserId $User -LogonType Interactive -RunLevel Highest
  $set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Seconds 0) -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew
  Register-ScheduledTask -TaskName 'PC Remote' -Action $act -Trigger $trg -Principal $prn -Settings $set -Force | Out-Null

  # Startmenue (fuer alle Benutzer)
  Set-Content -Encoding ASCII -Path (Join-Path $CommonMenu 'PC Remote koppeln.url') -Value @('[InternetShortcut]', 'URL=http://localhost:8766/setup')
  Set-Content -Encoding ASCII -Path (Join-Path $CommonMenu 'PC Remote Protokoll.url') -Value @('[InternetShortcut]', 'URL=http://localhost:8766/protokoll')

  # 5) Starten und pruefen
  Step '[5/5] Starte PC Remote...'
  Start-ScheduledTask -TaskName 'PC Remote'
  if (-not (Wait-Port 120)) { throw 'PC Remote startet nicht (Port 8765 antwortet nicht)' }

  # Aufraeumen: alte, ungeschuetzte Installation entfernen
  if ($From -and (Test-Path $From) -and ($From -like '*\AppData\Local\PCRemote')) {
    $profileDir = Split-Path (Split-Path (Split-Path $From))
    Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $profileDir 'AppData\Roaming\Microsoft\Windows\Start Menu\Programs\PC Remote koppeln.lnk')
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $From
  }
  Write-Host 'Installation erfolgreich.' -ForegroundColor Green
  $code = 0
} catch {
  Write-Host "FEHLER: $_" -ForegroundColor Red
  $code = 1
  if ($Migrate -and $oldTask) {
    # Umzug hat nicht geklappt -> alte Installation wieder starten
    Write-Host 'Stelle die alte Installation wieder her...'
    try {
      Get-NetFirewallRule -DisplayName 'PC Remote*' -ErrorAction SilentlyContinue | Remove-NetFirewallRule
      New-NetFirewallRule -DisplayName 'PC Remote (nur Heimnetz)' -Direction Inbound -Protocol TCP -LocalPort 8765 -RemoteAddress @('LocalSubnet', '100.64.0.0/10') -Action Allow -Profile Any | Out-Null
      Register-ScheduledTask -TaskName 'PC Remote' -Xml $oldTask -Force | Out-Null
      Start-ScheduledTask -TaskName 'PC Remote'
    } catch { Write-Host "Wiederherstellung: $_" }
  }
}

if ($Migrate) {
  Unregister-ScheduledTask -TaskName 'PC Remote Umzug' -Confirm:$false -ErrorAction SilentlyContinue
  if ($Src -like '*\PCRemote-Setup') { Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $Src }
}
try { Stop-Transcript | Out-Null } catch {}
exit $code
