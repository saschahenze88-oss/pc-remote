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
    fig.text(0.02,0.97,title,color=CU2,fontsize=14,fontweight='bold',va='top')
    if sub: fig.text(0.02,0.91,sub,color=DIM,fontsize=9,va='top')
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
# ---- 01
fig,ax=sheet('01  Vorderansicht – Soundbar AURA (1400 × 120 mm)','Maße in mm · rote Linien = Teilung in 7 Druckteile · Zahl unter dem Treiber = Abstand von links (Mitte)',18,4.4)
ax.add_patch(FancyBboxPatch((0,0),L,H,boxstyle='round,pad=0,rounding_size=14',fc=BODY,ec=EDGE,lw=1.5)); jt(ax,0,H)
for x in S.BB_FRONT: driver(ax,x,60,46); ax.text(x,-9,str(x),ha='center',fontsize=7,color=DIM)
for x in S.TW_X: driver(ax,x,60,33,fc=CU2); ax.text(x,-9,str(x),ha='center',fontsize=7,color=DIM)
ax.add_patch(Circle((S.LED[0],60),2.6,fc=GRN)); ax.add_patch(Circle((S.KNOB[0],60),9,fc='#cfd3dc',ec=EDGE)); ax.plot([S.KNOB[0]]*2,[60,67],color='k')
ax.text(700,100,'A U R A',ha='center',fontsize=9,color=CU2,alpha=.0)
ax.plot([5,L-5],[-1.5,-1.5],color=TEAL,lw=3); ax.text(700,-24,'Licht-Streifen an der Unterseite (LED)',ha='center',fontsize=8,color=TEAL)
for i in range(7): ax.text(100+200*i,H+4,f'Teil {i+1}',ha='center',fontsize=8,color=RED); ax.text(100+200*i,H+16,ROLES[i].split('\n')[0],ha='center',fontsize=7,color=DIM)
dim(ax,0,H+30,L,H+30,'1400 mm'); dim(ax,-18,0,-18,H,'120')
ax.set_xlim(-30,L+15); ax.set_ylim(-32,H+40); save(fig,'01_vorderansicht')
# ---- 02
fig,ax=sheet('02  Draufsicht – 2 Atmos-Lautsprecher (30° nach vorn geneigt), 2 seitlich','Front liegt unten · Gesamttiefe 160 mm (156 Schale + 4 Rückplatte) · Kammern = dichte Boxen',18,3.8)
ax.add_patch(FancyBboxPatch((0,0),L,D+S.PT,boxstyle='round,pad=0,rounding_size=8',fc=BODY,ec=EDGE,lw=1.5)); jt(ax,0,160)
for x in S.UP_X: ax.add_patch(Circle((x,S.AMB_Y),52,fc=BODY2,ec=CU2,lw=1.2)); ax.add_patch(Circle((x,S.AMB_Y),39,fc=CU,alpha=.9)); ax.text(x,S.AMB_Y+62,'Atmos 30°',ha='center',fontsize=7,color=CU2)
for x,tx,ha in ((0,-22,'right'),(L,L+22,'left')): ax.annotate('',(x,S.AMB_Y),(tx,S.AMB_Y),arrowprops=dict(arrowstyle='<-',color=CU2,lw=1.5)); ax.text(tx+(-4 if ha=='right' else 4),S.AMB_Y+8,'Seite',ha=ha,fontsize=8,color=CU2)
for i in S.PAIR_SEGS: ax.add_patch(FancyBboxPatch((SEG:=S.SEG[i]+13,150),174,8,boxstyle='round,pad=0,rounding_size=3',fc=PRC,ec='none'))
ax.text(700,-12,'▼ FRONT',ha='center',fontsize=8,color=DIM); dim(ax,0,176,L,176,'1400 mm'); dim(ax,-50,0,-50,160,'160')
ax.set_xlim(-90,L+90); ax.set_ylim(-22,195); save(fig,'02_draufsicht')
# ---- 03
fig,ax=sheet('03  Rückansicht – 4 große ovale Passivmembranen (quer), Anschlüsse, Lüftung','Ansicht von hinten, hier wie die Vorderseite angeordnet (links = linke Seite der Bar von vorne gesehen)',18,4.6)
ax.add_patch(FancyBboxPatch((0,0),L,H,boxstyle='round,pad=0,rounding_size=6',fc=BODY,ec=EDGE,lw=1.5)); jt(ax,0,H)
for i in S.PAIR_SEGS:
    x=S.SEG[i]+100; ax.add_patch(FancyBboxPatch((x-87,8),174,104,boxstyle='round,pad=0,rounding_size=51.9',fc='#2c3b44',ec=CU2,lw=1)); ax.add_patch(FancyBboxPatch((x-80,15),160,90,boxstyle='round,pad=0,rounding_size=44.9',fc=PRC,ec='none')); ax.text(x,60,'Passivmembran\n160 × 90 mm',ha='center',va='center',fontsize=7)
x0=600; ax.add_patch(Circle((x0+35,86),5.6,fc='k',ec=EDGE)); ax.text(x0+35,98,'24 V DC',ha='center',fontsize=7)
ax.add_patch(Rectangle((x0+35-9.6,45.5),19.2,13,fc='#d33',ec='k')); ax.text(x0+35,36,'Netzschalter',ha='center',fontsize=7)
ax.add_patch(Rectangle((x0+100-8.2,84.6),16.4,6.8,fc='k',ec=EDGE)); ax.text(x0+100,96,'HDMI (ARC zum TV)',ha='center',fontsize=7)
ax.add_patch(Circle((x0+150,88),3.2,fc='k',ec=EDGE)); ax.text(x0+150,96,'AUX 3,5 mm',ha='center',fontsize=7)
for k in range(6): ax.add_patch(Rectangle((x0+30+k*10-1.25,20),2.5,20,fc='k'))
for i in range(7): ax.text(100+200*i,H+4,f'Teil {i+1}',ha='center',fontsize=8,color=RED)
ax.set_xlim(-10,L+10); ax.set_ylim(-5,H+20); save(fig,'03_rueckansicht')
# ---- 04 Schnitt Paar-Kammer mit Innenausbau
fig,ax=sheet('04  Schnitt durch eine Paar-Kammer (x = 252): Treiber, Passivmembran, Innenausbau','y = Tiefe, z = Höhe · Kammer ca. 2,6 Liter · alle Maße in mm',12,7.6)
ax.add_patch(Rectangle((0,0),160,120,fc=BODY2,ec=EDGE,lw=1.5)); ax.add_patch(Rectangle((10,4),146,112,fc=BG,ec=EDGE)); ax.add_patch(Rectangle((156,0),4,120,fc=PRC,ec=CU2))
ax.add_patch(Rectangle((10,4),146,1.2,fc=TEAL)); ax.add_patch(Rectangle((10,114.8),146,1.2,fc=TEAL)); ax.add_patch(Rectangle((154.8,4),1.2,112,fc=TEAL)); ax.text(60,-8,'Epoxid-Dichtschicht innen (türkis) – alle Wände',color=TEAL,fontsize=8)
ax.add_patch(Rectangle((60,5.2),90,2.5,fc=BUT,ec='none')); ax.add_patch(Rectangle((60,112.3),90,2.5,fc=BUT,ec='none')); ax.text(108,10,'Alubutyl 2 mm',color=DIM,fontsize=7,ha='center'); 
ax.add_patch(Rectangle((2,14),8,92,fc=BG)); ax.add_patch(Rectangle((10,14),22,92,fc='#58616f',ec=EDGE)); ax.add_patch(Rectangle((32,35),28,50,fc='#3a3f4a',ec=EDGE)); ax.text(21,60,'Breitband 3,5"',rotation=90,ha='center',va='center',fontsize=8)
ax.add_patch(Rectangle((0,14),2,92,fc=CU)); ax.text(2,110,'Kupfer-Gitter',fontsize=7,color=CU2)
ax.add_patch(Rectangle((126,15),30,90,fc=PRC,ec=CU2)); ax.text(141,60,'Passiv-\nmembran\n160×90',ha='center',va='center',fontsize=7,rotation=0); ax.add_patch(Rectangle((116,22),10,76,fc='none',ec=GRN,ls='--')); ax.text(104,100,'freier Hub\n≥ 10 mm',color=GRN,fontsize=7,ha='center')
for k in range(14): ax.add_patch(Circle((70+(k%5)*9,30+(k//5)*18+(k%2)*5),4,fc='#c8ccd6',alpha=.25,ec='none'))
ax.text(86,22,'Polyesterwatte locker\n(nicht vor die Membran)',color=DIM,fontsize=7,ha='center')
ax.add_patch(Rectangle((0,0),160,1.5,fc=TEAL)); ax.annotate('LED-Streifen (Unterseite)',(40,1),(40,-18),color=TEAL,fontsize=7,arrowprops=dict(arrowstyle='->',color=TEAL))
dim(ax,0,-30,160,-30,'160',col=TEAL); dim(ax,-14,0,-14,120,'120',col=TEAL); ax.text(2,124,'Front',fontsize=8,color=DIM); ax.text(158,124,'hinten',fontsize=8,color=DIM,ha='right')
ax.text(80,-45,'Wand 4 · Front 10 · Rückplatte 4 · Kabeldurchführungen Ø10 nur bei y = 100 (mit Silikon dicht)',fontsize=7,color=DIM,ha='center'); ax.set_xlim(-24,172); ax.set_ylim(-52,132); save(fig,'04_schnitt_paar_kammer')
# ---- 05 Atmos
fig,ax=sheet('05  Atmos-Effekt: Deckenlautsprecher 30° zum Hörer geneigt','Seitenansicht, schematisch · Ideal: glatte Decke 2,2–3 m, Hörabstand 2–3 m',10,6)
a=math.radians(S.UP_TILT); ax.add_patch(Rectangle((0,0),160,120,fc=BODY2,ec=EDGE,lw=1.5)); ax.text(80,-14,'Soundbar',ha='center',fontsize=9)
cx,cz=70,112; ax.add_patch(Polygon([(cx-52*math.cos(a),cz+52*math.sin(a)-8),(cx+52*math.cos(a),cz-52*math.sin(a)-8),(cx+52*math.cos(a)-12*math.sin(a),cz-52*math.sin(a)+12),(cx-52*math.cos(a)-12*math.sin(a),cz+52*math.sin(a)+12)],fc=CU,ec=CU2))
ax.annotate('',(cx-250*math.tan(a),340),(cx-2,128),arrowprops=dict(arrowstyle='->',color=TEAL,lw=2)); ax.plot([-330,200],[345,345],color=EDGE,lw=5); ax.text(-120,357,'Decke',fontsize=10,color=DIM)
ax.annotate('',(-420,30),(cx-250*math.tan(a)-2,343),arrowprops=dict(arrowstyle='->',color=TEAL,lw=2)); ax.text(-430,5,'Hörer',fontsize=10)
ax.text(cx-32,130,'30°',fontsize=10,color=CU2); ax.set_xlim(-440,210); ax.set_ylim(-30,375); save(fig,'05_atmos_winkel')
# ---- 06 Teile
fig,ax=sheet('06  Teile und Druckplan – jedes Teil einzeln, Bauraum ≥ 220 × 220 × 160 mm','Gehäuse: Front nach unten · Zahlen = Druckfläche/Höhe in mm',17,7.6)
for i in range(7):
    x=i*34; ax.add_patch(Rectangle((x,44),30,26,fc=BODY2,ec=CU2,lw=1.3)); ax.text(x+15,60,f'Teil {i+1}\n'+ROLES[i].replace('\n',' '),ha='center',va='center',fontsize=5.8); ax.text(x+15,47,'200×'+('129' if i in(0,6) else '120')+'×156',ha='center',fontsize=5.5,color=DIM)
    ax.add_patch(Rectangle((x,8),30,24,fc=BG,ec=EDGE)); ax.text(x+15,20,f'Rückplatte {i+1}\n200×120×4'+('\n(Passivmembran)' if i in S.PAIR_SEGS else ''),ha='center',va='center',fontsize=5.8)
ax.text(119,74,'7 × Gehäuse (Front nach unten, Stützen NUR bei Teil 1 + 7 am Atmos-Ring)',ha='center',fontsize=9,color=CU2); ax.text(119,36,'7 × Rückplatten (flach, 100 % Füllung)',ha='center',fontsize=9,color=CU2)
ax.add_patch(Rectangle((0,-22),30,18,fc=BG,ec=EDGE)); ax.text(15,-13,'Montageplatte\nBoden',ha='center',va='center',fontsize=6); ax.add_patch(Rectangle((34,-22),30,18,fc=BG,ec=EDGE)); ax.text(49,-13,'Regal\nARC-Modul',ha='center',va='center',fontsize=6)
for k in range(6): ax.add_patch(Circle((82+k*8,-13),3.6,fc=CU)); 
for k in range(2): ax.add_patch(Circle((142+k*8,-13),2.6,fc=CU2))
ax.text(110,-28,'12 × Kupfer-Gitter Breitband Ø98 (Silk-Kupfer) + 2 × Gitter Hochtöner Ø72',ha='center',fontsize=8,color=CU2)
ax.set_xlim(-5,242); ax.set_ylim(-34,82); save(fig,'06_teile_druckplan')
# ---- 07 Teilzeichnungen
def teil(i,fname):
    x0,x1=S.SEG[i],S.SEG[i+1]; w=x1-x0
    fig,axs=plt.subplots(2,1,figsize=(11,7.6),gridspec_kw={'height_ratios':[1,1.3]}); fig.patch.set_facecolor(BG)
    fig.text(0.02,0.975,f'07  Teilzeichnung Teil {i+1} – {ROLES[i].replace(chr(10)," ")} (x = {x0}…{x1} mm)',color=CU2,fontsize=13,fontweight='bold',va='top')
    for a in axs: a.set_facecolor(BG); a.set_aspect('equal'); a.axis('off')
    a=axs[0]; a.set_title('Vorderansicht (Maße in mm ab linker Kante des Teils)',color=DIM,fontsize=9,loc='left')
    a.add_patch(Rectangle((0,0),w,H,fc=BODY,ec=EDGE,lw=1.5))
    ds=[(x-x0,46,CU) for x in S.BB_FRONT if x0<x<x1]+[(x-x0,33,CU2) for x in S.TW_X if x0<x<x1]
    for xx,r,c in ds: driver(a,xx,60,r,fc=c)
    for k,(xx,r,c) in enumerate(sorted(ds)): dim(a,0,-12-k*11,xx,-12-k*11,f'{xx:g}',fs=7)
    if x0<S.KNOB[0]<x1: a.add_patch(Circle((S.KNOB[0]-x0,60),3.6,fc='#cfd3dc')); a.add_patch(Circle((S.LED[0]-x0,60),2.6,fc=GRN)); a.text(S.KNOB[0]-x0,68,f'Poti Ø7,2 @ {S.KNOB[0]-x0:g}\nLED Ø5,2 @ {S.LED[0]-x0:g}',fontsize=6,ha='center',color=DIM)
    a.plot([2,w-2],[-1.5,-1.5],color=TEAL,lw=2); dim(a,0,H+8,w,H+8,f'{w}'); dim(a,w+8,0,w+8,H,'120')
    n=max(1,len(ds)); a.text(w/2,-12-11*n-6,'Breitband: Ausschnitt Ø78 · Lippe Ø92,6×3 · Gitter-Vertiefung Ø98×2   |   Hochtöner: Ø45 · Ø66,6×3 · Ø72×2   (Annahmen – nachmessen!)',ha='center',fontsize=6.3,color=DIM)
    a.set_xlim(-15,w+25); a.set_ylim(-12-11*n-16,H+22)
    b=axs[1]; b.set_title('Draufsicht (Front unten) · Tiefe 156 + 4 Rückplatte',color=DIM,fontsize=9,loc='left')
    b.add_patch(Rectangle((0,0),w,160,fc=BODY,ec=EDGE,lw=1.5)); li=S.left_in(i)-x0; ri=S.right_in(i)-x0; b.add_patch(Rectangle((li,S.FT),ri-li,D-S.FT,fc=BG,ec=EDGE,lw=.6)); b.add_patch(Rectangle((0,156),w,4,fc=PRC,ec=CU2))
    for x in S.UP_X:
        if x0<x<x1: b.add_patch(Circle((x-x0,S.AMB_Y),52,fc=BODY2,ec=CU2)); b.add_patch(Circle((x-x0,S.AMB_Y),39,fc=CU,alpha=.9)); dim(b,0,S.AMB_Y,x-x0,S.AMB_Y,f'{x-x0:g}',fs=7); b.text(x-x0,S.AMB_Y-66,'Atmos-Ring Ø104, 30°',fontsize=6.5,ha='center',color=CU2)
    if i in S.PAIR_SEGS: b.add_patch(FancyBboxPatch((13,150),174,8,boxstyle='round,pad=0,rounding_size=3',fc=PRC,ec='none')); b.text(w/2,134,'ovale Passivmembran quer 160×90 (Rückplatte)',ha='center',fontsize=7,color=PRC)
    for y,z in S.WIRE:
        if i<6: b.plot([w-4,w],[y,y],color=GRN,lw=3)
        if i>0: b.plot([0,4],[y,y],color=GRN,lw=3)
    for y,z in S.BOLTS:
        if i<6: b.plot([w-4,w],[y,y],color=RED,lw=2)
        if i>0: b.plot([0,4],[y,y],color=RED,lw=2)
    if i==0: b.text(w/2,35,'Seitentreiber in Stirnwand\nbei y = 70, Ø78 / Ø98',ha='center',fontsize=7,color=CU2)
    if i==3:
        for xl,y in S.SOCK: b.add_patch(Circle((xl,y),4,fc='none',ec=GRN))
        b.add_patch(Rectangle((24,50),152,102,fc='none',ec=TEAL,ls='--')); b.text(100,100,'Verstärkerboard (Annahme 152×102)\nauf Montageplatte; darüber Regal für ARC-Modul',ha='center',fontsize=7,color=TEAL)
    b.text(w/2,-14,'▼ Front',ha='center',fontsize=8,color=DIM); dim(b,0,172,w,172,f'{w}'); dim(b,-10,0,-10,160,'160')
    b.text(w/2,18,'rot = M3-Verschraubung (6 je Stoß: y = 40/115, z = 16/60/104) · grün = Kabeldurchführung Ø10 (y = 100, z = 30/90)',ha='center',fontsize=6.3,color=RED)
    b.set_xlim(-25,w+25); b.set_ylim(-24,188); fig.savefig(f'{out}/{fname}.png',dpi=130,facecolor=BG,bbox_inches='tight',pad_inches=.25); plt.close(fig)
for i in range(7): teil(i,f'07_teilzeichnung_teil{i+1}')
# ---- 08 Blockschaltbild
fig,ax=plt.subplots(figsize=(17,8)); fig.patch.set_facecolor(BG); ax.set_facecolor(BG); ax.axis('off'); ax.set_xlim(0,170); ax.set_ylim(0,84)
fig.text(0.02,0.97,'08  Blockschaltbild – eine Verstärkerplatine (KABD-4100) + kleines ARC-Modul',color=CU2,fontsize=14,fontweight='bold',va='top')
def blk(x,y,w,h,t,c=BODY2,ec=CU2,fs=8): ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.3,rounding_size=2',fc=c,ec=ec,lw=1.3)); ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=fs)
def arr(a,b,t='',c=TEAL): ax.annotate('',b,a,arrowprops=dict(arrowstyle='->',lw=1.4,color=c)); ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+1.2,t,fontsize=7,ha='center',color=c)
blk(2,66,26,10,'Fernseher / Konsole\nHDMI ARC',BODY); blk(2,48,26,10,'Handy / Tablet\nBluetooth 5 aptX HD',BODY); blk(2,30,26,10,'AUX-Kabel\n3,5 mm',BODY)
blk(40,66,28,10,'HDMI-ARC-Extractor\n(kleines Modul, PCM)'); arr((28,71),(40,71),'HDMI'); 
blk(84,30,38,46,'KABD-4100 – EINE Platine\nBluetooth 5 + DSP (ADAU1701)\n4 × 100 W Class-D\nEingang analog (J5)\nDSP: Hochpass, Hochton-Weiche,\nEQ, Pegel je Kanal','#1d3b38',TEAL)
arr((68,71),(84,66),'analog'); arr((28,53),(84,53),'Funk (im Board)'); arr((28,35),(84,40),'AUX')
blk(132,62,34,13,'CH1 links: 6 Breitband\n3 × 2 in Reihe parallel = 5,3 Ω'); blk(132,46,34,13,'CH2 rechts: 6 Breitband\n(wie CH1)'); blk(132,30,34,13,'CH3 Hochtöner links\n(DSP-Weiche ab 3 kHz)'); blk(132,14,34,13,'CH4 Hochtöner rechts')
for y in (68,52,36,20): arr((122,y+3 if y>40 else y+3),(132,y+3))
blk(2,3,50,12,'Netzteil extern (Spannung laut KABD-Handbuch)\n→ Sicherung → Schalter → Board','#3a2323',RED); blk(60,3,54,12,'Board versorgt: Verstärker + DSP + Bluetooth\n(kein extra Spannungswandler nötig – prüfen)','#3a2323',RED); arr((52,9),(60,9),c=RED)
save(fig,'08_blockschaltbild')
# ---- 09 Verdrahtung (linke Seite)
fig,ax=sheet('09  Lautsprecher-Verdrahtung, linke Seite (rechts gespiegelt)','8-Ω-Breitband: je 2 in Reihe (16 Ω), 3 Zweige parallel = 5,3 Ω an CH1 · Hochtöner an CH3 · „in Reihe“ = + → − → + → −',17,6.4)
def amp(x,y,t): ax.add_patch(FancyBboxPatch((x,y),36,24,boxstyle='round,pad=.3',fc='#1d3b38',ec=TEAL)); ax.text(x+18,y+12,t,ha='center',va='center',fontsize=8)
def spk(x,y,t,c=CU,r=5): ax.add_patch(Circle((x,y),r,fc=c,ec=CU2)); ax.text(x,y-r-4,t,ha='center',fontsize=6.5)
amp(0,40,'KABD-4100\nCH1 links'); amp(0,0,'KABD-4100\nCH3 links')
ax.text(37,58,'+',color=RED,fontsize=11,fontweight='bold'); ax.text(37,44,'−',color=TEAL,fontsize=11,fontweight='bold')
ax.plot([36,50],[56,56],color=RED,lw=1.6); ax.plot([50,50],[56,92],color=RED,lw=1.6)
ax.plot([36,118],[44,44],color=TEAL,lw=1.6); ax.plot([118,118],[44,92],color=TEAL,lw=1.6)
for lab,yy,sp in (('Zweig A: Paar L1 (Teil 2)',92,('Front 1','Front 2')),('Zweig B: Paar L2 (Teil 3)',72,('Front 3','Front 4')),('Zweig C: Ambiente L (Teil 1)',52,('Seite','Atmos oben'))):
    ax.plot([50,70],[yy,yy],color=RED,lw=1.6); spk(75,yy,sp[0]); ax.plot([80,92],[yy,yy],color=TXT,lw=1.6); spk(97,yy,sp[1]); ax.plot([102,118],[yy,yy],color=TEAL,lw=1.6)
    ax.text(124,yy,lab,fontsize=8,va='center',color=DIM)
ax.plot([50,50],[56,52],color=RED,lw=1.6); ax.plot([50,70],[52,52],color=RED,lw=1.6)
ax.text(124,36,'Alle 3 Zweige parallel: Plus-Enden zusammen an CH1 +, Minus-Enden zusammen an CH1 −',fontsize=8,color=DIM)
ax.plot([36,64],[14,14],color=RED,lw=1.6); spk(70,14,'Hochtöner links\nND25FA-4 (4 Ω)',CU2,r=5); ax.plot([75,90,90,36],[14,14,6,6],color=TEAL,lw=1.6)
ax.text(100,12,'DSP: Hochpass ca. 3 kHz (24 dB/Okt.), Pegel angleichen',fontsize=8,color=DIM)
ax.set_xlim(-5,230); ax.set_ylim(-8,102); save(fig,'09_verdrahtung')
# ---- 10 Explosion
fig,ax=sheet('10  Explosionszeichnung einer Paar-Kammer (Seitenansicht, schematisch)','So wird zusammengebaut: Kammer abdichten → Treiber → Passivmembran → Rückplatte → Gitter',14,5.6)
def part(x,y,w_,h_,t,c=BODY2,fs=7): ax.add_patch(Rectangle((x,y),w_,h_,fc=c,ec=CU2,lw=1.2)); ax.text(x+w_/2,y+h_/2,t,ha='center',va='center',fontsize=fs)
part(0,0,5,120,'Gitter',CU); part(25,0,14,120,'Front\n10'); part(25,0,110,5,'',BODY); part(25,115,110,5,'',BODY)
part(48,14,30,92,'Breitband\n3,5"',PRC); part(160,0,4,120,'Rück-\nplatte',PRC); part(184,15,36,90,'Passiv-\nmembran\noval',PRC)
ax.text(3,-12,'⑤',color=TEAL,fontsize=11); ax.text(63,-12,'② Treiber\neinsetzen',color=TEAL,fontsize=8,ha='center'); ax.text(120,-12,'① Kammer innen\nabdichten + dämmen',color=TEAL,fontsize=8,ha='center'); ax.text(202,-12,'③ Membran',color=TEAL,fontsize=8,ha='center'); ax.text(162,-12,'④ Platte',color=TEAL,fontsize=8,ha='center')
ax.set_xlim(-10,230); ax.set_ylim(-25,130); save(fig,'10_explosion')
# ---- 11 3D
from matplotlib.collections import PolyCollection
def verts(sh): v,t=sh.tessellate(0.4,0.5); v=np.array([(p.X,p.Y,p.Z) for p in v]); return v[np.array(t)]
body=np.concatenate([verts(S.segment(i)) for i in range(7)]); plates=np.concatenate([verts(S.rear_plate(i)) for i in range(7)])
def circ(c,n,r,N=40):
    n=np.array(n,float); n/=np.linalg.norm(n); u=np.cross(n,[0,0,1.0])
    if np.linalg.norm(u)<1e-6: u=np.cross(n,[1.0,0,0])
    u/=np.linalg.norm(u); v=np.cross(n,u); pts=[np.array(c)+r*(math.cos(t)*u+math.sin(t)*v) for t in np.linspace(0,2*math.pi,N,endpoint=False)]
    return np.array([[c,pts[k],pts[(k+1)%N]] for k in range(N)]),n
discs=[]
for x in S.BB_FRONT: discs.append(circ((x,-0.3,60),(0,-1,0),47)+(CU,))
for x in S.TW_X: discs.append(circ((x,-0.3,60),(0,-1,0),34)+(CU2,))
a_=math.radians(S.UP_TILT)
for x in S.UP_X: nr=np.array([0,-math.sin(a_),math.cos(a_)]); discs.append(circ(np.array([x,S.AMB_Y,S.UP_PIVOT])+nr*8.2,nr,47)+(CU,))
for x,sg in ((-0.3,-1),(L+0.3,1)): discs.append(circ((x,S.AMB_Y,60),(sg,0,0),47)+(CU,))
PRtr=[]
for i in S.PAIR_SEGS:
    x=S.SEG[i]+100; k=(160-90)/2
    for xx in np.linspace(x-k,x+k,2): pass
    pts=[(x-70,D+S.PT+.4,60-45+8*0)] 
def render(az,el,ax,title):
    A,E=np.radians(az),np.radians(el)
    Rz=np.array([[np.cos(A),-np.sin(A),0],[np.sin(A),np.cos(A),0],[0,0,1]]); Rx=np.array([[1,0,0],[0,np.cos(E),-np.sin(E)],[0,np.sin(E),np.cos(E)]]); M=Rz.T@Rx.T
    ctr=np.array([700,80,60]); proj=lambda T:(T-ctr)@M
    P=np.concatenate([body,plates]); Q=proj(P.reshape(-1,3)).reshape(P.shape)
    n=np.cross(Q[:,1]-Q[:,0],Q[:,2]-Q[:,0]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
    isplate=np.r_[np.zeros(len(body),bool),np.ones(len(plates),bool)]
    order=np.argsort(-Q[:,:,1].mean(1)); light=np.array([-.4,-.7,.55]); sh=np.clip(.35+.65*np.abs(n@light),0,1)
    base=np.where(isplate[:,None],np.array([0.34,0.42,0.47]),np.array([0.15,0.16,0.20])); cols=np.clip(base*(0.5+sh[:,None]*1.1),0,1)[order]
    ax.add_collection(PolyCollection(Q[order][:,:,[0,2]],facecolors=cols,edgecolors=cols,linewidths=.25))
    for tr,nrm,col in discs:
        Qd=proj(tr.reshape(-1,3)).reshape(tr.shape)
        if (nrm@M)[1]<0: ax.add_collection(PolyCollection(Qd[:,:,[0,2]],facecolors=col,edgecolors=col,linewidths=.2,zorder=5))
    if np.cos(A)>0: g=proj(np.array([[10,0,0],[L-10,0,0]])); ax.plot(g[:,0],g[:,2],color=TEAL,lw=2.5,zorder=6)
    ax.set_xlim(-760,760); ax.set_ylim(-150,170); ax.set_aspect('equal'); ax.axis('off'); ax.set_title(title,color=CU2,fontsize=11)
fig,axs=plt.subplots(3,1,figsize=(16,12.5)); fig.patch.set_facecolor(BG)
render(14,14,axs[0],'Von vorne links (Kupfer-Gitter, LED-Streifen unten)'); render(-30,26,axs[1],'Von vorne rechts oben (Atmos-Ringe)'); render(196,18,axs[2],'Von hinten (Anschlüsse, große Passivmembran-Öffnungen)')
fig.suptitle('11  3D-Ansicht – AURA',color=CU2,fontsize=14,fontweight='bold',x=.02,ha='left'); fig.savefig(f'{out}/11_3d_ansicht.png',dpi=120,facecolor=BG,bbox_inches='tight'); plt.close(fig)
print('ok')
