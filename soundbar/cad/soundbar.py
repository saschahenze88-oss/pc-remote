"""Soundbar "AURA" v3 – 7 Segmente à 200 mm = 1400 mm (jedes Teil passt auf Druckbetten >= 220 x 220 mm).
Aufruf:  python3 soundbar.py   ->  schreibt STL-Dateien nach ./stl  (Druck-Ausrichtung)
Alle Maße in mm. Treiber-/Membran-Maße stehen oben als Parameter – vor dem Druck mit den gekauften Teilen abgleichen!
Koordinaten: x = Länge (0 = links), y = Tiefe (0 = Front), z = Höhe (0 = Unterseite).

Aufteilung (von links):  1 Ambiente L | 2 Paar L1 | 3 Paar L2 | 4 Elektronik | 5 Paar R1 | 6 Paar R2 | 7 Ambiente R
  Ambiente = Seitentreiber (Stirnwand) + Deckentreiber (15° geneigt, Atmos)
  Paar     = 2 Breitband vorne + 1 große ovale Passivmembran quer auf der Rückseite, eigene dichte Kammer
  Elektronik = Verstärker, 2 Hochtöner, Lautstärke, LED, Anschlüsse (belüftet, von den Lautsprecherkammern getrennt)
"""
import os, math
from build123d import *

SEG   = [0,200,400,600,800,1000,1200,1400]
NSEG  = 7
H, D  = 120, 156                       # Höhe, Tiefe der Schale (+ PT Rückplatte = 160 gesamt)
T, TE = 4.0, 10.0                      # Wand / Stirnwand außen (dicker wegen Seitentreiber-Tasche)
FT, PT = 10.0, 4.0                     # Frontwand, Rückplatte
ZC    = H/2
RAD   = 10.0                           # Rundung Vorderkanten/Stirnseiten

# ---- Breitbandtreiber 3,5" (Annahme Dayton DSA90-8: Rahmen Ø92, Frontmontage mit Lippe) – NACHMESSEN! ----
BB = dict(hole=72.0, lip=92.6, lip_d=3.0, gr=98.0, gr_d=2.0)
# ---- Hochtöner 1" (Annahme Dayton ND25FA-4: Frontplatte Ø66, Ausschnitt Ø45) ----
TW = dict(hole=45.0, lip=66.6, lip_d=3.0, gr=72.0, gr_d=2.0)
PAIR_SEGS = (1,2,4,5)                  # Segmente mit Paar + Passivmembran
BB_FRONT = [SEG[i]+dx for i in PAIR_SEGS for dx in (52,148)]     # 8 Breitband vorne
TW_X     = [640, 760]                  # 2 Hochtöner (Segment 4)
UP_X     = [140, 1260]                 # 2 Deckentreiber (Segmente 1 und 7)
AMB_Y    = 70                          # Tiefe von Decken- und Seitentreiber
UP_TILT  = 30.0                        # Atmos-Neigung nach vorn zum Hörer (Grad)
UP_PIVOT = H-12
RING_R   = 52.0
PR_X     = [SEG[i]+100 for i in PAIR_SEGS]                       # Passivmembran je Paar-Kammer
PR_CUT, PR_FLANGE = (160.0, 90.0), (174.0, 104.0)                # ovale Membran quer: Länge x Höhe
KNOB, LED = (722, 7.2), (678, 5.2)
BOLTS=[(40,16),(40,60),(40,104),(115,16),(115,60),(115,104)]     # (y,z) M3 je Stoß
WIRE=[(100,30),(100,90)]               # Kabeldurchführungen Ø10 (mit Silikon verschließen!)
SOCK=[(14,52),(186,52),(14,140),(186,140)]                       # Sockel Montageplatte im Elektronik-Segment
BOARD=(122.0,92.0)                     # KABD-4100 laut Dayton 4,8x3,6 Zoll, Löcher 111,76x81,28

def box(x0,x1,y0,y1,z0,z1): return Pos((x0+x1)/2,(y0+y1)/2,(z0+z1)/2)*Box(x1-x0,y1-y0,z1-z0)
def cy(x,z,r,y0,y1): return Pos(x,(y0+y1)/2,z)*(Rot(X=90)*Cylinder(r,y1-y0))
def cz(x,y,r,z0,z1): return Pos(x,y,(z0+z1)/2)*Cylinder(r,z1-z0)
def cx(y,z,r,x0,x1): return Pos((x0+x1)/2,y,z)*(Rot(Y=90)*Cylinder(r,x1-x0))
def ovalh(x,z,w,h,y0,y1):
    k=(w-h)/2; return box(x-k,x+k,y0,y1,z-h/2,z+h/2)+cy(x-k,z,h/2,y0,y1)+cy(x+k,z,h/2,y0,y1)
def hexpocket(y,z,xa,xb,across=5.9):
    R=across/math.sqrt(3); pts=[Vector(xa,y+R*math.cos(math.radians(a)),z+R*math.sin(math.radians(a))) for a in range(0,360,60)]
    return Solid.extrude(Face(Wire.make_polygon(pts,close=True)),Vector(xb-xa,0,0))
def front_driver(s,x,spec):
    s-=cy(x,ZC,spec['hole']/2,-1,FT+1); s-=cy(x,ZC,spec['gr']/2,-1,spec['gr_d']); s-=cy(x,ZC,spec['lip']/2,spec['gr_d']-0.01,spec['gr_d']+spec['lip_d'])
    return s
def left_in(i):  return SEG[i]+(TE if i==0 else T)
def right_in(i): return SEG[i+1]-(TE if i==NSEG-1 else T)

def segment(i):
    x0,x1=SEG[i],SEG[i+1]; first=i==0; last=i==NSEG-1
    s=box(x0,x1,0,D,0,H)
    ed =[e for e in s.edges() if abs(e.center().Y)<0.1 and abs(e.length-(x1-x0))<0.1]
    ed+=[e for e in s.edges() if first and abs(e.center().X-x0)<0.1 and (abs(e.center().Y)<0.1 and abs(e.length-H)<0.1 or abs(e.length-D)<0.1)]
    ed+=[e for e in s.edges() if last  and abs(e.center().X-x1)<0.1 and (abs(e.center().Y)<0.1 and abs(e.length-H)<0.1 or abs(e.length-D)<0.1)]
    s=fillet(ed,RAD)
    s-=box(left_in(i),right_in(i),FT,D+1,T,H-T)
    for x in BB_FRONT:
        if x0<x<x1: s=front_driver(s,x,BB)
    for x in TW_X:
        if x0<x<x1: s=front_driver(s,x,TW)
    for x in UP_X:                                            # Atmos-Ring
        if x0<x<x1:
            P=lambda sh: Pos(x,AMB_Y,UP_PIVOT)*Rot(X=UP_TILT)*sh
            s+=P(Pos(0,0,-1)*Cylinder(RING_R,18))
            s-=P(Cylinder(BB['hole']/2,80)); s-=P(Pos(0,0,3)*Cylinder(BB['lip']/2,3.01)); s-=P(Pos(0,0,6)*Cylinder(BB['gr']/2,4))
    if first:  s-=cx(AMB_Y,ZC,BB['hole']/2,-1,TE+1); s-=cx(AMB_Y,ZC,BB['gr']/2,-1,BB['gr_d']); s-=cx(AMB_Y,ZC,BB['lip']/2,BB['gr_d']-.01,BB['gr_d']+BB['lip_d'])
    if last:   s-=cx(AMB_Y,ZC,BB['hole']/2,x1-TE-1,x1+1); s-=cx(AMB_Y,ZC,BB['gr']/2,x1-BB['gr_d'],x1+1); s-=cx(AMB_Y,ZC,BB['lip']/2,x1-BB['gr_d']-BB['lip_d'],x1-BB['gr_d']+.01)
    if x0<KNOB[0]<x1: s-=cy(KNOB[0],ZC,KNOB[1]/2,-1,FT+1); s-=cy(LED[0],ZC,LED[1]/2,-1,FT+1)
    s-=box(x0-1,x1+1,14,22,-1,1.5)                            # Lichtrille Unterseite
    if i==3: s-=cz(x0+30,18,4,-1,T+1)
    if not last:
        for y,z in WIRE: s-=cx(y,z,5,x1-T-1,x1+1)
        for y,z in BOLTS: s-=cx(y,z,1.75,x1-T-1,x1+1)
    if not first:
        for y,z in WIRE: s-=cx(y,z,5,x0-1,x0+T+1)
        for y,z in BOLTS: s-=cx(y,z,1.75,x0-1,x0+T+1); s-=hexpocket(y,z,x0+T-2.5,x0+T+0.01)
    for x,z in POSTS(i): s+=cy(x,z,4.0,D-12,D); s-=cy(x,z,1.3,D-10,D+0.1)
    if i==3:
        for xl,y in SOCK: s+=cz(x0+xl,y,4.0,T-0.5,T+9); s-=cz(x0+xl,y,1.3,T+1,T+9.1)
        for xa,xb in ((x0+T,x0+T+6),(x1-T-6,x1-T)): s+=box(xa,xb,46,146,68,72)       # Auflage Regal
        for k in range(8): s-=box(x0+50+k*13-1.25,x0+50+k*13+1.25,60,120,H-T-1,H+1)      # Lüftung oben
    return s

def POSTS(i):
    xl,xr=left_in(i)+3,right_in(i)-3; xm=(SEG[i]+SEG[i+1])/2
    return [(xl,7),(xm,7),(xr,7),(xl,H-7),(xm,H-7),(xr,H-7)]

def rear_plate(i):
    x0,x1=SEG[i],SEG[i+1]
    p=box(x0,x1,D,D+PT,0,H)
    for x,z in POSTS(i): p-=cy(x,z,1.7,D-1,D+PT+1)
    if i in PAIR_SEGS:
        x=x0+100; p-=ovalh(x,ZC,PR_CUT[0],PR_CUT[1],D-1,D+PT+1); p-=ovalh(x,ZC,PR_FLANGE[0],PR_FLANGE[1],D-0.01,D+2)
    if i==3:
        p-=cy(x0+35,86,5.6,D-1,D+PT+1)                                    # DC-Buchse
        p-=box(x0+35-9.6,x0+35+9.6,D-1,D+PT+1,52-6.5,52+6.5)             # Kippschalter 19,2 x 13
        p-=box(x0+100-8.2,x0+100+8.2,D-1,D+PT+1,88-3.4,88+3.4)           # HDMI-Buchse ARC-Modul (Regal)
        p-=cy(x0+150,88,3.2,D-1,D+PT+1)                                   # AUX 3,5 mm
        for k in range(6): p-=box(x0+30+k*10-1.25,x0+30+k*10+1.25,D-1,D+PT+1,20,40)
    return p

def tray():       # Montageplatte Verstärkerboard (liegt auf 4 Sockeln)
    t=box(6,194,46,146,T+9,T+11.5)
    for xl,y in SOCK: t-=cz(xl,y,1.7,T+8,T+12)
    for gx in range(30,180,15):
        for gy in (65,85,105,125): t-=box(gx-1.5,gx+1.5,gy-5,gy+5,T+8,T+12)
    return t
def shelf():      # Regal für ARC-Modul
    t=box(10,190,46,146,72,74.5)
    for gx in range(30,180,20):
        for gy in (65,100,130): t-=box(gx-1.5,gx+1.5,gy-5,gy+5,71,75.5)
    return t

def disc(d_out, holes_r, pitch=5.0, hole=3.0, spike=12.0, hub=9.0):
    """Kupfer-Gitter mit Spitze in der Mitte (Kegel) + Ring aus 8 Mini-Spitzen."""
    g=Cylinder(d_out/2,1.6,align=(Align.CENTER,Align.CENTER,Align.MIN)); cuts=[]
    n=int(holes_r/pitch)+2
    for a in range(-n,n+1):
        for b in range(-n,n+1):
            px=a*pitch+(b%2)*pitch/2; pz=b*pitch*0.866
            r=math.hypot(px,pz)
            if hub+2.5<r<=holes_r: cuts.append(Pos(px,pz,-1)*Cylinder(hole/2,4,align=(Align.CENTER,Align.CENTER,Align.MIN)))
    g=g-Compound(cuts)
    g+=Pos(0,0,1.5)*Cone(hub,0.4,spike)                        # Haupt-Spitze
    for k in range(8):
        an=math.radians(k*45+22.5); rr=hub+5.5
        g+=Pos(rr*math.cos(an),rr*math.sin(an),1.5)*Cone(2.6,0.3,spike*0.4)
    return g

def to_print(shape,name,rot=True):
    s=shape
    if rot: s=Rot(X=90)*s; s=Pos(0,H+40,0)*s
    bb=s.bounding_box(); s=Pos(-bb.min.X,-bb.min.Y,-bb.min.Z)*s
    path=os.path.join(os.path.dirname(__file__),'stl',name+'.stl'); export_stl(s,path,tolerance=0.05,angular_tolerance=0.2)
    bb=s.bounding_box(); print(f"{name:30s} {bb.size.X:6.1f} x {bb.size.Y:6.1f} x {bb.size.Z:6.1f} mm  Vol {s.volume/1000:7.1f} cm3  valid={s.is_valid}")
    return s

if __name__=='__main__':
    for i in range(NSEG):
        to_print(segment(i),f'teil{i+1}_gehaeuse')
        to_print(rear_plate(i),f'teil{i+1}_rueckplatte',rot=False)
    to_print(tray(),'montageplatte_boden',rot=False)
    to_print(shelf(),'regal_arc_modul',rot=False)
    to_print(disc(97.6,40),'gitter_breitband_12x',rot=False)
    to_print(disc(71.6,28,spike=7.0,hub=6.0),'gitter_hochtoener_2x',rot=False)
