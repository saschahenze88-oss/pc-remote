# PC Remote – Hinweise für Claude

Nutzer: spricht Deutsch, kein Entwickler. Antworten einfach und auf Deutsch halten.

## Neue Version veröffentlichen
1. Änderungen in `server/` (Windows-Server + Web-Oberfläche in `server/web/`) bzw. `android/` (App-Kern) machen.
2. `VERSION` hochzählen (z. B. 2.2.1 → 2.2.2). Bei Änderungen in `android/` zusätzlich `android/VERSION_CODE` um 1 erhöhen.
3. `NOTES.md` mit 1–2 Sätzen für den Nutzer füllen (erscheint in der App).
4. Auf `main` pushen. GitHub Actions (`.github/workflows/release.yml`) baut, signiert und veröffentlicht automatisch.
   Ohne neue `VERSION` passiert nichts.

## So kommen Updates an
- PCs prüfen alle 6 Std. `releases/latest/download/manifest.json`, prüfen die Ed25519-Signatur (Public Key in `server/server.py`, `UPDATE_PUBKEY`) und installieren sich selbst.
- Die App lädt neue Oberflächen vom eigenen PC (`/webbundle.zip`) über den TLS-Tunnel. Bei neuem `VERSION_CODE` bietet sie das APK-Update an.
- Nur Web-/Server-Änderungen → kein App-Update nötig (bevorzugen).

## Aufbau auf dem PC (ab 2.3)
- Programm + eigenes Python (embeddable) in `C:\Program Files\PCRemote`, Daten (config.json, cert/key, protokoll.jsonl, events.json, server.log) in `C:\ProgramData\PCRemote` (nur Admins). Start: `pythonw server.py --data <Datenordner>`.
- Alte Installationen in `%LOCALAPPDATA%\PCRemote` ziehen nach dem Update automatisch um (`maybe_migrate` → `install.ps1 -Migrate`, als SYSTEM-Aufgabe, mit Rückfall).
- Update-Notbremse: `handoff()` startet die neue Version und wartet auf `update_ok`; sonst `_backup` zurück + `bad_version`.

## Zuhause (ab 2.4)
- `server/web/home.js`: Smart-Home direkt vom Handy (Treiber Samsung/LG/Android TV/Roku/Roomba/Hue/Shelly/Tasmota/WLED + Infrarot). Native Bausteine in `android/.../HomeNet.java` (Sockets, HTTP, UDP, mDNS, IR, Client-Zertifikat) – nur Ziele im eigenen Netz.
- IR-Datenbank `server/web/ir/*.json` wird mit `tools/ir_build.py` aus Flipper-IRDB (CC0) erzeugt.

## Wichtig
- Beim lokalen Testen `server.py` NIE ohne `--data <Testordner>` aus dem Repo starten. Ohne VERSION-Datei (0.0.0) ist Auto-Update aus – sonst überschreibt der Server das Repo mit dem letzten Release.
- Signaturschlüssel liegen ausschließlich als GitHub-Secrets vor (`ANDROID_KEYSTORE_B64`, `KEYSTORE_PASS`, `UPDATE_SIGNING_KEY`). Nie ins Repo schreiben.
- Lokal bauen/testen: `bash tools/build.sh` (braucht die Schlüssel als Umgebungsvariablen) – für Tests reicht meist `python3 server/server.py --data /tmp/test` (am besten aus einer Kopie des Ordners) + Playwright gegen `server/web/`.
- `UPDATE_PUBKEY` nie ändern, sonst nehmen installierte PCs keine Updates mehr an.
- Sicherheit beibehalten: TLS + Zertifikats-Pinning, Kopplung nur über Freigabe am PC, nur Heimnetz + Tailscale (100.64.0.0/10). Gefährliche Aktionen in der App über `guard()` (Fingerabdruck).

## App-Updates ohne PC (ab 2.6)
- Jedes Release enthält `webbundle.zip` (Oberfläche). Die App (`startUiUpdate` in MainActivity) lädt `manifest.json` + `manifest.sig`, prüft die Ed25519-Signatur selbst (`Ed25519.java`, Schlüssel = `UPDATE_PUBKEY`), vergleicht `web_sha256` und aktiviert die Oberfläche. `web_needs_apk` = VERSION_CODE des Releases: ist die installierte App älter, wird nur das APK-Update angeboten.
- Wer neue Handy-Funktionen (Native-Brücke) braucht, MUSS `android/VERSION_CODE` erhöhen.

## Controller / Tastatur (ab 2.7)
- Das Handy kann sich per Bluetooth-HID (`HidPad.java`, `BluetoothHidDevice`, Android 9+) als Tastatur/Gamepad/Medientasten ausgeben. Oberfläche in `home.js` (`Hid`, `KB`, `Pad`, `showMode`). Typ-Erkennung `typeOf(d)`: Konsole → Controller, TV → Fernbedienung, umschaltbar. PlayStation-Suche per DDP (UDP 987/9302). Auf echter Hardware noch ungetestet.

## Automationen (ab 2.8)
- `server/web/auto.js` (Regeln in `localStorage.autos`, Oberfläche unter Zuhause) + `bg.html` (unsichtbare Seite für den Hintergrund). Der Wecker (`AutoService.schedule`, AlarmManager) startet `AutoService`; der lädt `bg.html` in einer WebView mit der schmalen `HomeBridge` (nur Heimnetz-Geräte), führt `Auto.runDue()` aus, meldet das Ergebnis und beendet sich. `HomeNet` arbeitet über das Interface `Host` (MainActivity oder AutoService). Aktionen pro Gerät: `Home.actionsOf/act` in home.js.
- Verpasste Zeitpläne werden bis 30 Min. später nachgeholt (auch nach Neustart, `AutoService$Alarm` auf BOOT_COMPLETED). Auf echten Handys noch ungetestet (Akku-Optimierung kann Wecker bremsen).

## Sprachen (ab 2.9)
- Ausgangssprache der Texte im Code ist Deutsch. `server/web/i18n.js` übersetzt die Oberfläche zur Laufzeit (Text, placeholder, title; auch später erzeugte Texte per MutationObserver) mit Wörterbüchern `server/web/lang/<code>.js` (`window.I18N_DICT = {"deutscher Text": "Übersetzung"}`; Platzhalter `{1}`, `{2}`; `__prefix` = Textanfänge). `lang/_list.js` listet die vorhandenen Sprachen (`I18N_AVAIL`). Unbekannte Handysprache → Englisch, fehlender Eintrag → Deutsch.
- Neue deutsche Texte im Code: Text im Wörterbuch jeder Sprache ergänzen. Dynamisch zusammengesetzte Texte (`'a' + x`) werden NICHT erkannt – lieber als ganzer Satz mit Platzhalter schreiben oder `I18N.t()` benutzen.
- Neue Sprache = nur Wörterbuch + Eintrag in `_list.js` (UI-Update, kein APK nötig). Sprachbefehle (Parser in app.js) und Android-/PC-Server-Meldungen sind noch deutsch.

## Windows-Installer (2.12)
- `tools/setup.nsi` (NSIS, wird in `tools/build.sh` gebaut, CI installiert `nsis`) → `PCRemote-Setup.exe` im Release. Packt den server-Ordner, startet als Admin `install.ps1 -Elevated -From %LOCALAPPDATA%\PCRemote` mit Anzeige des Logs, öffnet danach `http://localhost:8766/setup`.
- Nicht signiert (SmartScreen-Warnung möglich). Nicht auf echtem Windows getestet; install.ps1 selbst ist unverändert.

## Infrarot automatisch finden (2.13)
- `autoFind`/`autoConfirm` in home.js: Infrarot hat keinen Rückkanal, daher sendet die App das Ein/Aus-Signal jeder Marke nacheinander (2,2 s Abstand), der Nutzer meldet die Reaktion, die letzten 4 Signale werden einzeln bestätigt, dann wird das Gerät benannt und gespeichert. UI-only, nicht auf echter Hardware getestet.

## Kaffeemaschine (2.14)
- `drivers.coffee` in home.js: Gerät = Verweis (`plug`, `ch`) auf eine Shelly-/Tasmota-Steckdose; eigenes Layout (Kaffee kochen, Auto-Aus 15–60 Min per `toggle_after`/`timer` der Shelly-Steckdose, nur Shelly), Automations-Aktionen `on`, `on15/30/60`, `off`. Vollautomaten mit eigener App (Jura, De'Longhi, Thermomix …) sind NICHT unterstützt (kein offener Zugang). PlayStation: nur Bluetooth-Controller-Modus + manuelles Hinzufügen per IP, Sony erlaubt nichts weiter.

## 3D-Druck (automatisch)
- Schickt der Nutzer ein Foto/Bild oder möchte er etwas Physisches haben, bauen, reparieren oder drucken: sofort den Agenten `3d-druck-meister` (`.claude/agents/`) einsetzen, ohne dass der Nutzer ihn nennen muss. Ergebnis in `3d-druck/<projekt>/`. Nur eigene, lizenzfreie Designs; Setup bei Bedarf `bash 3d-druck/setup.sh`.
