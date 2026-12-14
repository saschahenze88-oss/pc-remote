import sys, os, numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, FancyBboxPatch
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','cad')); import soundbar as S
out=os.path.dirname(__file__)
def base(title,w=15,h=3.6):
    fig,ax=plt.subplots(figsize=(w,h)); ax.set_aspect('equal'); ax.set_title(title,fontsize=12,loc='left'); ax.axis('off'); return fig,ax
def dim(ax,x0,x1,y,txt,off=0):
    ax.annotate('',(x0,y),(x1,y),arrowprops=dict(arrowstyle='<->',lw=.8)); ax.text((x0+x1)/2,y+off+3,txt,ha='center',fontsize=8)
# ---- 1 Vorderansicht
fig,ax=base('1  Vorderansicht (960 x 100 mm) – Zahlen = Abstand von links in mm')
ax.add_patch(Rectangle((0,0),960,100,fc='#eee',ec='k'))
for b in S.SEG[1:-1]: ax.axvline(b,color='r',ls='--',lw=.8)
for x in S.TW_X: ax.add_patch(Circle((x,50),17,fc='#d9a',ec='k')); ax.add_patch(Circle((x,50),22,fc='none',ec='k',lw=.5)); ax.text(x,20,'Hochtöner',ha='center',fontsize=7)
for x in S.FRONT_FULL: ax.add_patch(Circle((x,50),22.5,fc='#999',ec='k')); ax.add_patch(Circle((x,50),27.8,fc='none',ec='k',lw=.5)); ax.text(x,8,f'{x}',ha='center',fontsize=7)
for x in S.FRONT_WOOF: ax.add_patch(Circle((x,50),33,fc='#555',ec='k')); ax.add_patch(Circle((x,50),39,fc='none',ec='k',lw=.5)); ax.text(x,-4,f'{x}',ha='center',fontsize=7)
ax.add_patch(Circle((S.KNOB[0],50),9,fc='#ccc',ec='k')); ax.text(S.KNOB[0],72,'Lautstärke',ha='center',fontsize=7)
ax.add_patch(Circle((S.LED[0],50),2.6,fc='lime',ec='k')); ax.text(S.LED[0],62,'LED',ha='center',fontsize=7)
ax.text(60,90,'Breitband 3"',ha='center',fontsize=7); ax.text(170,90,'6 x Breitband 2"',ha='center',fontsize=7)
for i,x in enumerate((120,360,600,840)): ax.text(x,-12,f'Teil {i+1}',ha='center',fontsize=8,color='r')
dim(ax,0,960,112,'960 mm'); ax.set_xlim(-10,970); ax.set_ylim(-20,125); fig.savefig(f'{out}/01_vorderansicht.png',dpi=130,bbox_inches='tight')
# ---- 2 Draufsicht
fig,ax=base('2  Draufsicht (oben) – 2 Lautsprecher strahlen nach oben (zur Decke), 2 seitlich',h=3.2)
ax.add_patch(Rectangle((0,0),960,120,fc='#eee',ec='k'))
for b in S.SEG[1:-1]: ax.plot([b,b],[0,120],'r--',lw=.8)
for x in S.UP_X: ax.add_patch(Circle((x,60),31,fc='#bbb',ec='k')); ax.add_patch(Circle((x,60),22.5,fc='#999',ec='k')); ax.text(x,100,'oben, 15° zum Hörer geneigt',ha='center',fontsize=7)
ax.annotate('seitlich ←',(0,58),(-60,58),arrowprops=dict(arrowstyle='<-'),va='center',fontsize=8)
ax.annotate('seitlich →',(960,58),(1020,58),arrowprops=dict(arrowstyle='<-'),va='center',fontsize=8,ha='left')
ax.text(480,-14,'Vorderseite (Front) – unten im Bild',ha='center',fontsize=8)
dim(ax,0,960,132,'960 mm'); dim(ax,-25,-25,0,''); ax.set_xlim(-80,1090); ax.set_ylim(-25,145)
fig.savefig(f'{out}/02_draufsicht.png',dpi=130,bbox_inches='tight')
# ---- 3 Rückansicht
fig,ax=base('3  Rückansicht – 4 ovale Passivmembranen, Anschlüsse, Lüftung')
ax.add_patch(Rectangle((0,0),960,100,fc='#eee',ec='k'))
for b in S.SEG[1:-1]: ax.axvline(b,color='r',ls='--',lw=.8)
from matplotlib.patches import FancyBboxPatch as FB
for x in S.PR_X: ax.add_patch(FB((x-20,8+0),40,84,boxstyle='round,pad=0,rounding_size=19.9',fc='#7aa',ec='k')); ax.text(x,48,'oval\nPassiv',ha='center',fontsize=7)
x0=240; ax.add_patch(Circle((x0+40,70),5.6,fc='k')); ax.text(x0+40,82,'24 V DC',ha='center',fontsize=7)
ax.add_patch(Rectangle((x0+40-9.6,28.5),19.2,13,fc='#c00')); ax.text(x0+40,20,'Netzschalter',ha='center',fontsize=7)
ax.add_patch(Rectangle((x0+150-8.2,46.6),16.4,6.8,fc='k')); ax.text(x0+150,58,'HDMI (ARC zum TV)',ha='center',fontsize=7)
for k in range(5): ax.add_patch(Rectangle((x0+195+k*7-1.25,25),2.5,50,fc='#444'))
x0=480; ax.add_patch(Circle((x0+60,50),3.2,fc='k')); ax.text(x0+60,60,'AUX 3,5 mm',ha='center',fontsize=7)
for k in range(10): ax.add_patch(Rectangle((x0+110+k*10-1.25,25),2.5,50,fc='#444'))
ax.text(600,-12,'(Ansicht von hinten: links im Bild = rechte Seite der Soundbar,\n hier gespiegelt zur Vorderansicht gezeichnet)',ha='center',fontsize=7)
ax.set_xlim(-10,970); ax.set_ylim(-25,115); fig.savefig(f'{out}/03_rueckansicht.png',dpi=130,bbox_inches='tight')
# ---- 4 Schnitt
fig,ax=base('4  Seitenschnitt durch einen Frontlautsprecher (y = Tiefe, z = Höhe)',w=8,h=5)
ax.add_patch(Rectangle((0,0),120,100,fc='#f4f4f4',ec='k',lw=1.5))
ax.add_patch(Rectangle((4,4),113,92,fc='w',ec='k')); ax.add_patch(Rectangle((0,5),1.6,90,fc='#bbb'))
ax.add_patch(Rectangle((0,27.5),5.6,45,fc='w',ec='none')); ax.add_patch(Rectangle((5.6,22),22,56,fc='#999',ec='k')); ax.text(16,50,'Magnet',rotation=90,ha='center',va='center',fontsize=7)
ax.add_patch(Rectangle((117,0),3,100,fc='#7aa',ec='k')); ax.text(118.5,104,'Rückplatte',ha='center',fontsize=7)
ax.add_patch(Rectangle((50,11),45,2.5,fc='#555')); ax.text(72,16,'Montageplatte + Elektronik',ha='center',fontsize=7)
ax.text(2,-10,'Front',fontsize=8); ax.text(100,-10,'hinten',fontsize=8); ax.text(30,88,'Frontgitter 1,4 mm',fontsize=7)
ax.text(60,98,'Wand 4 mm, Front 5,6 mm',fontsize=7,ha='center'); ax.set_xlim(-10,135); ax.set_ylim(-18,112)
fig.savefig(f'{out}/04_seitenschnitt.png',dpi=130,bbox_inches='tight')
# ---- 4b Atmos-Winkel
fig,ax=plt.subplots(figsize=(9,5)); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('4b  Atmos-Effekt: Deckenlautsprecher 15° zum Hörer geneigt (Seitenansicht)',loc='left')
ax.add_patch(Rectangle((0,0),120,100,fc='#eee',ec='k')); ax.text(60,-12,'Soundbar',ha='center')
import math as m
a=m.radians(15); ax.add_patch(plt.Polygon([(60-31*m.cos(a),102+31*m.sin(a)-6),(60+31*m.cos(a),102-31*m.sin(a)-6),(60+31*m.cos(a)-8*m.sin(a),102-31*m.sin(a)+8),(60-31*m.cos(a)-8*m.sin(a),102+31*m.sin(a)+8)],fc='#999',ec='k'))
ax.annotate('',(60-(330-110)*m.tan(a),330),(60-1.5,112),arrowprops=dict(arrowstyle='->',color='r',lw=1.5)); ax.plot([-250,160],[335,335],'k',lw=3); ax.text(-80,345,'Decke',fontsize=9)
ax.annotate('',(-380,60),(60-(330-110)*m.tan(a)-2,328),arrowprops=dict(arrowstyle='->',color='r',lw=1.5)); ax.text(-400,40,'Hörer',fontsize=9)
ax.text(5,120,'15°',fontsize=9,color='r'); ax.set_xlim(-430,190); ax.set_ylim(-45,370)
ax.text(-420,-30,'Schall → Decke → Hörer (Deckenhöhe ca. 2,4 m; Hörerabstand 2–3 m: 12–18° ist ideal)',fontsize=8)
fig.savefig(f'{out}/04b_atmos_winkel.png',dpi=130,bbox_inches='tight')
# ---- 5 Blockschaltbild
fig,ax=plt.subplots(figsize=(15,7)); ax.axis('off'); ax.set_xlim(0,150); ax.set_ylim(0,72); ax.set_title('5  Blockschaltbild / Verdrahtung',loc='left',fontsize=12)
def blk(x,y,w,h,t,c='#e8f0ff'): ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.3',fc=c,ec='k')); ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=8)
def arr(a,b,t=''): ax.annotate('',b,a,arrowprops=dict(arrowstyle='->',lw=1)); ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+1,t,fontsize=7,ha='center')
blk(2,55,24,10,'Fernseher / Konsole\n(HDMI ARC)','#fff3d6'); blk(2,38,24,10,'Handy\n(Bluetooth)','#fff3d6'); blk(2,21,24,10,'AUX-Kabel\n(3,5 mm)','#fff3d6')
blk(34,55,24,10,'HDMI-ARC-Adapter\n(Analog-Ausgang)'); blk(34,38,24,10,'Bluetooth-5-Modul\n(Analog-Ausgang)')
arr((26,60),(34,60),'HDMI'); arr((26,43),(34,43),'Funk'); 
blk(66,28,30,40,'EIGENE PLATINE W\nMischer + Lautstärke\nNE5532 Puffer\nSchutz-Hochpass 80 Hz\n(nur Front/Seite/Oben)\n7812 Spannung','#d9f7d9')
arr((58,60),(66,60)); arr((58,43),(66,43)); arr((26,26),(66,32),'AUX')
blk(104,52,28,12,'Verstärker A TPA3116 2x50W\n6 Front (3 + 3 in Reihe)'); blk(104,37,28,12,'Verstärker B TPA3116 2x50W\n2 oben + 2 seitlich + 2 Hochtöner'); blk(104,22,28,12,'Verstärker C TPA3116 2x50W\n2 Breitband-Bass 3"')
arr((96,60),(104,58),'Schutz-HP'); arr((96,50),(104,43),'Schutz-HP'); arr((96,38),(104,28),'ungefiltert')
blk(136,52,12,12,'6x 2"\nFront','#ffe0e0'); blk(136,37,12,12,'2x oben, 2x Seite\n2 Hochtöner (C)','#ffe0e0'); blk(136,22,12,12,'2x 3" Breitband\n+4 oval Passiv','#ffe0e0')
arr((132,58),(136,58)); arr((132,43),(136,43)); arr((132,28),(136,28))
blk(34,3,34,12,'Netzteil 24 V / 10 A (extern)\n→ Sicherung 10 A → Schalter','#ffd9d9'); blk(80,3,24,12,'Buck 5 V\n(BT + HDMI)','#ffd9d9'); blk(112,3,30,12,'24 V direkt an\nVerstärker A, B, C + 7812','#ffd9d9')
arr((68,9),(80,9)); arr((104,9),(112,9))
fig.savefig(f'{out}/05_blockschaltbild.png',dpi=130,bbox_inches='tight')
# ---- 6 3D-Ansicht aus den STL-Dateien (via Tessellation)
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
def verts(shape):
    v,t=shape.tessellate(0.3,0.5); v=np.array([(p.X,p.Y,p.Z) for p in v]); return v[np.array(t)]
tris=np.concatenate([verts(S.segment(i)) for i in range(4)]+[verts(S.rear_plate(i)) for i in range(4)])
from matplotlib.collections import PolyCollection
def render(az,el,ax,title):
    a,e=np.radians(az),np.radians(el)
    Rz=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
    Rx=np.array([[1,0,0],[0,np.cos(e),-np.sin(e)],[0,np.sin(e),np.cos(e)]])
    # Weltkoordinaten: x=Länge, y=Tiefe (Front bei y=0), z=Höhe
    P=(tris-np.array([480,60,50]))@Rz.T@Rx.T
    n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
    vis=n[:,1]<0 if False else np.ones(len(P),bool)
    depth=P[:,:,1].mean(1); order=np.argsort(-depth)
    light=np.array([-.4,-.7,.6]); sh=np.clip(.45+.55*np.abs(n@light),0,1)[order]
    pc=PolyCollection(P[order][:,:,[0,2]],facecolors=np.c_[sh,sh,sh],edgecolors=np.c_[sh,sh,sh],linewidths=.2); ax.add_collection(pc)
    ax.set_xlim(-520,520); ax.set_ylim(-110,110); ax.set_aspect('equal'); ax.axis('off'); ax.set_title(title)
fig,axs=plt.subplots(2,1,figsize=(14,7))
render(18,20,axs[0],'Ansicht von vorne-links oben (ohne Frontgitter)'); render(180-22,20,axs[1],'Ansicht von hinten (mit Rückplatten)')
fig.savefig(f'{out}/06_3d_ansicht.png',dpi=130,bbox_inches='tight')
print('ok')
