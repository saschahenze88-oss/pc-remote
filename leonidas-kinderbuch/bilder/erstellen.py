#!/usr/bin/env python3
"""Erzeugt die Bilder (SVG, weicher Pastellstil) und das Lese-Buch (03-buch.html)
aus 01-geschichte.md. Aufruf: python3 bilder/erstellen.py  (aus dem Buchordner)"""
import os
import re
import html

HERE = os.path.dirname(os.path.abspath(__file__))
BUCH = os.path.dirname(HERE)

W, H = 800, 560

# ---------- Figuren ----------
SKIN = "#F7D3B4"
HAIR_BLOND = "#F1CF6A"
EYE = "#2F6FC4"
PANTS = "#6C8EBF"
SHOE = "#5A4A3A"
SHIRT_LEO = "#E8705F"


def leo(x, y, s=1.0, mood="neutral", pose="stand", flip=False,
        shirt=SHIRT_LEO, hair=HAIR_BLOND, pants=PANTS, wet=False, kit=False):
    """Leonidas: Ursprung = Mitte der Füße. Kopf bei (0,-100).
    kit=True: schwarz-gelbes Fußballtrikot mit Nummer 7 (ohne Vereinswappen)."""
    fx = -s if flip else s
    if kit:
        shirt = "#16161A"
        pants = "#16161A"
    p = []
    # Beine / Sitzen
    if pose == "sit":
        p.append(f'<rect x="-6" y="-24" width="46" height="14" rx="7" fill="{pants}"/>')
        p.append(f'<rect x="-4" y="-18" width="10" height="18" rx="5" fill="{pants}" opacity="0"/>')
        p.append(f'<ellipse cx="44" cy="-14" rx="9" ry="6" fill="{SHOE}"/>')
    else:
        p.append(f'<rect x="-15" y="-32" width="13" height="32" rx="6" fill="{pants}"/>')
        p.append(f'<rect x="2" y="-32" width="13" height="32" rx="6" fill="{pants}"/>')
        p.append(f'<ellipse cx="-9" cy="2" rx="10" ry="5" fill="{SHOE}"/>')
        p.append(f'<ellipse cx="9" cy="2" rx="10" ry="5" fill="{SHOE}"/>')
    # Körper
    p.append(f'<rect x="-21" y="-76" width="42" height="48" rx="16" fill="{shirt}"/>')
    p.append('<path d="M-6,-74 Q0,-66 6,-74" stroke="#FFFFFF" stroke-width="2.5" fill="none" opacity=".7"/>')
    if kit:
        p.append('<rect x="-15" y="-12" width="13" height="7" rx="2" fill="#F5C518"/>'
                 '<rect x="2" y="-12" width="13" height="7" rx="2" fill="#F5C518"/>')
        p.append('<path d="M-21,-36 L21,-36 L21,-30 L-21,-30 Z" fill="#F5C518"/>')
        p.append('<path d="M-9,-76 Q0,-66 9,-76" stroke="#F5C518" stroke-width="4.5" fill="none" stroke-linecap="round"/>')
        p.append('<text x="0" y="-50" text-anchor="middle" font-family="Arial Black, Arial, sans-serif" '
                 'font-size="22" font-weight="900" fill="#F5C518">7</text>')
    # Arme
    if pose == "up":
        p.append(f'<path d="M-18,-70 Q-44,-96 -40,-128" stroke="{shirt}" stroke-width="11" stroke-linecap="round" fill="none"/>')
        p.append(f'<path d="M18,-70 Q44,-96 40,-128" stroke="{shirt}" stroke-width="11" stroke-linecap="round" fill="none"/>')
        p.append(f'<circle cx="-40" cy="-131" r="7" fill="{SKIN}"/><circle cx="40" cy="-131" r="7" fill="{SKIN}"/>')
    elif pose == "point":
        p.append(f'<path d="M-18,-70 Q-30,-50 -26,-36" stroke="{shirt}" stroke-width="11" stroke-linecap="round" fill="none"/>')
        p.append(f'<path d="M18,-70 Q48,-80 74,-92" stroke="{shirt}" stroke-width="11" stroke-linecap="round" fill="none"/>')
        p.append(f'<circle cx="-26" cy="-32" r="7" fill="{SKIN}"/><circle cx="78" cy="-94" r="7" fill="{SKIN}"/>')
    elif pose == "hold":
        p.append(f'<path d="M-18,-70 Q-36,-52 -22,-40" stroke="{shirt}" stroke-width="11" stroke-linecap="round" fill="none"/>')
        p.append(f'<path d="M18,-70 Q34,-52 22,-40" stroke="{shirt}" stroke-width="11" stroke-linecap="round" fill="none"/>')
        p.append(f'<circle cx="-22" cy="-38" r="7" fill="{SKIN}"/><circle cx="22" cy="-38" r="7" fill="{SKIN}"/>')
    elif pose == "sit":
        p.append(f'<path d="M-18,-70 Q-30,-48 -20,-30" stroke="{shirt}" stroke-width="11" stroke-linecap="round" fill="none"/>')
        p.append(f'<path d="M18,-70 Q28,-50 20,-34" stroke="{shirt}" stroke-width="11" stroke-linecap="round" fill="none"/>')
        p.append(f'<circle cx="-20" cy="-28" r="7" fill="{SKIN}"/><circle cx="20" cy="-32" r="7" fill="{SKIN}"/>')
    else:  # stand
        p.append(f'<path d="M-18,-70 Q-28,-50 -26,-30" stroke="{shirt}" stroke-width="11" stroke-linecap="round" fill="none"/>')
        p.append(f'<path d="M18,-70 Q28,-50 26,-30" stroke="{shirt}" stroke-width="11" stroke-linecap="round" fill="none"/>')
        p.append(f'<circle cx="-26" cy="-26" r="7" fill="{SKIN}"/><circle cx="26" cy="-26" r="7" fill="{SKIN}"/>')
    # Kopf
    p.append(f'<circle cx="0" cy="-100" r="31" fill="{SKIN}"/>')
    # Haare (blond, Pony) - Oberkopf + Seiten
    p.append(f'<path d="M-32,-98 Q-38,-138 0,-136 Q38,-138 32,-98 Q28,-112 16,-116 '
             f'Q4,-104 -10,-114 Q-24,-110 -32,-98 Z" fill="{hair}"/>')
    p.append(f'<path d="M-30,-104 Q-34,-118 -26,-124" stroke="#E2B94F" stroke-width="2" fill="none" opacity=".6"/>')
    # Ohren
    p.append(f'<circle cx="-31" cy="-96" r="6" fill="{SKIN}"/><circle cx="31" cy="-96" r="6" fill="{SKIN}"/>')
    # Augen
    if mood == "sad":
        brows = ('<path d="M-19,-106 Q-12,-114 -5,-110" stroke="#B9A07A" stroke-width="3" fill="none" stroke-linecap="round"/>'
                 '<path d="M5,-110 Q12,-114 19,-106" stroke="#B9A07A" stroke-width="3" fill="none" stroke-linecap="round"/>')
    elif mood == "worried" or mood == "scared":
        brows = ('<path d="M-19,-112 Q-12,-106 -5,-110" stroke="#B9A07A" stroke-width="3" fill="none" stroke-linecap="round"/>'
                 '<path d="M5,-110 Q12,-106 19,-112" stroke="#B9A07A" stroke-width="3" fill="none" stroke-linecap="round"/>')
    else:
        brows = ('<path d="M-19,-110 Q-12,-115 -5,-111" stroke="#B9A07A" stroke-width="3" fill="none" stroke-linecap="round"/>'
                 '<path d="M5,-111 Q12,-115 19,-110" stroke="#B9A07A" stroke-width="3" fill="none" stroke-linecap="round"/>')
    p.append(brows)
    if mood == "scared":
        p.append(f'<circle cx="-11" cy="-99" r="6" fill="#FFFFFF"/><circle cx="11" cy="-99" r="6" fill="#FFFFFF"/>')
        p.append(f'<circle cx="-11" cy="-98" r="4" fill="{EYE}"/><circle cx="11" cy="-98" r="4" fill="{EYE}"/>')
    else:
        p.append(f'<circle cx="-11" cy="-99" r="5.4" fill="{EYE}"/><circle cx="11" cy="-99" r="5.4" fill="{EYE}"/>')
        p.append('<circle cx="-9.4" cy="-100.6" r="1.8" fill="#FFFFFF"/><circle cx="12.6" cy="-100.6" r="1.8" fill="#FFFFFF"/>')
    # Wangen
    p.append('<circle cx="-18" cy="-88" r="5" fill="#F08C8C" opacity=".45"/><circle cx="18" cy="-88" r="5" fill="#F08C8C" opacity=".45"/>')
    # Mund
    if mood == "sad":
        p.append('<path d="M-7,-80 Q0,-86 7,-80" stroke="#8A5A4A" stroke-width="2.4" fill="none" stroke-linecap="round"/>')
        p.append('<path d="M-14,-96 Q-16,-90 -14,-87 Q-11,-90 -14,-96 Z" fill="#9FD3F5"/>')
    elif mood == "scared":
        p.append('<ellipse cx="0" cy="-80" rx="4.5" ry="5.5" fill="#8A5A4A"/>')
    elif mood == "worried":
        p.append('<path d="M-6,-79 Q0,-82 6,-79" stroke="#8A5A4A" stroke-width="2.4" fill="none" stroke-linecap="round"/>')
    elif mood == "hopeful":
        p.append('<path d="M-8,-82 Q0,-75 8,-82" stroke="#8A5A4A" stroke-width="2.4" fill="none" stroke-linecap="round"/>')
    else:  # happy / brave
        p.append('<path d="M-9,-84 Q0,-74 9,-84" stroke="#8A5A4A" stroke-width="2.6" fill="#FFFFFF" fill-opacity=".6" stroke-linecap="round"/>')
    if wet:
        p.append('<path d="M-30,-98 Q-32,-80 -26,-72" stroke="#8FC7E8" stroke-width="2" fill="none" opacity=".6"/>')
    return f'<g transform="translate({x},{y}) scale({fx},{s})">' + "".join(p) + "</g>"


def ida(x, y, s=1.0, mood="happy", flip=False):
    """Igel Ida: Ursprung = Bodenmitte."""
    fx = -s if flip else s
    spikes = []
    for i in range(9):
        a = 3.14159 * (0.12 + i * 0.1)
        import math
        cx = math.cos(3.14159 + a) * 34
        cy = math.sin(3.14159 + a) * 30 - 6
        ang = 3.14159 + a
        tipx = cx + math.cos(ang) * 10
        tipy = cy + math.sin(ang) * 10
        spikes.append(f'<path d="M{cx-4:.1f},{cy-2:.1f} L{tipx:.1f},{tipy:.1f} L{cx+4:.1f},{cy+2:.1f} Z" fill="#7A5238"/>')
    eyes = ('<circle cx="-18" cy="-14" r="3.2" fill="#2A1E16"/><circle cx="-8" cy="-14" r="3.2" fill="#2A1E16"/>')
    if mood == "sad":
        eyes = ('<path d="M-22,-12 Q-18,-8 -14,-12" stroke="#2A1E16" stroke-width="2" fill="none"/>'
                '<path d="M-12,-12 Q-8,-8 -4,-12" stroke="#2A1E16" stroke-width="2" fill="none"/>'
                '<path d="M-14,-4 Q-10,-9 -6,-4" stroke="#8A5A4A" stroke-width="2" fill="none"/>'
                '<path d="M-16,-6 Q-14,-18 -12,-7 Z" fill="#9FD3F5"/>')
    return (f'<g transform="translate({x},{y}) scale({fx},{s})">'
            f'<ellipse cx="0" cy="-16" rx="36" ry="26" fill="#C99A72"/>'
            f'<ellipse cx="0" cy="-16" rx="28" ry="20" fill="#D9B08A" opacity=".6"/>'
            + "".join(spikes) +
            '<ellipse cx="-30" cy="-6" rx="10" ry="8" fill="#E7C7A8"/>'
            '<ellipse cx="-38" cy="-6" rx="4" ry="3.5" fill="#2A1E16"/>'
            + eyes +
            '<ellipse cx="0" cy="-2" rx="8" ry="4" fill="#E7C7A8"/>'
            '<ellipse cx="-10" cy="4" rx="10" ry="4" fill="#E7C7A8"/>'
            '<ellipse cx="-4" cy="6" rx="5" ry="3" fill="#E7C7A8"/>'
            '<ellipse cx="4" cy="-2" rx="3" ry="3" fill="#F3A7A0" opacity=".6"/>'
            "</g>")


def glimmer(x, y, r=14):
    return (f'<circle cx="{x}" cy="{y}" r="{r*5}" fill="url(#glow)"/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="#D9F59A"/>'
            f'<circle cx="{x}" cy="{y}" r="{r*0.5}" fill="#FFFBE0"/>')


def owl(x, y, s=1.0):
    return (f'<g transform="translate({x},{y}) scale({s})">'
            '<ellipse cx="0" cy="0" rx="62" ry="72" fill="#A08060"/>'
            '<ellipse cx="0" cy="12" rx="44" ry="50" fill="#D9C2A0"/>'
            '<path d="M-54,-40 L-40,-82 L-22,-52 Z" fill="#8A6A4A"/>'
            '<path d="M54,-40 L40,-82 L22,-52 Z" fill="#8A6A4A"/>'
            '<circle cx="-24" cy="-22" r="24" fill="#FFF6DC"/><circle cx="24" cy="-22" r="24" fill="#FFF6DC"/>'
            '<circle cx="-24" cy="-20" r="13" fill="#E8A92E"/><circle cx="24" cy="-20" r="13" fill="#E8A92E"/>'
            '<circle cx="-24" cy="-20" r="6" fill="#2A1E16"/><circle cx="24" cy="-20" r="6" fill="#2A1E16"/>'
            '<circle cx="-20" cy="-24" r="2.5" fill="#FFFFFF"/><circle cx="28" cy="-24" r="2.5" fill="#FFFFFF"/>'
            '<path d="M-8,-2 L8,-2 L0,14 Z" fill="#E8A92E"/>'
            '<path d="M-30,40 Q-20,52 -10,40" stroke="#8A6A4A" stroke-width="5" fill="none" stroke-linecap="round"/>'
            '<path d="M30,40 Q20,52 10,40" stroke="#8A6A4A" stroke-width="5" fill="none" stroke-linecap="round"/>'
            "</g>")


def tree(x, y, s=1.0, crown="#8FBF9A", trunk="#8A6A4A"):
    return (f'<g transform="translate({x},{y}) scale({s})">'
            f'<rect x="-9" y="-60" width="18" height="70" rx="6" fill="{trunk}"/>'
            f'<circle cx="0" cy="-95" r="48" fill="{crown}"/>'
            f'<circle cx="-30" cy="-72" r="34" fill="{crown}"/>'
            f'<circle cx="30" cy="-72" r="34" fill="{crown}"/>'
            f'<circle cx="-12" cy="-118" r="0" fill="{crown}"/></g>')


def pine(x, y, s=1.0, c="#6E9B8A"):
    return (f'<g transform="translate({x},{y}) scale({s})">'
            f'<rect x="-6" y="-20" width="12" height="30" fill="#7A5C48"/>'
            f'<path d="M0,-150 L-44,-60 L44,-60 Z" fill="{c}"/>'
            f'<path d="M0,-115 L-52,-30 L52,-30 Z" fill="{c}"/></g>')


def fog(x, y, rx, ry, op=0.55):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="#FFFFFF" opacity="{op}" filter="url(#soft)"/>'


def sparkle(x, y, s=1.0, c="#FFF3B0"):
    return (f'<path transform="translate({x},{y}) scale({s})" d="M0,-14 Q2,-2 14,0 Q2,2 0,14 Q-2,2 -14,0 Q-2,-2 0,-14 Z" fill="{c}"/>')


def compass(x, y, s=1.0):
    return (f'<g transform="translate({x},{y}) scale({s})">'
            '<circle r="20" fill="#D7DEE6" stroke="#6B7480" stroke-width="3"/>'
            '<circle r="13" fill="#F4F7FA" stroke="#9AA3AE" stroke-width="1.5"/>'
            '<path d="M0,-9 L3,0 L0,9 L-3,0 Z" fill="#D9574A"/>'
            '<path d="M0,-9 L3,0 L0,0 Z" fill="#F4A08E"/>'
            '<path d="M0,-24 L3,-29 L-3,-29 Z" fill="#6B7480"/></g>')


def bubble(x, y, w, h, lines, size=18):
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="#FFFDF7" stroke="#B9A07A" stroke-width="2.5"/>',
           f'<path d="M{x+w*0.3},{y+h} L{x+w*0.22},{y+h+26} L{x+w*0.42},{y+h} Z" fill="#FFFDF7" stroke="#B9A07A" stroke-width="2.5"/>']
    for i, ln in enumerate(lines):
        out.append(f'<text x="{x+w/2}" y="{y+h/2 - (len(lines)-1)*13 + i*26 + 6}" text-anchor="middle" '
                   f'font-family="Georgia, serif" font-style="italic" font-size="{size}" fill="#4A3F35">{html.escape(ln)}</text>')
    return "".join(out)


def defs(extra=""):
    return ('<defs>'
            '<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>'
            '<filter id="blur2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.5"/></filter>'
            '<radialGradient id="glow"><stop offset="0" stop-color="#F4FFB8" stop-opacity=".9"/>'
            '<stop offset="1" stop-color="#F4FFB8" stop-opacity="0"/></radialGradient>'
            + extra + '</defs>')


def lin(id_, c1, c2, vertical=True):
    if vertical:
        return f'<linearGradient id="{id_}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>'
    return f'<linearGradient id="{id_}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>'


def wrap(body, grads=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
            + defs(grads) + body + "</svg>")


def ground(y, c1, c2="#D8E8C8"):
    return f'<rect x="0" y="{y}" width="{W}" height="{H-y}" fill="url(#gnd)"/>' + f'<path d="M0,{y} Q200,{y-14} 400,{y} T800,{y} L800,{y+6} L0,{y+6} Z" fill="{c1}" opacity=".5"/>'


# ---------- Szenen ----------
def szene_cover():
    g = lin("sky", "#CFE7F2", "#F9EBD0") + lin("gnd", "#B7D9A8", "#7FB586")
    b = [f'<rect width="{W}" height="{H}" fill="url(#sky)"/>',
         '<circle cx="640" cy="130" r="70" fill="#FFF4C8" opacity=".9"/>',
         pine(90, 420, 1.1), pine(170, 430, 0.9, "#86B49A"), pine(700, 420, 1.2), pine(620, 440, 0.9, "#86B49A"),
         ground(430, "#9CCB8E"),
         fog(400, 440, 420, 40, .35),
         '<path d="M0,500 Q400,470 800,500 L800,560 L0,560 Z" fill="#9CCB8E" opacity=".7"/>',
         glimmer(560, 330, 12),
         leo(360, 490, 1.9, "brave", "point", hair=HAIR_BLOND),
         ida(210, 500, 1.2, "happy"),
         sparkle(520, 160, 1.4), sparkle(250, 200, 1.0), sparkle(600, 280, 0.8),
         compass(620, 400, 0.9),
         '<rect x="60" y="34" width="680" height="110" rx="40" fill="#FFFFFF" opacity=".55"/>',
         '<text x="400" y="88" text-anchor="middle" font-family="Georgia, serif" font-size="58" fill="#3D4F66">Leonidas</text>',
         '<text x="400" y="128" text-anchor="middle" font-family="Georgia, serif" font-style="italic" font-size="26" fill="#3D4F66">und der Kompass im Nebelwald</text>']
    return wrap("".join(b), g)


def szene1():
    g = lin("wall", "#F3E6D8", "#E6D2BC")
    b = [f'<rect width="{W}" height="{H}" fill="url(#wall)"/>',
         '<rect x="0" y="470" width="800" height="90" fill="#D6BE9E"/>',
         '<rect x="410" y="60" width="330" height="330" rx="10" fill="#B6D2E2" stroke="#8A6E5A" stroke-width="12"/>',
         '<rect x="410" y="60" width="330" height="330" rx="10" fill="#E3EFF6" opacity=".4"/>',
         '<line x1="575" y1="60" x2="575" y2="390" stroke="#8A6E5A" stroke-width="10"/>',
         '<line x1="410" y1="225" x2="740" y2="225" stroke="#8A6E5A" stroke-width="10"/>',
         '<rect x="392" y="382" width="366" height="20" rx="8" fill="#B89A7C"/>']
    for i in range(26):
        x = 430 + (i * 37) % 300
        y = 80 + (i * 53) % 280
        b.append(f'<line x1="{x}" y1="{y}" x2="{x-6}" y2="{y+22}" stroke="#7FA3BF" stroke-width="2" opacity=".55" stroke-linecap="round"/>')
    b.append(fog(560, 200, 180, 90, .2))
    b.append('<ellipse cx="180" cy="520" rx="130" ry="18" fill="#B89A7C" opacity=".4"/>')
    b.append(leo(250, 468, 1.45, "sad", "stand", shirt="#E8705F"))
    b.append(leo(600, 468, 1.45, "happy", "point", shirt="#6FA37A", hair="#D9D6D0"))
    b.append(compass(480, 300, 1.2))
    b.append(sparkle(470, 268, 1.1)); b.append(sparkle(512, 330, .8))
    b.append('<rect x="100" y="250" width="90" height="16" rx="6" fill="#FFFDF7" stroke="#B9A07A" stroke-width="2" transform="rotate(-6 145 258)"/>')
    b.append('<rect x="80" y="300" width="60" height="16" rx="6" fill="#FFFDF7" stroke="#B9A07A" stroke-width="2" transform="rotate(-6 110 308)"/>')
    return wrap("".join(b), g)


def szene2():
    g = lin("sky", "#DDEBF5", "#F7F1E3") + lin("gnd", "#B5D6A4", "#8DBB8C")
    b = [f'<rect width="{W}" height="{H}" fill="url(#sky)"/>',
         '<circle cx="120" cy="110" r="50" fill="#FFF8DA"/>']
    for x, y, s in [(560, 360, 1.3), (640, 370, 1.5), (720, 360, 1.2), (480, 380, 1.0), (760, 300, 1.4)]:
        b.append(pine(x, y, s, "#4E7A6A"))
    b.append(fog(560, 380, 200, 60, .6))
    b.append(fog(330, 240, 180, 40, .3))
    b.append(ground(440, "#B5D6A4"))
    b.append(f'<path d="M0,500 Q300,470 600,520 L620,560 L0,560 Z" fill="#E6D6B4" opacity=".8"/>')
    b.append(leo(260, 486, 1.55, "worried", "hold", flip=False))
    b.append(compass(420, 360, 1.0))
    for i, (dx, dy) in enumerate([(-30, -10), (-40, 10), (-24, 26)]):
        b.append(f'<line x1="{400+dx}" y1="{360+dy-40}" x2="{400+dx-16}" y2="{360+dy-44}" stroke="#7B8C9C" stroke-width="3" stroke-linecap="round" opacity=".6"/>')
    b.append(bubble(470, 100, 260, 60, ["Der Kompass! ..."], 22) if False else "")
    b.append('<path d="M420,420 Q430,470 440,520" stroke="#E6D6B4" stroke-width="4" fill="none" stroke-dasharray="2 10" opacity="0"/>')
    b.append(sparkle(440, 340, 1.0))
    return wrap("".join(b), g)


def szene3():
    g = lin("sky", "#B9C9BE", "#E9EFE8") + lin("gnd", "#A9C4A4", "#C7DAC0")
    b = [f'<rect width="{W}" height="{H}" fill="url(#sky)"/>']
    for x, s in [(60, 1.2), (150, .9), (230, 1.3), (330, 1.0), (470, 1.2), (560, .9), (650, 1.3), (740, 1.0)]:
        b.append(pine(x, 460, s, "#7C9C8A"))
    b.append(ground(470, "#A9C4A4"))
    b.append(fog(200, 330, 260, 80, .55))
    b.append(fog(600, 260, 240, 70, .5))
    b.append(fog(400, 460, 380, 40, .4))
    b.append(leo(230, 480, 1.4, "worried", "stand"))
    b.append(ida(560, 500, 1.3, "sad"))
    b.append('<path d="M670,430 Q660,400 690,400 Q710,396 708,420" stroke="#FFFFFF" stroke-width="0" fill="none"/>')
    # Bänder (verschwunden) als blasse Reste
    b.append('<path d="M330,280 Q340,300 330,320" stroke="#E3A0A0" stroke-width="6" fill="none" opacity=".35" stroke-linecap="round"/>')
    b.append('<text x="650" y="200" font-family="Georgia, serif" font-size="30" font-style="italic" fill="#5E7460" opacity=".7">Hallo? ...</text>')
    b.append('<text x="300" y="130" font-family="Georgia, serif" font-size="22" font-style="italic" fill="#5E7460" opacity=".5">... hallo ...</text>')
    return wrap("".join(b), g)


def szene4():
    g = lin("sky", "#D8EEDC", "#F3F8EC") + lin("gnd", "#A8D39A", "#86B67A")
    b = [f'<rect width="{W}" height="{H}" fill="url(#sky)"/>',
         tree(90, 300, 1.2), tree(720, 300, 1.2, "#7FAE8A"), pine(240, 330, 1.0), pine(610, 330, 1.0),
         ground(360, "#A8D39A"),
         '<path d="M0,360 Q200,330 400,380 T800,370 L800,560 L0,560 Z" fill="#8CC16F"/>',
         '<path d="M0,410 Q260,380 420,420 Q580,460 800,420 L800,560 L0,560 Z" fill="#9BCB8C"/>']
    # Bach
    b.append('<path d="M0,430 Q200,400 400,450 T800,440 L800,505 Q600,480 400,510 T0,500 Z" fill="#A7DDEB"/>')
    b.append('<path d="M0,450 Q200,424 400,468 T800,460" stroke="#FFFFFF" stroke-width="3" fill="none" opacity=".55"/>')
    b.append('<ellipse cx="400" cy="480" rx="60" ry="22" fill="#B9B3A8"/>')
    b.append('<ellipse cx="400" cy="476" rx="52" ry="16" fill="#CFC9BE"/>')
    b.append(leo(390, 456, 1.35, "sad", "sit", wet=True))
    for dx, dy in [(-70, -40), (-50, -60), (60, -50), (80, -20), (-100, -20)]:
        b.append(f'<circle cx="{400+dx}" cy="{470+dy}" r="4" fill="#E8FAFF" opacity=".9"/>')
    b.append(ida(600, 482, 1.1, "happy"))
    b.append(sparkle(180, 160, .9))
    return wrap("".join(b), g)


def szene5():
    g = lin("sky", "#4C5E94", "#F3C9A0") + lin("gnd", "#3F4D6E", "#2F3A58")
    b = [f'<rect width="{W}" height="{H}" fill="url(#sky)"/>']
    import random
    rnd = random.Random(7)
    for _ in range(40):
        b.append(f'<circle cx="{rnd.randint(10,790)}" cy="{rnd.randint(10,250)}" r="{rnd.choice([1,1.5,2])}" fill="#FFFFFF" opacity=".8"/>')
    b.append('<circle cx="680" cy="110" r="46" fill="#FFF4D6" opacity=".95"/>')
    for x, s in [(60, 1.4), (170, 1.0), (700, 1.5), (600, 1.0)]:
        b.append(pine(x, 470, s, "#2F3A58"))
    b.append('<path d="M0,470 Q400,440 800,470 L800,560 L0,560 Z" fill="#3F4D6E"/>')
    b.append(fog(400, 460, 360, 36, .18))
    b.append(glimmer(430, 320, 16))
    b.append(leo(290, 486, 1.45, "hopeful", "stand"))
    b.append(ida(520, 500, 1.15, "happy"))
    b.append(sparkle(250, 230, 1.1, "#FFE9A8"))
    return wrap("".join(b), g)


def szene6():
    g = lin("sky", "#CFE3EE", "#F6EBDD") + lin("rock", "#B69A82", "#8E7560")
    b = [f'<rect width="{W}" height="{H}" fill="url(#sky)"/>',
         '<path d="M0,360 L0,560 L330,560 L300,420 Z" fill="url(#rock)"/>',
         '<path d="M800,360 L800,560 L470,560 L500,420 Z" fill="url(#rock)"/>',
         '<path d="M330,560 L300,420 L380,430 L400,560 Z" fill="#564B5A" opacity=".5"/>',
         '<path d="M470,560 L500,420 L420,430 L400,560 Z" fill="#564B5A" opacity=".5"/>',
         '<path d="M400,560 L380,430 L420,430 Z" fill="#3B3648"/>',
         tree(60, 330, 1.0, "#8FBF9A"), tree(750, 320, 1.0, "#7FAE8A")]
    # Brücke: Stämme, Lücke zwischen 360 und 440
    for x in range(40, 340, 40):
        b.append(f'<rect x="{x}" y="318" width="36" height="22" rx="5" fill="#B0834F"/>')
    for x in range(460, 780, 40):
        b.append(f'<rect x="{x}" y="318" width="36" height="22" rx="5" fill="#B0834F"/>')
    b.append('<path d="M40,318 Q400,300 760,318" stroke="#7A5A3A" stroke-width="5" fill="none"/>')
    b.append('<line x1="340" y1="300" x2="362" y2="318" stroke="#7A5A3A" stroke-width="5"/>')
    b.append('<line x1="438" y1="318" x2="460" y2="300" stroke="#7A5A3A" stroke-width="5"/>')
    b.append('<path d="M360,318 Q400,300 440,318" stroke="#7A5A3A" stroke-width="4" fill="none" opacity=".6"/>')
    b.append('<path d="M400,340 Q420,400 400,470" stroke="#8E7560" stroke-width="2" fill="none" opacity="0"/>')
    b.append(fog(400, 500, 380, 30, .3))
    b.append(leo(390, 300, 1.25, "scared", "up", hair=HAIR_BLOND))
    b.append(ida(250, 318, 1.0, "happy"))
    b.append(sparkle(560, 240, .8))
    return wrap("".join(b), g)


def szene7():
    g = lin("cave", "#2A2F45", "#1B1F30") + lin("gnd", "#4A4F66", "#343A50")
    b = [f'<rect width="{W}" height="{H}" fill="url(#cave)"/>',
         '<path d="M90,560 Q120,140 400,120 Q680,140 710,560 Z" fill="#3A4060"/>',
         '<path d="M170,560 Q200,210 400,190 Q600,210 630,560 Z" fill="#1E2236"/>',
         '<path d="M0,470 Q400,440 800,470 L800,560 L0,560 Z" fill="#343A50"/>',
         '<circle cx="180" cy="310" r="0" fill="#fff"/>']
    for x, y, r in [(260, 260, 10), (520, 240, 8), (420, 180, 6), (330, 380, 5)]:
        b.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#55608A" opacity=".5"/>')
    b.append(glimmer(230, 350, 14))
    b.append(leo(360, 480, 1.4, "scared", "stand"))
    b.append(ida(250, 486, 1.05, "sad"))
    for i, (x, y, o) in enumerate([(540, 140, .35), (560, 200, .25), (520, 260, .18)]):
        b.append(f'<text x="{x}" y="{y}" font-family="Georgia, serif" font-size="{34-i*4}" font-style="italic" fill="#CFD6F2" opacity="{o+0.3}">Feigling ...</text>')
    b.append('<path d="M520,240 Q580,260 600,300" stroke="#CFD6F2" stroke-width="2" fill="none" opacity=".4" stroke-dasharray="4 6"/>')
    return wrap("".join(b), g)


def szene8():
    g = lin("sky", "#D9EFD0", "#F4F7E4") + lin("gnd", "#B7DCA5", "#9AC88C")
    b = [f'<rect width="{W}" height="{H}" fill="url(#sky)"/>',
         '<path d="M0,420 Q400,380 800,420 L800,560 L0,560 Z" fill="#B7DCA5"/>',
         tree(120, 330, 1.2, "#7FB48A"), tree(700, 340, 1.3, "#7FB48A"), pine(640, 380, .9, "#5E8F7A"),
         '<rect x="0" y="510" width="800" height="50" fill="#A8D08E" opacity=".6"/>']
    b.append(owl(580, 330, 1.25))
    b.append(leo(250, 486, 1.4, "brave", "stand"))
    b.append(ida(150, 500, 1.0, "happy"))
    b.append(bubble(330, 40, 330, 150, ["Je mehr du von mir wegläufst,", "desto länger werde ich.", "Wer bin ich?"], 20))
    b.append(sparkle(440, 240, .9))
    return wrap("".join(b), g)


def szene9():
    g = lin("sky", "#FCEFC6", "#D9EEC4") + lin("gnd", "#A6D18E", "#86B67A")
    b = [f'<rect width="{W}" height="{H}" fill="url(#sky)"/>',
         '<path d="M0,430 Q400,400 800,430 L800,560 L0,560 Z" fill="#A6D18E"/>',
         '<polygon points="420,0 520,0 460,300 360,300" fill="#FFF6CF" opacity=".35"/>',
         '<polygon points="520,0 600,0 620,380 530,320" fill="#FFF6CF" opacity=".25"/>']
    # Eiche rechts
    b.append('<rect x="620" y="280" width="50" height="170" rx="18" fill="#8A6A4A"/>')
    b.append('<ellipse cx="650" cy="250" rx="130" ry="110" fill="#79AE7E"/>')
    b.append('<ellipse cx="580" cy="230" rx="90" ry="80" fill="#8DBF8B"/>')
    b.append('<ellipse cx="720" cy="230" rx="90" ry="80" fill="#8DBF8B"/>')
    b.append('<path d="M600,440 Q650,410 700,440" stroke="#7A5A3A" stroke-width="10" fill="none" opacity=".5"/>')
    # Dornenhecke links
    b.append('<ellipse cx="380" cy="420" rx="110" ry="60" fill="#5E8A66"/>')
    b.append('<ellipse cx="320" cy="430" rx="60" ry="45" fill="#4F7A5A"/>')
    for x, y in [(300, 400), (340, 380), (380, 372), (420, 390), (360, 445), (420, 440), (280, 430), (460, 420)]:
        b.append(f'<path d="M{x},{y} l-8,-12 l12,4 Z" fill="#3E6A4C"/>')
    b.append(sparkle(470, 440, 1.4, "#FFFFFF"))
    b.append(compass(480, 440, .8))
    b.append(leo(200, 488, 1.4, "brave", "point", flip=False))
    b.append(ida(690, 500, 1.0, "happy"))
    b.append('<ellipse cx="750" cy="500" rx="40" ry="28" fill="none" opacity="0"/>')
    b.append(ida(740, 470, 1.2, "happy", flip=True))
    b.append(sparkle(180, 200, 1.0, "#FFF0A8"))
    b.append(sparkle(280, 160, .8, "#FFF0A8"))
    return wrap("".join(b), g)


def szene10():
    g = lin("sky", "#FBD9A4", "#F7B68E") + lin("gnd", "#B9D6A0", "#9AC28A")
    b = [f'<rect width="{W}" height="{H}" fill="url(#sky)"/>',
         '<circle cx="560" cy="300" r="90" fill="#FFF0C4" opacity=".7"/>',
         '<circle cx="560" cy="300" r="55" fill="#FFF8DC"/>',
         '<path d="M0,450 Q400,420 800,450 L800,560 L0,560 Z" fill="#B9D6A0"/>']
    # Haus links
    b.append('<rect x="40" y="300" width="200" height="160" rx="6" fill="#F1E2CF"/>')
    b.append('<path d="M20,310 L140,220 L260,310 Z" fill="#C47E6A"/>')
    b.append('<rect x="110" y="360" width="60" height="100" rx="6" fill="#8A6A4A"/>')
    b.append('<rect x="60" y="340" width="36" height="36" rx="4" fill="#FFE9A8"/>')
    b.append('<rect x="190" y="340" width="36" height="36" rx="4" fill="#FFE9A8"/>')
    b.append(tree(740, 360, 1.1, "#8DBF9A"))
    b.append(leo(330, 486, 1.5, "happy", "up"))
    b.append(leo(450, 480, 1.45, "happy", "hold", shirt="#7FB38C", hair="#8B5A2B", pants="#5A6E8C"))
    b.append(leo(595, 486, 1.4, "happy", "hold", shirt="#6FA37A", hair="#D9D6D0", pants="#4E5E7C"))
    b.append(
        f'<g transform="translate(232,486) scale(1.0)">'
        '<ellipse cx="0" cy="-18" rx="34" ry="20" fill="#B88A62"/>'
        '<circle cx="28" cy="-30" r="16" fill="#C99A72"/>'
        '<ellipse cx="42" cy="-26" rx="7" ry="5" fill="#2A1E16"/>'
        '<circle cx="30" cy="-36" r="3" fill="#2A1E16"/>'
        '<path d="M22,-44 Q18,-60 28,-48 Z" fill="#8A5A3A"/>'
        '<path d="M-30,-16 Q-44,-8 -30,0" stroke="#8A5A3A" stroke-width="7" fill="none" stroke-linecap="round"/>'
        '<rect x="-22" y="-4" width="8" height="10" rx="3" fill="#8A5A3A"/><rect x="8" y="-4" width="8" height="10" rx="3" fill="#8A5A3A"/>'
        '</g>')
    for x, y in [(380, 240), (520, 210), (640, 250)]:
        b.append(f'<path d="M{x},{y} c-10,-14 -26,-2 -14,12 l14,14 l14,-14 c12,-14 -4,-26 -14,-12 Z" fill="#F48C8C" opacity=".8"/>')
    b.append(sparkle(170, 180, 1.0, "#FFF8D8"))
    return wrap("".join(b), g)


# ---------- Leonidas im Trikot (eigene Bilderserie) ----------
def vignette():
    return (f'<rect width="{W}" height="{H}" fill="url(#vig)"/>')


def pitch(y0=400):
    """Rasen mit Spielfeldlinien, unten im Bild."""
    return (f'<rect x="0" y="{y0}" width="{W}" height="{H-y0}" fill="url(#grass)"/>'
            f'<path d="M0,{y0+30} Q400,{y0+10} 800,{y0+30}" stroke="#FFFFFF" stroke-width="4" fill="none" opacity=".85"/>'
            f'<ellipse cx="400" cy="{y0+80}" rx="120" ry="30" fill="none" stroke="#FFFFFF" stroke-width="4" opacity=".7"/>'
            f'<line x1="0" y1="{y0+95}" x2="800" y2="{y0+95}" stroke="#FFFFFF" stroke-width="0" opacity="0"/>')


def ball(x, y, r=18):
    pent = ('<path d="M0,-6 L5.7,-1.9 L3.5,4.8 L-3.5,4.8 L-5.7,-1.9 Z" fill="#1C1C1C"/>')
    return (f'<g transform="translate({x},{y})">'
            f'<ellipse cx="2" cy="{r*0.9:.1f}" rx="{r*0.9:.1f}" ry="{r*0.28:.1f}" fill="#000000" opacity=".18" filter="url(#blur2)"/>'
            f'<circle r="{r}" fill="url(#ballg)" stroke="#9A9A9A" stroke-width="1"/>'
            f'<g transform="scale({r/18:.2f})">{pent}</g></g>')


def trikot_grads():
    return (lin("grass", "#A9D98C", "#6FAE5E")
            + '<radialGradient id="vig" cx="50%" cy="45%" r="75%"><stop offset=".6" stop-color="#000" stop-opacity="0"/>'
              '<stop offset="1" stop-color="#2A2030" stop-opacity=".35"/></radialGradient>'
            + '<radialGradient id="ballg" cx="35%" cy="35%" r="70%"><stop offset="0" stop-color="#FFFFFF"/>'
              '<stop offset="1" stop-color="#D9D9D9"/></radialGradient>'
            + '<radialGradient id="bokeh"><stop offset="0" stop-color="#FFF6C8" stop-opacity=".9"/>'
              '<stop offset="1" stop-color="#FFF6C8" stop-opacity="0"/></radialGradient>')


def bokeh_lights(seed=3):
    import random
    rnd = random.Random(seed)
    out = []
    for _ in range(14):
        x, y = rnd.randint(0, W), rnd.randint(0, 300)
        r = rnd.randint(18, 48)
        out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#bokeh)" opacity="{rnd.uniform(.3,.8):.2f}"/>')
    return "".join(out)


def trikot_portrait():
    b = [f'<rect width="{W}" height="{H}" fill="url(#tsky)"/>',
         bokeh_lights(5),
         pitch(420),
         '<circle cx="400" cy="250" r="190" fill="#FFFFFF" opacity=".12"/>',
         leo(400, 500, 2.0, "happy", "stand", kit=True),
         ball(230, 470, 22),
         sparkle(590, 170, 1.4, "#FFE27A"), sparkle(190, 150, 1.0, "#FFE27A"),
         vignette()]
    return wrap("".join(b), trikot_grads() + lin("tsky", "#2B2F4A", "#8C7AA6"))


def trikot_dribbeln():
    b = [f'<rect width="{W}" height="{H}" fill="url(#tsky)"/>',
         bokeh_lights(9),
         '<path d="M0,300 Q400,260 800,300 L800,420 L0,420 Z" fill="#3B3F61" opacity=".6"/>',
         pitch(400),
         '<path d="M90,470 L210,470" stroke="#FFFFFF" stroke-width="5" opacity=".55" stroke-linecap="round"/>',
         '<path d="M50,500 L170,500" stroke="#FFFFFF" stroke-width="4" opacity=".4" stroke-linecap="round"/>',
         '<path d="M120,540 L200,540" stroke="#FFFFFF" stroke-width="3" opacity=".3" stroke-linecap="round"/>',
         leo(420, 500, 2.0, "brave", "stand", flip=True, kit=True),
         ball(330, 520, 22),
         sparkle(640, 190, 1.2, "#FFE27A"),
         vignette()]
    return wrap("".join(b), trikot_grads() + lin("tsky", "#2B2F4A", "#8C7AA6"))


def trikot_jubel():
    b = [f'<rect width="{W}" height="{H}" fill="url(#tsky)"/>',
         bokeh_lights(12),
         pitch(430),
         leo(400, 510, 2.1, "happy", "up", kit=True),
         ball(560, 520, 20),
         sparkle(200, 150, 1.5, "#FFE27A"), sparkle(640, 120, 1.2, "#FFE27A"), sparkle(420, 60, 1.0, "#FFF0B0")]
    konfetti = ["#F5C518", "#FFFFFF", "#F5C518", "#7FB8E8"]
    import random
    rnd = random.Random(4)
    for _ in range(26):
        x, y = rnd.randint(40, 760), rnd.randint(40, 300)
        b.append(f'<rect x="{x}" y="{y}" width="8" height="14" rx="2" fill="{rnd.choice(konfetti)}" '
                 f'transform="rotate({rnd.randint(0,180)} {x} {y})" opacity=".9"/>')
    b.append(vignette())
    return wrap("".join(b), trikot_grads() + lin("tsky", "#2B2F4A", "#8C7AA6"))


def trikot_kompass():
    b = [f'<rect width="{W}" height="{H}" fill="url(#tsky)"/>',
         '<path d="M0,380 Q200,330 400,380 T800,370 L800,560 L0,560 Z" fill="#4E7A6A" opacity=".7"/>',
         pine(120, 420, 1.1, "#3E6A5A"), pine(690, 430, 1.3, "#3E6A5A"), pine(620, 440, .9, "#4E7A6A"),
         fog(400, 440, 400, 50, .25),
         pitch(470),
         leo(360, 520, 2.0, "brave", "hold", kit=True),
         compass(346, 440, 1.0),
         sparkle(372, 418, 1.1, "#FFFFFF"), sparkle(500, 360, .8, "#FFE27A"),
         vignette()]
    return wrap("".join(b), trikot_grads() + lin("tsky", "#2B2F4A", "#9FB5C8") + lin("gnd", "#A9D98C", "#6FAE5E"))


TRIKOT = [
    ("portrait", trikot_portrait),
    ("dribbeln", trikot_dribbeln),
    ("jubel", trikot_jubel),
    ("kompass", trikot_kompass),
]


SZENEN = [
    ("seite-01", szene1),
    ("seite-02", szene2),
    ("seite-03", szene3),
    ("seite-04", szene4),
    ("seite-05", szene5),
    ("seite-06", szene6),
    ("seite-07", szene7),
    ("seite-08", szene8),
    ("seite-09", szene9),
    ("seite-10", szene10),
]


def md_kapitel(pfad):
    text = open(pfad, encoding="utf-8").read()
    titel = re.search(r"^# (.+)$", text, re.M).group(1).strip()
    teile = re.split(r"^## ", text, flags=re.M)[1:]
    kapitel = []
    for t in teile:
        kopf, _, rest = t.partition("\n")
        kapitel.append((kopf.strip(), rest.strip()))
    return titel, kapitel


def absaetze(rest):
    out = []
    for block in re.split(r"\n\s*\n", rest):
        block = block.strip()
        if not block or block.startswith("**Ende"):
            if block.startswith("**Ende"):
                out.append('<p class="ende">Ende</p>')
            continue
        if "\n" in block and not block.startswith("„") and "," in block.split("\n")[0]:
            zeilen = [html.escape(z.strip()) for z in block.split("\n")]
            out.append('<p class="reim">' + "<br>".join(zeilen) + "</p>")
        else:
            out.append("<p>" + html.escape(block).replace("\n", " ") + "</p>")
    return "\n".join(out)


TITELBILD = "bilder/final/cover.jpg" if os.path.isdir(os.path.join(HERE, "final")) else "bilder/cover.svg"
BILD_SEITE = [
    f"bilder/final/seite-{i+1:02d}." + ("png" if i == 9 else "jpg")
    if os.path.isdir(os.path.join(HERE, "final")) else f"bilder/{SZENEN[i][0]}.svg"
    for i in range(10)]


def buch_html(titel, kapitel):
    seiten = []
    seiten.append(f'''
<section class="seite cover">
  <img src="{TITELBILD}" alt="Titelbild: Leonidas mit dem Kompass">
</section>''')
    for i, (kopf, rest) in enumerate(kapitel):
        bild = BILD_SEITE[i]
        seiten.append(f'''
<section class="seite">
  <div class="bild"><img src="{bild}" alt="Illustration zu {html.escape(kopf)}"></div>
  <div class="text"><h2>{html.escape(kopf)}</h2>
{absaetze(rest)}
  </div>
</section>''')
    return f'''<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titel)}</title>
<style>
  body {{ margin:0; background:#F4EEE6; font-family: Georgia, "Times New Roman", serif; color:#3D3128; }}
  .seite {{ max-width:880px; margin:32px auto; background:#FFFDF8; border-radius:18px;
           box-shadow:0 6px 24px rgba(90,70,50,.12); overflow:hidden; }}
  .seite img {{ width:100%; display:block; }}
  .text {{ padding:24px 48px 40px; font-size:21px; line-height:1.6; }}
  .text h2 {{ font-size:30px; color:#5B6E8A; margin:8px 0 14px; }}
  .text p {{ margin:0 0 14px; }}
  .reim {{ font-style:italic; background:#F6F0E4; border-radius:12px; padding:12px 18px; }}
  .ende {{ text-align:center; font-size:26px; color:#5B6E8A; margin-top:20px; }}
  .cover {{ margin-bottom:8px; }}
  @media print {{ body {{ background:#fff; }} .seite {{ box-shadow:none; margin:0; page-break-after:always; border-radius:0; }} }}
</style>
</head>
<body>
{"".join(seiten)}
</body>
</html>
'''


def buch_43_html(titel, kapitel):
    """Querformat 4:3 (1024 x 768 px) für PDF. Bilder aus bilder/final/."""
    seiten = [f'''
<section class="page cover">
  <img src="bilder/final/cover.jpg" alt="Titelbild">
  <div class="titel"><h1>Leonidas</h1><p>und der Kompass im Nebelwald</p></div>
</section>''']
    for i, (kopf, rest) in enumerate(kapitel):
        bild = BILD_SEITE[i]
        seiten.append(f'''
<section class="page">
  <div class="bild"><img src="{bild}" alt=""></div>
  <div class="text"><h2>{html.escape(kopf)}</h2>
{absaetze(rest)}
  </div>
</section>''')
    return f'''<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><title>{html.escape(titel)}</title>
<style>
  @page {{ size: 1024px 768px; margin: 0; }}
  body {{ margin:0; font-family: Georgia, "Times New Roman", serif; color:#3D3128; }}
  .page {{ width:1024px; height:768px; position:relative; overflow:hidden; page-break-after:always;
          display:flex; background:#FFFDF8; }}
  .cover img {{ position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }}
  .cover .titel {{ position:absolute; left:0; right:0; top:36px; text-align:center; }}
  .cover .titel h1 {{ display:block; width:fit-content; margin:0 auto; background:rgba(255,255,255,.72); padding:4px 40px 0; margin:0; font-size:72px; color:#3D4F66; border-radius:24px; }}
  .cover .titel p {{ display:block; width:fit-content; margin:6px auto 0; background:rgba(255,255,255,.72); padding:0 28px 6px; margin:6px 0 0; font-size:28px; font-style:italic; color:#3D4F66; border-radius:14px; }}
  .bild {{ width:540px; height:768px; flex:none; }}
  .bild img {{ width:100%; height:100%; object-fit:cover; display:block; }}
  .text {{ flex:1; padding:30px 38px; font-size:16px; line-height:1.5; overflow:hidden; }}
  .text h2 {{ font-size:28px; color:#5B6E8A; margin:0 0 12px; }}
  .text p {{ margin:0 0 11px; }}
  .reim {{ font-style:italic; background:#F6F0E4; border-radius:10px; padding:10px 14px; }}
  .ende {{ text-align:center; font-size:24px; color:#5B6E8A; margin-top:14px; }}
</style></head>
<body>
{"".join(seiten)}
</body></html>
'''


def main():
    if os.path.isdir(os.path.join(HERE, "final")):
        with open(os.path.join(HERE, "..", "04-buch-4-3.html"), "w", encoding="utf-8") as f:
            f.write(buch_43_html(*md_kapitel(os.path.join(BUCH, "01-geschichte.md"))))
    os.makedirs(os.path.join(HERE), exist_ok=True)
    with open(os.path.join(HERE, "cover.svg"), "w", encoding="utf-8") as f:
        f.write(szene_cover())
    for name, fn in SZENEN:
        with open(os.path.join(HERE, name + ".svg"), "w", encoding="utf-8") as f:
            f.write(fn())
    os.makedirs(os.path.join(HERE, "trikot"), exist_ok=True)
    for name, fn in TRIKOT:
        with open(os.path.join(HERE, "trikot", name + ".svg"), "w", encoding="utf-8") as f:
            f.write(fn())
    titel, kapitel = md_kapitel(os.path.join(BUCH, "01-geschichte.md"))
    with open(os.path.join(BUCH, "03-buch.html"), "w", encoding="utf-8") as f:
        f.write(buch_html(titel, kapitel))
    print("fertig:", len(SZENEN) + 1, "Bilder,", len(kapitel), "Kapitel")


if __name__ == "__main__":
    main()
