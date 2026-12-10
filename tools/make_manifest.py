"""Erzeugt dist/manifest.json und dist/manifest.sig (Ed25519). Der PC installiert nur korrekt signierte Updates."""
import base64, hashlib, json, os, sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

version, code, dist = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3])
notes_file = Path(__file__).resolve().parent.parent / "NOTES.md"
notes = notes_file.read_text(encoding="utf-8").strip() if notes_file.exists() else ""
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
m = {"version": version, "apk_code": code, "apk": "PCRemote.apk", "apk_sha256": sha(dist / "PCRemote.apk"),
     "server_zip": "pcremote-server.zip", "server_sha256": sha(dist / "pcremote-server.zip"),
     "web": "webbundle.zip", "web_sha256": sha(dist / "webbundle.zip"), "web_needs_apk": code, "notes": notes}
data = json.dumps(m, ensure_ascii=False, indent=1).encode("utf-8")
key = Ed25519PrivateKey.from_private_bytes(base64.b64decode(os.environ["UPDATE_SIGNING_KEY"]))
(dist / "manifest.json").write_bytes(data)
(dist / "manifest.sig").write_text(base64.b64encode(key.sign(data)).decode())
print("Manifest signiert:", version)
