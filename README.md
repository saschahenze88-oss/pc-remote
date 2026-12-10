# PC Remote

PC und Laptop (Windows) sicher vom Android-Handy steuern: Bildschirm, Schalter, Aktivität, Dateien, Kamera, Ton, Terminal.

## Installation
1. **Handy:** `PCRemote.apk` aus dem [neuesten Release](../../releases/latest) installieren.
2. **PC/Laptop:** `PCRemote-Installation.zip` laden, entpacken, `install.bat` doppelklicken.
3. In der App: Geräte → + → Im WLAN suchen → PIN eingeben → Sicherheitscode vergleichen.

## Updates (automatisch)
- PCs prüfen alle 6 Stunden auf ein neues Release, prüfen die **Ed25519-Signatur** von `manifest.json` und die SHA-256-Prüfsummen und aktualisieren sich selbst.
- Die App übernimmt neue Oberflächen über den gesicherten Tunnel vom eigenen PC. Bei Änderungen am App-Kern fragt sie „Update installieren?“.

## Neue Version veröffentlichen
1. Änderungen machen, `VERSION` hochzählen (bei Änderungen in `android/` auch `android/VERSION_CODE`), `NOTES.md` anpassen.
2. Auf `main` pushen – GitHub Actions baut, signiert und veröffentlicht.

Benötigte Repository-Secrets: `ANDROID_KEYSTORE_B64`, `KEYSTORE_PASS`, `UPDATE_SIGNING_KEY`.

## Aufbau
- `server/` – Windows-Server (Python, aiohttp, TLS), Weboberfläche `server/web/`, Installer
- `android/` – Android-App (WebView + TLS-Tunnel mit Zertifikats-Pinning)
- `tools/` – Build und Signatur
