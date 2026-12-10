"""PC Remote - Server fuer Windows.

Laeuft auf dem PC/Laptop, das Handy verbindet sich per WLAN.
Start: pythonw server.py   (siehe install.bat)
"""
import asyncio
import ctypes
import hashlib
import io
import json
import os
import platform
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from aiohttp import WSMsgType, web
import psutil

IS_WIN = os.name == "nt"
BASE = Path(__file__).resolve().parent
try:
    VERSION = (BASE / "VERSION").read_text().strip()
except Exception:
    VERSION = "0.0.0"
# Updates kommen von GitHub und muessen mit diesem Schluessel signiert sein (Ed25519)
UPDATE_REPO = "saschahenze88-oss/pc-remote"
UPDATE_PUBKEY = "aGOIOakSiRwmK5zC9S5B0cSqJ9U0cH3BNrI3sQW1iMA="
WEB = BASE / "web"


def _arg(name):
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None


# Daten (Schluessel, gekoppelte Geraete, Protokoll) liegen getrennt vom Programm,
# bei der geschuetzten Installation in C:\ProgramData\PCRemote (nur Admins duerfen dort schreiben).
DATA = Path(_arg("--data") or BASE)
DATA.mkdir(parents=True, exist_ok=True)
CONFIG_FILE = DATA / "config.json"
LOG_FILE = DATA / "server.log"
AUDIT_FILE = DATA / "protokoll.jsonl"

# Wichtig: vor pyautogui/mss, damit Koordinaten bei Skalierung (125%, 150%) stimmen
if IS_WIN:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

try:
    import pyautogui

    pyautogui.FAILSAFE = False
    pyautogui.PAUSE = 0
except Exception:  # z.B. ohne Bildschirm (Tests)
    pyautogui = None

try:
    import mss
    from PIL import Image
except Exception:
    mss = None

try:
    from send2trash import send2trash
except Exception:
    send2trash = None


def log(*a):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(x) for x in a)
    try:
        print(line, flush=True)
    except Exception:
        pass
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


# ---------------------------------------------------------------- Konfiguration
def load_config():
    cfg = {}
    if CONFIG_FILE.exists():
        try:
            cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            cfg = {}
    changed = False
    if "pin" not in cfg:
        cfg["pin"] = f"{secrets.randbelow(10**6):06d}"
        changed = True
    if "port" not in cfg:
        cfg["port"] = 8765
        changed = True
    if "tokens" not in cfg:
        cfg["tokens"] = []
        changed = True
    if "name" not in cfg:
        cfg["name"] = socket.gethostname()
        changed = True
    if changed:
        save_config(cfg)
    return cfg


def save_config(cfg):
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


CFG = load_config()
# alte Token-Liste (nur Hashes) in Geraete-Eintraege umwandeln
CFG["tokens"] = [t if isinstance(t, dict) else {"h": t, "name": "Altes Geraet", "ip": "", "created": 0, "id": secrets.token_hex(4)} for t in CFG["tokens"]]
PAIR = {"until": 0, "fails": 0}  # Kopplung nur kurz nach Freigabe am PC
PAIR_SECONDS = 600
CERT_FILE = DATA / "cert.pem"
KEY_FILE = DATA / "key.pem"


def hash_token(t):
    return hashlib.sha256(t.encode()).hexdigest()


def token_entry(tok):
    h = hash_token(tok)
    for e in CFG["tokens"]:
        if hmac_eq(e["h"], h):
            return e
    return None


def hmac_eq(a, b):
    import hmac
    return hmac.compare_digest(a, b)


def ensure_cert():
    """Selbstsigniertes Zertifikat (einmalig erzeugt). Die App prueft dessen Fingerabdruck."""
    if not CERT_FILE.exists() or not KEY_FILE.exists():
        import datetime
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.x509.oid import NameOID
        key = ec.generate_private_key(ec.SECP256R1())
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "PC Remote " + socket.gethostname())])
        now = datetime.datetime.now(datetime.timezone.utc)
        cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
                .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(days=1))
                .not_valid_after(now + datetime.timedelta(days=3650)).sign(key, hashes.SHA256()))
        KEY_FILE.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                               serialization.NoEncryption()))
        CERT_FILE.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        log("Neues Zertifikat erzeugt")


def cert_fingerprint():
    import ssl as _ssl
    der = _ssl.PEM_cert_to_DER_cert(CERT_FILE.read_text())
    return hashlib.sha256(der).hexdigest().upper()


def short_code(fp):
    return "-".join(fp[i:i + 4] for i in range(0, 16, 4))


def allowed_remote(ip):
    import ipaddress
    try:
        a = ipaddress.ip_address(ip.split("%")[0])
        if getattr(a, "ipv4_mapped", None):
            a = a.ipv4_mapped
        return a.is_private or a.is_loopback or a.is_link_local or a in ipaddress.ip_network("100.64.0.0/10")
    except Exception:
        return False


def notify_pc(text):
    if IS_WIN:
        threading.Thread(target=lambda: ctypes.windll.user32.MessageBoxW(0, text, "PC Remote - Sicherheit", 0x40 | 0x40000), daemon=True).start()


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.168.255.255", 1))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def mac_addresses():
    out = []
    stats = psutil.net_if_stats()
    for name, addrs in psutil.net_if_addrs().items():
        mac = ip = None
        for a in addrs:
            if a.family == psutil.AF_LINK and a.address and a.address not in ("00-00-00-00-00-00", "00:00:00:00:00:00"):
                mac = a.address.replace("-", ":").upper()
            elif a.family == socket.AF_INET and not a.address.startswith("127."):
                ip = a.address
        if mac and len(mac) == 17:
            up = stats.get(name).isup if name in stats else False
            out.append({"name": name, "mac": mac, "ip": ip, "up": up})
    return out


# ---------------------------------------------------------------- Middleware
CORS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Authorization, Content-Type",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Private-Network": "true",
}
PUBLIC = {"/api/login", "/api/ping"}


def is_local(request):
    return request.remote in ("127.0.0.1", "::1")


@web.middleware
async def middleware(request, handler):
    if not allowed_remote(request.remote or ""):
        log("BLOCKIERT (nicht aus dem Heimnetz):", request.remote)
        raise web.HTTPForbidden()
    if request.method == "OPTIONS":
        return web.Response(headers=CORS)
    path = request.path
    if path.startswith("/api/") or path.startswith("/ws"):
        if path not in PUBLIC:
            tok = request.headers.get("Authorization", "").removeprefix("Bearer ").strip() or request.query.get("token", "")
            entry = token_entry(tok) if tok else None
            if not entry:
                return web.json_response({"error": "Nicht angemeldet"}, status=401, headers=CORS)
            request["session"] = entry
            entry["seen"] = int(time.time())
    detail = None
    try:
        detail = await audit_prepare(request)
    except Exception as e:
        log("Protokoll", repr(e))
    try:
        resp = await handler(request)
    except web.HTTPException as e:
        raise e
    except Exception as e:
        log("Fehler", path, repr(e))
        resp = web.json_response({"error": str(e)}, status=500)
    if detail is not None and not path.startswith("/ws/"):
        if not (path == "/api/update" and not detail):
            audit(request["session"].get("name", "?"), AUDIT_NAMES[path], detail, request.remote or "",
                  getattr(resp, "status", 200) < 400)
    if not getattr(resp, "prepared", False):
        resp.headers.update(CORS)
    return resp


async def audit_prepare(request):
    """Vor der Aktion: Beschreibung fuers Protokoll ermitteln (None = nicht protokollieren)."""
    path = request.path
    sess = request.get("session")
    if not sess or path not in AUDIT_NAMES:
        return None
    ws = path.startswith("/ws/")
    if request.method != "POST" and not ws and path != "/api/download":
        return None
    detail = ""
    q = request.query
    if path in ("/api/download", "/api/text"):
        detail = q.get("path", "")
    elif path == "/api/upload":
        detail = "nach " + q.get("dir", "")
    elif path == "/ws/camera":
        detail = "Kamera " + q.get("cam", "0")
    elif request.method == "POST" and request.content_type == "application/json":
        try:
            data = await request.json()
            detail = audit_detail(path, data)
            if path == "/api/kill":
                try:
                    detail = f"{psutil.Process(int(data['pid'])).name()} (PID {data['pid']})"
                except Exception:
                    pass
        except Exception:
            pass
    if ws:  # Verbindungen gleich beim Start eintragen
        audit(sess.get("name", "?"), AUDIT_NAMES[path], detail, request.remote or "")
    return detail


# ---------------------------------------------------------------- Helfer
def run(cmd, timeout=30, shell=False):
    flags = 0x08000000 if IS_WIN else 0  # CREATE_NO_WINDOW
    return subprocess.run(cmd, capture_output=True, timeout=timeout, shell=shell, creationflags=flags)


def ps(script, timeout=60):
    r = run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script], timeout=timeout)
    out = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
    return out


def popen(cmd):
    flags = 0x08000000 if IS_WIN else 0
    subprocess.Popen(cmd, creationflags=flags, close_fds=True)


async def in_thread(fn, *a):
    return await asyncio.get_running_loop().run_in_executor(None, fn, *a)


def ok(**kw):
    return web.json_response({"ok": True, **kw})


# ---------------------------------------------------------------- Protokoll (wer hat wann was gemacht)
from collections import deque

AUDIT = deque(maxlen=400)
AUDIT_LOCK = threading.Lock()
AUDIT_NAMES = {
    "/api/power": "Energie", "/api/wol": "Geraet aufgeweckt", "/api/keys": "Tasten gedrueckt",
    "/api/brightness": "Helligkeit", "/api/clipboard": "Zwischenablage", "/api/open": "Geoeffnet",
    "/api/windows": "Fenster", "/api/kill": "Programm beendet", "/api/shell": "Terminal-Befehl",
    "/api/text": "Datei bearbeitet", "/api/upload": "Datei gesendet", "/api/fileop": "Datei-Aktion",
    "/api/say": "Sprachausgabe", "/api/perf": "Luefter/Leistung", "/api/sessions": "Gekoppelte Geraete geaendert",
    "/api/toggles": "Schalter", "/api/volume": "Lautstaerke", "/api/update": "Update",
    "/api/download": "Datei geladen", "/api/selftest": "Selbsttest",
    "/ws/screen": "Bildschirm-Fernsteuerung", "/ws/camera": "Kamera angesehen",
    "/ws/listen": "Mikrofon mitgehoert", "/ws/talk": "Durchsage gesprochen",
}
POWER_NAMES = {"shutdown": "Herunterfahren", "restart": "Neustart", "sleep": "Energiesparen", "hibernate": "Ruhezustand",
               "lock": "Sperren", "logoff": "Abmelden", "monitor_off": "Bildschirm aus", "cancel": "Abbrechen"}


def _load_audit():
    try:
        if AUDIT_FILE.exists():
            lines = AUDIT_FILE.read_text(encoding="utf-8", errors="replace").splitlines()[-400:]
            for ln in lines:
                try:
                    AUDIT.append(json.loads(ln))
                except Exception:
                    pass
            if len(lines) >= 400 and AUDIT_FILE.stat().st_size > 400_000:  # Datei klein halten
                AUDIT_FILE.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in AUDIT), encoding="utf-8")
    except Exception:
        pass


def audit(who, what, detail="", ip="", ok_=True):
    """Einen Eintrag ins Protokoll schreiben. Gleiche Aktionen kurz hintereinander werden zusammengefasst."""
    now = int(time.time())
    detail = str(detail or "")[:160]
    with AUDIT_LOCK:
        last = AUDIT[-1] if AUDIT else None
        if last and last.get("who") == who and last.get("what") == what and now - last.get("last", last["t"]) < 60 \
                and (last.get("detail") == detail or what in ("Tasten gedrueckt", "Lautstaerke", "Helligkeit")):
            last["n"] = last.get("n", 1) + 1
            last["last"] = now
            if detail:
                last["detail"] = detail
            return
        e = {"t": now, "who": who, "ip": ip, "what": what, "detail": detail, "ok": ok_}
        AUDIT.append(e)
        try:
            with open(AUDIT_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
        except Exception:
            pass


def audit_detail(path, data):
    """Kurze, verstaendliche Beschreibung aus der Anfrage."""
    if not isinstance(data, dict):
        return ""
    g = data.get
    if path == "/api/power":
        return POWER_NAMES.get(g("action"), g("action") or "")
    if path == "/api/shell":
        return g("cmd") or ""
    if path == "/api/kill":
        return f"PID {g('pid')}"
    if path == "/api/fileop":
        return f"{g('op', '')} {g('path') or g('src') or ''}".strip()
    if path == "/api/toggles":
        return f"{g('id', '')} {'an' if g('on') else 'aus'}"
    if path == "/api/open":
        return g("target") or g("url") or ""
    if path == "/api/perf":
        return g("mode") or ""
    if path == "/api/keys":
        return g("keys") if isinstance(g("keys"), str) else "+".join(map(str, g("keys") or []))
    if path == "/api/windows":
        return g("action") or ""
    if path == "/api/sessions":
        return "alle anderen gesperrt" if g("all_others") else "Geraet entfernt"
    if path == "/api/update":
        return g("action") or ("Auto-Update " + ("an" if g("auto") else "aus") if "auto" in data else "")
    if path == "/api/clipboard":
        return "Text gesetzt"
    return ""


async def api_audit(request):
    with AUDIT_LOCK:
        items = list(AUDIT)
    return web.json_response(items[::-1])


# ---------------------------------------------------------------- Ereignisse (fuer Benachrichtigungen am Handy)
EVENTS = deque(maxlen=100)


def event(kind, text):
    """kind: boot, login, game, pair, alarm, battery, update"""
    t = int(time.time() * 1000)
    if EVENTS and EVENTS[-1]["id"] >= t:
        t = EVENTS[-1]["id"] + 1
    EVENTS.append({"id": t, "kind": kind, "text": text, "pc": CFG["name"]})
    log("Ereignis:", kind, text)
    try:  # ueberlebt Neustarts (z. B. nach einem Update)
        (DATA / "events.json").write_text(json.dumps(list(EVENTS)[-50:]), encoding="utf-8")
    except Exception:
        pass


def _load_events():
    try:
        old = json.loads((DATA / "events.json").read_text(encoding="utf-8"))
        cutoff = (time.time() - 86400) * 1000
        EVENTS.extend(e for e in old if e.get("id", 0) > cutoff)
    except Exception:
        pass


async def api_events(request):
    """Long-Polling: wartet bis zu 'wait' Sekunden auf neue Ereignisse nach 'after'."""
    after = int(request.query.get("after", "0") or 0)
    wait = min(int(request.query.get("wait", "0") or 0), 55)
    end = time.time() + wait
    while True:
        new = [e for e in list(EVENTS) if e["id"] > after]
        if new or time.time() >= end:
            break
        await asyncio.sleep(1)
    return web.json_response({"events": new, "boot": int(psutil.boot_time()), "name": CFG["name"],
                              "now": int(time.time() * 1000)})


# ---------------------------------------------------------------- Login / Info
async def api_ping(request):
    return web.json_response({"app": "pcremote", "name": CFG["name"], "version": VERSION})


async def api_login(request):
    ip = request.remote
    if PAIR["until"] < time.time():
        await asyncio.sleep(1)
        return web.json_response({"error": "Kopplung ist gesperrt. Am PC/Laptop die Einrichtungsseite oeffnen "
                                           "(Startmenue: 'PC Remote koppeln'), dann 10 Minuten Zeit."}, status=403)
    data = await request.json()
    await asyncio.sleep(0.8)  # bremst automatisches Durchprobieren
    if not hmac_eq(str(data.get("pin", "")).strip(), CFG["pin"]):
        PAIR["fails"] += 1
        log("Falsche PIN von", ip, "Versuch", PAIR["fails"])
        audit("Unbekannt", "Falsche PIN", f"Versuch {PAIR['fails']}", ip, False)
        if PAIR["fails"] >= 5:
            PAIR["until"] = 0
            log("Kopplung nach 5 Fehlversuchen gesperrt")
            notify_pc(f"Achtung: 5 falsche PIN-Eingaben von {ip}.\nDie Kopplung wurde gesperrt.")
            event("alarm", f"5 falsche PIN-Eingaben von {ip} - Kopplung gesperrt")
        return web.json_response({"error": "Falsche PIN"}, status=403)
    tok = secrets.token_urlsafe(32)
    name = str(data.get("device", "Handy"))[:40]
    CFG["tokens"].append({"h": hash_token(tok), "name": name, "ip": ip, "created": int(time.time()), "id": secrets.token_hex(4)})
    CFG["tokens"] = CFG["tokens"][-20:]
    save_config(CFG)
    PAIR["until"] = 0  # nach erfolgreicher Kopplung sofort wieder schliessen
    log("Neues Geraet gekoppelt:", name, ip)
    audit(name, "Neues Geraet gekoppelt", "", ip)
    event("pair", f"Neues Geraet gekoppelt: {name} ({ip})")
    notify_pc(f"Neues Geraet gekoppelt: {name} ({ip})\n\nWarst du das nicht? Dann in der App unter "
              f"Geraete > Gekoppelte Geraete sperren oder deinstallieren.bat ausfuehren.")
    return web.json_response({"token": tok, "name": CFG["name"]})


async def api_sessions(request):
    me = request["session"]
    if request.method == "POST":
        data = await request.json()
        if data.get("all_others"):
            CFG["tokens"] = [t for t in CFG["tokens"] if t is me]
        else:
            CFG["tokens"] = [t for t in CFG["tokens"] if t.get("id") != data.get("id")]
        save_config(CFG)
        log("Gekoppelte Geraete geaendert")
    return web.json_response([{"id": t.get("id"), "name": t.get("name"), "ip": t.get("ip"), "created": t.get("created"),
                               "seen": t.get("seen"), "me": t is me} for t in CFG["tokens"]])


async def api_info(request):
    def collect():
        vm = psutil.virtual_memory()
        disks = []
        for p in psutil.disk_partitions(all=False):
            try:
                u = psutil.disk_usage(p.mountpoint)
                disks.append({"mount": p.mountpoint, "total": u.total, "used": u.used})
            except Exception:
                pass
        bat = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
        return {
            "name": CFG["name"],
            "host": socket.gethostname(),
            "os": f"{platform.system()} {platform.release()}",
            "user": os.environ.get("USERNAME") or os.environ.get("USER", ""),
            "cpu": psutil.cpu_percent(interval=0.3),
            "ram": {"total": vm.total, "used": vm.used},
            "disks": disks,
            "battery": {"percent": bat.percent, "plugged": bat.power_plugged} if bat else None,
            "uptime": int(time.time() - psutil.boot_time()),
            "ip": lan_ip(),
            "macs": mac_addresses(),
            "monitors": monitors(),
            "admin": is_admin(),
            "tailscale": tailscale_ips(),
            "port": CFG["port"],
            "version": VERSION,
        }

    return web.json_response(await in_thread(collect))


# ---------------------------------------------------------------- Energie
POWER = {
    "shutdown": ["shutdown", "/s", "/t", "{d}"],
    "restart": ["shutdown", "/r", "/t", "{d}"],
    "logoff": ["shutdown", "/l"],
    "hibernate": ["shutdown", "/h"],
    "cancel": ["shutdown", "/a"],
    "lock": ["rundll32.exe", "user32.dll,LockWorkStation"],
}


async def api_power(request):
    data = await request.json()
    action = data.get("action")
    delay = str(int(data.get("delay", 0)))
    log("Energie:", action, delay)
    if not IS_WIN:
        return web.json_response({"error": "Nur unter Windows"}, status=400)
    if action == "sleep":
        # kurz verzoegert, damit die Antwort noch beim Handy ankommt
        popen(["powershell", "-NoProfile", "-Command",
               "Start-Sleep 1; Add-Type -AssemblyName System.Windows.Forms;"
               "[System.Windows.Forms.Application]::SetSuspendState('Suspend',$false,$false)"])
    elif action == "monitor_off":
        ctypes.windll.user32.PostMessageW(0xFFFF, 0x0112, 0xF170, 2)
    elif action in POWER:
        popen([c.replace("{d}", delay) for c in POWER[action]])
    else:
        return web.json_response({"error": "Unbekannte Aktion"}, status=400)
    return ok()


def magic_packet(mac):
    m = mac.replace(":", "").replace("-", "").replace(".", "")
    if len(m) != 12:
        raise ValueError("Ungueltige MAC-Adresse")
    payload = b"\xff" * 6 + bytes.fromhex(m) * 16
    targets = {"255.255.255.255"}
    for i in psutil.net_if_addrs().values():
        for a in i:
            if a.family == socket.AF_INET and a.broadcast:
                targets.add(a.broadcast)
            elif a.family == socket.AF_INET and a.netmask and not a.address.startswith("127."):
                ip = [int(x) for x in a.address.split(".")]
                nm = [int(x) for x in a.netmask.split(".")]
                targets.add(".".join(str(ip[k] | (255 - nm[k])) for k in range(4)))
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    for _ in range(3):
        for t in targets:
            for port in (9, 7):
                try:
                    s.sendto(payload, (t, port))
                except Exception:
                    pass
    s.close()
    return sorted(targets)


async def api_wol(request):
    data = await request.json()
    sent = magic_packet(data.get("mac", ""))
    log("Wake-on-LAN an", data.get("mac"), sent)
    return ok(targets=sent)


# ---------------------------------------------------------------- Tasten / Medien
KEY_ALIASES = {"win": "win", "ctrl": "ctrl", "alt": "alt", "shift": "shift"}


def send_keys(keys, times=1):
    if not pyautogui:
        raise RuntimeError("Keine Tastatursteuerung verfuegbar")
    for _ in range(max(1, min(int(times), 50))):
        if len(keys) == 1:
            pyautogui.press(keys[0])
        else:
            pyautogui.hotkey(*keys)


async def api_keys(request):
    data = await request.json()
    await in_thread(send_keys, data.get("keys", []), data.get("times", 1))
    return ok()


async def api_brightness(request):
    data = await request.json()
    v = max(0, min(100, int(data.get("value", 50))))
    out = await in_thread(ps, f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{v})")
    if "Exception" in out or "Fehler" in out:
        return web.json_response({"error": "Helligkeit wird von diesem Bildschirm nicht unterstuetzt"}, status=400)
    return ok()


async def api_clipboard(request):
    if request.method == "GET":
        txt = await in_thread(ps, "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-Clipboard -Raw")
        return ok(text=txt.rstrip("\r\n"))
    data = await request.json()
    text = data.get("text", "")
    def setclip():
        flags = 0x08000000 if IS_WIN else 0
        p = subprocess.Popen(["powershell", "-NoProfile", "-Command",
                              "$i=[Console]::In.ReadToEnd(); Set-Clipboard -Value $i"],
                             stdin=subprocess.PIPE, creationflags=flags)
        p.communicate(text.encode("utf-8"), timeout=15)
    await in_thread(setclip)
    return ok()


# ---------------------------------------------------------------- Programme / Fenster / Prozesse
async def api_open(request):
    data = await request.json()
    target = data.get("target", "").strip()
    if not target:
        return web.json_response({"error": "Kein Ziel"}, status=400)
    log("Oeffne:", target)
    if IS_WIN:
        def go():
            try:
                os.startfile(target)  # kein cmd.exe: Zeichen wie & | ^ im Link koennen nichts ausloesen
            except OSError:
                import re
                if not re.fullmatch(r"[\w.\-: ]+", target):
                    raise
                popen(["cmd", "/c", "start", "", target])
        await in_thread(go)
    else:
        popen(["xdg-open", target])
    return ok()


def list_windows():
    if not IS_WIN:
        return []
    import ctypes.wintypes as wt
    user32 = ctypes.windll.user32
    res = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(hwnd, _):
        if user32.IsWindowVisible(hwnd) and not user32.GetWindow(hwnd, 4):  # kein Owner
            n = user32.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                ex = user32.GetWindowLongW(hwnd, -20)
                if not ex & 0x80 and buf.value not in ("Program Manager",):  # WS_EX_TOOLWINDOW
                    res.append({"id": int(hwnd), "title": buf.value, "min": bool(user32.IsIconic(hwnd))})
        return True

    user32.EnumWindows(cb, 0)
    return res


def window_action(hwnd, action):
    user32 = ctypes.windll.user32
    if action == "focus":
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        # Trick, damit Windows den Fokuswechsel erlaubt
        if pyautogui:
            pyautogui.press("alt")
        user32.SetForegroundWindow(hwnd)
    elif action == "minimize":
        user32.ShowWindow(hwnd, 6)
    elif action == "maximize":
        user32.ShowWindow(hwnd, 3)
    elif action == "close":
        user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE


async def api_windows(request):
    if request.method == "GET":
        return web.json_response(await in_thread(list_windows))
    data = await request.json()
    await in_thread(window_action, int(data["id"]), data["action"])
    return ok()


async def api_processes(request):
    def collect():
        procs = []
        for p in psutil.process_iter(["pid", "name", "memory_info", "username"]):
            try:
                mem = p.info["memory_info"].rss if p.info["memory_info"] else 0
                procs.append({"pid": p.info["pid"], "name": p.info["name"], "mem": mem})
            except Exception:
                pass
        procs.sort(key=lambda x: -x["mem"])
        return procs[:150]

    return web.json_response(await in_thread(collect))


async def api_kill(request):
    data = await request.json()
    pid = int(data["pid"])
    def k():
        p = psutil.Process(pid)
        log("Beende Prozess", pid, p.name())
        p.kill()
    await in_thread(k)
    return ok()


# ---------------------------------------------------------------- Terminal
SHELL_CWD = {"cwd": str(Path.home())}
MARK = "__PCREMOTE_CWD__"


async def api_shell(request):
    data = await request.json()
    cmd = data.get("cmd", "")
    timeout = min(int(data.get("timeout", 60)), 600)
    cwd = SHELL_CWD["cwd"]
    log("Terminal:", cmd)

    def go():
        if IS_WIN:
            script = (
                "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $ProgressPreference='SilentlyContinue';"
                f"Set-Location -LiteralPath '{cwd.replace(chr(39), chr(39)*2)}';"
                f"try {{ {cmd} | Out-String -Width 200 }} catch {{ $_ | Out-String }};"
                f"Write-Output ('{MARK}' + (Get-Location).Path)"
            )
            args = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script]
        else:
            args = ["bash", "-c", f"cd '{cwd}' && {cmd}; echo {MARK}$(pwd)"]
        try:
            r = run(args, timeout=timeout)
            out = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
        except subprocess.TimeoutExpired:
            return f"[Abgebrochen nach {timeout}s]", cwd
        new = cwd
        if MARK in out:
            out, _, rest = out.rpartition(MARK)
            new = rest.strip().splitlines()[0] if rest.strip() else cwd
        return out.rstrip(), new

    out, new = await in_thread(go)
    SHELL_CWD["cwd"] = new
    return ok(output=out, cwd=new)


# ---------------------------------------------------------------- Dateien
def list_roots():
    roots = []
    home = Path.home()
    for n in ["Desktop", "Downloads", "Documents", "Pictures", "Music", "Videos", "OneDrive"]:
        p = home / n
        if p.exists():
            roots.append({"name": n, "path": str(p), "dir": True, "fav": True})
    for p in psutil.disk_partitions(all=False):
        roots.append({"name": p.mountpoint, "path": p.mountpoint, "dir": True, "drive": True})
    return roots


async def api_files(request):
    path = request.query.get("path", "")
    if not path:
        return web.json_response({"path": "", "parent": None, "items": await in_thread(list_roots)})

    def ls():
        p = Path(path)
        items = []
        with os.scandir(p) as it:
            for e in it:
                try:
                    st = e.stat()
                    isdir = e.is_dir()
                    items.append({"name": e.name, "path": e.path, "dir": isdir,
                                  "size": 0 if isdir else st.st_size, "mtime": int(st.st_mtime)})
                except Exception:
                    items.append({"name": e.name, "path": e.path, "dir": False, "size": 0, "mtime": 0})
        items.sort(key=lambda x: (not x["dir"], x["name"].lower()))
        parent = str(p.parent) if p.parent != p else ""
        return {"path": str(p), "parent": parent, "items": items}

    return web.json_response(await in_thread(ls))


async def api_download(request):
    p = Path(request.query["path"])
    if p.is_dir():
        return web.json_response({"error": "Ordner koennen nicht direkt geladen werden"}, status=400)
    inline = request.query.get("inline") == "1"
    disp = "inline" if inline else "attachment"
    from urllib.parse import quote
    return web.FileResponse(p, headers={**CORS, "Content-Disposition": f"{disp}; filename*=UTF-8''{quote(p.name)}"})


async def api_text(request):
    if request.method == "GET":
        p = Path(request.query["path"])
        if p.stat().st_size > 3_000_000:
            return web.json_response({"error": "Datei zu gross zum Bearbeiten"}, status=400)
        raw = p.read_bytes()
        for enc in ("utf-8-sig", "cp1252"):
            try:
                return ok(text=raw.decode(enc), encoding=enc)
            except UnicodeDecodeError:
                continue
        return web.json_response({"error": "Keine Textdatei"}, status=400)
    data = await request.json()
    p = Path(data["path"])
    enc = data.get("encoding") or "utf-8"
    if p.exists():
        shutil.copy2(p, str(p) + ".bak")
    p.write_text(data["text"], encoding=enc, newline="")
    log("Datei gespeichert:", p)
    return ok()


async def api_upload(request):
    folder = Path(os.path.expanduser(request.query["dir"]))
    folder.mkdir(parents=True, exist_ok=True)
    reader = await request.multipart()
    saved = []
    while True:
        part = await reader.next()
        if part is None:
            break
        if not part.filename:
            continue
        name = Path(part.filename).name
        target = folder / name
        i = 1
        while target.exists():
            target = folder / f"{Path(name).stem} ({i}){Path(name).suffix}"
            i += 1
        with open(target, "wb") as f:
            while chunk := await part.read_chunk(1 << 20):
                f.write(chunk)
        saved.append(str(target))
    log("Hochgeladen:", folder, saved)
    return ok(saved=[Path(x).name for x in saved], paths=saved)


async def api_fileop(request):
    data = await request.json()
    op = data["op"]
    p = Path(data["path"])

    def go():
        if op == "delete":
            log("Loesche (Papierkorb):", p)
            if send2trash:
                send2trash(str(p))
            elif p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
        elif op == "rename":
            p.rename(p.parent / Path(data["name"]).name)
        elif op == "mkdir":
            (p / Path(data["name"]).name).mkdir()
        elif op == "newfile":
            (p / Path(data["name"]).name).touch(exist_ok=False)
        elif op == "open":
            if IS_WIN:
                os.startfile(str(p))
            else:
                popen(["xdg-open", str(p)])
        else:
            raise ValueError("Unbekannte Aktion")

    await in_thread(go)
    return ok()


# ---------------------------------------------------------------- Sprache (PC spricht)
async def api_say(request):
    data = await request.json()
    text = data.get("text", "")[:2000]
    def go():
        flags = 0x08000000 if IS_WIN else 0
        p = subprocess.Popen(["powershell", "-NoProfile", "-Command",
                              "[Console]::InputEncoding=[Text.Encoding]::UTF8; $t=[Console]::In.ReadToEnd();"
                              "Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                              "$s.Volume=100; $s.Speak($t)"],
                             stdin=subprocess.PIPE, creationflags=flags)
        p.stdin.write(text.encode("utf-8")); p.stdin.close()
    await in_thread(go)
    return ok()


# ---------------------------------------------------------------- Leistung & Luefter
# Windows bietet keine allgemeine Luefter-Schnittstelle. Wirksam ist:
#  - max. CPU-Leistung (unter 100 % = Turbo aus = deutlich kuehler/leiser)
#  - Kuehlrichtlinie: aktiv = erst Luefter hochdrehen, passiv = erst CPU drosseln
PERF_MODES = {"leise": (60, 0), "kuehl": (99, 1), "normal": (100, 1), "max": (100, 1)}


def perf_get():
    import re
    out = run(["powercfg", "/q", "SCHEME_CURRENT", "SUB_PROCESSOR", "PROCTHROTTLEMAX"]).stdout.decode("cp850", "replace")
    vals = re.findall(r"0x([0-9a-fA-F]{8})", out)
    cool = run(["powercfg", "/q", "SCHEME_CURRENT", "SUB_PROCESSOR", "SYSCOOLPOL"]).stdout.decode("cp850", "replace")
    cv = re.findall(r"0x([0-9a-fA-F]{8})", cool)
    return {"max_cpu": int(vals[-2], 16) if len(vals) >= 2 else None,
            "cooling": int(cv[-2], 16) if len(cv) >= 2 else None}


def perf_set(max_cpu, cooling):
    errs = []
    for kind in ("/setacvalueindex", "/setdcvalueindex"):
        for sub, val in (("PROCTHROTTLEMAX", max_cpu), ("SYSCOOLPOL", cooling)):
            if val is None:
                continue
            r = run(["powercfg", kind, "SCHEME_CURRENT", "SUB_PROCESSOR", sub, str(int(val))])
            if r.returncode:
                errs.append(r.stdout.decode("cp850", "replace") + r.stderr.decode("cp850", "replace"))
    if IS_WIN:
        run(["powercfg", "/setactive", "SCHEME_CURRENT"])
    if errs:
        raise RuntimeError("powercfg: " + errs[0].strip()[:200])


async def api_perf(request):
    if not IS_WIN:
        return web.json_response({"error": "Nur unter Windows"}, status=400)
    if request.method == "POST":
        data = await request.json()
        if data.get("mode") in PERF_MODES:
            mx, cool = PERF_MODES[data["mode"]]
        else:
            mx, cool = max(5, min(100, int(data.get("max_cpu", 100)))), data.get("cooling")
        log("Leistung:", mx, cool)
        await in_thread(perf_set, mx, cool)
    return web.json_response(await in_thread(perf_get))


# ---------------------------------------------------------------- Kamera (Webcam am PC)
_cam_lock = threading.Lock()


def list_cameras():
    try:
        import cv2
    except Exception:
        return {"error": "Kamera-Modul fehlt (install.bat erneut ausfuehren)"}
    found = []
    with _cam_lock:
        for i in range(4):
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW) if IS_WIN else cv2.VideoCapture(i)
            if cap is not None and cap.isOpened():
                found.append(i)
            if cap is not None:
                cap.release()
    return {"cameras": found}


async def api_cameras(request):
    return web.json_response(await in_thread(list_cameras))


async def ws_camera(request):
    try:
        import cv2
    except Exception:
        raise web.HTTPServiceUnavailable(text="opencv fehlt")
    ws = web.WebSocketResponse(heartbeat=20)
    await ws.prepare(request)
    idx = int(request.query.get("cam", 0))
    width = int(request.query.get("w", 1280))
    pool = ThreadPoolExecutor(max_workers=1)
    loop = asyncio.get_running_loop()
    log("Kamera", idx, "geoeffnet von", request.remote)

    def open_cam():
        cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW) if IS_WIN else cv2.VideoCapture(idx)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, int(width * 9 / 16))
        return cap

    def frame(cap):
        okk, img = cap.read()
        if not okk:
            return None
        okk, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 70])
        return buf.tobytes() if okk else None

    cap = await loop.run_in_executor(pool, open_cam)
    try:
        if not cap.isOpened():
            await ws.send_json({"warn": "Kamera nicht verfuegbar (belegt oder nicht vorhanden)"})
        else:
            async def reader():
                async for _ in ws:
                    pass
            rtask = asyncio.create_task(reader())
            while not ws.closed and not rtask.done():
                jpg = await loop.run_in_executor(pool, frame, cap)
                if jpg:
                    await ws.send_bytes(jpg)
                else:
                    await asyncio.sleep(0.2)
                await asyncio.sleep(0.04)
            rtask.cancel()
    except Exception as e:
        log("Kamera-Fehler", repr(e))
    finally:
        await loop.run_in_executor(pool, cap.release)
        pool.shutdown(wait=False)
        log("Kamera geschlossen")
    return ws


# ---------------------------------------------------------------- Schalter (wie Lichtschalter)
def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin()) if IS_WIN else os.geteuid() == 0
    except Exception:
        return False


def _endpoint(flow):  # 0 = Lautsprecher, 1 = Mikrofon
    import comtypes
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    comtypes.CoInitialize()
    dev = AudioUtilities.GetDeviceEnumerator().GetDefaultAudioEndpoint(flow, 1)
    iface = dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return ctypes.cast(iface, ctypes.POINTER(IAudioEndpointVolume))


RADIO_PS = r"""
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$m = ([System.WindowsRuntimeSystemExtensions].GetMethods() | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($t, $rt) { $n = $m.MakeGenericMethod($rt).Invoke($null, @($t)); $n.Wait(-1) | Out-Null; $n.Result }
[Windows.Devices.Radios.Radio,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null
Await ([Windows.Devices.Radios.Radio]::RequestAccessAsync()) ([Windows.Devices.Radios.RadioAccessStatus]) | Out-Null
$rs = Await ([Windows.Devices.Radios.Radio]::GetRadiosAsync()) ([System.Collections.Generic.IReadOnlyList[Windows.Devices.Radios.Radio]])
"""


def radios_get():
    out = ps(RADIO_PS + "foreach($r in $rs){ Write-Output ('R:' + $r.Kind + '=' + $r.State) }", timeout=25)
    res = {}
    for line in out.splitlines():
        if line.startswith("R:") and "=" in line:
            k, v = line[2:].split("=", 1)
            res.setdefault(k.strip(), v.strip() == "On")
    return res


def radio_set(kind, on):
    ps(RADIO_PS + "foreach($r in $rs){ if ([string]$r.Kind -eq '" + kind + "') { Await ($r.SetStateAsync('"
       + ("On" if on else "Off") + "')) ([Windows.Devices.Radios.RadioAccessStatus]) | Out-Null } }", timeout=25)


CAM_KEY = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\webcam"


def _reg_get(root, path, name):
    import winreg
    try:
        with winreg.OpenKey(root, path) as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


def _reg_set(root, path, name, value, kind=None):
    import winreg
    kind = kind if kind is not None else (winreg.REG_DWORD if isinstance(value, int) else winreg.REG_SZ)
    with winreg.CreateKeyEx(root, path, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, name, 0, kind, value)


def camera_get():
    import winreg
    for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        if _reg_get(root, CAM_KEY, "Value") == "Deny":
            return False
    if is_admin():
        st = ps("Get-PnpDevice -PresentOnly -Class Camera,Image -ErrorAction SilentlyContinue | % { $_.Status }").split()
        if st and all(x != "OK" for x in st):
            return False
    return True


def camera_set(on):
    import winreg
    val = "Allow" if on else "Deny"
    _reg_set(winreg.HKEY_CURRENT_USER, CAM_KEY, "Value", val)
    if is_admin():
        try:
            _reg_set(winreg.HKEY_LOCAL_MACHINE, CAM_KEY, "Value", val)
        except Exception:
            pass
        verb = "Enable-PnpDevice" if on else "Disable-PnpDevice"
        ps(f"Get-PnpDevice -PresentOnly -Class Camera,Image -ErrorAction SilentlyContinue | {verb} -Confirm:$false -ErrorAction SilentlyContinue")


THEME_KEY = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"


def dark_get():
    import winreg
    return _reg_get(winreg.HKEY_CURRENT_USER, THEME_KEY, "AppsUseLightTheme") == 0


def dark_set(on):
    import winreg
    for n in ("AppsUseLightTheme", "SystemUsesLightTheme"):
        _reg_set(winreg.HKEY_CURRENT_USER, THEME_KEY, n, 0 if on else 1)
    res = ctypes.c_size_t()
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "ImmersiveColorSet", 2, 2000, ctypes.byref(res))


STATE = {"display": True}


def display_set(on):
    if on:
        ctypes.windll.user32.PostMessageW(0xFFFF, 0x0112, 0xF170, -1)
        if pyautogui:
            pyautogui.moveRel(1, 0); pyautogui.moveRel(-1, 0)
    else:
        ctypes.windll.user32.PostMessageW(0xFFFF, 0x0112, 0xF170, 2)
    STATE["display"] = on


TOGGLES = [  # id, Symbol, Name, Hinweis
    ("ton", "🔊", "Ton", "Lautsprecher an/stumm"),
    ("mikrofon", "🎙", "Mikrofon", "Mikrofon an/stumm"),
    ("kamera", "📷", "Kamera", "Webcam für alle Programme"),
    ("wlan", "📶", "WLAN", "Achtung: trennt das Handy"),
    ("bluetooth", "🔵", "Bluetooth", ""),
    ("bildschirm", "🖥", "Bildschirm", "Monitor an/aus"),
    ("wach", "☕", "Wach bleiben", "Kein Energiesparen/Sperren"),
    ("dunkel", "🌙", "Dunkler Modus", "Windows-Design"),
]


def toggles_get():
    res = []
    radios = {}
    try:
        radios = radios_get()
    except Exception:
        pass
    for tid, icon, name, note in TOGGLES:
        st = None
        try:
            if tid == "ton":
                st = not _endpoint(0).GetMute()
            elif tid == "mikrofon":
                st = not _endpoint(1).GetMute()
            elif tid == "kamera":
                st = camera_get()
            elif tid == "wlan":
                st = radios.get("WiFi")
            elif tid == "bluetooth":
                st = radios.get("Bluetooth")
            elif tid == "bildschirm":
                st = STATE["display"]
            elif tid == "wach":
                st = bool(CFG.get("awake"))
            elif tid == "dunkel":
                st = dark_get()
        except Exception as e:
            log("Schalter", tid, repr(e))
            st = None
        if st is not None:
            res.append({"id": tid, "icon": icon, "name": name, "note": note, "on": bool(st)})
    return res


def toggle_set(tid, on, minutes=0):
    log("Schalter:", tid, "AN" if on else "AUS")
    if tid == "ton":
        _endpoint(0).SetMute(0 if on else 1, None)
    elif tid == "mikrofon":
        _endpoint(1).SetMute(0 if on else 1, None)
    elif tid == "kamera":
        camera_set(on)
    elif tid in ("wlan", "bluetooth"):
        kind = "WiFi" if tid == "wlan" else "Bluetooth"
        if not on and minutes:
            # Sicherheitsnetz: nach X Minuten automatisch wieder einschalten
            threading.Timer(minutes * 60, lambda: radio_set(kind, True)).start()
        radio_set(kind, on)
    elif tid == "bildschirm":
        display_set(on)
    elif tid == "wach":
        CFG["awake"] = bool(on); save_config(CFG)
        if not on:
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
    elif tid == "dunkel":
        dark_set(on)
    else:
        raise ValueError("Unbekannter Schalter")


async def api_toggles(request):
    if not IS_WIN:
        return web.json_response({"error": "Nur unter Windows"}, status=400)
    if request.method == "POST":
        data = await request.json()
        await in_thread(toggle_set, data["id"], bool(data["on"]), int(data.get("minutes", 0)))
        await asyncio.sleep(0.4)
    return web.json_response({"admin": is_admin(), "items": await in_thread(toggles_get)})


async def keep_awake_loop(app):
    async def loop_():
        while True:
            if IS_WIN and CFG.get("awake"):
                ctypes.windll.kernel32.SetThreadExecutionState(0x00000001 | 0x00000002)
            await asyncio.sleep(30)
    task = asyncio.create_task(loop_())
    yield
    task.cancel()


async def api_volume(request):
    def get():
        ev = _endpoint(0)
        return {"level": round(ev.GetMasterVolumeLevelScalar() * 100), "muted": bool(ev.GetMute())}
    if request.method == "POST":
        data = await request.json()
        lvl = max(0, min(100, int(data["level"]))) / 100
        def setv():
            ev = _endpoint(0)
            ev.SetMasterVolumeLevelScalar(lvl, None)
            if lvl > 0:
                ev.SetMute(0, None)
        await in_thread(setv)
    return web.json_response(await in_thread(get))


# ---------------------------------------------------------------- Ton: Mithoeren & Sprechen
RATE = 16000


async def ws_listen(request):
    """Mikrofon des PCs/Laptops live aufs Handy (16 kHz, mono, int16)."""
    import sounddevice as sd
    ws = web.WebSocketResponse(heartbeat=20)
    await ws.prepare(request)
    loop = asyncio.get_running_loop()
    q = asyncio.Queue(maxsize=50)

    def cb(indata, frames, t, status):
        try:
            loop.call_soon_threadsafe(q.put_nowait, bytes(indata))
        except Exception:
            pass

    log("Mithoeren gestartet von", request.remote)
    try:
        stream = sd.RawInputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=RATE // 10, callback=cb)
        stream.start()
    except Exception as e:
        await ws.send_json({"warn": f"Mikrofon nicht verfuegbar: {e}"})
        await ws.close()
        return ws

    async def reader():
        async for _ in ws:
            pass
    rt = asyncio.create_task(reader())
    try:
        while not ws.closed and not rt.done():
            try:
                data = await asyncio.wait_for(q.get(), 1)
            except asyncio.TimeoutError:
                continue
            await ws.send_bytes(data)
    except Exception:
        pass
    finally:
        rt.cancel()
        stream.stop(); stream.close()
        log("Mithoeren beendet")
    return ws


async def ws_talk(request):
    """Handy-Mikrofon live ueber die Lautsprecher des PCs/Laptops."""
    import sounddevice as sd
    ws = web.WebSocketResponse(heartbeat=20, max_msg_size=1 << 20)
    await ws.prepare(request)
    log("Sprechen gestartet von", request.remote)
    try:
        stream = sd.RawOutputStream(samplerate=RATE, channels=1, dtype="int16", latency="low")
        stream.start()
    except Exception as e:
        await ws.send_json({"warn": f"Lautsprecher nicht verfuegbar: {e}"})
        await ws.close()
        return ws
    pool = ThreadPoolExecutor(max_workers=1)
    loop = asyncio.get_running_loop()
    try:
        async for msg in ws:
            if msg.type == WSMsgType.BINARY:
                loop.run_in_executor(pool, stream.write, msg.data)
    finally:
        pool.shutdown(wait=True)
        stream.stop(); stream.close()
        log("Sprechen beendet")
    return ws


# ---------------------------------------------------------------- Aktivitaet (was passiert gerade am PC?)
APP_NAMES = {
    "chrome.exe": "Google Chrome", "msedge.exe": "Microsoft Edge", "firefox.exe": "Firefox", "opera.exe": "Opera",
    "opera_gx.exe": "Opera GX", "brave.exe": "Brave", "vivaldi.exe": "Vivaldi", "explorer.exe": "Explorer",
    "code.exe": "Visual Studio Code", "spotify.exe": "Spotify", "discord.exe": "Discord", "steam.exe": "Steam",
    "steamwebhelper.exe": "Steam", "winword.exe": "Word", "excel.exe": "Excel", "powerpnt.exe": "PowerPoint",
    "outlook.exe": "Outlook", "olk.exe": "Outlook", "notepad.exe": "Editor", "teams.exe": "Teams", "ms-teams.exe": "Teams",
    "whatsapp.exe": "WhatsApp", "telegram.exe": "Telegram", "vlc.exe": "VLC", "obs64.exe": "OBS",
    "windowsterminal.exe": "Terminal", "cmd.exe": "Eingabeaufforderung", "powershell.exe": "PowerShell",
    "taskmgr.exe": "Task-Manager", "systemsettings.exe": "Einstellungen", "claude.exe": "Claude",
    "applicationframehost.exe": "Windows-App", "lockapp.exe": "Sperrbildschirm", "mspaint.exe": "Paint",
    "epicgameslauncher.exe": "Epic Games", "battle.net.exe": "Battle.net", "zoom.exe": "Zoom", "acrobat.exe": "Adobe Acrobat",
}
BROWSERS = {"chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "opera_gx.exe", "brave.exe", "vivaldi.exe"}
BROWSER_SUFFIX = (" - Google Chrome", " - Microsoft Edge", " – Microsoft Edge", " — Mozilla Firefox", " - Mozilla Firefox",
                  " - Opera", " - Brave", " - Vivaldi", " und weitere Seiten", " and more pages")
HISTORY = []          # [{start, end, app, exe, title}]
NOW = {"app": "", "exe": "", "title": "", "since": time.time()}


def app_name(exe):
    exe = (exe or "").lower()
    return APP_NAMES.get(exe, exe[:-4].capitalize() if exe.endswith(".exe") else exe or "Unbekannt")


def clean_title(t):
    for suf in BROWSER_SUFFIX:
        if t.endswith(suf):
            t = t[: -len(suf)]
    for suf in BROWSER_SUFFIX:
        if t.endswith(suf):
            t = t[: -len(suf)]
    return t


def win_pid(hwnd):
    pid = ctypes.c_ulong()
    ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def proc_exe(pid):
    try:
        return psutil.Process(pid).name()
    except Exception:
        return ""


def win_title(hwnd):
    n = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    ctypes.windll.user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def idle_seconds():
    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
    li = LASTINPUTINFO(ctypes.sizeof(LASTINPUTINFO), 0)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li))
    return max(0, (ctypes.windll.kernel32.GetTickCount() - li.dwTime) // 1000)


def foreground():
    hwnd = ctypes.windll.user32.GetForegroundWindow()
    if not hwnd:
        return "", "Sperrbildschirm / kein Fenster"
    exe = proc_exe(win_pid(hwnd))
    return exe, win_title(hwnd)


GAME_DIRS = ("\\steamapps\\common\\", "\\epic games\\", "\\gog galaxy\\games\\", "\\riot games\\",
             "\\xboxgames\\", "\\ea games\\", "\\ubisoft game launcher\\games\\", "\\battle.net\\",
             "\\games\\", "\\spiele\\")
GAME_EXES = {"minecraft.exe", "javaw.exe", "robloxplayerbeta.exe", "fortniteclient-win64-shipping.exe",
             "valorant.exe", "valorant-win64-shipping.exe", "leagueoflegends.exe", "league of legends.exe",
             "cs2.exe", "dota2.exe", "gta5.exe", "rocketleague.exe", "eldenring.exe", "overwatch.exe"}
NOT_GAMES = {"steam.exe", "steamwebhelper.exe", "epicgameslauncher.exe", "galaxyclient.exe", "riotclientservices.exe",
             "battle.net.exe", "eadesktop.exe", "upc.exe", "unitycrashhandler64.exe"}
WATCH = {"locked": None, "game_pid": 0, "battery_warned": False}


def is_locked():
    """Windows-Sperrbildschirm aktiv? (SwitchDesktop klappt dann nicht)"""
    u = ctypes.windll.user32
    h = u.OpenInputDesktop(0, False, 0x0100)
    if not h:
        return True
    try:
        return not u.SwitchDesktop(h)
    finally:
        u.CloseDesktop(h)


def game_name(hwnd):
    """(pid, Name) des Spiels, falls das Vordergrund-Programm eines ist - sonst (0, '')."""
    try:
        pid = win_pid(hwnd)
        p = psutil.Process(pid)
        exe = p.name().lower()
        if exe in NOT_GAMES:
            return 0, ""
        path = (p.exe() or "").lower()
        if exe in GAME_EXES or any(d in path for d in GAME_DIRS):
            title = win_title(hwnd) or ""
            if exe == "javaw.exe" and "minecraft" not in title.lower():
                return 0, ""
            return pid, clean_title(title) or Path(path).stem
    except Exception:
        pass
    return 0, ""


def watch_events(hwnd):
    """Fuer Benachrichtigungen: Anmelden, Spiele, Akku."""
    locked = is_locked()
    if WATCH["locked"] is True and not locked:
        event("login", f"{CFG['name']}: Jemand hat sich angemeldet")
    WATCH["locked"] = locked
    if WATCH.get("game_pid") and not psutil.pid_exists(WATCH["game_pid"]):
        WATCH["game_pid"] = 0  # Spiel beendet
    if not locked and hwnd:
        pid, g = game_name(hwnd)
        if pid and pid != WATCH.get("game_pid"):
            WATCH["game_pid"] = pid
            event("game", f"{CFG['name']}: Spiel gestartet - {g}")
    b = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
    if b and not b.power_plugged and b.percent <= 15:
        if not WATCH["battery_warned"]:
            WATCH["battery_warned"] = True
            event("battery", f"{CFG['name']}: Akku fast leer ({int(b.percent)} %)")
    elif b and (b.power_plugged or b.percent > 25):
        WATCH["battery_warned"] = False


def tracker():
    """Merkt sich, welches Programm wann im Vordergrund war (nur im Arbeitsspeicher, max. 24 h)."""
    n = 0
    while True:
        n += 1
        if n % 3 == 0:
            try:
                watch_events(ctypes.windll.user32.GetForegroundWindow())
            except Exception as e:
                log("Ereignisse", repr(e))
        try:
            exe, title = foreground()
            if idle_seconds() > 300:
                exe, title = "__idle__", "Niemand am PC (keine Eingabe)"
            now = time.time()
            if exe != NOW["exe"] or clean_title(title) != NOW["title"]:
                if NOW["exe"] and now - NOW["since"] >= 2:
                    HISTORY.append({"start": NOW["since"], "end": now, "app": NOW["app"], "exe": NOW["exe"], "title": NOW["title"]})
                    while HISTORY and HISTORY[0]["end"] < now - 86400:
                        HISTORY.pop(0)
                    del HISTORY[:-500]
                NOW.update(exe=exe, title=clean_title(title), since=now,
                           app="Inaktiv" if exe == "__idle__" else app_name(exe))
        except Exception as e:
            log("Tracker", repr(e))
        time.sleep(2)


_uia = {}


def browser_tabs(hwnd):
    """Tabs eines Browserfensters per Windows-Bedienungshilfe (UI Automation) lesen."""
    try:
        import comtypes
        import comtypes.client
        comtypes.CoInitialize()
        if "u" not in _uia:
            comtypes.client.GetModule("UIAutomationCore.dll")
            from comtypes.gen.UIAutomationClient import CUIAutomation, IUIAutomation
            _uia["u"] = comtypes.client.CreateObject(CUIAutomation._reg_clsid_, interface=IUIAutomation)
        u = _uia["u"]
        el = u.ElementFromHandle(hwnd)
        cond = u.CreatePropertyCondition(30003, 50019)  # ControlType = TabItem
        arr = el.FindAll(4, cond)  # alle Nachkommen
        tabs = []
        for i in range(min(arr.Length, 60)):
            name = arr.GetElement(i).CurrentName
            if name and name not in tabs:
                tabs.append(name)
        return tabs
    except Exception:
        _uia.pop("u", None)
        return []


def activity():
    wins = list_windows()
    fg = ctypes.windll.user32.GetForegroundWindow()
    by_pid = {}
    for w in wins:
        pid = win_pid(w["id"])
        by_pid.setdefault(pid, []).append(w)
    apps, browsers = {}, []
    for pid, ws in by_pid.items():
        exe = proc_exe(pid)
        if not exe:
            continue
        key = exe.lower()
        a = apps.setdefault(key, {"name": app_name(exe), "exe": exe, "pids": [], "windows": [], "active": False, "cpu": 0.0, "mem": 0})
        a["pids"].append(pid)
        for w in ws:
            a["windows"].append({"id": w["id"], "title": clean_title(w["title"]), "min": w["min"], "active": w["id"] == fg})
            if w["id"] == fg:
                a["active"] = True
    # CPU/RAM aller Prozesse eines Programms (Browser haben viele Unterprozesse)
    for p in psutil.process_iter(["name", "memory_info"]):
        try:
            k = (p.info["name"] or "").lower()
            if k in apps:
                apps[k]["mem"] += p.info["memory_info"].rss
                apps[k]["cpu"] += p.cpu_percent(None)
        except Exception:
            pass
    for k, a in apps.items():
        a["cpu"] = round(a["cpu"] / max(1, psutil.cpu_count()), 1)
        if k in BROWSERS:
            wl = []
            for w in a["windows"]:
                if w["min"] and not w["title"]:
                    continue
                wl.append({"id": w["id"], "active_tab": w["title"], "tabs": browser_tabs(w["id"]), "focused": w["active"]})
            browsers.append({"name": a["name"], "windows": wl})
    hist = HISTORY[-80:] + ([{"start": NOW["since"], "end": time.time(), "app": NOW["app"], "exe": NOW["exe"], "title": NOW["title"], "now": True}] if NOW["exe"] else [])
    exe, title = foreground()
    return {
        "now": {"app": app_name(exe) if exe else "Sperrbildschirm", "exe": exe, "title": clean_title(title),
                "since": int(time.time() - NOW["since"]) if NOW["exe"] not in ("", "__idle__") else 0},
        "idle": idle_seconds(),
        "locked": (exe or "").lower() in ("lockapp.exe", "") ,
        "apps": sorted(apps.values(), key=lambda a: (not a["active"], -a["mem"])),
        "browsers": browsers,
        "history": list(reversed(hist)),
    }


async def api_activity(request):
    if not IS_WIN:
        return web.json_response({"error": "Nur unter Windows"}, status=400)
    return web.json_response(await in_thread(activity))


async def api_thumb(request):
    if not mss:
        raise web.HTTPNotFound()
    w = max(200, min(int(request.query.get("w", 640)), 1280))
    jpg, _ = await asyncio.get_running_loop().run_in_executor(_grab_pool, grab, 0, w, 55)
    return web.Response(body=jpg, content_type="image/jpeg", headers={"Cache-Control": "no-store"})


# ---------------------------------------------------------------- Automatische Updates
UPD = {"state": "idle", "latest": None, "checked": 0, "error": None, "notes": ""}


def vtuple(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except Exception:
        return (0,)


UPDATE_BASE = os.environ.get("PCREMOTE_UPDATE_BASE")  # nur fuer Tests; Signaturpruefung gilt trotzdem
PENDING_FILE = DATA / "update_pending.json"
UPDATE_OK_FILE = DATA / "update_ok"
SITES = []      # offene Ports (zum Freigeben bei der Update-Uebergabe)
LOOP = {}


def _http_get(url, timeout=30):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "pc-remote-updater"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch_manifest():
    """Manifest der neuesten Version laden und die Signatur pruefen."""
    import base64
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    base = UPDATE_BASE or f"https://github.com/{UPDATE_REPO}/releases/latest/download/"
    data = _http_get(base + "manifest.json")
    sig = base64.b64decode(_http_get(base + "manifest.sig").strip())
    Ed25519PublicKey.from_public_bytes(base64.b64decode(UPDATE_PUBKEY)).verify(sig, data)  # wirft bei Faelschung
    m = json.loads(data)
    m["_base"] = UPDATE_BASE or f"https://github.com/{UPDATE_REPO}/releases/download/v{m['version']}/"
    return m


def check_update():
    UPD.update(state="checking", error=None)
    try:
        m = fetch_manifest()
        UPD.update(latest=m["version"], notes=m.get("notes", ""), checked=int(time.time()), state="idle", manifest=m)
        return m
    except Exception as e:
        msg = "Signatur ungueltig - Update abgelehnt!" if type(e).__name__ == "InvalidSignature" else f"Pruefung fehlgeschlagen: {e}"
        UPD.update(state="idle", error=msg, checked=int(time.time()))
        log("Update-Pruefung:", repr(e))
        return None


def install_update(m):
    import zipfile
    UPD.update(state="installing", error=None)
    log("Installiere Update", m["version"])
    try:
        blob = _http_get(m["_base"] + m["server_zip"], timeout=120)
        if hashlib.sha256(blob).hexdigest() != m["server_sha256"]:
            raise RuntimeError("Pruefsumme falsch - Update verworfen")
        stage = BASE / "_update"
        backup = BASE / "_backup"
        shutil.rmtree(stage, ignore_errors=True)
        stage.mkdir()
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            for n in z.namelist():
                if n.startswith("/") or ".." in n:
                    raise RuntimeError("Ungueltige Datei im Update")
            z.extractall(stage)
        if not (stage / "server.py").exists():
            raise RuntimeError("Update unvollstaendig")
        # Sicherung der aktuellen Version
        shutil.rmtree(backup, ignore_errors=True)
        backup.mkdir()
        for n in sorted(set(BACKUP_ITEMS) | {i.name for i in stage.iterdir()}):
            src = BASE / n
            if src.is_dir():
                shutil.copytree(src, backup / n)
            elif src.exists():
                shutil.copy2(src, backup / n)
        old_req = (BASE / "requirements.txt").read_text() if (BASE / "requirements.txt").exists() else ""
        for item in stage.iterdir():
            dst = BASE / item.name
            if item.is_dir():
                shutil.rmtree(dst, ignore_errors=True)
                shutil.copytree(item, dst)
            else:
                shutil.copy2(item, dst)
        shutil.rmtree(stage, ignore_errors=True)
        if (BASE / "requirements.txt").read_text() != old_req:
            log("Installiere neue Pakete...")
            run([sys.executable.replace("pythonw.exe", "python.exe"), "-m", "pip", "install", "--disable-pip-version-check",
                 "-q", "setuptools", "wheel"], timeout=900)
            run([sys.executable.replace("pythonw.exe", "python.exe"), "-m", "pip", "install", "--disable-pip-version-check",
                 "--no-build-isolation", "-q", "-r", str(BASE / "requirements.txt")], timeout=900)
        log("Update installiert - uebergebe an neue Version")
        UPD["state"] = "restarting"
        handoff(m["version"], old_req)
    except Exception as e:
        UPD.update(state="idle", error=f"Update fehlgeschlagen: {e}")
        log("Update fehlgeschlagen:", repr(e))


BACKUP_ITEMS = ("server.py", "requirements.txt", "VERSION", "web", "install.ps1")


def restore_backup():
    backup = BASE / "_backup"
    if not (backup / "server.py").exists():
        return False
    for item in backup.iterdir():
        dst = BASE / item.name
        if item.is_dir():
            shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(item, dst)
        else:
            shutil.copy2(item, dst)
    return True


def server_cmd():
    args = [a for a in sys.argv[1:] if a != "--setup"]
    return [sys.executable, str(BASE / "server.py"), *args]


def handoff(new_version, old_req):
    """Update-Notbremse: neue Version starten und pruefen. Startet sie nicht, kommt die alte zurueck."""
    flags = 0x08000000 if IS_WIN else 0
    UPDATE_OK_FILE.unlink(missing_ok=True)
    PENDING_FILE.write_text(json.dumps({"from": VERSION, "to": new_version, "starts": 0}), encoding="utf-8")
    loop = LOOP.get("loop")
    if loop:  # Ports freigeben, damit die neue Version sie uebernehmen kann
        async def stop_sites():
            for site in SITES:
                try:
                    await site.stop()
                except Exception:
                    pass
        try:
            asyncio.run_coroutine_threadsafe(stop_sites(), loop).result(15)
        except Exception as e:
            log("Ports freigeben:", repr(e))
    proc = subprocess.Popen(server_cmd(), cwd=str(BASE), creationflags=flags, close_fds=True)
    end = time.time() + 120
    while time.time() < end:
        time.sleep(1)
        if UPDATE_OK_FILE.exists():
            log("Neue Version", new_version, "laeuft - alte beendet sich")
            os._exit(0)
        if proc.poll() is not None:
            break
    # neue Version ist nicht sauber gestartet -> zurueck zur alten
    log("NOTBREMSE: Version", new_version, "startet nicht - stelle", VERSION, "wieder her")
    try:
        proc.kill()
    except Exception:
        pass
    restore_backup()
    if (BASE / "requirements.txt").read_text() != old_req and old_req:
        pass  # alte Pakete sind weiterhin installiert
    PENDING_FILE.unlink(missing_ok=True)
    CFG["bad_version"] = new_version
    save_config(CFG)
    event("update", f"{CFG['name']}: Update auf {new_version} fehlgeschlagen - alte Version {VERSION} wiederhergestellt")
    audit("PC", "Update-Notbremse", f"{new_version} -> zurueck auf {VERSION}", "", False)
    restart()


def startup_checks():
    """Beim Start: Update bestaetigen, oder bei wiederholtem Absturz zurueck zur Sicherung."""
    if not PENDING_FILE.exists():
        return
    try:
        pend = json.loads(PENDING_FILE.read_text(encoding="utf-8"))
    except Exception:
        PENDING_FILE.unlink(missing_ok=True)
        return
    if pend.get("to") != VERSION:
        PENDING_FILE.unlink(missing_ok=True)
        return
    pend["starts"] = pend.get("starts", 0) + 1
    PENDING_FILE.write_text(json.dumps(pend), encoding="utf-8")
    if pend["starts"] > 3 and restore_backup():
        # stuerzt immer wieder ab -> alte Version
        log("NOTBREMSE: Version", VERSION, "stuerzt ab - zurueck zu", pend.get("from"))
        CFG["bad_version"] = VERSION
        save_config(CFG)
        PENDING_FILE.unlink(missing_ok=True)
        restart()
        sys.exit(0)


def confirm_running():
    """Nach erfolgreichem Start: der alten Version Bescheid geben."""
    try:
        pend = json.loads(PENDING_FILE.read_text(encoding="utf-8")) if PENDING_FILE.exists() else None
    except Exception:
        pend = None
    if pend is not None and pend.get("to") == VERSION:
        UPDATE_OK_FILE.write_text(VERSION)
        PENDING_FILE.unlink(missing_ok=True)
        event("update", f"{CFG['name']}: PC Remote auf Version {VERSION} aktualisiert")
        audit("PC", "Update installiert", f"{pend.get('from', '?')} -> {VERSION}")
    elif pend is None:
        UPDATE_OK_FILE.unlink(missing_ok=True)


PROGRAM_FILES = Path(os.environ.get("ProgramW6432") or os.environ.get("ProgramFiles") or r"C:\Program Files")


def is_protected():
    """Liegt das Programm samt Python in einem Ordner, den nur Admins aendern duerfen?"""
    pf = str(PROGRAM_FILES).lower().rstrip("\\") + "\\"
    exe = str(Path(sys.executable).resolve()).lower()
    base_py = str(Path(getattr(sys, "_base_executable", sys.executable)).resolve()).lower()
    return str(BASE).lower().startswith(pf) and exe.startswith(pf) and base_py.startswith(pf)


def ensure_firewall():
    """Firewall: Heimnetz + Tailscale (100.64.0.0/10) fuer den Zugriff von unterwegs."""
    out = ps("$r = Get-NetFirewallRule -DisplayName 'PC Remote*' -ErrorAction SilentlyContinue; if ($r) { "
             "$r | Set-NetFirewallRule -RemoteAddress @('LocalSubnet','100.64.0.0/10'); 'ok' } else { 'none' }", timeout=60)
    log("Firewall:", out.strip()[:200])


def maybe_migrate():
    """Alte Installation im Benutzerordner -> einmalig in den geschuetzten Programmordner umziehen."""
    if not IS_WIN or not is_admin() or is_protected() or CFG.get("migrate_tries", 0) >= 2:
        return
    if not (BASE / "install.ps1").exists():
        return
    CFG["migrate_tries"] = CFG.get("migrate_tries", 0) + 1
    save_config(CFG)
    setup = PROGRAM_FILES / "PCRemote-Setup"  # nur Admins duerfen hier schreiben
    try:
        shutil.rmtree(setup, ignore_errors=True)
        skip = {"_backup", "_update", "__pycache__", "config.json", "cert.pem", "key.pem", "server.log",
                "protokoll.jsonl", "update_pending.json", "update_ok", "admin.ok"}
        setup.mkdir(parents=True)
        for item in BASE.iterdir():
            if item.name in skip:
                continue
            if item.is_dir():
                shutil.copytree(item, setup / item.name, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy2(item, setup / item.name)
        user = f"{os.environ.get('USERDOMAIN', '')}\\{os.environ.get('USERNAME', '')}".strip("\\")
        script = setup / "install.ps1"
        arg = f'-NoProfile -ExecutionPolicy Bypass -File "{script}" -Migrate -From "{BASE}" -User "{user}"'
        log("Starte Umzug in den geschuetzten Ordner (Versuch", CFG["migrate_tries"], ")")
        audit("PC", "Sicherheits-Umzug gestartet", str(PROGRAM_FILES / "PCRemote"))
        out = ps("$a = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument '" + arg.replace("'", "''") + "'; "
                 "$p = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest; "
                 "Register-ScheduledTask -TaskName 'PC Remote Umzug' -Action $a -Principal $p -Force | Out-Null; "
                 "Start-ScheduledTask -TaskName 'PC Remote Umzug'; 'gestartet'", timeout=60)
        log("Umzug:", out.strip()[:300])
    except Exception as e:
        log("Umzug fehlgeschlagen:", repr(e))


def after_start():
    time.sleep(10)
    confirm_running()
    try:
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > 3_000_000:
            LOG_FILE.replace(LOG_FILE.with_suffix(".old.log"))
    except Exception:
        pass
    if IS_WIN and is_admin():
        try:
            ensure_firewall()
        except Exception as e:
            log("Firewall", repr(e))
        time.sleep(20)
        maybe_migrate()


def restart():
    flags = 0x08000000 if IS_WIN else 0
    subprocess.Popen(server_cmd(), cwd=str(BASE), creationflags=flags, close_fds=True)
    threading.Timer(1.0, lambda: os._exit(0)).start()


def updater_loop():
    if VERSION == "0.0.0":
        return  # Entwicklungskopie ohne VERSION-Datei: nie selbst ueberschreiben
    time.sleep(60)
    while True:
        if CFG.get("auto_update", True):
            m = check_update()
            if m and vtuple(m["version"]) > vtuple(VERSION) and m["version"] != CFG.get("bad_version"):
                install_update(m)
        time.sleep(6 * 3600)


async def api_update(request):
    if request.method == "POST":
        data = await request.json()
        if "auto" in data:
            CFG["auto_update"] = bool(data["auto"]); save_config(CFG)
        if data.get("action") == "check":
            await in_thread(check_update)
        elif data.get("action") == "install":
            m = await in_thread(check_update)
            if m and vtuple(m["version"]) > vtuple(VERSION):
                threading.Thread(target=install_update, args=(m,), daemon=True).start()
                await asyncio.sleep(0.5)
            else:
                return web.json_response({"error": "Schon die neueste Version"}, status=400)
    return web.json_response({"version": VERSION, "latest": UPD["latest"], "state": UPD["state"], "error": UPD["error"],
                              "notes": UPD["notes"], "checked": UPD["checked"], "auto": CFG.get("auto_update", True),
                              "available": bool(UPD["latest"] and vtuple(UPD["latest"]) > vtuple(VERSION))})


async def webbundle(request):
    """Die App-Oberflaeche als Paket - die Handy-App holt sich so neue Versionen (ueber den gesicherten Tunnel)."""
    import zipfile
    def build():
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for f in WEB.rglob("*"):
                if f.is_file():
                    z.write(f, f.relative_to(WEB).as_posix())
        return buf.getvalue()
    return web.Response(body=await in_thread(build), content_type="application/zip", headers={"X-Web-Version": VERSION})


# ---------------------------------------------------------------- Bildschirm
_grab_pool = ThreadPoolExecutor(max_workers=1)
_tls = threading.local()


def _sct():
    if not hasattr(_tls, "sct"):
        _tls.sct = mss.mss()
    return _tls.sct


def monitors():
    if not mss:
        return []
    try:
        return _grab_pool.submit(lambda: [
            {"left": m["left"], "top": m["top"], "width": m["width"], "height": m["height"]}
            for m in _sct().monitors[1:]
        ]).result(5)
    except Exception:
        return []


def grab(mon_idx, max_w, quality):
    sct = _sct()
    mons = sct.monitors
    mon = mons[mon_idx + 1] if 0 <= mon_idx + 1 < len(mons) and mon_idx >= 0 else mons[1]
    shot = sct.grab(mon)
    img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
    if img.width > max_w:
        img = img.resize((max_w, int(img.height * max_w / img.width)), Image.BILINEAR)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=quality)
    return buf.getvalue(), mon


def cursor_pos():
    if pyautogui:
        try:
            return pyautogui.position()
        except Exception:
            pass
    return (0, 0)


# Unicode-Text tippen (Umlaute, Emojis ...) ueber SendInput
if IS_WIN:
    from ctypes import wintypes

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                    ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class _IU(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", _IU)]


def type_text(s):
    if not IS_WIN:
        if pyautogui:
            pyautogui.write(s)
        return
    for ch in s:
        if ch == "\n":
            pyautogui.press("enter")
            continue
        data = ch.encode("utf-16-le")
        for i in range(0, len(data), 2):
            cu = int.from_bytes(data[i:i + 2], "little")
            for flags in (0x0004, 0x0004 | 0x0002):  # UNICODE, UNICODE|KEYUP
                inp = INPUT(type=1, u=_IU(ki=KEYBDINPUT(0, cu, flags, 0, 0)))
                ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def handle_input(ev, mon):
    if not pyautogui:
        return
    t = ev.get("t")
    def absxy():
        return (mon["left"] + ev["x"] * mon["width"], mon["top"] + ev["y"] * mon["height"])
    if t == "move":
        pyautogui.moveTo(*absxy())
    elif t == "rel":
        pyautogui.moveRel(ev["dx"], ev["dy"])
    elif t == "click":
        if "x" in ev:
            pyautogui.moveTo(*absxy())
        pyautogui.click(button=ev.get("b", "left"), clicks=ev.get("n", 1), interval=0.05)
    elif t == "down":
        if "x" in ev:
            pyautogui.moveTo(*absxy())
        pyautogui.mouseDown(button=ev.get("b", "left"))
    elif t == "up":
        if "x" in ev:
            pyautogui.moveTo(*absxy())
        pyautogui.mouseUp(button=ev.get("b", "left"))
    elif t == "scroll":
        pyautogui.scroll(int(ev["dy"]))
    elif t == "hscroll":
        pyautogui.hscroll(int(ev["dx"]))
    elif t == "key":
        send_keys(ev["keys"], ev.get("times", 1))
    elif t == "text":
        type_text(ev["s"])


async def ws_screen(request):
    ws = web.WebSocketResponse(heartbeat=20, max_msg_size=1 << 20)
    await ws.prepare(request)
    state = {"mon": 0, "w": 1280, "q": 60, "fps": 10, "paused": False}
    cur_mon = {"left": 0, "top": 0, "width": 1920, "height": 1080}
    log("Bildschirm-Verbindung von", request.remote)
    loop = asyncio.get_running_loop()
    input_pool = ThreadPoolExecutor(max_workers=1)  # Eingaben in Reihenfolge

    async def sender():
        nonlocal cur_mon
        last_hash = None
        last_cur = None
        last_sent = 0
        while not ws.closed:
            t0 = time.monotonic()
            if not state["paused"] and mss:
                try:
                    jpg, mon = await loop.run_in_executor(_grab_pool, grab, state["mon"], state["w"], state["q"])
                    cur_mon = mon
                    h = hash(jpg)
                    if h != last_hash or time.monotonic() - last_sent > 3:
                        await ws.send_bytes(jpg)
                        last_hash = h
                        last_sent = time.monotonic()
                    cx, cy = cursor_pos()
                    c = ((cx - mon["left"]) / mon["width"], (cy - mon["top"]) / mon["height"])
                    if c != last_cur:
                        await ws.send_json({"cursor": c, "w": mon["width"], "h": mon["height"]})
                        last_cur = c
                except (ConnectionResetError, RuntimeError):
                    break
                except Exception as e:
                    # z.B. Sperrbildschirm / UAC: kurzer Fehler, weiter versuchen
                    try:
                        await ws.send_json({"warn": "Bildschirm nicht lesbar (gesperrt?)"})
                    except Exception:
                        break
                    _tls.__dict__.pop("sct", None)
                    await asyncio.sleep(1)
            wait = 1 / max(1, state["fps"]) - (time.monotonic() - t0)
            await asyncio.sleep(max(0.01, wait))

    task = asyncio.create_task(sender())
    try:
        async for msg in ws:
            if msg.type != WSMsgType.TEXT:
                continue
            ev = json.loads(msg.data)
            if ev.get("t") == "cfg":
                for k in ("mon", "w", "q", "fps", "paused"):
                    if k in ev:
                        state[k] = ev[k]
                state["w"] = max(320, min(int(state["w"]), 3840))
                state["q"] = max(10, min(int(state["q"]), 95))
                state["fps"] = max(1, min(int(state["fps"]), 30))
            else:
                loop.run_in_executor(input_pool, _safe_input, ev, dict(cur_mon))
    finally:
        task.cancel()
        input_pool.shutdown(wait=False)
        log("Bildschirm-Verbindung beendet")
    return ws


def _safe_input(ev, mon):
    try:
        handle_input(ev, mon)
    except Exception as e:
        log("Eingabefehler", repr(e))


# ---------------------------------------------------------------- Selbsttest + Fehlerbericht
def selftest():
    """Prueft alle Funktionen auf diesem PC. Ergebnis: Liste + Text zum Teilen (ohne PIN/Schluessel)."""
    results = []

    def check(name, fn):
        t0 = time.time()
        try:
            r = fn()
            st, detail = (r if isinstance(r, tuple) else ("ok", r))
        except Exception as e:
            st, detail = "fehler", f"{type(e).__name__}: {e}"
        results.append({"name": name, "status": st, "detail": str(detail)[:300], "ms": int((time.time() - t0) * 1000)})

    def mods():
        missing = []
        for m in ("aiohttp", "psutil", "mss", "PIL", "pyautogui", "qrcode", "send2trash", "cv2", "pycaw", "comtypes",
                  "sounddevice", "numpy", "cryptography"):
            try:
                __import__(m)
            except Exception as e:
                missing.append(f"{m} ({type(e).__name__})")
        return ("fehler", "Fehlt: " + ", ".join(missing)) if missing else "alle vorhanden"

    def admin():
        return ("ok", "ja") if is_admin() else ("warnung", "nein - einige Schalter eingeschraenkt")

    def protected():
        if not IS_WIN:
            return "nicht Windows"
        return ("ok", str(BASE)) if is_protected() else ("warnung", f"Programm liegt im Benutzerordner ({BASE}) - Umzug folgt")

    def screen():
        if not mss:
            return "fehler", "Bildschirm-Modul fehlt"
        data, mon = _grab_pool.submit(grab, 0, 640, 50).result(20)
        return f"{len(monitors())} Bildschirm(e), Bild {len(data) // 1024} KB"

    def inputs():
        if not pyautogui:
            return "fehler", "Maus/Tastatur-Modul fehlt"
        return "Maus/Tastatur bereit, Mauszeiger bei " + str(tuple(pyautogui.position()))

    def cams():
        r = list_cameras()
        if "error" in r:
            return "fehler", r["error"]
        return ("ok", f"{len(r['cameras'])} Kamera(s)") if r["cameras"] else ("warnung", "keine Kamera gefunden")

    def audio():
        import sounddevice as sd
        devs = sd.query_devices()
        ins = sum(1 for d in devs if d["max_input_channels"] > 0)
        outs = sum(1 for d in devs if d["max_output_channels"] > 0)
        return ("ok" if ins and outs else "warnung"), f"{ins} Mikrofon(e), {outs} Lautsprecher"

    def volume():
        if not IS_WIN:
            return "warnung", "nur Windows"
        return f"Lautstaerke {round(_endpoint(0).GetMasterVolumeLevelScalar() * 100)} %"

    def toggles():
        if not IS_WIN:
            return "warnung", "nur Windows"
        t = toggles_get()
        names = [x["id"] for x in t]
        miss = [x[0] for x in TOGGLES if x[0] not in names]
        return ("ok" if not miss else "warnung"), f"{len(t)} von {len(TOGGLES)} Schaltern" + (f" (fehlt: {', '.join(miss)})" if miss else "")

    def perf():
        if not IS_WIN:
            return "warnung", "nur Windows"
        return str(perf_get())

    def act():
        if not IS_WIN:
            return "warnung", "nur Windows"
        a = activity()
        tabs = sum(len(w.get("tabs") or []) for b in a["browsers"] for w in b["windows"])
        return f"{len(a['apps'])} Programme, {len(a['browsers'])} Browser, {tabs} Tabs erkannt"

    def locked():
        if not IS_WIN:
            return "warnung", "nur Windows"
        return "gesperrt" if is_locked() else "entsperrt"

    def firewall():
        if not IS_WIN:
            return "warnung", "nur Windows"
        out = ps("Get-NetFirewallRule -DisplayName 'PC Remote*' -ErrorAction SilentlyContinue | "
                 "ForEach-Object { $_.DisplayName + ' [' + $_.Enabled + '] ' + (($_ | Get-NetFirewallAddressFilter).RemoteAddress -join ',') }", 40)
        lines = [x for x in out.splitlines() if x.strip()]
        return ("ok", "; ".join(lines)) if lines else ("warnung", "keine Firewall-Regel gefunden")

    def task():
        if not IS_WIN:
            return "warnung", "nur Windows"
        out = ps("$t = Get-ScheduledTask -TaskName 'PC Remote' -ErrorAction SilentlyContinue; if ($t) { $t.State.ToString() + ' | ' + "
                 "$t.Principal.RunLevel + ' | ' + $t.Actions[0].Execute } else { 'fehlt' }", 40).strip()
        return ("warnung" if "fehlt" in out else "ok"), out

    def wol():
        macs = mac_addresses()
        return ("ok", f"{len(macs)} Netzwerkkarte(n)") if macs else ("warnung", "keine MAC-Adresse")

    def tailscale():
        ips = tailscale_ips()
        return ("ok", "verbunden: " + ", ".join(ips)) if ips else ("info", "nicht eingerichtet (nur fuer Zugriff von unterwegs)")

    def update():
        m = fetch_manifest()
        return f"neueste {m['version']}, Signatur gueltig" + (", ist installiert" if m["version"] == VERSION else "")

    def disk():
        u = psutil.disk_usage(str(BASE.anchor or "/"))
        return ("ok" if u.free > 2 * 1024 ** 3 else "warnung"), f"{u.free // 1024 ** 3} GB frei"

    def cert():
        import ssl as _ssl
        return "Sicherheitscode " + short_code(cert_fingerprint())

    for name, fn in [("Python-Module", mods), ("Admin-Rechte", admin), ("Geschuetzter Ordner", protected),
                     ("Bildschirm", screen), ("Maus & Tastatur", inputs), ("Kamera", cams), ("Audio", audio),
                     ("Lautstaerke", volume), ("Schalter", toggles), ("Luefter/Leistung", perf), ("Aktivitaet", act),
                     ("Sperrbildschirm-Erkennung", locked), ("Firewall", firewall), ("Autostart", task),
                     ("Wake-on-LAN", wol), ("Tailscale", tailscale), ("Update-Server", update), ("Speicherplatz", disk),
                     ("Zertifikat", cert)]:
        check(name, fn)
    home = str(Path.home())
    info = {"version": VERSION, "pc": CFG["name"], "windows": platform.platform(), "python": sys.version.split()[0],
            "exe": sys.executable.replace(home, "~"), "ordner": str(BASE).replace(home, "~"), "daten": str(DATA).replace(home, "~"),
            "admin": is_admin(), "zeit": time.strftime("%Y-%m-%d %H:%M")}
    try:
        errs = [ln for ln in LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()[-400:]
                if any(k in ln for k in ("Fehler", "Error", "fehlgeschlagen", "Traceback", "NOTBREMSE"))][-15:]
    except Exception:
        errs = []
    sym = {"ok": "OK  ", "warnung": "WARN", "fehler": "FEHL", "info": "INFO"}
    lines = [f"PC Remote Selbsttest - {info['pc']} - Version {VERSION} - {info['zeit']}",
             f"{info['windows']} | Python {info['python']} | Admin: {'ja' if info['admin'] else 'nein'}",
             f"Programm: {info['ordner']} | Daten: {info['daten']}", ""]
    lines += [f"[{sym.get(r['status'], r['status'])}] {r['name']}: {r['detail']}" for r in results]
    if errs:
        lines += ["", "Letzte Fehler im Log:"] + [e.replace(home, "~")[:220] for e in errs]
    text = "\n".join(lines)
    for secret in (CFG.get("pin", ""),):
        if secret:
            text = text.replace(secret, "******")
    return {"info": info, "results": results, "text": text}


async def api_selftest(request):
    return web.json_response(await in_thread(selftest))


def tailscale_ips():
    import ipaddress
    net = ipaddress.ip_network("100.64.0.0/10")
    res = []
    for name, addrs in psutil.net_if_addrs().items():
        for a in addrs:
            if a.family == socket.AF_INET:
                try:
                    if ipaddress.ip_address(a.address) in net:
                        res.append(a.address)
                except Exception:
                    pass
    return res


# ---------------------------------------------------------------- Einrichtungsseite (nur lokal)
async def setup_page(request):
    host = request.host.split(":")[0].strip("[]")
    if not is_local(request) or host not in ("localhost", "127.0.0.1", "::1"):
        raise web.HTTPForbidden(text="Nur direkt am PC aufrufbar")
    PAIR["until"] = time.time() + PAIR_SECONDS
    PAIR["fails"] = 0
    log("Kopplung fuer 10 Minuten freigegeben")
    ip = lan_ip()
    fp = cert_fingerprint()
    url = f"https://{ip}:{CFG['port']}/"
    pair = f"pcremote://pair?h={ip}:{CFG['port']}&fp={fp}&pin={CFG['pin']}"
    svg = ""
    try:
        import qrcode
        import qrcode.image.svg
        img = qrcode.make(pair, image_factory=qrcode.image.svg.SvgPathImage, box_size=12)
        svg = img.to_string(encoding="unicode")
    except Exception as e:
        svg = f"<p>QR-Code nicht verfuegbar: {e}</p>"
    html = f"""<!doctype html><html lang=de><meta charset=utf-8><title>PC Remote einrichten</title>
<style>body{{font-family:Segoe UI,system-ui,sans-serif;background:#0f1115;color:#e8eaf0;display:flex;
justify-content:center;padding:40px}}.c{{max-width:560px;text-align:center}}svg{{background:#fff;padding:16px;border-radius:16px;width:320px;height:320px}}
code{{background:#1c2029;padding:4px 10px;border-radius:6px;font-size:1.2em}}li{{text-align:left;margin:8px 0;line-height:1.5}}</style>
<div class=c><h1>PC Remote &ndash; {CFG['name']}</h1>
<p>In der App <b>QR-Code scannen</b> (oder mit der Handy-Kamera):</p>{svg}
<p>Adresse: <code>{ip}</code> &nbsp; PIN: <code>{CFG['pin']}</code><br><br>
Sicherheitscode: <code>{short_code(fp)}</code></p>
<p style="color:#2ecc71">&#128275; Kopplung ist jetzt 10 Minuten offen.</p>
<ol><li>In der <b>PC Remote App</b> auf dem Handy: <b>Geraete &rarr; + Geraet hinzufuegen &rarr; &#128247; QR-Code scannen</b>.</li>
<li>Diesen QR-Code in den Rahmen halten &ndash; fertig. Keine PIN, keine Adresse noetig.</li>
<li>Ohne Kamera: &bdquo;Andere Wege&ldquo; &rarr; Im WLAN suchen, PIN eingeben und pruefen, dass der <b>Sicherheitscode</b> in der App genauso aussieht wie hier.</li></ol>
<p style="color:#8b93a5">Ohne App: im Handy-Browser {url} oeffnen (Zertifikatswarnung bestaetigen).</p>
</div></html>"""
    return web.Response(text=html, content_type="text/html")


async def protokoll_page(request):
    """Protokoll direkt am PC ansehen (Startmenue: 'PC Remote Protokoll')."""
    import html as _h
    host = request.host.split(":")[0].strip("[]")
    if not is_local(request) or host not in ("localhost", "127.0.0.1", "::1"):
        raise web.HTTPForbidden(text="Nur direkt am PC aufrufbar")
    with AUDIT_LOCK:
        items = list(AUDIT)[::-1]
    rows = "".join(
        f"<tr class={'' if e.get('ok', True) else 'bad'}><td>{time.strftime('%d.%m. %H:%M:%S', time.localtime(e['t']))}</td>"
        f"<td>{_h.escape(e.get('who', ''))}<small>{_h.escape(e.get('ip', ''))}</small></td>"
        f"<td>{_h.escape(e.get('what', ''))}{' (' + str(e['n']) + 'x)' if e.get('n', 1) > 1 else ''}</td>"
        f"<td>{_h.escape(e.get('detail', ''))}</td></tr>" for e in items) or "<tr><td colspan=4>Noch keine Eintraege</td></tr>"
    html = f"""<!doctype html><html lang=de><meta charset=utf-8><title>PC Remote Protokoll</title>
<meta http-equiv=refresh content=30>
<style>body{{font-family:Segoe UI,system-ui,sans-serif;background:#0f1115;color:#e8eaf0;padding:24px}}
table{{border-collapse:collapse;width:100%}}td,th{{padding:8px 10px;border-bottom:1px solid #262b36;text-align:left;vertical-align:top}}
th{{color:#8b93a5;font-weight:600}}small{{display:block;color:#8b93a5}}tr.bad td{{color:#ff6b6b}}</style>
<h1>PC Remote &ndash; Protokoll ({_h.escape(CFG['name'])})</h1>
<p style="color:#8b93a5">Alle Aktionen, die von gekoppelten Handys ausgefuehrt wurden. Neueste oben. Aktualisiert sich alle 30 Sekunden.
Fremdes Geraet? In der App unter Geraete &rarr; Gekoppelte Geraete sperren.</p>
<table><tr><th>Zeit</th><th>Geraet</th><th>Aktion</th><th>Details</th></tr>{rows}</table></html>"""
    return web.Response(text=html, content_type="text/html")


async def index(request):
    return web.FileResponse(WEB / "index.html", headers={"Cache-Control": "no-cache"})


def make_app():
    app = web.Application(middlewares=[middleware], client_max_size=1024 ** 4)
    r = app.router
    r.add_get("/", index)
    r.add_get("/api/ping", api_ping)
    r.add_post("/api/login", api_login)
    r.add_get("/api/info", api_info)
    r.add_post("/api/power", api_power)
    r.add_post("/api/wol", api_wol)
    r.add_post("/api/keys", api_keys)
    r.add_post("/api/brightness", api_brightness)
    r.add_get("/api/clipboard", api_clipboard)
    r.add_post("/api/clipboard", api_clipboard)
    r.add_post("/api/open", api_open)
    r.add_get("/api/windows", api_windows)
    r.add_post("/api/windows", api_windows)
    r.add_get("/api/processes", api_processes)
    r.add_post("/api/kill", api_kill)
    r.add_post("/api/shell", api_shell)
    r.add_get("/api/files", api_files)
    r.add_get("/api/download", api_download)
    r.add_get("/api/text", api_text)
    r.add_post("/api/text", api_text)
    r.add_post("/api/upload", api_upload)
    r.add_post("/api/fileop", api_fileop)
    r.add_get("/ws/screen", ws_screen)
    r.add_post("/api/say", api_say)
    r.add_get("/api/perf", api_perf)
    r.add_post("/api/perf", api_perf)
    r.add_get("/api/cameras", api_cameras)
    r.add_get("/ws/camera", ws_camera)
    r.add_get("/api/update", api_update)
    r.add_post("/api/update", api_update)
    r.add_get("/webbundle.zip", webbundle)
    r.add_get("/api/activity", api_activity)
    r.add_get("/api/thumb", api_thumb)
    r.add_get("/api/sessions", api_sessions)
    r.add_post("/api/sessions", api_sessions)
    r.add_get("/api/toggles", api_toggles)
    r.add_post("/api/toggles", api_toggles)
    r.add_get("/api/volume", api_volume)
    r.add_post("/api/volume", api_volume)
    r.add_get("/ws/listen", ws_listen)
    r.add_get("/ws/talk", ws_talk)
    r.add_get("/api/audit", api_audit)
    r.add_get("/api/events", api_events)
    r.add_get("/api/selftest", api_selftest)
    app.cleanup_ctx.append(keep_awake_loop)
    r.add_static("/", WEB, show_index=False)
    return app


async def serve():
    import ssl as _ssl
    port = CFG["port"]
    LOOP["loop"] = asyncio.get_running_loop()
    startup_checks()
    _load_audit()
    _load_events()
    ensure_cert()
    if IS_WIN:
        threading.Thread(target=tracker, daemon=True).start()
    threading.Thread(target=updater_loop, daemon=True).start()
    ctx = _ssl.SSLContext(_ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = _ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(CERT_FILE, KEY_FILE)
    app = make_app()
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    for attempt in range(30):  # nach einem Update laeuft die alte Version evtl. noch kurz
        try:
            site = web.TCPSite(runner, "0.0.0.0", port, ssl_context=ctx)
            await site.start()
            SITES.append(site)
            break
        except OSError:
            await asyncio.sleep(1)
    else:
        log("Port belegt - laeuft PC Remote schon?")
        return
    # Einrichtungsseite nur lokal und ohne Zertifikatswarnung
    local = web.Application(middlewares=[middleware])
    local.router.add_get("/setup", setup_page)
    local.router.add_get("/protokoll", protokoll_page)
    lr = web.AppRunner(local, access_log=None)
    await lr.setup()
    for attempt in range(30):
        try:
            lsite = web.TCPSite(lr, "127.0.0.1", port + 1)
            await lsite.start()
            SITES.append(lsite)
            break
        except OSError:
            await asyncio.sleep(1)
    log(f"PC Remote {VERSION} laeuft: https://{lan_ip()}:{port}/  Sicherheitscode {short_code(cert_fingerprint())}")
    if time.time() - psutil.boot_time() < 600:
        event("boot", f"{CFG['name']} wurde eingeschaltet")
    threading.Thread(target=after_start, daemon=True).start()
    if "--setup" in sys.argv:
        import webbrowser
        threading.Timer(1.0, lambda: webbrowser.open(f"http://localhost:{port + 1}/setup")).start()
    while True:
        await asyncio.sleep(3600)


def main():
    asyncio.run(serve())


if __name__ == "__main__":
    # pythonw hat kein stdout
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
        sys.stderr = open(os.devnull, "w")
    main()
