# Druckplan – wie, was und wie lange

**Drucker:** Bauraum mind. **220 × 220 × 160 mm** (Ender 3 V2/Neo ist zu klein in Z; Prusa MK3/MK4, Bambu A1/P1S/X1C, Creality K1 passen). **Jedes Teil wird einzeln gedruckt**, nichts muss gleichzeitig in den Drucker. Größtes Teil: 200 × 129 × 156 mm (Teil 1 und 7 mit Atmos-Ring).
**Material:** Gehäuse + Rückplatten **PETG oder PLA+ (schwarz/anthrazit, matt)**, steif und dicht. Gitter **Silk-Kupfer (PLA)**.

## Einstellungen (alle Teile)
- Düse 0,4 mm · Schichthöhe 0,2 mm (Gitter 0,12 mm)
- **Wände (Perimeter): 4–5** · Deckel/Boden: 5 Schichten · Füllung: **Gehäuse 25 % Gyroid**, Rückplatten/Gitter/Regal 100 %
- Geschwindigkeit 50–60 mm/s (Außenwand 40), Bett PETG 70–80 °C / PLA 60 °C, **Rand (Brim) 5 mm** bei Gehäusen
- **Extrusion +2–3 %** und eher warm drucken für dichte Schichten (wichtig für die Kammern); **kein Vase-Mode**
- **Atmos-Ring 30° (Teil 1 + 7):** „Stützen überall“, 45°, Abstand 0,2 mm. Alternativ das Teil auf den Rücken legen (Öffnung nach oben): dann braucht nur die Frontkante wenig Stütze.

## Liste (Mengen pro Soundbar)
| Datei | Menge | Teil | Lage im Drucker | Stützen | Gewicht je Stk (ca.) | Zeit je Stk (ca.) |
|---|---|---|---|---|---|---|
| `teil1_gehaeuse.stl` | 1× | Teil 1: Ambiente links (Seite + Atmos) | Front nach unten (liegt schon so) | Stützen am Atmos-Ring | 371 g | 14.9 h |
| `teil2_gehaeuse.stl` | 1× | Teil 2: Paar links 1 | Front nach unten (liegt schon so) | keine | 272 g | 10.9 h |
| `teil3_gehaeuse.stl` | 1× | Teil 3: Paar links 2 | Front nach unten (liegt schon so) | keine | 272 g | 10.9 h |
| `teil4_gehaeuse.stl` | 1× | Teil 4: Elektronik + Hochtöner | Front nach unten (liegt schon so) | keine | 310 g | 12.4 h |
| `teil5_gehaeuse.stl` | 1× | Teil 5: Paar rechts 1 | Front nach unten (liegt schon so) | keine | 272 g | 10.9 h |
| `teil6_gehaeuse.stl` | 1× | Teil 6: Paar rechts 2 | Front nach unten (liegt schon so) | keine | 272 g | 10.9 h |
| `teil7_gehaeuse.stl` | 1× | Teil 7: Ambiente rechts (Seite + Atmos) | Front nach unten (liegt schon so) | Stützen am Atmos-Ring | 371 g | 14.9 h |
| `teil1_rueckplatte.stl` | 1× | Rückplatte Teil 1 | flach | keine | 109 g | 4.4 h |
| `teil2_rueckplatte.stl` | 1× | Rückplatte Teil 2 | flach | keine | 44 g | 1.8 h |
| `teil3_rueckplatte.stl` | 1× | Rückplatte Teil 3 | flach | keine | 44 g | 1.8 h |
| `teil4_rueckplatte.stl` | 1× | Rückplatte Teil 4 | flach | keine | 106 g | 4.2 h |
| `teil5_rueckplatte.stl` | 1× | Rückplatte Teil 5 | flach | keine | 44 g | 1.8 h |
| `teil6_rueckplatte.stl` | 1× | Rückplatte Teil 6 | flach | keine | 44 g | 1.8 h |
| `teil7_rueckplatte.stl` | 1× | Rückplatte Teil 7 | flach | keine | 109 g | 4.4 h |
| `montageplatte_boden.stl` | 1× | Montageplatte Verstärker | flach | keine | 56 g | 2.2 h |
| `regal_arc_modul.stl` | 1× | Regal ARC-Modul | flach | keine | 55 g | 2.2 h |
| `gitter_breitband_12x.stl` | 12× | Kupfer-Gitter Ø98 | flach, Außenseite oben | keine | 12 g | 0.5 h |
| `gitter_hochtoener_2x.stl` | 2× | Kupfer-Gitter Ø72 | flach | keine | 6 g | 0.3 h |

**Gesamt ca. 2.9 kg Filament, ca. 116 Stunden** (grobe Schätzung; dein Slicer ist genauer; wird mit 4–5 Wänden eher schwerer).

## Reihenfolge / Kontrolle
1. **Zuerst Teil 2 (Paar) + Rückplatte 2 drucken** und die gekauften Breitband-Treiber, die Passivmembran und die Stoßflächen probeweise anpassen. Stimmt etwas nicht: Parameter oben in `cad/soundbar.py` ändern (`BB`, `TW`, `PR_CUT`, `PR_FLANGE`, `BOARD`) und `python3 soundbar.py` ausführen.
2. Dann alle Gehäuseteile, dann Rückplatten, zuletzt Gitter, Regal, Montageplatte.
3. Entgraten (Schleifpapier 240), Löcher mit 3-mm-Bohrer nachziehen; Nutpassung zwischen zwei Teilen prüfen.
4. **Teile 2/3 und 5/6 sind baugleich** (Treiber an denselben Stellen); trotzdem alle 7 Gehäuseteile + 7 Rückplatten einzeln drucken (Dateinamen), weil Teil 1/7 und Teil 4 verschieden sind.

## Oberfläche („edel“)
- Gehäuse matt schwarz drucken; optional Füllgrund + Schleifen (400) + Mattlack seidenmatt schwarz (Sprühdose) – vor dem Innenausbau, Lack nur außen.
- Kupfer-Gitter in Silk-Kupfer oder mit Kupfer-Metallic-Spray lackieren; Rückseite mit schwarzem Akustikstoff hinterlegen.
- **Licht-Streifen:** 5-V-LED-Streifen (8 mm) in die Rille an der Unterseite kleben, dazu 4 Gummifüße 10 mm → „schwebende“ Bar.
