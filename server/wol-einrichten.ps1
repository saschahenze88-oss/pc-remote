# Wake-on-LAN vorbereiten (nur auf dem Geraet, das per Handy EINGESCHALTET werden soll, meist der PC)
$id = [Security.Principal.WindowsIdentity]::GetCurrent()
if (-not ([Security.Principal.WindowsPrincipal]$id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
  Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',"`"$PSCommandPath`""
  exit
}
Write-Host '=== Wake-on-LAN einrichten ===' -ForegroundColor Cyan
# Schnellstart aus: sonst reagiert der PC nach dem Herunterfahren oft nicht auf das Signal
reg add "HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Power" /v HiberbootEnabled /t REG_DWORD /d 0 /f | Out-Null
Write-Host 'Windows-Schnellstart deaktiviert.'
foreach ($a in Get-NetAdapter -Physical) {
  Write-Host ("Netzwerkkarte: {0}  MAC: {1}  Status: {2}" -f $a.InterfaceDescription, $a.MacAddress, $a.Status)
  foreach ($k in '*WakeOnMagicPacket','S5WakeOnLan','WakeOnLink','*ModernStandbyWoLMagicPacket','EnablePME') {
    try { Set-NetAdapterAdvancedProperty -Name $a.Name -RegistryKeyword $k -RegistryValue 1 -ErrorAction Stop; Write-Host "   $k = an" } catch {}
  }
  try { Set-NetAdapterPowerManagement -Name $a.Name -WakeOnMagicPacket Enabled -ErrorAction Stop; Write-Host '   Energieverwaltung: Magic Packet erlaubt' } catch {}
  powercfg /deviceenablewake "$($a.InterfaceDescription)" 2>$null | Out-Null
}
Write-Host ''
Write-Host 'WICHTIG:' -ForegroundColor Yellow
Write-Host ' - Wake-on-LAN klappt zuverlaessig nur mit LAN-Kabel, kaum ueber WLAN.'
Write-Host ' - Im BIOS/UEFI muss "Wake on LAN" bzw. "Power On By PCI-E" aktiviert sein'
Write-Host '   (beim Start Entf/F2 druecken, meist unter Power/APM, "ErP" ausschalten).'
Write-Host ' - Nach dem Neustart den PC einmal normal herunterfahren und dann vom Handy testen.'
Read-Host 'Enter zum Schliessen'
