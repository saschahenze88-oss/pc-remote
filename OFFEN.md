# PC Remote – offene Punkte (Stand: Version 2.14.0)

Zuletzt bewusst pausiert vom Nutzer: "Lege das erst mal alles ab und speicher es".

## Fertig und veröffentlicht
PC-Steuerung, Zuhause (Samsung/LG/Android TV/Roku/Roomba/Hue/Shelly/Tasmota/WLED, Infrarot mit Datenbank und automatischer Suche), Bluetooth (Govee, SwitchBot), Controller/Tastatur-Modus, Automationen, 11 Sprachen, TV-Anbieter (GigaTV, MagentaTV, Sky Q, waipu.tv), Kaffeemaschine an Shelly-/Tasmota-Steckdose, Ein-Klick-Installer PCRemote-Setup.exe (auf echtem Windows bestätigt: läuft).

## Offen / noch zu klären
1. **PC einschalten (Wake-on-LAN)** klappt bei dem Nutzer nicht. Mögliche Ursachen: PC per WLAN, `wol-einrichten.bat` nicht ausgeführt, BIOS "Wake on LAN"/"Power On By PCI-E" aus, ErP an. Alternative: PC an Shelly-Steckdose + BIOS "Restore on AC Power Loss = Power On". Idee: Funktion "PC über Steckdose einschalten". Offene Fragen an den Nutzer: LAN-Kabel oder WLAN? Mainboard (ASUS ROG)? Shelly vorhanden?
2. **De'Longhi Prima Donna Soul** (und andere Kaffeevollautomaten) werden nicht gefunden. Soul ist vermutlich ein WLAN-Modell; Bluetooth-Projekt: github.com/Arbuzov/home_assistant_delonghi_primadonna (getestet mit Elite, nicht Soul); Soul-Hinweis: github.com/miditkl/cremalink-ha (nicht geprüft). Plan: Prüf-Modus "Geräte im WLAN untersuchen" (zeigt Name/offene Anschlüsse/mDNS), dann gezielt bauen.
3. **Thermomix** (hat WLAN, aber nur Vorwerk-Cloud/Cookidoo, keine bekannte offene lokale Schnittstelle): mit demselben Prüf-Modus nachsehen. Nie an eine Steckdose hängen.
4. **PlayStation**: nur Bluetooth-Controller-Modus (Sony lässt meist nur Original-Controller zu) + manuelles Hinzufügen per IP. Offen: was genau beim Nutzer passiert (gefunden? Meldung?). Einschalten aus Ruhemodus nur mit Sonys Anmeldung.
5. **Infrarot GigaTV Home** (Part 50007, DE-3330): keine fertigen Codes in der Datenbank; Nutzer hatte bei der automatischen Suche 2 Reaktionen, App war zu langsam (seit 2.13.1: 2,2 s pro Marke, 4 Kandidaten). Rückmeldung zum Ergebnis steht aus.
6. **Allgemeine Rückmeldung des Nutzers: "Die App ist noch kacke"**. Vieles nur am Computer getestet, nicht auf echten Geräten. Vor neuen Funktionen: die 2–3 wichtigsten Probleme beim Nutzer klären und auf echter Hardware prüfen.

## Spätere Ideen
- Widgets für den Startbildschirm
- Matter
- Cloud-Anbindung Roborock/Ecovacs/Dreame/Tuya
- Sprachsteuerung mit Claude-API (sprachunabhängig; API-Schlüssel nur über request_credential, nie im Chat)
- Übersetzungen von Muttersprachlern prüfen lassen (Swahili, Hindi, Arabisch)
- iOS erst mit Entwicklerkonto
- Installer-Signierung (Code-Signing-Zertifikat) gegen die Windows-Warnung

## Nicht auf echter Hardware getestet
Zuhause-Treiber, Bluetooth HID/BLE, Hintergrund-Automationen (Honor-Akkuoptimierung!), Infrarot, Kaffeemaschine/Steckdose, TV-Anbieter, alle Übersetzungen durch Muttersprachler.
