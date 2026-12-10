#!/usr/bin/env python3
"""Baut die Infrarot-Datenbank der App aus Flipper-IRDB (CC0, https://github.com/Lucaslhm/Flipper-IRDB).

    git clone --depth 1 https://github.com/Lucaslhm/Flipper-IRDB.git /tmp/flip
    python3 tools/ir_build.py /tmp/flip

Ergebnis: server/web/ir/<kategorie>.json  ->  {"Marke": [["Modell", [["Taste", "Code"], ...]], ...]}
Code: "P:<Protokoll>:<Adresse hex>:<Befehl hex>"  oder  "R:<Frequenz>:<Dauer,Dauer,...>" (Mikrosekunden)
"""
import json, os, re, sys
from pathlib import Path

CATS = {  # Ordner -> (Datei, Anzeigename)
    "TVs": ("tv", "Fernseher"), "Projectors": ("projector", "Beamer"), "SoundBars": ("soundbar", "Soundbar"),
    "Audio_and_Video_Receivers": ("receiver", "AV-Receiver / Verstärker"), "Speakers": ("speaker", "Lautsprecher"),
    "Streaming_Devices": ("streaming", "Streaming-Box"), "Cable_Boxes": ("settop", "Sat-/Kabel-Receiver"),
    "DVB-T": ("settop", None), "TV_Tuner": ("settop", None), "Blu-Ray": ("bluray", "Blu-ray / DVD"),
    "DVD_Players": ("bluray", None), "Consoles": ("console", "Spielkonsole"), "Monitors": ("monitor", "Monitor"),
    "ACs": ("ac", "Klimaanlage"), "Fans": ("fan", "Ventilator"), "Air_Purifiers": ("purifier", "Luftreiniger"),
    "Heaters": ("heater", "Heizlüfter"), "Humidifiers": ("humidifier", "Luftbefeuchter"),
    "LED_Lighting": ("light", "Licht / LED"), "Fireplaces": ("fireplace", "Kamin"),
    "Vacuum_Cleaners": ("vacuum", "Saugroboter"), "CD_Players": ("audio", "Stereoanlage / CD"),
    "Multimedia": ("streaming", None),
}
PROTO = {"NEC", "NECext", "NEC42", "NEC42ext", "Samsung32", "RC5", "RC5X", "RC6", "SIRC", "SIRC15", "SIRC20", "Kaseikyo", "RCA", "Pioneer"}


def le(hexbytes):  # "04 00 00 00" -> Zahl (little endian, wie bei Flipper gespeichert)
    b = bytes.fromhex(hexbytes.replace(" ", ""))
    return int.from_bytes(b, "little")


def parse(path):
    sig, cur = [], {}
    for line in path.read_text(errors="ignore").splitlines():
        line = line.strip()
        if line.startswith("#") or not line:
            if cur: sig.append(cur); cur = {}
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            k = k.strip()
            if k == "name" and cur: sig.append(cur); cur = {}
            cur[k] = v.strip()
    if cur: sig.append(cur)
    out, seen = [], set()
    for s in sig:
        name = s.get("name", "").strip()[:24]
        if not name or name in seen: continue
        if s.get("type") == "parsed" and s.get("protocol") in PROTO:
            try:
                code = "P:%s:%x:%x" % (s["protocol"], le(s["address"]), le(s["command"]))
            except Exception:
                continue
        elif s.get("type") == "raw" and s.get("data"):
            d = [int(x) for x in s["data"].split()]
            if len(d) < 6 or len(d) > 1200 or min(d) <= 0 or max(d) > 200000 or sum(d) > 1900000: continue
            code = "R:%s:%s" % (s.get("frequency", "38000"), ",".join(str(x) for x in d))
        else:
            continue
        seen.add(name)
        out.append([name, code])
    return out


def main(src, dst):
    src, dst = Path(src), Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    data, names = {}, {}
    for folder, (fid, title) in CATS.items():
        if title: names[fid] = title
        base = src / folder
        if not base.is_dir(): continue
        for p in sorted(base.rglob("*.ir")):
            rel = p.relative_to(base).parts
            brand = rel[0].replace("_", " ") if len(rel) > 1 else "Sonstige"
            model = re.sub(r"[_]+", " ", p.stem)
            model = re.sub(r"^" + re.escape(brand) + r"\s*", "", model, flags=re.I).strip() or brand
            sigs = parse(p)
            if len(sigs) < 1: continue
            data.setdefault(fid, {}).setdefault(brand, []).append([model, sigs])
    index = []
    for fid, brands in data.items():
        b = dict(sorted(brands.items(), key=lambda kv: kv[0].lower()))
        (dst / (fid + ".json")).write_text(json.dumps(b, separators=(",", ":"), ensure_ascii=False))
        index.append({"id": fid, "name": names[fid], "brands": len(b), "remotes": sum(len(v) for v in b.values())})
    index.sort(key=lambda x: -x["remotes"])
    (dst / "index.json").write_text(json.dumps({"source": "Flipper-IRDB (CC0)", "cats": index}, ensure_ascii=False, indent=0))
    for i in index: print(i)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent / "server/web/ir")
