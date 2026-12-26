"""Selbsttest: baut ein Beispielteil, exportiert STL/3MF/STEP, prüft Druckbarkeit, testet Bildbearbeitung."""
import sys, os, tempfile
from build123d import *
import trimesh, numpy as np
from PIL import Image, ImageDraw

out = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
os.makedirs(out, exist_ok=True)

# 1) Parametrisches Teil: Handyständer
breite, tiefe, dicke, winkel = 80, 70, 4, 65
with BuildPart() as p:
    Box(breite, tiefe, dicke, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with Locations((0, -tiefe/2 + dicke/2, 0)):
        Box(breite, dicke, 60, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with Locations((0, tiefe/2 - 6, dicke)):
        Box(breite, 6, 12, align=(Align.CENTER, Align.CENTER, Align.MIN))
    chamfer(p.edges().filter_by(Axis.Z).group_by(Axis.X)[0], length=1)
part = p.part
export_stl(part, f"{out}/test.stl")
export_step(part, f"{out}/test.step")

# 2) Prüfen
m = trimesh.load(f"{out}/test.stl")
assert m.is_watertight, "nicht wasserdicht"
assert m.is_winding_consistent
bb = m.bounds[1] - m.bounds[0]
assert all(bb < [220, 220, 250]), "passt nicht auf Bett"
print("Maße mm:", np.round(bb, 1), "Volumen cm3:", round(m.volume/1000, 1))

# 3) 3MF
m.export(f"{out}/test.3mf")
s3 = trimesh.load(f"{out}/test.3mf"); assert all(g.is_watertight for g in s3.geometry.values())

# 4) Bildbearbeitung -> Relief
img = Image.new("L", (200, 200), 255)
ImageDraw.Draw(img).ellipse((40, 40, 160, 160), fill=0)
img.save(f"{out}/bild.png")
a = np.array(Image.open(f"{out}/bild.png").convert("L").resize((100, 100)))
h = (255 - a) / 255 * 3 + 1
from trimesh.creation import box
cells = [box(extents=(1, 1, h[i, j]), transform=trimesh.transformations.translation_matrix((j, -i, h[i, j]/2)))
         for i in range(0, 100, 4) for j in range(0, 100, 4)]
r = trimesh.util.concatenate(cells); r.export(f"{out}/relief.stl")
print("Relief ok, Dreiecke:", len(r.faces))
print("ALLES OK ->", out)
