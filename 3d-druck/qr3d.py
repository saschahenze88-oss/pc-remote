"""QR-Code als 3D-Druck-Schild (2 Teile: Platte + erhabene Module, für Zweifarbdruck / Farbwechsel).
Aufruf: python3 qr3d.py "<link-oder-text>" <ausgabeordner> [seite_mm=60]
Liest auch Bilder: python3 qr3d.py bild.png <ordner>  (erkennt den QR-Inhalt und baut neu)"""
import sys, os, qrcode
import numpy as np, trimesh, cv2

src, out = sys.argv[1], sys.argv[2]
side = float(sys.argv[3]) if len(sys.argv) > 3 else 60
os.makedirs(out, exist_ok=True)
if os.path.isfile(src):
    data, _, _ = cv2.QRCodeDetector().detectAndDecode(cv2.imread(src))
    assert data, "QR im Bild nicht lesbar - bitte schärferes/gerades Foto"
else:
    data = src
print("Inhalt:", data)

q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=0, box_size=1)
q.add_data(data); q.make(fit=True)
m = np.array(q.get_matrix(), dtype=bool)
n = len(m); quiet = 4
cell = side / (n + 2 * quiet)
assert cell >= 0.8, f"Modul {cell:.2f} mm zu klein - Schild größer machen"
base, hoch = 2.0, 0.8
plate = trimesh.creation.box(extents=(side, side, base), transform=trimesh.transformations.translation_matrix((side/2, side/2, base/2)))
boxes = [trimesh.creation.box(extents=(cell, cell, hoch),
         transform=trimesh.transformations.translation_matrix(((quiet + j + .5) * cell, side - (quiet + i + .5) * cell, base + hoch/2)))
         for i in range(n) for j in range(n) if m[i, j]]
mods = trimesh.util.concatenate(boxes)
plate.export(f"{out}/qr_platte_hell.stl"); mods.export(f"{out}/qr_module_dunkel.stl")
trimesh.Scene([plate, mods]).export(f"{out}/qr_komplett.3mf")
print(f"OK: {n}x{n} Module, Modul {cell:.2f} mm, Schild {side} mm")

# Scan-Test: Vorderansicht rendern und wieder lesen
px = 12
img = np.full(((n + 2*quiet) * px,) * 2, 255, np.uint8)
for i in range(n):
    for j in range(n):
        if m[i, j]: img[(quiet+i)*px:(quiet+i+1)*px, (quiet+j)*px:(quiet+j+1)*px] = 0
back, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
assert back == data, "Scan-Test fehlgeschlagen"
print("Scan-Test bestanden")
