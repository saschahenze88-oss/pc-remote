import sys, os, math, numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, FancyBboxPatch, Polygon
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','cad')); import soundbar as S
out=os.path.dirname(__file__)
BG='#12141a'; BODY='#23262f'; BODY2='#2d313c'; EDGE='#6b7280'; CU='#c98a4b'; CU2='#e6b27a'; TEAL='#2ee6d6'; TXT='#e9ecf2'; DIM='#9aa3b2'; RED='#ff6b6b'; PRC='#4f6d7a'; GRN='#7bd88f'; BUT='#454b57'
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':TXT})
L,H,D=S.SEG[-1],S.H,S.D
def sheet(title,sub=None,w=16,h=4.2):
    fig,ax=plt.subplots(figsize=(w,h)); fig.patch.set_facecolor(BG); ax.set_facecolor(BG); ax.set_aspect('equal'); ax.axis('off')
    fig.text(0.5,0.97,title,color=CU2,fontsize=14,fontweight='bold',va='top',ha='center')
    if sub: fig.text(0.5,0.91,sub,color=DIM,fontsize=9,va='top',ha='center')
    return fig,ax
def save(fig,name): fig.savefig(f'{out}/{name}.png',dpi=130,facecolor=BG,bbox_inches='tight',pad_inches=.25); plt.close(fig)
def dim(ax,x0,y0,x1,y1,txt,col=TEAL,fs=8):
    ax.annotate('',(x1,y1),(x0,y0),arrowprops=dict(arrowstyle='<->',lw=.9,color=col))
    ax.text((x0+x1)/2,(y0+y1)/2+(3 if y0==y1 else 0),txt,ha='center',va='bottom' if y0==y1 else 'center',fontsize=fs,color=col,rotation=0 if y0==y1 else 90)
def jt(ax,y0,y1):
    for b in S.SEG[1:-1]: ax.plot([b,b],[y0,y1],ls='--',color=RED,lw=.8)
def driver(ax,x,z,r,fc=CU):
    ax.add_patch(Circle((x,z),r,fc=BODY,ec=CU2,lw=1.2)); ax.add_patch(Circle((x,z),r-4,fc=fc,ec='none',alpha=.9)); ax.add_patch(Circle((x,z),r*.3,fc=BODY,ec='none'))
ROLES=['Ambiente L\nSeite + Atmos','Paar L1','Paar L2','Elektronik\n+ Hochtöner','Paar R1','Paar R2','Ambiente R\nSeite + Atmos']

import matplotlib.patches as mp
ROLES=['Ambiente L\nSeite + Atmos','Paar L1','Paar L2','Elektronik\n+ Hochtöner','Paar R1','Paar R2','Ambiente R\nSeite + Atmos']
RB=51.75; GB=55.0   # Treiber-Rahmen / Gitter-Radius
def stad(ax,x,y,w,h,**kw):  # Stadion in Draufsicht/Unteransicht
    ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle=f'round,pad=0,rounding_size={h/2}',**kw))
def seglabels(ax,y):
    for i in range(S.NSEG): ax.text((S.SEG[i]+S.SEG[i+1])/2,y,f'Teil {i+1}',ha='center',fontsize=8,color=RED)
# ---- 01 Vorderansicht
fig,ax=sheet(f'01  Vorderansicht – Soundbar AURA ({L} × {H} mm)','Maße in mm · rote Linien = Teilung in 7 Druckteile',20,3.6)
ax.add_patch(FancyBboxPatch((0,0),L,H,boxstyle='round,pad=0,rounding_size=8',fc=BODY,ec=EDGE,lw=1.5)); jt(ax,0,H)
for x in S.BB_FRONT: driver(ax,x,S.ZB,GB-3); ax.text(x,S.ZB-RB-9,f'{x:g}',ha='center',fontsize=6,color=DIM)
for x in S.TW_X: driver(ax,x,S.ZC,33,fc=CU2); ax.text(x,S.ZC-43,f'{x:g}',ha='center',fontsize=6,color=DIM)
ax.add_patch(Circle((S.LED[0],S.ZC),2.6,fc=TEAL,ec='none')); ax.add_patch(Circle((S.KNOB[0],S.ZC),3.6,fc=CU,ec='none'))
ax.text(S.LED[0],S.ZC-10,'LED',ha='center',fontsize=6,color=TEAL); ax.text(S.KNOB[0],S.ZC-10,'Regler',ha='center',fontsize=6,color=CU2)
ax.add_patch(Rectangle((0,0),L,1.5,fc=TEAL)); ax.text(L/2,-14,'LED-Streifen in Rille an der Unterseite',ha='center',fontsize=7,color=TEAL)
for x,tx in ((10,'Seitentreiber (Stirnwand)'),(L-10,'Seitentreiber (Stirnwand)')): ax.text(x,H+6,tx,fontsize=6,color=DIM,ha='left' if x<100 else 'right')
seglabels(ax,H+14); dim(ax,0,H+34,L,H+34,f'{L} mm'); dim(ax,-22,0,-22,H,f'{H}')
dim(ax,S.BB_FRONT[0]-RB,-34,S.BB_FRONT[0]+RB,-34,'Ø103,5',fs=7)
ax.set_xlim(-45,L+30); ax.set_ylim(-48,H+48); save(fig,'01_vorderansicht')
# ---- 02 Draufsicht
fig,ax=sheet('02  Draufsicht – 2 Atmos-Lautsprecher (30° nach vorn geneigt), 2 seitlich',f'Front liegt unten · Gesamttiefe {D+S.PT:g} mm ({D:g} Schale + {S.PT:g} Rückplatte) · jede Paar-Kammer ist eine dichte Box',20,4.4)
ax.add_patch(FancyBboxPatch((0,0),L,D+S.PT,boxstyle='round,pad=0,rounding_size=8',fc=BODY,ec=EDGE,lw=1.5)); jt(ax,0,D+S.PT)
for x in S.UP_X:
    ax.add_patch(Circle((x,S.AMB_Y),S.RING_R,fc=BODY2,ec=CU2,lw=1.2)); ax.add_patch(Circle((x,S.AMB_Y),GB,fc=CU,alpha=.9)); ax.add_patch(Circle((x,S.AMB_Y),10,fc=CU2,ec='none'))
    ax.text(x,S.AMB_Y+S.RING_R+8,f'Atmos {S.UP_TILT:g}° nach vorn',ha='center',fontsize=7,color=CU2); dim(ax,0,S.AMB_Y-S.RING_R-8,x,S.AMB_Y-S.RING_R-8,f'{x:g}',fs=7)
for x in S.TW_X: ax.add_patch(Circle((x,S.FT+14),4,fc=CU2,ec='none')); 
ax.annotate('',(-26,S.AMB_Y),(8,S.AMB_Y),arrowprops=dict(arrowstyle='->',color=TEAL,lw=2)); ax.annotate('',(L+26,S.AMB_Y),(L-8,S.AMB_Y),arrowprops=dict(arrowstyle='->',color=TEAL,lw=2))
ax.text(-30,S.AMB_Y+8,'Seite',fontsize=7,color=TEAL,ha='right'); ax.text(L+30,S.AMB_Y+8,'Seite',fontsize=7,color=TEAL)
for i in S.PAIR_SEGS: ax.text((S.SEG[i]+S.SEG[i+1])/2,S.D/2,'Breitband-Paar\n(Passivmembran im Boden)',ha='center',va='center',fontsize=7,color=DIM)
ax.text(L/2,-14,'▼ FRONT',ha='center',fontsize=8,color=DIM); dim(ax,0,D+S.PT+16,L,D+S.PT+16,f'{L} mm'); dim(ax,-50,0,-50,D+S.PT,f'{D+S.PT:g}')
seglabels(ax,D+S.PT+30); ax.set_xlim(-80,L+80); ax.set_ylim(-30,D+S.PT+50); save(fig,'02_draufsicht')
# ---- 03 Untersicht
fig,ax=sheet('03  Untersicht – Passivmembranen strahlen NACH UNTEN (Wandmontage-tauglich)',f'Oval quer · Ausschnitt {S.PR_CUT[0]:g} × {S.PR_CUT[1]:g} mm, Flansch ca. {S.PR_FLANGE[0]:g} × {S.PR_FLANGE[1]:g} mm · Front unten',20,4.4)
ax.add_patch(Rectangle((0,0),L,D+S.PT,fc=BODY,ec=EDGE,lw=1.5)); jt(ax,0,D+S.PT)
ax.add_patch(Rectangle((15,14),L-30,8,fc=TEAL,alpha=.35,ec=TEAL)); ax.text(L/2,18,'LED-Rille (y 14–22)',ha='center',va='center',fontsize=6,color=TEAL)
for x,_,_ in [(p[0],0,0) for p in [(S.SEG[i]+S.SEG[i+1])/2 and ((S.SEG[i]+S.SEG[i+1])/2,0,0) for i in S.PAIR_SEGS]]:
    stad(ax,x,S.PR_Y,S.PR_FLANGE[0],S.PR_FLANGE[1],fc=BODY2,ec=EDGE,lw=1); stad(ax,x,S.PR_Y,S.PR_CUT[0],S.PR_CUT[1],fc=PRC,ec=CU2,lw=1.4)
    ax.text(x,S.PR_Y,'Passivmembran\noval',ha='center',va='center',fontsize=7); dim(ax,x-S.PR_CUT[0]/2,S.PR_Y+S.PR_CUT[1]/2+8,x+S.PR_CUT[0]/2,S.PR_Y+S.PR_CUT[1]/2+8,f'{S.PR_CUT[0]:g}',fs=7)
for fx in (60,S.SEG[3]+100,L-60):
    for fy in (30,130): ax.add_patch(Circle((fx,fy),6,fc=BUT,ec=DIM))
ax.text(L/2,S.D+S.PT+8,'Gummifüße 12 mm (Abstand zur Membran) – 4 bis 6 Stück',ha='center',fontsize=7,color=DIM)
seglabels(ax,-14); dim(ax,-30,0,-30,D+S.PT,f'{D+S.PT:g}'); ax.set_xlim(-60,L+30); ax.set_ylim(-30,D+S.PT+25); save(fig,'03_untersicht')
# ---- 04 Schnitt Paar-Kammer (y–z, Blick von links)
fig,ax=sheet('04  Schnitt durch eine Paar-Kammer (Seitenansicht)','Dicht verschlossene Box · Passivmembran im Boden · Innen: Epoxid + Alubutyl + Füllwatte',12,7)
ax.add_patch(Rectangle((0,0),D+S.PT,H,fc=BODY2,ec=EDGE,lw=1.5)); ax.add_patch(Rectangle((S.FT,S.T),D-S.FT,H-2*S.T,fc=BG,ec=EDGE))
ax.add_patch(Rectangle((D,0),S.PT,H,fc=PRC,ec=CU2)); ax.text(D+2,H/2,'Rückplatte 4',rotation=90,fontsize=7,va='center',ha='center')
dz=S.ZB; ax.add_patch(Polygon([(2,dz-RB),(5,dz-RB),(5,dz-45),(48,dz-30),(58,dz-18),(58,dz+18),(48,dz+30),(5,dz+45),(5,dz+RB),(2,dz+RB)],fc=BODY,ec=CU2,lw=1.2))
ax.add_patch(Polygon([(0.4,dz-GB),(2,dz-GB),(2,dz+GB),(0.4,dz+GB)],fc=CU)); ax.add_patch(Polygon([(-12,dz),(2,dz-4),(2,dz+4)],fc=CU))
ax.text(30,dz,'Breitband\nND91-8',ha='center',va='center',fontsize=8); ax.text(-4,dz+GB+6,'Kupfer-Gitter\nmit Spitze',fontsize=7,color=CU2,ha='center')
y0=S.PR_Y-S.PR_CUT[1]/2; ax.add_patch(Rectangle((y0,-8),S.PR_CUT[1],8,fc=PRC,ec=CU2)); ax.add_patch(Rectangle((y0+10,2),S.PR_CUT[1]-20,6,fc=PRC,ec=CU2,alpha=.8))
ax.annotate('',(S.PR_Y,-34),(S.PR_Y,-9),arrowprops=dict(arrowstyle='->',color=TEAL,lw=2)); ax.text(S.PR_Y,-42,'Passivmembran strahlt nach unten',ha='center',fontsize=8,color=TEAL)
ax.add_patch(Rectangle((S.FT+1,S.T),D-S.FT-1,1.2,fc=CU,alpha=.7)); ax.add_patch(Rectangle((S.FT+1,H-S.T-2.5),D-S.FT-1,2.5,fc=BUT,ec='none')); ax.add_patch(Rectangle((D-3,S.T),3,H-2*S.T,fc=BUT,ec='none'))
ax.text(110,H-S.T-12,'Alubutyl 2 mm auf großen Flächen',fontsize=7,color=GRN); ax.text(110,S.T+50,'Polyester-Füllwatte 20–40 g/l',fontsize=7,color=GRN)
dim(ax,0,H+10,D+S.PT,H+10,f'{D+S.PT:g}'); dim(ax,-24,0,-24,H,f'{H:g}'); dim(ax,y0,-60,y0+S.PR_CUT[1],-60,f'{S.PR_CUT[1]:g}',fs=7)
ax.text(2,H+20,'Front',fontsize=8,color=DIM); ax.text(D,H+20,'hinten',fontsize=8,color=DIM)
ax.text(D/2,-80,f'Wand {S.T:g} · Front {S.FT:g} · Kabeldurchführungen Ø10 nur zwischen den Kammern (mit Silikon dicht)',fontsize=7,color=DIM,ha='center')
ax.set_xlim(-45,D+40); ax.set_ylim(-95,H+35); save(fig,'04_schnitt_paar_kammer')
# ---- 05 Atmos
fig,ax=sheet(f'05  Atmos-Effekt: Deckenlautsprecher {S.UP_TILT:g}° nach vorn geneigt','Seitenansicht, schematisch · Ideal: glatte Decke 2,2–3 m, Hörabstand 2–3 m',11,6.4)
a=math.radians(S.UP_TILT); ax.add_patch(Rectangle((0,0),D+S.PT,H,fc=BODY2,ec=EDGE,lw=1.5)); ax.text((D+S.PT)/2,-16,'Soundbar (Seitenansicht, Front links)',ha='center',fontsize=9)
cx,cz=S.AMB_Y,S.UP_PIVOT; R=S.RING_R
ax.add_patch(Polygon([(cx-R*math.cos(a),cz+R*math.sin(a)+4),(cx+R*math.cos(a),cz-R*math.sin(a)+4),(cx+R*math.cos(a)+3*math.sin(a),cz-R*math.sin(a)-3),(cx-R*math.cos(a)+3*math.sin(a),cz+R*math.sin(a)-3)],fc=CU,ec=CU2))
dx,dz2=-math.sin(a),math.cos(a); ceil=2400-0; t=(ceil-cz)/dz2; hx=cx+dx*t
ax.plot([cx,hx],[cz,ceil],color=TEAL,lw=2); ax.annotate('',(hx,ceil),(hx-dx*80,ceil-dz2*80),arrowprops=dict(arrowstyle='->',color=TEAL,lw=2)); ax.plot([hx-700,hx+500],[ceil+6,ceil+6],color=EDGE,lw=6); ax.text(hx-300,ceil+60,'Decke',fontsize=10,color=DIM)
ax.plot([hx,hx-2300],[ceil,300],color=TEAL,lw=2,ls='--'); ax.annotate('',(hx-2300,300),(hx-2300+60,300+(ceil-300)/2300*60),arrowprops=dict(arrowstyle='->',color=TEAL,lw=2)); ax.text(hx-2300,180,'Hörer',fontsize=10,ha='center')
ax.text(cx+R,cz+24,f'{S.UP_TILT:g}°',fontsize=11,color=CU2)
ax.set_xlim(hx-2500,hx+700); ax.set_ylim(-60,ceil+160); save(fig,'05_atmos_winkel')
# ---- 06 Druckplan
fig,ax=sheet('06  Teile und Druckplan – jedes Teil einzeln','Gehäuse: Front nach unten · Maße = Druckfläche (X × Y) / Höhe (Z) · gestrichelt = Druckbett 250 × 210 mm (Höhe 160 reicht)',14,5.6)
def fp(i):
    w=S.SEG[i+1]-S.SEG[i]; h=S.H+(26 if i in (0,6) else 0); return w,h
x=0
for i in range(S.NSEG):
    w,h=fp(i); ox=(i%4)*270; oy=-(i//4)*230
    ax.add_patch(Rectangle((ox,oy),250,210,fc='none',ec=RED,ls='--',lw=.8)); ax.add_patch(Rectangle((ox+(250-w)/2,oy+(210-h)/2),w,h,fc=BODY2,ec=CU2,lw=1.3))
    ax.text(ox+125,oy+105,f'Teil {i+1}\n{ROLES[i].replace(chr(10)," ")}\n{w} × {h:g} × 156',ha='center',va='center',fontsize=8)
    if i in (0,6): ax.text(ox+125,oy+20,'Stützen am Atmos-Ring',ha='center',fontsize=7,color=TEAL)
ax.text(1080,-245,'dazu: 7 Rückplatten (flach, 4 mm), Montageplatte, Regal,\n12 + 2 Kupfer-Gitter (flach, Spitze nach oben)',fontsize=8,color=DIM,ha='right')
ax.set_xlim(-10,1090); ax.set_ylim(-270,215); save(fig,'06_teile_druckplan')
# ---- 07 Teilzeichnungen
def teil(i):
    x0,x1=S.SEG[i],S.SEG[i+1]; w=x1-x0; first=i==0; last=i==S.NSEG-1
    amb=i in (0,6)
    fig,axs=plt.subplots(3 if i==3 else 2,1,figsize=(12,10 if i==3 else 8.4)); fig.patch.set_facecolor(BG)
    for a in axs: a.set_facecolor(BG); a.set_aspect('equal'); a.axis('off')
    fig.text(.5,.985,f'07  Teil {i+1} – {ROLES[i].replace(chr(10)," ")}  ({w} × {S.H:g} × {S.D+S.PT:g} mm)',color=CU2,fontsize=13,fontweight='bold',va='top',ha='center')
    a=axs[0]; a.set_title('Vorderansicht (Maße von links)',color=DIM,fontsize=9,loc='left')
    a.add_patch(FancyBboxPatch((0,0),w,S.H,boxstyle='round,pad=0,rounding_size=8',fc=BODY,ec=EDGE,lw=1.5))
    for xx in S.BB_FRONT:
        if x0<xx<x1: driver(a,xx-x0,S.ZB,GB-3); dim(a,0,S.ZB-RB-12,xx-x0,S.ZB-RB-12,f'{xx-x0:g}',fs=7)
    for xx in S.TW_X:
        if x0<xx<x1: driver(a,xx-x0,S.ZC,33,fc=CU2); dim(a,0,S.ZC-45,xx-x0,S.ZC-45,f'{xx-x0:g}',fs=7)
    if x0<S.LED[0]<x1: a.add_patch(Circle((S.LED[0]-x0,S.ZC),2.6,fc=TEAL)); a.add_patch(Circle((S.KNOB[0]-x0,S.ZC),3.6,fc=CU))
    a.add_patch(Rectangle((0,0),w,1.5,fc=TEAL)); dim(a,0,S.H+10,w,S.H+10,f'{w}'); dim(a,-14,0,-14,S.H,f'{S.H:g}'); 
    if any(x0<xx<x1 for xx in S.BB_FRONT): dim(a,w+14,0,w+14,S.ZB,f'{S.ZB:g} (Mitte Breitband)',fs=7)
    if amb: a.text(w/2,S.H/2,'Seitentreiber in der Stirnwand,\nAtmos-Ring auf der Oberseite',ha='center',fontsize=8,color=DIM)
    a.set_xlim(-30,w+60); a.set_ylim(-70,S.H+30)
    b=axs[1]; b.set_title(f'Draufsicht (Front unten) · Tiefe {S.D:g} + {S.PT:g}',color=DIM,fontsize=9,loc='left')
    b.add_patch(Rectangle((0,0),w,S.D+S.PT,fc=BODY,ec=EDGE,lw=1.5)); li=S.left_in(i)-x0; ri=S.right_in(i)-x0; b.add_patch(Rectangle((li,S.FT),ri-li,S.D-S.FT,fc=BG,ec=EDGE,lw=.8))
    for xx in S.UP_X:
        if x0<xx<x1: b.add_patch(Circle((xx-x0,S.AMB_Y),S.RING_R,fc=BODY2,ec=CU2,lw=1.2)); b.add_patch(Circle((xx-x0,S.AMB_Y),GB,fc=CU,alpha=.9)); dim(b,0,S.AMB_Y-S.RING_R-10,xx-x0,S.AMB_Y-S.RING_R-10,f'{xx-x0:g}',fs=7)
    if first: b.add_patch(Rectangle((0,S.AMB_Y-RB),S.TE,2*RB,fc=CU,alpha=.8)); b.text(-6,S.AMB_Y,'Seiten-\ntreiber',fontsize=7,ha='right',color=CU2)
    if last: b.add_patch(Rectangle((w-S.TE,S.AMB_Y-RB),S.TE,2*RB,fc=CU,alpha=.8)); b.text(w+6,S.AMB_Y,'Seiten-\ntreiber',fontsize=7,color=CU2)
    if i in S.PAIR_SEGS:
        b.text(w/2,S.D/2,'dichte Kammer ca. 4,5 l\n(Passivmembran im Boden)',ha='center',fontsize=8,color=DIM)
    for y,z in S.WIRE:
        pass
    b.text(w/2,-14,'▼ Front',ha='center',fontsize=8,color=DIM); dim(b,0,S.D+S.PT+12,w,S.D+S.PT+12,f'{w}'); dim(b,-12,0,-12,S.D+S.PT,f'{S.D+S.PT:g}')
    b.set_xlim(-40,w+50); b.set_ylim(-30,S.D+S.PT+30)
    if i in S.PAIR_SEGS:
        c=None
    if i==3:
        c=axs[2]; c.set_title('Rückplatte 4 (Blick von hinten) – Anschlüsse',color=DIM,fontsize=9,loc='left')
        c.add_patch(Rectangle((0,0),w,S.H,fc=PRC,ec=CU2))
        c.add_patch(Circle((w-35,86),5.6,fc=BG)); c.text(w-35,98,'DC-Buchse Ø11',ha='center',fontsize=7)
        c.add_patch(Rectangle((w-35-9.6,52-6.5),19.2,13,fc=BG)); c.text(w-35,40,'Ein/Aus',ha='center',fontsize=7)
        c.add_patch(Rectangle((w-100-8.2,88-3.4),16.4,6.8,fc=BG)); c.text(w-100,98,'HDMI (ARC)',ha='center',fontsize=7)
        c.add_patch(Circle((w-150,88),3.2,fc=BG)); c.text(w-150,98,'AUX',ha='center',fontsize=7)
        for k in range(6): c.add_patch(Rectangle((w-(30+k*10)-1.25,20),2.5,20,fc=BG))
        c.text(w-60,12,'Lüftung',fontsize=7); c.set_xlim(-10,w+10); c.set_ylim(-10,S.H+10); dim(c,0,S.H+4,w,S.H+4,f'{w}')
    fig.savefig(f'{out}/07_teilzeichnung_teil{i+1}.png',dpi=110,facecolor=BG,bbox_inches='tight',pad_inches=.25); plt.close(fig)
for i in range(S.NSEG): teil(i)
print('ok')
