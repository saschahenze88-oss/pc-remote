"""Moderner Weihnachtsbaum aus überlappenden, geschwungenen Schleifen.
Aufruf: python3 schleifenbaum.py     Braucht: pip install manifold3d trimesh scipy networkx lxml

Der Baum ist ein Relief: für jeden Punkt (Winkel, Höhe) wird berechnet, wie weit
die oberste Schleife herausragt. Überhänge werden dabei auf 45 Grad begrenzt."""
import math
import numpy as np
import trimesh
from scipy.ndimage import gaussian_filter
from manifold3d import Manifold, Mesh

SEED = 7                     # andere Zahl = andere Anordnung
R0, RT, ZT = 38.0, 4.5, 145.0
NA, DZ = 800, 0.36           # Auflösung


def schleife(x, y, w, dreh, schwung, ebene, hoch=0.32, enden=True):
    """Höhe der Schleife an (x, y); -99 = dort ist keine Schleife."""
    c, s_ = math.cos(dreh), math.sin(dreh)
    x, y = (c * x + s_ * y) / w, (-s_ * x + c * y) / w
    H = np.full(x.shape, -99.0)
    for seite in (-1, 1):
        lift = ebene + seite * 0.045 * w          # eine Schlaufe liegt höher, eine tiefer
        # --- Schlaufe
        L = 0.56 + 0.05 * seite * schwung
        ch, sh = math.cos(hoch), math.sin(hoch)
        px, py = seite * x * ch + y * sh, -seite * x * sh + y * ch
        s = px / L
        mitte = 0.13 * schwung * seite * np.sin(np.pi * np.clip(s, 0, 1)) - 0.10 * np.clip(s, 0, 1) ** 2
        sc = np.clip(s, 0, 1)
        b = 0.035 + 0.40 * sc ** 0.9 * np.sqrt(np.clip(1 - sc ** 3.2, 0, 1)) * 0.72
        t = (py - mitte) / b
        drin = (s > 0) & (s < 1) & (np.abs(t) < 1)
        bauch = np.sin(np.pi * sc ** 0.75) ** 0.7
        h = lift + w * (0.05 + 0.085 * bauch) * (0.65 + 0.35 * np.sqrt(np.clip(1 - t * t, 0, 1)))
        # Öffnung der Schlaufe: man sieht hinein
        q = ((s - 0.62) / 0.27) ** 2 + ((t - 0.02) / 0.52) ** 2
        h -= w * 0.085 * np.clip((1 - q) * 2.2, 0, 1)
        # Falten, die zum Knoten laufen
        h -= w * 0.016 * (0.5 + 0.5 * np.cos(t * 7.5)) * np.clip(1 - s / 0.42, 0, 1) * np.clip(s * 12, 0, 1)
        H = np.where(drin, np.maximum(H, h), H)
        # --- geschwungenes Bandende
        if enden:
            LE = 0.66 + 0.08 * seite * schwung
            s = -y / LE
            sc = np.clip(s, 0, 1)
            mitte = seite * (0.30 * sc + 0.07 * np.sin(sc * 2 * np.pi) * (1 + 0.5 * schwung * seite))
            b = 0.035 + 0.075 * sc ** 0.7
            t = (x - mitte) / b
            drin = (s > 0) & (np.abs(t) < 1) & (s < 0.86 + 0.14 * np.abs(t))
            welle = 0.018 * np.sin(sc * 2.2 * np.pi + seite)
            h = lift * 0.8 + w * (0.05 + welle) * (0.75 + 0.25 * np.sqrt(np.clip(1 - t * t, 0, 1)))
            H = np.where(drin, np.maximum(H, h), H)
    q = (x / 0.075) ** 2 + (y / 0.095) ** 2       # Knoten
    h = ebene + w * (0.075 + 0.095 * np.sqrt(np.clip(1 - q, 0, 1)))
    return np.where(q < 1, np.maximum(H, h), H)


def begrenze(R, dz):
    """Unterseiten höchstens 45 Grad: von oben nach unten auffüllen."""
    for j in range(R.shape[0] - 2, -1, -1):
        R[j] = np.maximum(R[j], R[j + 1] - dz)
    return R


def baum():
    rng = np.random.default_rng(SEED)
    z = np.linspace(0, ZT, round(ZT / DZ) + 1)
    a = np.arange(NA) * 2 * np.pi / NA
    A, Z = np.meshgrid(a, z)
    kern = R0 + (RT - R0) * Z / ZT
    H = np.zeros_like(Z)
    frei = np.ones_like(Z, bool)
    zahl = []

    def setze(a0, z0, w, ebene):
        nonlocal H, frei
        dx = (np.mod(A - a0 + np.pi, 2 * np.pi) - np.pi) * (kern + 2)
        h = schleife(dx, Z - z0, w, rng.uniform(-.3, .3), rng.choice([-1, 1]) * rng.uniform(.5, 1),
                     ebene + rng.uniform(0, .8))
        H = np.maximum(H, h)
        frei &= h < -50
        zahl.append(w)

    def schrumpf(z0):
        return 1 - 0.5 * z0 / ZT

    # 1. große Schleifen in einer Spirale (goldener Winkel)
    for i in range(22):
        z0 = 14 + (ZT - 34) * (1 - (1 - i / 21) ** 1.35) if i < 21 else ZT - 20
        setze(i * 2.39996, z0, 50 * schrumpf(z0) * rng.uniform(.9, 1.1), 2.6)
    # 2. mittlere und 3. kleine dorthin, wo noch Lücken sind
    for basis, ziel, hoechst, ebene in ((36, .13, 30, 1.0), (25, .05, 30, 0.0)):
        for _ in range(hoechst):
            f = frei & (Z > 5) & (Z < ZT - 8)
            if f.sum() < ziel * ((Z > 5) & (Z < ZT - 8)).sum():
                break
            # Punkt mit der größten Lücke unter einigen zufälligen
            js, is_ = np.nonzero(f)
            best = None
            for k in rng.integers(0, len(js), 25):
                j0, i0 = js[k], is_[k]
                rad = basis * .3
                dj = int(rad / DZ); di = int(rad / kern[j0, 0] / (2 * np.pi / NA))
                fen = f[max(0, j0 - dj):j0 + dj + 1][:, np.arange(i0 - di, i0 + di + 1) % NA]
                if best is None or fen.mean() > best[0]:
                    best = (fen.mean(), a[i0], z[j0])
            setze(best[1], best[2], basis * schrumpf(best[2]) * rng.uniform(.85, 1.15), ebene)
    print("Schleifen:", len(zahl) + 1, "| Breite von", round(min(zahl)), "bis", round(max(zahl)), "mm",
          "| Kern noch sichtbar: %.0f %%" % (100 * frei[(Z > 5) & (Z < ZT - 8)].mean()))
    R = begrenze(gaussian_filter(kern + H, 1.1, mode=('nearest', 'wrap')), z[1] - z[0])
    # Netz: Mantel + Boden + Deckel
    nz = len(z)
    v = np.stack([R * np.cos(A), R * np.sin(A), Z], -1).reshape(-1, 3)
    v = np.vstack([v, [0, 0, 0], [0, 0, ZT]])
    i = np.arange(NA); k = (i + 1) % NA
    j = np.arange(nz - 1)[:, None] * NA
    p, q, r, s = (j + i).ravel(), (j + k).ravel(), (j + NA + k).ravel(), (j + NA + i).ravel()
    o = (nz - 1) * NA
    f = np.vstack([np.c_[p, q, r], np.c_[p, r, s],
                   np.c_[k, i, np.full(NA, len(v) - 2)], np.c_[o + i, o + k, np.full(NA, len(v) - 1)]])
    return Manifold(Mesh(v.astype(np.float32), f.astype(np.uint32)))


def spitze(w=44):
    """Große aufrechte Schleife, beidseitig."""
    d = 0.3
    xs, ys = np.arange(-w * .95, w * .95, d), np.arange(-w * .35, w * 1.0, d)
    X, Y = np.meshgrid(xs, ys)
    h = schleife(X, Y, w, 0, .35, 2.4, hoch=.85, enden=False)
    h = begrenze(gaussian_filter(np.maximum(h, -1.5), 1.1), d)
    ny, nx = X.shape
    v = np.vstack([np.stack([X, Y, h], -1).reshape(-1, 3), np.stack([X, Y, X * 0 - 4], -1).reshape(-1, 3)])
    j, i = np.meshgrid(np.arange(ny - 1), np.arange(nx - 1), indexing="ij")
    p = (j * nx + i).ravel(); N = nx * ny
    f = [np.c_[p, p + 1, p + nx + 1], np.c_[p, p + nx + 1, p + nx],
         N + np.c_[p, p + nx + 1, p + 1], N + np.c_[p, p + nx, p + nx + 1]]
    rand = np.r_[np.arange(nx - 1), np.arange(ny - 1) * nx + nx - 1,
                 (ny - 1) * nx + np.arange(nx - 1, 0, -1), np.arange(ny - 1, 0, -1) * nx]
    n = np.roll(rand, -1)
    f += [np.c_[rand, rand + N, n + N], np.c_[rand, n + N, n]]
    m = Manifold(Mesh(v.astype(np.float32), np.vstack(f).astype(np.uint32)))
    m = m.trim_by_plane((0, 0, 1), -0.02)
    m = m + m.mirror((0, 0, 1))
    return m.rotate((90, 0, 0))


if __name__ == "__main__":
    g = (baum() + spitze().translate((0, 0, ZT + 1))).simplify(0.02).to_mesh()
    m = trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts)
    print("Hüllen:", m.body_count, "| Maße:", m.extents.round(1), "| cm3:", round(m.volume / 1000, 1),
          "| dicht:", m.is_watertight, "| Dreiecke:", len(m.faces))
    m.export("schleifenbaum.stl")
    m.export("schleifenbaum.3mf")
