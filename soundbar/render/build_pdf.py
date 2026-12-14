"""Baut AURA_Soundbar_Bauplan.pdf aus Renderings, Zeichnungen und den Textdateien (Chromium druckt HTML -> PDF)."""
import os, re, markdown, csv, subprocess, html
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))
def img(p,cap=''): return f'<section class="land"><h2>{html.escape(cap)}</h2><img src="file://{R}/{p}"></section>'
def md(p):
    t=open(os.path.join(R,p),encoding='utf-8').read()
    return '<section class="port">'+markdown.markdown(t,extensions=['tables'])+'</section>'
parts=[f'<section class="land cover"><h1>Soundbar AURA</h1><p>Bauplan · 1060 × 150 × 160 mm · 8 Breitband (davon 2 Atmos 30°) · 2 Hochtöner · 2 Passivmembranen (nach unten)</p><img src="file://{R}/3d_render/3d_01_gesamt.png"></section>']
for f,c in [('3d_02_front','Vorderansicht (Render)'),('3d_03_ende_links','Detail: Atmos-Lautsprecher, Seitentreiber, Kupfer-Gitter mit Spitze'),('3d_04_mitte','Detail: Hochtöner, LED, Regler'),('3d_05_unterseite','Unterseite: Passivmembranen strahlen nach unten, LED-Streifen'),('3d_06_rueckseite','Rückseite'),('3d_07_explosion','Explosionsansicht: 7 Teile + Rückplatten + Treiber'),('3d_08_an_der_wand','An der Wand')]:
    parts.append(img(f'3d_render/{f}.png',c))
parts.append(md('README.md'))
for f in sorted(os.listdir(os.path.join(R,'sketches'))):
    if f.endswith('.png'): parts.append(img('sketches/'+f,f[:-4].replace('_',' ')))
for p in ['BUDGET.md','KAUFLISTE.md','HARDWARE.md','BAUANLEITUNG.md','electronics/VERKABELUNG.md','electronics/DSP_EINSTELLUNGEN.md','DRUCKPLAN.md','AKUSTIK.md','electronics/ELEKTRONIK.md']: parts.append(md(p))
rows=list(csv.reader(open(os.path.join(R,'BOM.csv'),encoding='utf-8'),delimiter=';'))
parts.append('<section class="port"><h1>Stückliste (BOM)</h1><table>'+''.join('<tr>'+''.join(f'<{"th" if i==0 else "td"}>{html.escape(c)}</{"th" if i==0 else "td"}>' for c in r)+'</tr>' for i,r in enumerate(rows))+'</table></section>')
css='''@page land{size:A4 landscape;margin:8mm}@page port{size:A4 portrait;margin:14mm}
html{background:#12141a}body{font-family:DejaVu Sans,Arial,sans-serif;background:#12141a;color:#e9ecf2;-webkit-print-color-adjust:exact;print-color-adjust:exact;margin:0}
section{break-after:page}.land{page:land;text-align:center}.port{page:port;font-size:10.5px;line-height:1.45}
.land img{max-width:100%;max-height:178mm;border-radius:4px}.land h2{color:#e6b27a;font-size:15px;margin:2px 0 6px}
.cover h1{font-size:44px;color:#e6b27a;margin:6mm 0 2mm}.cover p{color:#9aa3b2;font-size:14px}
h1,h2,h3{color:#e6b27a}a{color:#2ee6d6}code{background:#23262f;padding:1px 4px;border-radius:3px}
table{border-collapse:collapse;width:100%;font-size:9.5px}th,td{border:1px solid #454b57;padding:3px 5px;vertical-align:top}th{background:#23262f;color:#e6b27a}'''
open(os.path.join(os.path.dirname(__file__),'plan.html'),'w',encoding='utf-8').write('<!DOCTYPE html><meta charset="utf-8"><style>'+css+'</style>'+''.join(parts))
