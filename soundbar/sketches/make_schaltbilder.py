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
