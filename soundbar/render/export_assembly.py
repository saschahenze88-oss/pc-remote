"""Exportiert das MONTIERTE Modell (Koordinaten wie im Bauplan) für den 3D-Render: render/assembled/*.stl + layout.json"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'cad'))
import soundbar as S
from build123d import *
out = os.path.join(os.path.dirname(__file__), 'assembled'); os.makedirs(out, exist_ok=True)
def ex(shape, name): export_stl(shape, os.path.join(out, name + '.stl'), tolerance=0.05, angular_tolerance=0.2)
for i in range(S.NSEG):
    ex(S.segment(i), f'seg{i+1}'); ex(S.rear_plate(i), f'rear{i+1}')
ex(S.disc(109.6, 47, spike=14.0, hub=10.0), 'grille_bb')
ex(S.disc(71.6, 28, spike=7.0, hub=6.0), 'grille_tw')
L = dict(H=S.H, D=S.D, PT=S.PT, L=S.SEG[-1], bb=[], tw=[], side=[], up=[], pr=[], seg=S.SEG,
         led=[S.LED[0], S.ZC], knob=[S.KNOB[0], S.ZC], tilt=S.UP_TILT, pivot=[S.AMB_Y, S.UP_PIVOT], pr_cut=S.PR_CUT, pr_flange=S.PR_FLANGE)
L['bb']  = [[x, 2.0, S.ZB] for x in S.BB_FRONT]
L['tw']  = [[x, 2.0, S.ZC] for x in S.TW_X]
L['side'] = [[2.0, S.AMB_Y, S.ZC, -1], [S.SEG[-1]-2.0, S.AMB_Y, S.ZC, 1]]
L['up']  = [[x, S.AMB_Y, S.UP_PIVOT] for x in S.UP_X]
L['pr']  = [[(S.SEG[i]+S.SEG[i+1])/2, S.PR_Y, 0.0] for i in S.PAIR_SEGS]
json.dump(L, open(os.path.join(out, 'layout.json'), 'w'))
print('ok')
