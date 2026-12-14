"""Kollisionsprüfung: Treiber-/Membran-/Elektronikkörper gegeneinander und gegen die Innenwände (Annahmen: Treibertiefe 52, Tweeter 36, PR 40, Board 122x92x38)."""
import soundbar as S
from build123d import *
DEPTH_BB, DEPTH_TW, DEPTH_PR = 56.4, 36.0, 40.0
def front(x,r,depth,y0=2,z=None): return Pos(x,y0+depth/2,S.ZC if z is None else z)*(Rot(X=90)*Cylinder(r,depth))
def inner(i):
    return S.box(S.left_in(i),S.right_in(i),S.FT,S.D,S.T,S.H-S.T)
res=[]
for i in range(S.NSEG):
    x0,x1=S.SEG[i],S.SEG[i+1]; items={}
    for x in S.BB_FRONT:
        if x0<x<x1: items[f'BB{int(x)}']=front(x,51.75,DEPTH_BB,z=S.ZB)
    for x in S.TW_X:
        if x0<x<x1: items[f'TW{int(x)}']=front(x,33.3,DEPTH_TW)
    for x in S.UP_X:
        if x0<x<x1:
            # Treiber ragt vom äußeren Ringende nach hinten/unten
            items[f'UP{int(x)}']=Pos(x,S.AMB_Y,S.UP_PIVOT)*Rot(X=S.UP_TILT)*Pos(0,0,8-DEPTH_BB/2-3)*Cylinder(51.75,DEPTH_BB)
    if i==0: items['SIDE_L']=Pos(S.TE+(DEPTH_BB-3)/2-0,S.AMB_Y,S.ZC)*(Rot(Y=90)*Cylinder(51.75,DEPTH_BB-3-0))
    if i==S.NSEG-1: items['SIDE_R']=Pos(x1-S.TE-(DEPTH_BB-3)/2,S.AMB_Y,S.ZC)*(Rot(Y=90)*Cylinder(51.75,DEPTH_BB-3))
    if i in S.PAIR_SEGS:
        k=(S.PR_CUT[0]-S.PR_CUT[1])/2; x=(x0+x1)/2
        items['PR']=S.ovalz(x,S.PR_Y,S.PR_CUT[0]+10,S.PR_CUT[1]+10,0,DEPTH_PR)
    if i==S.ELEC:
        items['BOARD']=S.box(x0+24,x0+24+S.BOARD[0],S.D-S.BOARD[1]-8,S.D-8,S.T+11.5,S.T+11.5+38)
        items['ARC']=S.box(x0+40,x0+120,60,110,74.5,74.5+30)
    names=list(items); env=inner(i)
    for n in names:
        out=items[n]-env
        if out.volume>200: res.append((i+1,n,'ragt aus der Kammer',round(out.volume/1000,1)))
    for a in range(len(names)):
        for b in range(a+1,len(names)):
            v=(items[names[a]]&items[names[b]]).volume
            if v>50: res.append((i+1,names[a],names[b],round(v/1000,1)))
print('Kollisionen/Überstände (Teil, A, B, cm3):')
print(res if res else 'keine')
