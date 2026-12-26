"""Schleifenbaum: Weihnachtsbaum aus stoffartigen, überlappenden Schleifen.
Aufruf: python3 schleifenbaum.py     Braucht: pip install manifold3d trimesh scipy networkx lxml

Der Baum ist ein Relief: für jeden Punkt (Winkel, Höhe) wird berechnet, wie weit
die oberste Schleife herausragt. Unterseiten werden dabei auf 45 Grad begrenzt."""
import math
import numpy as np
import trimesh
from scipy.ndimage import gaussian_filter
from manifold3d import Manifold, Mesh

SEED = 11                    # andere Zahl = andere Anordnung
R0, RT, ZT = 37.0, 4.0, 160.0  # Kern: Radius unten / oben, Höhe
W0, W1 = 41.0, 25.0          # Schleifenbreite unten / oben
NA, DZ = 1000, 0.3           # Auflösung
LEER = -99.0


def glatt(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def schleife(x, y, w, dreh=0.0, hoch=0.0, rng=None, enden=True, spreiz=0.40):
    """Höhe einer Schleife der Breite w an (x, y); LEER = keine Schleife."""
    rng = rng or np.random.default_rng(1)
    c, s_ = math.cos(dreh), math.sin(dreh)
    x, y = (c * x + s_ * y) / w, (-s_ * x + c * y) / w
    H = np.full(x.shape, LEER)

    def dazu(drin, h):
        np.maximum(H, np.where(drin, h, LEER), out=H)

    for seite in (-1, 1):
        # --- Bandende: schmal am Knoten, unten weit, schwingt nach außen
        if enden:
            wi = seite * (spreiz + rng.uniform(-.07, .07))
            L = 0.86 + rng.uniform(-.05, .06)
            px = x * math.cos(wi) + y * math.sin(wi)      # quer
            s = (x * math.sin(wi) - y * math.cos(wi)) / L  # längs
            sc = np.clip(s, 0, 1)
            b = 0.045 + 0.160 * sc ** 0.85
            t = (px - seite * 0.03 * np.sin(sc * np.pi)) / b
            ende = 0.97 - 0.07 * t * seite - 0.03 * t * t   # schräg geschnitten
            drin = (s > 0) & (np.abs(t) < 1) & (s < ende)
            ph = rng.uniform(-.5, .5)
            h = 0.055 + 0.125 * sc ** 0.9
            h = h + (0.010 + 0.026 * sc) * np.cos(t * 3.8 + ph)          # weiche Längsfalten
            h = h - 0.05 * np.abs(t) ** 6 - 0.035 * glatt(-.05, 0, s - ende)
            dazu(drin, h)
        # --- Schlaufe: am Knoten gerafft, außen bauschig
        wi = hoch + rng.uniform(-.08, .08)
        px = seite * x * math.cos(wi) + y * math.sin(wi)
        py = -seite * x * math.sin(wi) + y * math.cos(wi)
        L = 0.54 + rng.uniform(-.02, .02)
        s = px / L
        sc = np.clip(s, 0, 1)
        kappe = np.clip(1 - np.clip((sc - .72) / .28, 0, 1) ** 2.6, 0, 1) ** .5
        b = (0.060 + 0.135 * glatt(0.0, 0.85, sc)) * (0.25 + 0.75 * kappe)
        mitte = -0.055 * sc ** 2
        t = (py - mitte) / b
        drin = (s > 0) & (s < 1) & (np.abs(t) < 1)
        rund = np.clip(1 - np.abs(t) ** 2.6, 0, 1) ** .5
        bausch = 0.075 + 0.110 * np.sin(np.pi * np.clip(sc * .86 + .07, 0, 1)) ** .9
        h = 0.03 + bausch * (0.30 + 0.70 * rund) * (0.45 + 0.55 * kappe)
        # Raffung: Falten strahlen vom Knoten aus und laufen weich aus
        h = h - 0.026 * (0.5 - 0.5 * np.cos(t * 8.0 + .6)) * (1 - glatt(.25, .85, sc))
        # untere Stofflage der Schlaufe schaut hervor
        kante = -0.52 + 0.30 * (1 - sc)
        h = h - 0.060 * glatt(.10, -.02, t - kante) * glatt(.25, .55, sc)
        dazu(drin, h)
    # --- Knoten: gewickeltes Band
    kx, ky = np.abs(x) / .075, np.abs(y + .005) / .092
    q = kx ** 3.2 + ky ** 3.2
    h = 0.095 + 0.13 * np.clip(1 - q, 0, 1) ** .42 - 0.010 * np.exp(-((x - .022) / .010) ** 2)
    dazu(q < 1, h)
    return np.where(H > LEER / 2, H * w, LEER)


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
    H = 0.5 * np.cos(13 * A) * np.clip((ZT - Z) / 30, 0, 1)   # Kern mit leichten Falten
    frei = np.ones_like(Z, bool)
    zahl = []

    def setze(a0, z0, w, ebene, dreh):
        j = np.nonzero((z > z0 - w * 1.0) & (z < z0 + w * .6))[0]
        j = slice(j[0], j[-1] + 1)
        dx = (np.mod(A[j] - a0 + np.pi, 2 * np.pi) - np.pi) * (kern[j] + 3)
        h = schleife(dx, Z[j] - z0, w, dreh, rng.uniform(-.02, .16), rng)
        # wie Stoff: die neue Schleife liegt auf dem, was schon da ist
        unter = gaussian_filter(H[j], w * .10 / DZ, mode=("nearest", "wrap"))
        H[j] = np.where(h > -50, 0.60 * unter + h + ebene, H[j])
        frei[j] &= h < -50
        zahl.append(w)

    def breite(z0):
        return W0 + (W1 - W0) * z0 / ZT

    # Reihen festlegen, jede gegen die vorige versetzt, leicht unregelmäßig
    reihen, z0, versatz = [], 14.0, 0.0
    while z0 < ZT - 24:
        w = breite(z0)
        r = R0 + (RT - R0) * z0 / ZT + 4
        n = max(3, round(2 * math.pi * r / (w * 1.12)))
        reihen += [(versatz + 2 * math.pi * (i + rng.uniform(-.06, .06)) / n,
                        z0 + rng.uniform(-.10, .10) * w, w * rng.uniform(.90, 1.10)) for i in range(n)]
        versatz += math.pi / n + .06
        z0 += w * 0.44
    # Kranz direkt unter der Spitze, eine davon genau vorn
    for a0 in (30, 150, 270):
        setze(math.radians(a0), ZT - 13, 25, 0.0, 0.0)
    # von oben nach unten auflegen: jede Schleife liegt auf den Bändern der oberen Reihe
    # (mit etwas Zufall, damit manche Bänder über die unteren Schleifen fallen)
    reihen.sort(key=lambda q: -(q[1] + rng.normal(0, .42) * q[2]))
    for q in reihen:
        setze(*q, rng.uniform(0, .6), rng.uniform(-.24, .24))
    innen = (Z > 3) & (Z < ZT - 26)
    print("Schleifen:", len(zahl) + 1, "| Breite", round(min(zahl)), "bis", round(max(zahl)), "mm",
          "| Kern sichtbar: %.0f %%" % (100 * frei[innen].mean()))
    R = begrenze(gaussian_filter(kern + H, 1.0, mode=("nearest", "wrap")), z[1] - z[0])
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


def spitze(w=31):
    """Aufrechte Schleife ganz oben, von vorn und hinten gleich."""
    d = 0.25
    n = round(w * .8 / d)
    xs, ys = np.arange(-n, n + 1) * d, np.arange(-w * .9, w * .7, d)
    X, Y = np.meshgrid(xs, ys)
    h = np.maximum(schleife(X, Y, w, 0, .34, np.random.default_rng(3), enden=False), -1.5)
    h = gaussian_filter(h, 1.0)
    # Schlaufen wachsen mit 45 Grad aus der Mitte heraus, statt frei zu hängen
    for j in range(len(ys) - 2, -1, -1):
        o = h[j + 1]
        nach_innen = np.where(X[j] < 0, np.r_[-1.5, o[:-1]], np.r_[o[1:], -1.5])
        h[j] = np.maximum.reduce([h[j], np.minimum(nach_innen, 2.6) - .05 * d, o - d])
    ny, nx = X.shape
    v = np.vstack([np.stack([X, Y, h], -1).reshape(-1, 3), np.stack([X, Y, X * 0 - 4], -1).reshape(-1, 3)])
    j, i = np.meshgrid(np.arange(ny - 1), np.arange(nx - 1), indexing="ij")
    p = (j * nx + i).ravel(); N = nx * ny
    f = [np.c_[p, p + 1, p + nx + 1], np.c_[p, p + nx + 1, p + nx],
         N + np.c_[p, p + nx + 1, p + 1], N + np.c_[p, p + nx, p + nx + 1]]
    rand = np.r_[np.arange(nx - 1), np.arange(ny - 1) * nx + nx - 1,
                 (ny - 1) * nx + np.arange(nx - 1, 0, -1), np.arange(ny - 1, 0, -1) * nx]
    m_ = np.roll(rand, -1)
    f += [np.c_[rand, rand + N, m_ + N], np.c_[rand, m_ + N, m_]]
    m = Manifold(Mesh(v.astype(np.float32), np.vstack(f).astype(np.uint32)))
    m = m.trim_by_plane((0, 0, 1), -0.02)
    return (m + m.mirror((0, 0, 1))).rotate((90, 0, 0))


if __name__ == "__main__":
    g = (baum() + spitze().translate((0, 0, ZT + 3))).simplify(0.02).to_mesh()
    m = trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts)
    print("Hüllen:", m.body_count, "| Maße:", m.extents.round(1), "| cm3:", round(m.volume / 1000, 1),
          "| dicht:", m.is_watertight, "| Dreiecke:", len(m.faces))
    m.export("schleifenbaum.stl")
    m.export("schleifenbaum.3mf")
