import sys, os, math, numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, FancyBboxPatch, Polygon, Arc
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','cad')); import soundbar as S
out=os.path.dirname(__file__)
BG='#12141a'; BODY='#23262f'; BODY2='#2d313c'; EDGE='#6b7280'; CU='#c98a4b'; CU2='#e6b27a'; TEAL='#2ee6d6'; TXT='#e9ecf2'; DIM='#9aa3b2'; RED='#ff6b6b'; PR='#4f6d7a'; GRN='#7bd88f'
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':TXT,'axes.labelcolor':TXT,'axes.edgecolor':EDGE,'xtick.color':TXT,'ytick.color':TXT})
def sheet(title,sub=None,w=16,h=4.2):
    fig,ax=plt.subplots(figsize=(w,h)); fig.patch.set_facecolor(BG); ax.set_facecolor(BG); ax.set_aspect('equal'); ax.axis('off')
    fig.text(0.02,0.97,title,color=CU2,fontsize=14,fontweight='bold',va='top')
    if sub: fig.text(0.02,0.91,sub,color=DIM,fontsize=9,va='top')
    return fig,ax
def save(fig,name): fig.savefig(f'{out}/{name}.png',dpi=130,facecolor=BG,bbox_inches='tight',pad_inches=.25); plt.close(fig)
def dim(ax,x0,y0,x1,y1,txt,off=0,col=TEAL,fs=8):
    ax.annotate('',(x1,y1),(x0,y0),arrowprops=dict(arrowstyle='<->',lw=.9,color=col))
    ax.text((x0+x1)/2+(off if y0==y1 else 0),(y0+y1)/2+(off if x0==x1 else 3),txt,ha='center',va='bottom' if y0==y1 else 'center',fontsize=fs,color=col,rotation=0 if y0==y1 else 90)
def jt(ax,y0,y1,lab=True):
    for k,b in enumerate(S.SEG[1:-1]):
        ax.plot([b,b],[y0,y1],ls='--',color=RED,lw=.8)
def driver(ax,x,z,r,fc=CU,ring=None):
    ax.add_patch(Circle((x,z),r,fc=BODY,ec=CU2,lw=1.2)); ax.add_patch(Circle((x,z),r-3,fc=fc,ec='none',alpha=.9)); ax.add_patch(Circle((x,z),r*.35,fc=BODY,ec='none'))
# ---------- 01 Vorderansicht
H=S.H; fig,ax=sheet('01  Vorderansicht – Soundbar AURA (1200 × 110 mm)','Maße in mm · rote Linien = Teilung in 6 Druckteile · Zahl unter dem Treiber = Abstand von links (Mitte)',17,4.6)
ax.add_patch(FancyBboxPatch((0,0),1200,H,boxstyle='round,pad=0,rounding_size=14',fc=BODY,ec=EDGE,lw=1.5)); jt(ax,0,H)
for x in S.BB_FRONT: driver(ax,x,55,36.8); ax.text(x,-9,str(x),ha='center',fontsize=7,color=DIM)
for x in S.TW_X: driver(ax,x,55,20.8,fc=CU2); ax.text(x,-9,str(x),ha='center',fontsize=7,color=DIM)
ax.add_patch(Circle((S.LED[0],55),2.6,fc=GRN,ec='none')); ax.add_patch(Circle((S.KNOB[0],55),9,fc='#cfd3dc',ec=EDGE)); ax.plot([S.KNOB[0],S.KNOB[0]],[55,62],color='k')
ax.text(S.LED[0],68,'LED',ha='center',fontsize=7); ax.text(S.KNOB[0],68,'Lautstärke',ha='center',fontsize=7)
ax.plot([5,1195],[-1.5,-1.5],color=TEAL,lw=3,alpha=.9); ax.text(600,-24,'Licht-Streifen unter der Bar (LED, Unterseite)',ha='center',fontsize=8,color=TEAL)
for i in range(6): ax.text(100+200*i,H+4,f'Teil {i+1}',ha='center',fontsize=9,color=RED)
dim(ax,0,H+22,1200,H+22,'1200 mm'); dim(ax,-18,0,-18,H,'110',col=TEAL)
ax.text(100,98,'Bass-Treiber + Seite',fontsize=6.5,color=DIM,ha='center'); ax.text(150+0,18,'',fontsize=1)
ax.set_xlim(-30,1215); ax.set_ylim(-32,H+32); save(fig,'01_vorderansicht')
# ---------- 02 Draufsicht
fig,ax=sheet('02  Draufsicht – 2 Atmos-Lautsprecher (15° geneigt), 2 seitlich','Front liegt unten im Bild · Gesamttiefe 133 mm (130 Schale + 3 Rückplatte)',17,3.6)
ax.add_patch(FancyBboxPatch((0,0),1200,S.D+S.PT,boxstyle='round,pad=0,rounding_size=8',fc=BODY,ec=EDGE,lw=1.5)); jt(ax,0,133)
for x in S.UP_X: ax.add_patch(Circle((x,S.UP_Y),46,fc=BODY2,ec=CU2,lw=1.2)); ax.add_patch(Circle((x,S.UP_Y),33,fc=CU,ec='none',alpha=.9)); ax.text(x,S.UP_Y-60,'Atmos 15° →Hörer',ha='center',fontsize=7,color=CU2)
for x,tx in ((0,-18),(1200,1218)): ax.annotate('',(x,S.SIDE_Y),(tx,S.SIDE_Y),arrowprops=dict(arrowstyle='<-',color=CU2,lw=1.5))
ax.text(-22,S.SIDE_Y+8,'Seite',ha='right',fontsize=8,color=CU2); ax.text(1222,S.SIDE_Y+8,'Seite',ha='left',fontsize=8,color=CU2)
ax.text(600,-12,'▼ FRONT',ha='center',fontsize=8,color=DIM); dim(ax,0,148,1200,148,'1200 mm'); dim(ax,-45,0,-45,133,'133',col=TEAL)
ax.set_xlim(-80,1260); ax.set_ylim(-22,165); save(fig,'02_draufsicht')
# ---------- 03 Rückansicht
fig,ax=sheet('03  Rückansicht – 4 ovale Passivmembranen, Anschlüsse, Lüftung','Ansicht von hinten, hier wie die Vorderseite gezeichnet (links = linke Seite der Soundbar von vorne)',17,4.4)
ax.add_patch(FancyBboxPatch((0,0),1200,H,boxstyle='round,pad=0,rounding_size=6',fc=BODY,ec=EDGE,lw=1.5)); jt(ax,0,H)
for x in S.PR_X: ax.add_patch(FancyBboxPatch((x-27,5),54,100,boxstyle='round,pad=0,rounding_size=26.9',fc='#2c3b44',ec=CU2,lw=1)); ax.add_patch(FancyBboxPatch((x-22,10),44,90,boxstyle='round,pad=0,rounding_size=21.9',fc=PR,ec='none')); ax.text(x,55,'oval\nPassiv',ha='center',va='center',fontsize=6.5)
x0=400; ax.add_patch(Circle((x0+40,78),5.6,fc='k',ec=EDGE)); ax.text(x0+40,90,'24 V DC',ha='center',fontsize=7)
ax.add_patch(Rectangle((x0+40-9.6,31.5),19.2,13,fc='#d33',ec='k')); ax.text(x0+40,22,'Netzschalter',ha='center',fontsize=7)
ax.add_patch(Rectangle((x0+110-8.2,51.6),16.4,6.8,fc='k',ec=EDGE)); ax.text(x0+110,64,'HDMI (ARC zum TV)',ha='center',fontsize=7)
for k in range(5): ax.add_patch(Rectangle((x0+150+k*8-1.25,25),2.5,60,fc='k'))
x0=600; ax.add_patch(Circle((x0+40,55),3.2,fc='k',ec=EDGE)); ax.text(x0+40,65,'AUX 3,5 mm',ha='center',fontsize=7)
for k in range(10): ax.add_patch(Rectangle((x0+80+k*10-1.25,25),2.5,60,fc='k'))
for i in range(6): ax.text(100+200*i,H+4,f'Teil {i+1}',ha='center',fontsize=9,color=RED)
ax.set_xlim(-10,1210); ax.set_ylim(-5,H+22); save(fig,'03_rueckansicht')
# ---------- 04 Schnitt (durch Teil 1: Bass-Treiber bei x=50 mit Passivmembranen)
fig,ax=sheet('04  Seitenschnitt (Teil 1 bei x = 50 mm): Bass-Treiber + ovale Passivmembran','y = Tiefe, z = Höhe · Schnitt durch die Mitte des Bass-Treibers',9.5,6)
ax.add_patch(Rectangle((0,0),133,110,fc=BODY2,ec=EDGE,lw=1.5)); ax.add_patch(Rectangle((8,4),122,102,fc=BG,ec=EDGE)); ax.add_patch(Rectangle((130,0),3,110,fc=PR,ec=CU2))
ax.add_patch(Rectangle((0,16),8,78,fc=BG)); ax.add_patch(Rectangle((8,16.5),30,77,fc='#58616f',ec=EDGE)); ax.add_patch(Rectangle((38,35),6,40,fc='#3a3f4a',ec=EDGE)); ax.text(21,55,'3" Bass-\nTreiber',rotation=90,ha='center',va='center',fontsize=8)
ax.add_patch(Rectangle((-0.1,16),2,78,fc=CU,ec='none')); ax.text(3,100,'Kupfer-Gitter',fontsize=6.5,color=CU2)
ax.add_patch(Rectangle((125,5),5,100,fc=PR,ec='none')); ax.text(110,60,'Passiv-\nmembran\noval',fontsize=8,ha='center',va='center',color=TXT)
ax.add_patch(Rectangle((0,0),133,1.5,fc=TEAL,ec='none')); ax.annotate('LED-Streifen\n(Unterseite)',(45,1),(60,-14),color=TEAL,fontsize=7,arrowprops=dict(arrowstyle='->',color=TEAL))
dim(ax,0,-26,133,-26,'133',col=TEAL); dim(ax,-14,0,-14,110,'110',col=TEAL); ax.text(2,114,'Front',fontsize=8,color=DIM); ax.text(125,114,'hinten',fontsize=8,color=DIM,ha='right')
ax.text(66,98,'Wand 4 · Front 8 · Rückplatte 3',fontsize=7,color=DIM,ha='center'); ax.set_xlim(-25,145); ax.set_ylim(-35,124); save(fig,'04_seitenschnitt')
# ---------- 05 Atmos
fig,ax=sheet('05  Atmos-Effekt: Deckenlautsprecher 15° zum Hörer geneigt','Seitenansicht, schematisch (nicht maßstäblich) · Ideal: glatte Decke 2,2–3 m, Hörabstand 2–3 m',10,6)
a=math.radians(15); ax.add_patch(Rectangle((0,0),133,110,fc=BODY2,ec=EDGE,lw=1.5)); ax.text(66,-14,'Soundbar',ha='center',fontsize=9)
cx,cz=UP=(72,100); ax.add_patch(Polygon([(cx-46*math.cos(a),cz+46*math.sin(a)-8),(cx+46*math.cos(a),cz-46*math.sin(a)-8),(cx+46*math.cos(a)-12*math.sin(a),cz-46*math.sin(a)+12),(cx-46*math.cos(a)-12*math.sin(a),cz+46*math.sin(a)+12)],fc=CU,ec=CU2))
ax.annotate('',(cx-250*math.tan(a),330),(cx-2,115),arrowprops=dict(arrowstyle='->',color=TEAL,lw=2)); ax.plot([-330,200],[335,335],color=EDGE,lw=5); ax.text(-120,347,'Decke',fontsize=10,color=DIM)
ax.annotate('',(-420,30),(cx-250*math.tan(a)-2,333),arrowprops=dict(arrowstyle='->',color=TEAL,lw=2)); ax.text(-430,5,'Hörer',fontsize=10)
ax.text(cx-30,118,'15°',fontsize=10,color=CU2); ax.set_xlim(-440,210); ax.set_ylim(-30,365); save(fig,'05_atmos_winkel')
# ---------- 06 Teile & Druckplan
fig,ax=sheet('06  Teile und Druckplan – alles passt auf ein 220 × 220 mm Druckbett','Jedes Teil wird einzeln gedruckt · Gehäuse: Front nach unten · Maße der Teile = Druckfläche in mm',17,7.2)
parts=[('Teil 1\nlinks außen','200×120×130',1),('Teil 2\nlinks mitte','200×120×130',1),('Teil 3\nElektronik links','200×110×130',1),('Teil 4\nElektronik rechts','200×110×130',1),('Teil 5\nrechts mitte','200×120×130',1),('Teil 6\nrechts außen','200×110×130',1)]
for i,(n,m,q) in enumerate(parts):
    x=i*38; ax.add_patch(Rectangle((x,40),34,24,fc=BODY2,ec=CU2,lw=1.3)); ax.text(x+17,56,n,ha='center',va='center',fontsize=6.5); ax.text(x+17,44,m,ha='center',fontsize=5.5,color=DIM)
ax.text(114,70,'6 × Gehäuse (Front nach unten, 20 % Füllung, Stützen NUR bei Teil 2 + 5 am Atmos-Ring)',ha='center',fontsize=9,color=CU2)
for i in range(6): ax.add_patch(Rectangle((i*38,5),34,22,fc=BG,ec=EDGE)); ax.text(i*38+17,16,f'Rückplatte {i+1}\n200×110×3',ha='center',va='center',fontsize=6)
ax.text(114,30,'6 × Rückplatten (flach, 100 % Füllung)',ha='center',fontsize=9,color=CU2)
ax.add_patch(Rectangle((0,-24),34,20,fc=BG,ec=EDGE)); ax.text(17,-14,'Montage-\nplatte 2×',ha='center',va='center',fontsize=6)
for k in range(6): ax.add_patch(Circle((50+k*10,-14),4.5,fc=CU,ec='none'))
ax.text(80,-8,'',fontsize=1); ax.text(75,-27,'12 × Kupfer-Gitter 3" (Seide-Kupfer/PLA) + 2 × Gitter Hochtöner',ha='center',fontsize=8,color=CU2)
ax.set_xlim(-5,230); ax.set_ylim(-32,78); save(fig,'06_teile_druckplan')
# ---------- 07 Teilzeichnungen mit Maßen
def teil(i,fname):
    x0,x1=S.SEG[i],S.SEG[i+1]; w=x1-x0
    fig,axs=plt.subplots(2,1,figsize=(11,6.6),gridspec_kw={'height_ratios':[1,1.15]}); fig.patch.set_facecolor(BG)
    fig.text(0.02,0.975,f'07  Teilzeichnung Teil {i+1} (x = {x0}…{x1} mm)',color=CU2,fontsize=14,fontweight='bold',va='top')
    for a in axs: a.set_facecolor(BG); a.set_aspect('equal'); a.axis('off')
    a=axs[0]; a.set_title('Vorderansicht (Maße in mm, von der linken Kante des Teils)',color=DIM,fontsize=9,loc='left')
    a.add_patch(Rectangle((0,0),w,H,fc=BODY,ec=EDGE,lw=1.5))
    ds=[(x-x0,36.8,CU) for x in S.BB_FRONT if x0<x<x1]+[(x-x0,20.8,CU2) for x in S.TW_X if x0<x<x1]
    for xx,r,c in ds: driver(a,xx,55,r,fc=c); dim(a,0,-10,xx,-10,f'{xx:g}',col=TEAL,fs=7) if False else None
    for k,(xx,r,c) in enumerate(sorted(ds)): dim(a,0,-12-k*11,xx,-12-k*11,f'{xx:g}',col=TEAL,fs=7)
    if x0<S.KNOB[0]<x1: a.add_patch(Circle((S.KNOB[0]-x0,55),S.KNOB[1]/2,fc='#cfd3dc')); a.add_patch(Circle((S.LED[0]-x0,55),2.6,fc=GRN)); a.text(S.KNOB[0]-x0,65,f'Poti Ø7,2 @ {S.KNOB[0]-x0:g}\nLED Ø5,2 @ {S.LED[0]-x0:g}',fontsize=6,ha='center',color=DIM)
    a.plot([2,w-2],[-1.5,-1.5],color=TEAL,lw=2); dim(a,0,H+8,w,H+8,f'{w}',col=TEAL); dim(a,w+8,0,w+8,H,'110',col=TEAL)
    a.text(w/2,H-6,'Treiber-Ausschnitt 3": Ø66 (Gitter-Vertiefung Ø74×2 außen, Flansch Ø78×2 innen) · Hochtöner: Ø34 / Ø42 / Ø44',ha='center',fontsize=6.5,color=DIM)
    a.set_xlim(-15,w+25); a.set_ylim(-12-11*max(1,len(ds))-14,H+22)
    b=axs[1]; b.set_title('Draufsicht (Front unten, Tiefe 130 + 3 Rückplatte)',color=DIM,fontsize=9,loc='left')
    b.add_patch(Rectangle((0,0),w,133,fc=BODY,ec=EDGE,lw=1.5)); b.add_patch(Rectangle((4,8),w-8,118,fc=BG,ec=EDGE,lw=.6)); b.add_patch(Rectangle((0,130),w,3,fc=PR,ec=CU2))
    for x in S.UP_X:
        if x0<x<x1: b.add_patch(Circle((x-x0,S.UP_Y),46,fc=BODY2,ec=CU2)); b.add_patch(Circle((x-x0,S.UP_Y),33,fc=CU,alpha=.9)); dim(b,0,S.UP_Y,x-x0,S.UP_Y,f'{x-x0:g}',col=TEAL,fs=7); b.text(x-x0,S.UP_Y-58,'Atmos-Ring Ø92, 15°',fontsize=6.5,ha='center',color=CU2)
    for y,z in S.BOLTS:
        if i<5: b.plot([w-4,w],[y,y],color=RED,lw=2)
        if i>0: b.plot([0,4],[y,y],color=RED,lw=2)
    if i in (0,5): b.text(w/2 if i==0 else w/2,70,'Seitentreiber in Stirnwand\nbei y = 82, Ø66',ha='center',fontsize=7,color=CU2)
    if i in S.TRAY_SEGS: 
        for xl,y in S.SOCK: b.add_patch(Circle((xl,y),4,fc='none',ec=GRN)); 
        b.text(w/2,70,'Sockel für Montageplatte (grün)\nBohrungen Ø2,6 für M3 selbstschneidend',ha='center',fontsize=7,color=GRN)
    b.text(w/2,-12,'▼ Front',ha='center',fontsize=8,color=DIM); dim(b,0,145,w,145,f'{w}',col=TEAL); dim(b,-10,0,-10,133,'133',col=TEAL)
    b.text(w/2,115,'rote Striche = Verschraubung M3 (4 Stück je Stoß: y = 35 / 110, z = 15 / 95)',ha='center',fontsize=6.5,color=RED)
    b.set_xlim(-25,w+25); b.set_ylim(-22,160); fig.savefig(f'{out}/{fname}.png',dpi=130,facecolor=BG,bbox_inches='tight',pad_inches=.25); plt.close(fig)
for i in range(6): teil(i,f'07_teilzeichnung_teil{i+1}')
# ---------- 08 Blockschaltbild
fig,ax=plt.subplots(figsize=(17,8)); fig.patch.set_facecolor(BG); ax.set_facecolor(BG); ax.axis('off'); ax.set_xlim(0,170); ax.set_ylim(0,82)
fig.text(0.02,0.97,'08  Blockschaltbild / Signalweg',color=CU2,fontsize=14,fontweight='bold',va='top')
def blk(x,y,w,h,t,c=BODY2,ec=CU2,fs=8): ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.3,rounding_size=2',fc=c,ec=ec,lw=1.3)); ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=fs)
def arr(a,b,t='',c=TEAL): ax.annotate('',b,a,arrowprops=dict(arrowstyle='->',lw=1.4,color=c)); ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+1.2,t,fontsize=7,ha='center',color=c)
blk(2,62,26,10,'Fernseher / Konsole\nHDMI ARC',BODY); blk(2,46,26,10,'Handy\nBluetooth',BODY); blk(2,30,26,10,'AUX-Kabel\n3,5 mm',BODY)
blk(38,62,26,10,'HDMI-ARC-Adapter\n→ Analog'); blk(38,46,26,10,'Bluetooth-5-Modul\n→ Analog'); arr((28,67),(38,67),'HDMI'); arr((28,51),(38,51),'Funk')
blk(76,32,32,40,'PLATINE W\nMischer · Lautstärke\nPuffer NE5532\nSchutz-Hochpass 80 Hz\n(nur für A und B)\n+12 V (7812)','#1d3b38',TEAL)
arr((64,67),(76,67)); arr((64,51),(76,51)); arr((28,35),(76,38),'AUX')
blk(120,58,30,13,'Verstärker A  TPA3116  2×50 W\n6 × Breitband 3" (3+3 in Reihe)'); blk(120,40,30,13,'Verstärker B  TPA3116  2×50 W\n2 oben + 2 seitlich + 2 Hochtöner'); blk(120,22,30,13,'Verstärker C  TPA3116  2×50 W\n2 × Breitband 3" (Bass)')
arr((108,66),(120,65),'HP'); arr((108,56),(120,47),'HP'); arr((108,40),(120,28),'ungefiltert')
blk(154,58,14,13,'6 ×\nFront',BODY,CU); blk(154,40,14,13,'2× oben\n2× Seite\n2× Hochton',BODY,CU); blk(154,22,14,13,'2 × Bass\n+4 Passiv',BODY,CU)
for y in (65,47,28): arr((150,y),(154,y))
blk(2,3,40,12,'Netzteil 24 V / 10 A (extern, CE)\n→ Sicherung 10 A → Kippschalter','#3a2323',RED); blk(52,3,30,12,'Buck 5 V (3 A)\nBT + HDMI + LED-Streifen','#3a2323',RED); blk(92,3,50,12,'24 V direkt an Verstärker A, B, C\nund an Platine W (→ 7812)','#3a2323',RED)
arr((42,9),(52,9),c=RED); arr((82,9),(92,9),c=RED)
save(fig,'08_blockschaltbild')
# ---------- 09 Schaltplan Platine W (ein Kanal)
fig,ax=plt.subplots(figsize=(17,8)); fig.patch.set_facecolor(BG); ax.set_facecolor(BG); ax.axis('off'); ax.set_aspect('equal'); ax.set_xlim(0,235); ax.set_ylim(8,100)
fig.text(0.02,0.97,'09  Schaltplan Platine W – ein Kanal (links und rechts jeweils identisch aufbauen)',color=CU2,fontsize=14,fontweight='bold',va='top')
L=dict(color=TXT,lw=1.2)
def w(*p): ax.plot([q[0] for q in p],[q[1] for q in p],**L)
def dot(x,y): ax.plot([x],[y],'o',color=TXT,ms=4)
def Rh(x,y,t): ax.add_patch(Rectangle((x-5,y-1.8),10,3.6,fc=BG,ec=CU2,lw=1.2)); ax.text(x,y+3,t,ha='center',fontsize=7,color=CU2)
def Rv(x,y,t): ax.add_patch(Rectangle((x-1.8,y-5),3.6,10,fc=BG,ec=CU2,lw=1.2)); ax.text(x+3,y,t,va='center',fontsize=7,color=CU2)
def Ch(x,y,t): ax.plot([x-1,x-1],[y-3.5,y+3.5],color=GRN,lw=2); ax.plot([x+1,x+1],[y-3.5,y+3.5],color=GRN,lw=2); ax.text(x,y+5,t,ha='center',fontsize=7,color=GRN)
def Cv(x,y,t): ax.plot([x-3.5,x+3.5],[y-1,y-1],color=GRN,lw=2); ax.plot([x-3.5,x+3.5],[y+1,y+1],color=GRN,lw=2); ax.text(x+5,y,t,va='center',fontsize=7,color=GRN)
def OA(x,y,t): ax.add_patch(Polygon([(x,y-8),(x,y+8),(x+14,y)],fc=BODY2,ec=TEAL,lw=1.5)); ax.text(x+2,y+3.5,'+',fontsize=9,color=TEAL); ax.text(x+2,y-6,'−',fontsize=9,color=TEAL); ax.text(x+6,y+13,t,fontsize=8,color=TEAL,ha='center')
def vref(x,y): w((x,y),(x,y-3)); w((x-3,y-3),(x+3,y-3)); w((x-1.8,y-4.3),(x+1.8,y-4.3)); ax.text(x+4,y-4.5,'VREF',fontsize=6.5,color=DIM)
# Eingänge -> Mischpunkt M
for k,(lab,yy) in enumerate((('HDMI-Adapter',90),('Bluetooth',82),('AUX',74))):
    ax.text(0,yy,lab,fontsize=8,va='center'); w((16,yy),(20,yy)); Ch(22,yy,'2,2µ'); w((23,yy),(28,yy)); Rh(33,yy,'10k'); w((38,yy),(42,yy)); ax.text(46,yy-3,f'JP{k+1}',fontsize=6,color=DIM)
w((42,90),(42,70)); dot(42,82); dot(42,74); w((42,70),(54,70)); ax.text(44,92,'M (Mischpunkt)',fontsize=7,color=DIM)
w((54,70),(54,64)); Rv(54,59,'RV1  50k log\n(Doppelpoti)'); w((54,54),(54,50)); vref(54,50)
ax.annotate('',(57,59),(64,59),arrowprops=dict(arrowstyle='<-',color=CU2)); w((57,59),(55.8,59)); ax.text(60,62,'Schleifer',fontsize=6.5,color=CU2)
w((64,59),(66,59)); w((64,59),(66,59)); Ch(68,59,'2,2µ'); w((69,59),(80,59)); dot(80,59); w((80,59),(80,54),(90,54))
w((80,59),(80,57)); Rv(80,49.5,'100k') if False else None
w((80,59),(76,59)) if False else None
# R4 nach VREF (links am + Eingang)
w((80,54),(80,50)); Rv(80,45,''); ax.text(77,45,'100k',ha='right',va='center',fontsize=7,color=CU2); w((80,40),(80,38)); vref(80,38)
OA(90,50,'U1A  NE5532')
# Rückkopplung Verstärkung 2
dot(104,50); w((104,50),(104,66),(97,66)); Rh(92,66,'10k'); w((87,66),(86,66)) ; w((86,66),(86,46),(90,46)); dot(86,46)
w((86,46),(86,43)); Rv(86,38,'10k'); w((86,33),(86,31)); Cv(86,29,'22µ'); w((86,28),(86,26)); vref(86,26)
ax.text(98,72,'Verstärkung ×2 (R5 = R6 = 10k)',fontsize=7,color=DIM)
w((104,50),(116,50)); ax.text(108,53,'S',fontsize=11,color=TEAL); dot(112,50)
# Stufe 2 Schutz-Hochpass
w((116,50),(120,50)); Ch(122,50,'100n'); w((123,50),(129,50)); dot(131,50); w((129,50),(133,50)); Ch(135,50,'100n'); w((136,50),(144,50),(144,54),(150,54)); dot(144,54)
w((144,54),(144,60)); Rv(144,65,'27k'); w((144,70),(144,72)); vref(144,72) if False else None
w((144,70),(144,72)); ax.plot([144],[72],'v',color=DIM,ms=4); ax.text(147,72,'VREF',fontsize=6.5,color=DIM)
OA(150,50,'U2A  NE5532'); dot(164,50)
w((150,46),(147,46),(147,40),(170,40),(170,50)); w((164,50),(176,50)) ; dot(170,50)
w((131,50),(131,30),(140,30)); Rh(146,30,'15k'); w((151,30),(170,30),(170,40)); ax.text(132,33,'R7',fontsize=6.5,color=DIM)
ax.text(118,82,'Schutz-Hochpass ≈ 80 Hz (12 dB/Okt.)\nC6 · C7 = 100n, R7 = 15k, R8 = 27k',fontsize=8,color=DIM)
w((176,50),(178,50)); Ch(180,50,'4,7µ'); w((181,50),(190,50)); ax.text(192,50,'→ Verstärker A + B (Front, Seite/Oben)',fontsize=8,va='center',color=CU2)
w((112,50),(112,18),(124,18)); Ch(126,18,'4,7µ'); w((127,18),(190,18)); ax.text(192,18,'→ Verstärker C (Bass), ungefiltert',fontsize=8,va='center',color=CU2)
ax.text(2,12,'Alle Opamps NE5532 · Versorgung +12 V (LM7812 aus 24 V) · VREF = 6 V (2 × 10k Teiler + 100 µF) · je Opamp 100 nF an +12 V · R6/C5-Zweig = DC-Verstärkung 1',fontsize=8,color=DIM)
ax.text(2,97,'Quellen werden gemischt (Lötbrücke JP1–JP3 auftrennen = Quelle aus)',fontsize=8,color=DIM)
save(fig,'09_schaltplan_platine_w')
# ---------- 10 Verdrahtung Lautsprecher
fig,ax=sheet('10  Lautsprecher-Verdrahtung (je Seite; „in Reihe“ = Plus → Minus → Plus → Minus …)','12 Breitband-Treiber 3" (4 Ω) + 2 Hochtöner (8 Ω) · Verstärkermodule TPA3116D2',16,6.4)
def amp(x,y,t): ax.add_patch(FancyBboxPatch((x,y),30,14,boxstyle='round,pad=.3',fc='#1d3b38',ec=TEAL)); ax.text(x+15,y+7,t,ha='center',va='center',fontsize=8)
def spk(x,y,t,c=CU): ax.add_patch(Circle((x,y),4.5,fc=c,ec=CU2)); ax.text(x,y-8,t,ha='center',fontsize=6.5)
amp(0,60,'Verstärker A\nlinker Kanal'); 
for k in range(3): spk(50+k*18,67,f'Front {k+1}'); 
ax.plot([30,45.5],[67,67],color=TXT); ax.plot([54.5,63.5],[67,67],color=TXT); ax.plot([72.5,81.5],[67,67],color=TXT); ax.plot([86,90,90,30],[67,67,57,57],color=TXT,lw=1); ax.text(95,62,'3 × 4 Ω in Reihe = 12 Ω (rechter Kanal gleich)',fontsize=8,color=DIM)
amp(0,32,'Verstärker B\nlinker Kanal'); spk(50,39,'Seite'); spk(68,39,'Oben'); ax.plot([30,45.5],[39,39],color=TXT); ax.plot([54.5,63.5],[39,39],color=TXT); ax.plot([72.5,78,78,30],[39,39,29,29],color=TXT)
spk(110,44,'Hochtöner\n8 Ω',CU2); ax.plot([30,34,34,105.5],[41,41,50,44],color=TEAL) if False else None
ax.plot([78,95,95,105.5],[39,39,44,44],color=TXT,lw=1); ax.add_patch(Rectangle((96,34),6,3,fc=BG,ec=GRN)); ax.text(99,30,'4,7 µF\nFolie',fontsize=6.5,color=GRN,ha='center')
ax.text(120,38,'(Seite + Oben in Reihe = 8 Ω), parallel dazu\nHochtöner mit 4,7 µF in Reihe (Hochpass ≈ 4 kHz).\nGesamtlast bleibt ≥ 4 Ω',fontsize=8,color=DIM)
amp(0,4,'Verstärker C\nlinker Kanal'); spk(50,11,'Bass 3"'); ax.plot([30,45.5],[11,11],color=TXT); ax.plot([54.5,60,60,30],[11,11,1,1],color=TXT); ax.text(70,8,'1 × 4 Ω; die 2 Passivmembranen hängen dahinter (keine Verkabelung)',fontsize=8,color=DIM)
ax.set_xlim(-5,200); ax.set_ylim(-8,82); save(fig,'10_verdrahtung')
# ---------- 11 Explosionszeichnung (Seitenansicht)
fig,ax=sheet('11  Explosionszeichnung (Seitenansicht, schematisch)','So wird zusammengebaut: Treiber von innen · Rückplatte zuletzt',13,5.4)
def part(x,y,w_,h_,t,c=BODY2): ax.add_patch(Rectangle((x,y),w_,h_,fc=c,ec=CU2,lw=1.2)); ax.text(x+w_/2,y+h_/2,t,ha='center',va='center',fontsize=7)
part(0,0,10,110,'Kupfer-\nGitter',CU); part(25,0,10,110,'Front\n8 mm'); ax.plot([35,35],[0,110],color=EDGE)
part(25,0,100,6,'',BODY); part(25,104,100,6,'',BODY); part(45,18,30,74,'3"\nBreitband',PR)
part(150,0,3,110,'Rück-\nplatte',PR); part(175,10,12,90,'Passiv-\nmembran\noval',PR)
for x in (12,60,157): ax.annotate('',(x,-10),(x,-4),arrowprops=dict(arrowstyle='->',color=TEAL))
ax.text(5,-16,'①',color=TEAL,fontsize=11); ax.text(60,-16,'② Treiber von innen\nin die Front kleben',color=TEAL,fontsize=8,ha='center'); ax.text(165,-16,'③ Rückplatte\nschrauben',color=TEAL,fontsize=8,ha='center')
ax.set_xlim(-10,195); ax.set_ylim(-25,120); save(fig,'11_explosion')
# ---------- 12 3D-Ansichten in Farbe
from matplotlib.collections import PolyCollection
def verts(sh): v,t=sh.tessellate(0.4,0.5); v=np.array([(p.X,p.Y,p.Z) for p in v]); return v[np.array(t)]
body=np.concatenate([verts(S.segment(i)) for i in range(6)]); plates=np.concatenate([verts(S.rear_plate(i)) for i in range(6)])
def circ(c,n,r,N=36):
    n=np.array(n,float); n/=np.linalg.norm(n); u=np.cross(n,[0,0,1.0]); 
    if np.linalg.norm(u)<1e-6: u=np.cross(n,[1.0,0,0])
    u/=np.linalg.norm(u); v=np.cross(n,u); pts=[np.array(c)+r*(math.cos(t)*u+math.sin(t)*v) for t in np.linspace(0,2*math.pi,N,endpoint=False)]
    return np.array([[c,pts[k],pts[(k+1)%N]] for k in range(N)]),n
discs=[]
for x in S.BB_FRONT: discs.append(circ((x,-0.3,55),(0,-1,0),36.8)+(CU,))
for x in S.TW_X: discs.append(circ((x,-0.3,55),(0,-1,0),20.8)+(CU2,))
a=math.radians(S.UP_TILT)
for x in S.UP_X:
    nrm=np.array([0,-math.sin(a),math.cos(a)]); c=np.array([x,S.UP_Y,S.H-10])+nrm*8.2; discs.append(circ(c,nrm,36.8)+(CU,))
for x,sg in ((-0.3,-1),(1200.3,1)): discs.append(circ((x,S.SIDE_Y,55),(sg,0,0),36.8)+(CU,))
for x in S.PR_X:  # ovale Passivmembran: Platte hinten (Rechteck-Näherung)
    pass
def render(az,el,ax,title):
    A,E=np.radians(az),np.radians(el)
    Rz=np.array([[np.cos(A),-np.sin(A),0],[np.sin(A),np.cos(A),0],[0,0,1]]); Rx=np.array([[1,0,0],[0,np.cos(E),-np.sin(E)],[0,np.sin(E),np.cos(E)]]); M=Rz.T@Rx.T
    ctr=np.array([600,66,55])
    def proj(T): return (T-ctr)@M
    allt=[(body,None),(plates,None)]
    P=np.concatenate([body,plates]); Q=proj(P.reshape(-1,3)).reshape(P.shape)
    n=np.cross(Q[:,1]-Q[:,0],Q[:,2]-Q[:,0]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
    isplate=np.r_[np.zeros(len(body),bool),np.ones(len(plates),bool)]
    order=np.argsort(-Q[:,:,1].mean(1)); light=np.array([-.4,-.7,.55]); sh=np.clip(.35+.65*np.abs(n@light),0,1)
    base=np.where(isplate[:,None],np.array([0.34,0.42,0.47]),np.array([0.15,0.16,0.20])); cols=np.clip(base*(0.5+sh[:,None]*1.1),0,1)[order]
    ax.add_collection(PolyCollection(Q[order][:,:,[0,2]],facecolors=cols,edgecolors=cols,linewidths=.25))
    for tr,nrm,col in discs:
        Qd=proj(tr.reshape(-1,3)).reshape(tr.shape); nq=nrm@M
        if nq[1]<0: 
            ax.add_collection(PolyCollection(Qd[:,:,[0,2]],facecolors=col,edgecolors=col,linewidths=.2,zorder=5))
    # LED-Glühen an der Unterseite
    g=proj(np.array([[10,0,0],[1190,0,0]]))
    if np.cos(A)>0 and az<90 or az<0: ax.plot(g[:,0],g[:,2],color=TEAL,lw=2.5,zorder=6)
    ax.set_xlim(-640,640); ax.set_ylim(-130,150); ax.set_aspect('equal'); ax.axis('off'); ax.set_title(title,color=CU2,fontsize=11)
fig,axs=plt.subplots(3,1,figsize=(16,13)); fig.patch.set_facecolor(BG)
for a_ in axs: a_.set_facecolor(BG)
render(14,14,axs[0],'Von vorne links (Kupfer-Gitter, LED-Streifen unten)'); render(-30,26,axs[1],'Von vorne rechts oben (Atmos-Ringe)'); render(196,18,axs[2],'Von hinten (ovale Passivmembranen, Anschlüsse)')
fig.suptitle('12  3D-Ansicht – AURA',color=CU2,fontsize=14,fontweight='bold',x=.02,ha='left'); fig.savefig(f'{out}/12_3d_ansicht.png',dpi=120,facecolor=BG,bbox_inches='tight'); plt.close(fig)
print('ok')
