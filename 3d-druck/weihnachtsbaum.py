"""Weihnachtsbaum mit goldenen Kugeln – druckbar ohne Stützen (alle Überhänge <= 45 Grad)."""
import math
import build123d as bd

# Profil (Radius, Höhe) in mm – Rotationskörper
prof = [(0, 0), (11, 0), (11, 10)]
tiers = [  # (Rand-Radius, Höhe der Spitze dieser Etage über dem Rand, Radius oben)
    (42, 34, 14), (34, 30, 11), (26, 27, 8), (18, 24, 4)]
z = 10
r_in = 11
for R, h, r_top in tiers:
    z += (R - r_in)            # Unterseite 45 Grad nach außen
    prof.append((R, z))
    z += h
    prof.append((r_top, z))
    r_in = r_top
prof.append((0, z + 6))
top_z = z + 6

pts = [(r, zz) for r, zz in prof]
with bd.BuildPart() as tree:
    with bd.BuildSketch(bd.Plane.XZ):
        bd.Polygon(*pts, align=None)
    bd.revolve(axis=bd.Axis.Z)
body = tree.part

def surface_r(zz):
    """Radius der Außenfläche in Höhe zz."""
    for (r1, z1), (r2, z2) in zip(prof, prof[1:]):
        if z1 <= zz <= z2 and abs(z2 - z1) > 1e-6 and r2 < r1 or (z1 <= zz <= z2 and r2 > r1 and abs(r2-r1) < (z2-z1)*0.99 and False):
            return r1 + (r2 - r1) * (zz - z1) / (z2 - z1)
    return None

# Kugeln: (Höhe, Winkel in Grad, Durchmesser)
balls = [(30, 20, 11), (38, 150, 9), (27, 250, 9), (52, 60, 10), (60, 200, 8),
         (70, 300, 9), (84, 100, 8), (92, 240, 7), (104, 10, 7), (110, 170, 6),
         (46, 330, 8), (76, 30, 7)]
solid = body
for zz, ang, d in balls:
    # nächstliegende Außenfläche (steile Seite) suchen
    r = None
    for (r1, z1), (r2, z2) in zip(prof, prof[1:]):
        if z1 <= zz <= z2 and r2 < r1:
            r = r1 + (r2 - r1) * (zz - z1) / (z2 - z1)
    if r is None:
        continue
    a = math.radians(ang)
    s = bd.Pos(r * math.cos(a) * 1.0, r * math.sin(a), zz) * bd.Sphere(d / 2)
    solid = solid + s
# Spitze: Kugel
solid = solid + bd.Pos(0, 0, top_z + 1) * bd.Sphere(5)
solid = solid.scale(0.75)  # Endhöhe ca. 16 cm
solid.label = "weihnachtsbaum"

if __name__ == "__main__":
    bb = solid.bounding_box()
    print("Maße mm:", round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1))
    print("Volumen cm3:", round(solid.volume / 1000, 1), "gültig:", solid.is_valid)
    bd.export_stl(solid, "weihnachtsbaum.stl", tolerance=0.02)
    bd.export_step(solid, "weihnachtsbaum.step")
