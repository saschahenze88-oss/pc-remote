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

## Wichtig
- Signaturschlüssel liegen ausschließlich als GitHub-Secrets vor (`ANDROID_KEYSTORE_B64`, `KEYSTORE_PASS`, `UPDATE_SIGNING_KEY`). Nie ins Repo schreiben.
- Lokal bauen/testen: `bash tools/build.sh` (braucht die Schlüssel als Umgebungsvariablen) – für Tests reicht meist `python3 server/server.py` + Playwright gegen `server/web/`.
- `UPDATE_PUBKEY` nie ändern, sonst nehmen installierte PCs keine Updates mehr an.
- Sicherheit beibehalten: TLS + Zertifikats-Pinning, Kopplung nur über Freigabe am PC, nur LAN-Zugriff.
