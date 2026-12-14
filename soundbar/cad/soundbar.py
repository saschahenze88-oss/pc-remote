"""Soundbar "AURA" – Gehäuse in 6 Teilen à 200 mm (passt auf Druckbetten >= 220 x 220 mm).
Aufruf:  python3 soundbar.py   ->  schreibt STL-Dateien nach ./stl  (Druck-Ausrichtung, Ursprung 0,0,0)
Alle Maße in mm. Treiber-Maße unten anpassen, falls dein gekaufter Treiber abweicht!
Koordinaten: x = Länge (0 = links), y = Tiefe (0 = Front), z = Höhe (0 = Unterseite).
"""
import os, math
from build123d import *

# ---------------- Gesamtmaße ----------------
SEG   = [0, 200, 400, 600, 800, 1000, 1200]      # 6 Teile
H, D  = 110, 130                                  # Höhe, Tiefe der Schale (+3 mm Rückplatte = 133 gesamt)
T, FT, PT = 4.0, 8.0, 3.0                         # Wand, Frontwand, Rückplatte
ZC    = H/2                                       # Mittelhöhe der Treiber
RAD   = 10.0                                      # Rundung der Vorderkanten / Stirnseiten

# ---------------- Treiber ----------------
BB   = (66.0, 78.0, 2.0, 74.0, 2.0)               # 3"-Breitband: Ausschnitt, Flansch-Vertiefung innen, Tiefe, Gitter-Vertiefung außen, Tiefe
TW   = (34.0, 44.0, 2.0, 42.0, 2.0)               # 1"-Hochtöner
BB_FRONT = [50, 150, 250, 350, 850, 950, 1050, 1150]   # 8 Breitband vorne (äußere = Bass-Treiber für die Passivmembranen)
TW_X     = [440, 760]                             # 2 Hochtöner vorne
UP_X     = [300, 900]                             # 2 Breitband nach oben (geneigt)
UP_Y     = 72                                     # Tiefe der Deckentreiber
UP_TILT  = 15.0                                   # Atmos-Neigung (Grad) zum Hörer
SIDE_Y   = 82                                     # Tiefe der Seitentreiber (Stirnwände)
PR_X     = [40, 105, 1095, 1160]                  # 4 ovale Passivmembranen (Rückplatten 1 und 6)
PR_CUT, PR_FLANGE = (44.0, 90.0), (54.0, 100.0)   # oval Breite x Höhe
KNOB, LED = (560, 7.2), (520, 5.2)                # Lautstärke-Poti, Status-LED (x, Bohrung)

def box(x0,x1,y0,y1,z0,z1): return Pos((x0+x1)/2,(y0+y1)/2,(z0+z1)/2)*Box(x1-x0,y1-y0,z1-z0)
def cy(x,z,r,y0,y1): return Pos(x,(y0+y1)/2,z)*(Rot(X=90)*Cylinder(r,y1-y0))   # Achse = Y
def cz(x,y,r,z0,z1): return Pos(x,y,(z0+z1)/2)*Cylinder(r,z1-z0)                # Achse = Z
def cx(y,z,r,x0,x1): return Pos((x0+x1)/2,y,z)*(Rot(Y=90)*Cylinder(r,x1-x0))    # Achse = X
def oval(x,z,w,h,y0,y1):
    k=(h-w)/2; return box(x-w/2,x+w/2,y0,y1,z-k,z+k)+cy(x,z-k,w/2,y0,y1)+cy(x,z+k,w/2,y0,y1)
def hexpocket(y,z,xa,xb,across=5.9):
    R=across/math.sqrt(3); pts=[Vector(xa,y+R*math.cos(math.radians(a)),z+R*math.sin(math.radians(a))) for a in range(0,360,60)]
    return Solid.extrude(Face(Wire.make_polygon(pts,close=True)),Vector(xb-xa,0,0))

BOLTS=[(35,15),(35,H-15),(110,15),(110,H-15)]
POSTS=lambda x0,x1:[(x0+T+3,7),(x1-T-3,7),(x0+T+3,H-7),(x1-T-3,H-7)]
TRAY_SEGS=(2,3)                                   # Segmente mit Elektronik (0-basiert)
SOCK=[(14,40),(186,40),(14,102),(186,102)]        # Sockel (x lokal, y)

def segment(i):
    x0,x1=SEG[i],SEG[i+1]; first=i==0; last=i==5
    s=box(x0,x1,0,D,0,H)
    ed =[e for e in s.edges() if abs(e.center().Y)<0.1 and abs(e.length-(x1-x0))<0.1]
    ed+=[e for e in s.edges() if first and abs(e.center().X-x0)<0.1 and (abs(e.center().Y)<0.1 and abs(e.length-H)<0.1 or abs(e.length-D)<0.1)]
    ed+=[e for e in s.edges() if last  and abs(e.center().X-x1)<0.1 and (abs(e.center().Y)<0.1 and abs(e.length-H)<0.1 or abs(e.length-D)<0.1)]
    s=fillet(ed,RAD)
    s-=box(x0+T,x1-T,FT,D+1,T,H-T)
    # Treiber vorne (Ausschnitt, Flansch innen, Gitter-Vertiefung außen)
    for x in BB_FRONT:
        if x0<x<x1:
            s-=cy(x,ZC,BB[0]/2,-1,FT+1); s-=cy(x,ZC,BB[1]/2,FT-BB[2],FT+0.01); s-=cy(x,ZC,BB[3]/2,-1,BB[4])
    for x in TW_X:
        if x0<x<x1:
            s-=cy(x,ZC,TW[0]/2,-1,FT+1); s-=cy(x,ZC,TW[1]/2,FT-TW[2],FT+0.01); s-=cy(x,ZC,TW[3]/2,-1,TW[4])
    # Atmos: geneigter Ring (Flansch innen, Gitter-Vertiefung außen)
    for x in UP_X:
        if x0<x<x1:
            P=lambda sh: Pos(x,UP_Y,H-10)*Rot(X=UP_TILT)*sh
            s+=P(Pos(0,0,-1)*Cylinder(46,18))
            s-=P(Cylinder(BB[0]/2,80)); s-=P(Pos(0,0,-9)*Cylinder(BB[1]/2,4)); s-=P(Pos(0,0,7)*Cylinder(BB[3]/2,4))
    # Seitentreiber in den Stirnwänden
    if first: s-=cx(SIDE_Y,ZC,BB[0]/2,-1,T+1); s-=cx(SIDE_Y,ZC,BB[1]/2,T-2,T+0.01); s-=cx(SIDE_Y,ZC,BB[3]/2,-1,2)
    if last:  s-=cx(SIDE_Y,ZC,BB[0]/2,x1-T-1,x1+1); s-=cx(SIDE_Y,ZC,BB[1]/2,x1-T-0.01,x1-T+2); s-=cx(SIDE_Y,ZC,BB[3]/2,x1-2,x1+1)
    if x0<KNOB[0]<x1: s-=cy(KNOB[0],ZC,KNOB[1]/2,-1,FT+1); s-=cy(LED[0],ZC,LED[1]/2,-1,FT+1)
    # Lichtrille an der Unterseite (LED-Streifen 5 V, 8 mm breit) + Kabeldurchgang
    s-=box(x0-1,x1+1,14,22,-1,1.5)
    if i==2: s-=cz(x0+30,18,4,-1,T+1)
    # Stöße: Kabeldurchgang, M3-Schrauben, Mutternfach
    cab=lambda xj: 40 if xj==600 else 20
    if not last:
        s-=cx(75,ZC,cab(x1)/2,x1-T-1,x1+1)
        for y,z in BOLTS: s-=cx(y,z,1.75,x1-T-1,x1+1)
    if not first:
        s-=cx(75,ZC,cab(x0)/2,x0-1,x0+T+1)
        for y,z in BOLTS: s-=cx(y,z,1.75,x0-1,x0+T+1); s-=hexpocket(y,z,x0+T-2.5,x0+T+0.01)
    for x,z in POSTS(x0,x1): s+=cy(x,z,4.0,D-12,D); s-=cy(x,z,1.3,D-10,D+0.1)
    if i in TRAY_SEGS:
        for xl,y in SOCK: s+=cz(x0+xl,y,4.0,T-0.5,T+9); s-=cz(x0+xl,y,1.3,T+1,T+9.1)
    return s

def rear_plate(i):
    x0,x1=SEG[i],SEG[i+1]
    p=box(x0,x1,D,D+PT,0,H)
    for x,z in POSTS(x0,x1): p-=cy(x,z,1.7,D-1,D+PT+1)
    for x in PR_X:
        if x0<x<x1: p-=oval(x,ZC,PR_CUT[0],PR_CUT[1],D-1,D+PT+1); p-=oval(x,ZC,PR_FLANGE[0],PR_FLANGE[1],D-0.01,D+1.5)
    if i==2:
        p-=cy(x0+40,78,5.6,D-1,D+PT+1)                                   # DC-Buchse 5,5/2,1 (Ø11)
        p-=box(x0+40-9.6,x0+40+9.6,D-1,D+PT+1,38-6.5,38+6.5)             # Kippschalter 19,2 x 13
        p-=box(x0+110-8.2,x0+110+8.2,D-1,D+PT+1,ZC-3.4,ZC+3.4)           # HDMI-Buchse 16,4 x 6,8
        for k in range(5): p-=box(x0+150+k*8-1.25,x0+150+k*8+1.25,D-1,D+PT+1,25,85)
    if i==3:
        p-=cy(x0+40,ZC,3.2,D-1,D+PT+1)                                   # AUX 3,5 mm
        for k in range(10): p-=box(x0+80+k*10-1.25,x0+80+k*10+1.25,D-1,D+PT+1,25,85)
    return p

def tray():
    t=box(6,194,34,108,T+9,T+11.5)
    for xl,y in SOCK: t-=cz(xl,y,1.7,T+8,T+12)
    for gx in range(30,180,20):
        for gy in (55,75,95): t-=box(gx-1.5,gx+1.5,gy-5,gy+5,T+8,T+12)
    return t

def disc(d_out, holes_r):
    """Rundes Gitter (kupferfarben), 1.6 mm dick, Sechseck-Lochmuster; liegt flach, Außenseite = Z+"""
    g=Cylinder(d_out/2,1.6,align=(Align.CENTER,Align.CENTER,Align.MIN))
    cuts=[]; pitch=4.6
    for a in range(-12,13):
        for b in range(-12,13):
            px=a*pitch+(b%2)*pitch/2; pz=b*pitch*0.866
            if math.hypot(px,pz)<=holes_r: cuts.append(Pos(px,pz,-1)*Cylinder(1.3,4,align=(Align.CENTER,Align.CENTER,Align.MIN)))
    return g-Compound(cuts)

def to_print(shape,name,rot=True):
    s=shape
    if rot: s=Rot(X=90)*s; s=Pos(0,H+30,0)*s        # Front nach unten (Y -> Z)
    bb=s.bounding_box(); s=Pos(-bb.min.X,-bb.min.Y,-bb.min.Z)*s
    path=os.path.join(os.path.dirname(__file__),'stl',name+'.stl'); export_stl(s,path,tolerance=0.05,angular_tolerance=0.2)
    bb=s.bounding_box(); print(f"{name:30s} {bb.size.X:6.1f} x {bb.size.Y:6.1f} x {bb.size.Z:6.1f} mm  Vol {s.volume/1000:7.1f} cm3  valid={s.is_valid}")
    return s

if __name__=='__main__':
    for i in range(6):
        to_print(segment(i),f'teil{i+1}_gehaeuse')
        to_print(rear_plate(i),f'teil{i+1}_rueckplatte',rot=False)
    to_print(tray(),'montageplatte_2x',rot=False)
    to_print(disc(73.6,29),'gitter_3zoll_12x',rot=False)
    to_print(disc(41.6,13),'gitter_hochtoener_2x',rot=False)
