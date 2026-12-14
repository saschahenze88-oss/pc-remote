# Druckplan – wie, was und wie lange

**Drucker:** Druckbett mind. **250 × 210 × 160 mm** (z. B. Bambu A1/P1S/X1, Prusa MK4, Creality K1). Ender 3 (220 × 220) ist für die 240-mm-Teile zu klein. **Jedes Teil wird einzeln gedruckt.** Größte Teile: 240 × 150 × 156 mm (Paar-Teile), Teil 1 und 7 mit Atmos-Ring: 190 × 176 × 156 mm.
**Material:** Gehäuse + Rückplatten **PETG oder PLA+ (schwarz/anthrazit, matt)**, Gitter **Silk-Kupfer (PLA)**.

## Einstellungen (alle Teile)
- Düse 0,4 mm · Schichthöhe 0,2 mm (Gitter 0,12 mm)
- **Wände: 4–5** · Deckel/Boden: 5 Schichten · Füllung Gehäuse **25 % Gyroid**, Rückplatten/Gitter/Regal 100 %
- Geschwindigkeit 50–60 mm/s (Außenwand 40), Bett PETG 70–80 °C / PLA 60 °C, **Rand (Brim) 5 mm**
- **Extrusion +2–3 %** für dichte Schichten (wichtig für die Kammern), **kein Vase-Mode**
- **Atmos-Ring (Teil 1 + 7):** Stützen nur dort („Stützen überall", 45°); Bauteil liegt mit der Front unten.
- **Gitter:** flach, Spitze zeigt nach oben – am besten 8–12 Stück gleichzeitig auf einer Platte.

## Liste (Mengen pro Soundbar)
| Datei | Menge | Teil | Maße X × Z × Y (mm) | Stützen | Gewicht je Stk (ca.) | Zeit je Stk (ca.) |
|---|---|---|---|---|---|---|
| `teil1_gehaeuse.stl` | 1× | Teil 1: Ambiente links (Seite + Atmos) | 190 × 176 × 156 | Stützen am Atmos-Ring | 436 g | 17.5 h |
| `teil2_gehaeuse.stl` | 1× | Teil 2: Paar links 1 | 240 × 150 × 156 | keine | 328 g | 13.1 h |
| `teil3_gehaeuse.stl` | 1× | Teil 3: Paar links 2 | 240 × 150 × 156 | keine | 328 g | 13.1 h |
| `teil4_gehaeuse.stl` | 1× | Teil 4: Elektronik + Hochtöner | 200 × 150 × 156 | keine | 364 g | 14.6 h |
| `teil5_gehaeuse.stl` | 1× | Teil 5: Paar rechts 1 | 240 × 150 × 156 | keine | 328 g | 13.1 h |
| `teil6_gehaeuse.stl` | 1× | Teil 6: Paar rechts 2 | 240 × 150 × 156 | keine | 328 g | 13.1 h |
| `teil7_gehaeuse.stl` | 1× | Teil 7: Ambiente rechts (Seite + Atmos) | 190 × 176 × 156 | Stützen am Atmos-Ring | 436 g | 17.4 h |
| `teil1_rueckplatte.stl` | 1× | Rückplatte Teil 1 | 190 × 150 × 4 | keine | 130 g | 5.2 h |
| `teil2_rueckplatte.stl` | 1× | Rückplatte Teil 2 | 240 × 150 × 4 | keine | 164 g | 6.6 h |
| `teil3_rueckplatte.stl` | 1× | Rückplatte Teil 3 | 240 × 150 × 4 | keine | 164 g | 6.6 h |
| `teil4_rueckplatte.stl` | 1× | Rückplatte Teil 4 | 200 × 150 × 4 | keine | 133 g | 5.3 h |
| `teil5_rueckplatte.stl` | 1× | Rückplatte Teil 5 | 240 × 150 × 4 | keine | 164 g | 6.6 h |
| `teil6_rueckplatte.stl` | 1× | Rückplatte Teil 6 | 240 × 150 × 4 | keine | 164 g | 6.6 h |
| `teil7_rueckplatte.stl` | 1× | Rückplatte Teil 7 | 190 × 150 × 4 | keine | 130 g | 5.2 h |
| `montageplatte_boden.stl` | 1× | Montageplatte Verstärker | 188 × 100 × 2,5 | keine | 56 g | 2.2 h |
| `regal_arc_modul.stl` | 1× | Regal ARC-Modul | 180 × 100 × 2,5 | keine | 55 g | 2.2 h |
| `gitter_breitband_12x.stl` | 12× | Kupfer-Gitter Ø110 mit Spitze | 110 × 110 × 14 | keine (Spitze nach oben) | 17 g | 0.7 h |
| `gitter_hochtoener_2x.stl` | 2× | Kupfer-Gitter Ø72 mit Spitze | 72 × 72 × 7 | keine | 7 g | 0.3 h |

**Gesamt ca. 3.9 kg Filament, ca. 157 Stunden** (grobe Schätzung; dein Slicer ist genauer).

## Reihenfolge
1. **Zuerst Teil 2 (Paar) + Rückplatte 2** drucken und die gekauften Treiber probeweise einsetzen. Stimmt etwas nicht, in `cad/soundbar.py` oben die Parameter (`BB`, `TW`, `PR_CUT`, `BOARD`) ändern und `python3 soundbar.py` ausführen.
2. Dann alle Gehäuseteile, danach Rückplatten, zuletzt Gitter, Regal, Montageplatte.
3. Entgraten (Schleifpapier 240), Löcher mit 3-mm-Bohrer nachziehen.
4. **Wandmontage:** Die Passivmembranen sitzen im **Boden** und strahlen nach unten, deshalb schlagen sie an der Wand nicht an. Bar mit Wandhalter an der Rückplatte befestigen (Bohrungen für Halter selbst anbringen), Gummifüße 12 mm unten.

## Oberfläche („edel")
- Gehäuse matt schwarz; optional Füllgrund, Schleifen (400), Mattlack seidenmatt schwarz (außen).
- Kupfer-Gitter in Silk-Kupfer oder mit Kupfer-Metallic-Spray lackieren; Rückseite mit schwarzem Akustikstoff hinterlegen.
- LED-Streifen 5 V (8 mm) in die Rille an der Unterseite (nicht bei den Membran-Öffnungen unterbrechen, sie liegt davor).
