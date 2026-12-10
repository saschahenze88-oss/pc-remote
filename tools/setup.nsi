; PC Remote - Ein-Klick-Installer (Windows). Gebaut mit NSIS: makensis -DVERSION=x -DSRC=<server-Ordner> -DOUT=<exe> tools/setup.nsi
Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
Name "PC Remote ${VERSION}"
OutFile "${OUT}"
RequestExecutionLevel admin
InstallButtonText "Installieren"
BrandingText "PC Remote ${VERSION}"
ShowInstDetails show
!define MUI_ICON "${NSISDIR}\Contrib\Graphics\Icons\modern-install.ico"
!define MUI_WELCOMEPAGE_TITLE "PC Remote installieren"
!define MUI_WELCOMEPAGE_TEXT "Mit einem Klick auf $\"Installieren$\" wird alles eingerichtet: eigenes Python, Programm, Sicherheit (Firewall nur fuer dein Heimnetz) und Autostart.$\r$\n$\r$\nDas dauert ein paar Minuten und braucht Internet. Danach oeffnet sich die Seite mit dem QR-Code zum Koppeln mit dem Handy."
!define MUI_FINISHPAGE_TITLE "Fertig!"
!define MUI_FINISHPAGE_TEXT "PC Remote laeuft jetzt. Auf der Seite im Browser scannst du den QR-Code mit der Handy-App.$\r$\n$\r$\nSpaeter ein weiteres Handy koppeln: Startmenue -> $\"PC Remote koppeln$\"."
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "Kopplungsseite jetzt oeffnen"
!define MUI_FINISHPAGE_RUN_FUNCTION OpenSetup
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "German"

Function OpenSetup
  ExecShell "open" "http://localhost:8766/setup"
FunctionEnd

Section
  SetOutPath "$TEMP\PCRemote-Setup"
  RMDir /r "$TEMP\PCRemote-Setup"
  File /r /x __pycache__ /x config.json /x cert.pem /x key.pem /x server.log /x *.apk "${SRC}\*.*"
  DetailPrint "Starte Installation (Admin-Rechte sind schon da)..."
  nsExec::ExecToLog 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$TEMP\PCRemote-Setup\install.ps1" -Elevated -From "$LOCALAPPDATA\PCRemote"'
  Pop $0
  RMDir /r "$TEMP\PCRemote-Setup"
  ${If} $0 != 0
    MessageBox MB_ICONSTOP "Die Installation ist fehlgeschlagen. Details: C:\ProgramData\PCRemote\install.log"
    Abort "Installation fehlgeschlagen"
  ${EndIf}
SectionEnd
