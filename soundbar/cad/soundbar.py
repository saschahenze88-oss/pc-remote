"""Soundbar-Gehäuse, 4 Teile à 240 mm (passt auf Druckbetten >= 250 mm).
Aufruf:  python3 soundbar.py   ->  schreibt STL-Dateien nach ./stl  (Druck-Ausrichtung)
Alle Maße in mm. Treiber-Maße unten anpassen, falls dein gekaufter Treiber abweicht!
"""
import os, math
from build123d import *

# ---------------- Parameter ----------------
L_TOTAL, H, D = 960, 100, 117          # Länge, Höhe, Tiefe der Schale (+3 mm Rückplatte = 120)
SEG = [0, 240, 480, 720, 960]
T   = 4.0                              # Wandstärke
FT  = 5.6                              # Frontwand (4 + 1.6 Gitter-Vertiefung)
PT  = 3.0                              # Rückplatte
ZC  = 50                               # Mittelhöhe der Treiber

# Treiber: (Durchmesser Ausschnitt, Durchmesser Flansch-Vertiefung, Tiefe der Vertiefung)
D2  = (45.0, 55.5, 2.0)                # 2"-Breitband (Front/oben/seitlich)
D3  = (66.0, 78.0, 2.0)                # 3"-Tieftöner und 3"-Passivmembran
FRONT_FULL = [135, 205, 275, 685, 755, 825]     # x der 6 Frontlautsprecher
FRONT_WOOF = [60, 900]                           # x der 2 Breitband-Bass-Treiber 3" (treiben die Passivmembranen)
UP_X       = [175, 785]                          # 2 nach oben
SIDE       = [(0, 'L'), (960, 'R')]              # 2 seitlich (Stirnwände)
PR_X       = [45, 115, 845, 915]                 # x der 4 ovalen Passivmembranen (Rückplatten Seg. 1+4)
PR_CUT     = (40.0, 84.0)                        # oval: Breite x Höhe Ausschnitt
PR_FLANGE  = (50.0, 94.0)                        # oval: Flansch-Vertiefung
TWEETER    = (34.0, 44.0, 2.0)                   # 1"-Kalotten-Hochtöner: Ausschnitt, Flansch, Tiefe
TW_X       = [335, 625]                          # 2 Hochtöner vorne
RAD        = 6.0                                 # Rundung der Vorderkanten
GM         = 8                                   # Rand Frontgitter oben/unten
UP_TILT    = 15.0                                # Atmos-Neigung der Deckenlautsprecher (Grad, Richtung Hörer/vorne)
KNOB = (440, 7.2)                      # Lautstärke-Poti (x, Bohrung)
LED  = (400, 5.2)

def box(x0,x1,y0,y1,z0,z1): return Pos((x0+x1)/2,(y0+y1)/2,(z0+z1)/2)*Box(x1-x0,y1-y0,z1-z0)
def cy(x,z,r,y0,y1): return Pos(x,(y0+y1)/2,z)*(Rot(X=90)*Cylinder(r,y1-y0))   # Achse = Y
def cz(x,y,r,z0,z1): return Pos(x,y,(z0+z1)/2)*Cylinder(r,z1-z0)                # Achse = Z
def cx(y,z,r,x0,x1): return Pos((x0+x1)/2,y,z)*(Rot(Y=90)*Cylinder(r,x1-x0))    # Achse = X
def oval(x,z,w,h,y0,y1):
    k=(h-w)/2; return box(x-w/2,x+w/2,y0,y1,z-k,z+k)+cy(x,z-k,w/2,y0,y1)+cy(x,z+k,w/2,y0,y1)
def hexpocket(y,z,xa,xb,across=5.9):
    R=across/math.sqrt(3); pts=[Vector(xa,y+R*math.cos(math.radians(a)),z+R*math.sin(math.radians(a))) for a in range(0,360,60)]
    return Solid.extrude(Face(Wire.make_polygon(pts,close=True)),Vector(xb-xa,0,0))

BOLTS=[(30,15),(30,85),(100,15),(100,85)]       # (y,z) der M3-Schrauben an den Stößen
POSTS=lambda x0,x1:[(x0+T+3,7),(x1-T-3,7),(x0+T+3,H-7),(x1-T-3,H-7)]   # Rückplatten-Domen

def segment(i):
    x0,x1=SEG[i],SEG[i+1]; first=i==0; last=i==3
    s=box(x0,x1,0,D,0,H)
    ed=[e for e in s.edges() if abs(e.center().Y)<0.1 and abs(e.length-(x1-x0))<0.1]            # Front oben/unten
    ed+=[e for e in s.edges() if first and abs(e.center().X-x0)<0.1 and abs(e.center().Y)<0.1 and abs(e.length-H)<0.1]
    ed+=[e for e in s.edges() if last and abs(e.center().X-x1)<0.1 and abs(e.center().Y)<0.1 and abs(e.length-H)<0.1]
    ed+=[e for e in s.edges() if first and abs(e.center().X-x0)<0.1 and abs(e.length-D)<0.1]   # Stirn oben/unten
    ed+=[e for e in s.edges() if last and abs(e.center().X-x1)<0.1 and abs(e.length-D)<0.1]
    s=fillet(ed,RAD)
    s-=box(x0+T,x1-T,FT,D+1,T,H-T)
    s-=box(x0+5,x1-5,-1,1.6,GM,H-GM)                       # Vertiefung fürs Frontgitter
    for x in FRONT_FULL+FRONT_WOOF:
        if x0<x<x1:
            hole,rec,dep=(D3 if x in FRONT_WOOF else D2)
            s-=cy(x,ZC,hole/2,-1,FT+1); s-=cy(x,ZC,rec/2,FT-dep,FT+0.01)
    for x in UP_X:                                        # Atmos: geneigter Ring, Flansch innen
        if x0<x<x1:
            ring=Pos(x,60,H-2)*Rot(X=UP_TILT)*(Pos(0,0,-1)*Cylinder(31,18))
            s+=ring
            s-=Pos(x,60,H-2)*Rot(X=UP_TILT)*Cylinder(D2[0]/2,60)
            s-=Pos(x,60,H-2)*Rot(X=UP_TILT)*(Pos(0,0,-9)*Cylinder(D2[1]/2,4))   # Flansch-Vertiefung
    if first: s-=cx(58,ZC,D2[0]/2,-1,T+1); s-=cx(58,ZC,D2[1]/2,T-2,T+0.01)
    if last:  s-=cx(58,ZC,D2[0]/2,x1-T-1,x1+1); s-=cx(58,ZC,D2[1]/2,x1-T-0.01,x1-T+2)
    for x in TW_X:
        if x0<x<x1: s-=cy(x,ZC,TWEETER[0]/2,-1,FT+1); s-=cy(x,ZC,TWEETER[1]/2,FT-TWEETER[2],FT+0.01)
    if i==1:
        s-=cy(KNOB[0],ZC,KNOB[1]/2,-1,FT+1); s-=cy(LED[0],ZC,LED[1]/2,-1,FT+1)
    # Stöße: Kabeldurchgang + M3-Schrauben + Mutternfach (in der linken Wand des rechten Segments)
    if not last:
        cab=30 if i==1 else 16
        s-=cx(70,ZC,cab/2,x1-T-1,x1+1)
        for y,z in BOLTS: s-=cx(y,z,1.75,x1-T-1,x1+1)
    if not first:
        cab=30 if i==2 else 16
        s-=cx(70,ZC,cab/2,x0-1,x0+T+1)
        for y,z in BOLTS: s-=cx(y,z,1.75,x0-1,x0+T+1); s-=hexpocket(y,z,x0+T-2.5,x0+T+0.01)
    for x,z in POSTS(x0,x1):                              # Domen für Rückplatte (M3 selbstschneidend)
        s+=cy(x,z,4.0,D-12,D); s-=cy(x,z,1.3,D-10,D+0.1)
    if i in (1,2):                                        # Sockel für Montageplatte
        for xl,y in [(14,40),(226,40),(14,102),(226,102)]:
            s+=cz(x0+xl,y,4.0,T-0.5,T+9); s-=cz(x0+xl,y,1.3,T+1,T+9.1)
    return s

def rear_plate(i):
    x0,x1=SEG[i],SEG[i+1]
    p=box(x0,x1,D,D+PT,0,H)
    for x,z in POSTS(x0,x1): p-=cy(x,z,1.7,D-1,D+PT+1)
    xm=x0
    if i in (0,3):
        for x in PR_X:
            if x0<x<x1: p-=oval(x,ZC,PR_CUT[0],PR_CUT[1],D-1,D+PT+1); p-=oval(x,ZC,PR_FLANGE[0],PR_FLANGE[1],D-0.01,D+1.5)
    if i==1:
        p-=cy(xm+40,70,5.6,D-1,D+PT+1)                       # DC-Buchse 5,5/2,1 (Ø11)
        p-=box(xm+40-9.6,xm+40+9.6,D-1,D+PT+1,35-6.5,35+6.5) # Kippschalter 19,2x13
        p-=box(xm+150-8.2,xm+150+8.2,D-1,D+PT+1,ZC-3.4,ZC+3.4) # HDMI-ARC-Buchse 16,4x6,8
        for k in range(5): p-=box(xm+195+k*7-1.25,xm+195+k*7+1.25,D-1,D+PT+1,25,75)  # Lüftungsschlitze
    if i==2:
        p-=cy(xm+60,ZC,3.2,D-1,D+PT+1)                       # AUX 3,5 mm
        for k in range(10): p-=box(xm+110+k*10-1.25,xm+110+k*10+1.25,D-1,D+PT+1,25,75)
    return p

def tray():   # Montageplatte, auf die 4 Sockel in Segment 2 / 3 geschraubt
    t=box(6,234,34,108,T+9,T+11.5)
    for xl,y in [(14,40),(226,40),(14,102),(226,102)]: t-=cz(xl,y,1.7,T+8,T+12)
    for gx in range(30,220,20):                                # 5-mm-Schlitze für Kabelbinder
        for gy in (55,75,95): t-=box(gx-1.5,gx+1.5,gy-5,gy+5,T+8,T+12)
    return t

def grille(i):
    x0,x1=SEG[i],SEG[i+1]; w=x1-x0-10-0.4; h=H-10-0.4
    g=box(x0+5.2,x1-5.2,0,1.4,GM+.2,H-GM-.2)
    cuts=[]
    for x in FRONT_FULL+FRONT_WOOF:
        if x0<x<x1:
            r=(D3[0] if x in FRONT_WOOF else D2[0])/2-2
            n=int(r//2.6)
            for a in range(-n,n+1):
                for b in range(-n,n+1):
                    px,pz=a*5.0*(1),b*5.0
                    if math.hypot(px,pz)<=r: cuts.append(cy(x+px,ZC+pz,1.5,-1,3))
    for x in TW_X:
        if x0<x<x1:
            r=TWEETER[0]/2-2; n=int(r//2.6)
            for a in range(-n,n+1):
                for b in range(-n,n+1):
                    if math.hypot(a*5.0,b*5.0)<=r: cuts.append(cy(x+a*5.0,ZC+b*5.0,1.5,-1,3))
    if i==1:
        cuts+= [cy(KNOB[0],ZC,5,-1,3), cy(LED[0],ZC,3.2,-1,3)]
    return g-Compound(cuts) if cuts else g

def to_print(shape,name,rot=True):
    """Front nach unten auf das Druckbett (Y -> Z), Ursprung bei 0."""
    s=shape
    if rot: s=Rot(X=90)*s; s=Pos(0,H,0)*s
    bb=s.bounding_box(); s=Pos(-bb.min.X,-bb.min.Y,-bb.min.Z)*s
    path=os.path.join(os.path.dirname(__file__),'stl',name+'.stl'); export_stl(s,path,tolerance=0.05,angular_tolerance=0.2)
    bb=s.bounding_box(); print(f"{name:28s} {bb.size.X:6.1f} x {bb.size.Y:6.1f} x {bb.size.Z:6.1f} mm  Vol {s.volume/1000:7.1f} cm3  valid={s.is_valid}")
    return s

if __name__=='__main__':
    names=['1_links_aussen','2_mitte_links','3_mitte_rechts','4_rechts_aussen']
    for i in range(4):
        to_print(segment(i),f'seg{names[i]}')
        to_print(rear_plate(i),f'rueckplatte_{names[i]}',rot=False)
        to_print(grille(i),f'frontgitter_{names[i]}',rot=False)
    to_print(tray(),'montageplatte_2x_drucken',rot=False)
