#!/usr/bin/env bash
# Baut alles fuer ein Release: Handy-App (APK), PC-Paket, signiertes Update-Manifest.
# Benoetigt: java (17+), python3 mit "cryptography", zip, curl
# Umgebungsvariablen: KEYSTORE_FILE, KEYSTORE_PASS (App-Signatur), UPDATE_SIGNING_KEY (Ed25519, base64)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
VERSION="$(tr -d '[:space:]' < VERSION)"; CODE="$(tr -d '[:space:]' < android/VERSION_CODE)"
T="$ROOT/.tools"; D="$ROOT/dist"; W="$ROOT/.build"
mkdir -p "$T"; rm -rf "$D" "$W"; mkdir -p "$D" "$W"
get() { [ -s "$T/$1" ] || curl -fsSL --retry 3 -o "$T/$1" "$2"; }
get apktool.jar https://github.com/iBotPeaches/Apktool/releases/download/v2.10.0/apktool_2.10.0.jar
get dx.jar https://repo1.maven.org/maven2/com/jakewharton/android/repackaged/dalvik-dx/11.0.0_r3/dalvik-dx-11.0.0_r3.jar
get android-all.jar https://repo1.maven.org/maven2/org/robolectric/android-all/10-robolectric-5803371/android-all-10-robolectric-5803371.jar
get uber.jar https://github.com/patrickfav/uber-apk-signer/releases/download/v1.3.0/uber-apk-signer-1.3.0.jar

echo "== Version $VERSION (App-Code $CODE)"
# ---- PC-Paket
mkdir -p "$W/server"; cp -r server/. "$W/server/"
echo "$VERSION" > "$W/server/VERSION"
sed -i "s/__VERSION__/$VERSION/g" "$W/server/web/app.js"
sed -i "s/pcremote-v[0-9a-z.]*/pcremote-$VERSION/" "$W/server/web/sw.js"
(cd "$W/server" && find . -name '__pycache__' -prune -o -type f -print | sed 's|^\./||' | sort | zip -q -X "$D/pcremote-server.zip" -@)

# ---- Oberflaeche als eigenes Paket (die App holt sie direkt von GitHub, Signatur steht im Manifest)
(cd "$W/server/web" && find . -type f | sed 's|^\./||' | sort | zip -q -X "$D/webbundle.zip" -@)

# ---- Handy-App
A="$W/apk"; mkdir -p "$A/cls"; cp -r android/app "$A/app"
rm -rf "$A/app/assets/web"; mkdir -p "$A/app/assets"; cp -r "$W/server/web" "$A/app/assets/web"
sed -i "s/^  versionCode: .*/  versionCode: $CODE/; s/^  versionName: .*/  versionName: $VERSION/" "$A/app/apktool.yml"
if ! javac -nowarn --release 8 -cp "$T/android-all.jar" -d "$A/cls" $(find android/src -name '*.java') > "$A/javac.log" 2>&1; then
  cat "$A/javac.log"; echo "Java-Fehler - Abbruch"; exit 1
fi
java -cp "$T/dx.jar" com.android.dx.command.Main --dex --min-sdk-version=26 --output="$A/app/classes.dex" "$A/cls"
java -jar "$T/apktool.jar" b "$A/app" -o "$A/unsigned.apk" >/dev/null
java -jar "$T/uber.jar" --apks "$A/unsigned.apk" --out "$A/out" --ks "$KEYSTORE_FILE" --ksAlias pcremote \
     --ksPass "$KEYSTORE_PASS" --ksKeyPass "$KEYSTORE_PASS" | grep -E "verified|rror"
cp "$A/out/unsigned-aligned-signed.apk" "$D/PCRemote.apk"

# ---- Erstinstallation (Ordner mit allem drin)
mkdir -p "$W/inst"; cp -r "$W/server" "$W/inst/PCRemote"; cp "$D/PCRemote.apk" "$W/inst/PCRemote/"
(cd "$W/inst" && zip -qr -X "$D/PCRemote-Installation.zip" PCRemote -x '*/__pycache__/*')

# ---- Ein-Klick-Installer fuer Windows (NSIS)
command -v makensis >/dev/null || { echo "makensis fehlt (apt install nsis)"; exit 1; }
makensis -V1 -DVERSION="$VERSION" -DSRC="$W/server" -DOUT="$D/PCRemote-Setup.exe" tools/setup.nsi

# ---- Signiertes Manifest
python3 tools/make_manifest.py "$VERSION" "$CODE" "$D"
ls -la "$D"
