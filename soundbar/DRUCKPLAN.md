# Druckplan – wie, was und wie lange

**Drucker:** Bauraum mind. **220 × 220 × 140 mm** (z. B. Ender 3, Prusa MK3/MK4, Bambu A1 mini ist zu klein; A1, P1S, X1C passen). Jedes Teil wird **einzeln** gedruckt, nichts muss auf einmal in den Drucker.
**Material:** Gehäuse + Rückplatten **PETG oder PLA+ (schwarz/anthrazit, matt)**. Gitter **Seide-Kupfer (Silk-PLA)** für den edlen Look. Gehäuse bitte nicht aus normalem PLA, wenn die Bar auf einem warmen Gerät (TV-Board/Fernseher) steht.

## Einstellungen (alle Teile)
- Düse 0,4 mm · Schichthöhe 0,2 mm
- **Wände (Perimeter): 4** · Deckel/Boden: 5 Schichten · Füllung: **Gehäuse 20–25 % Gyroid**, Rückplatten/Gitter 100 %
- Geschwindigkeit 50–60 mm/s (Außenwand 40), Bett 70 °C (PETG) / 60 °C (PLA)
- Gehäuse: **Rand/„Brim“ 5 mm** gegen Abheben
- **Teil 2 und Teil 5 (Atmos):** der geneigte Ring braucht **Stützen** (im Slicer „Stützen überall“, Winkel 45°, Abstand 0,2 mm). Alternativ das Teil auf den Rücken legen (Öffnung nach oben), dann braucht nur die Frontkante wenig Stütze. Alle anderen Teile ohne Stützen.
- Gitter (kupfer): Außenseite nach oben drucken, 100 %, 0,12 mm Schichthöhe für sauberes Lochbild

## Liste (Mengen sind Stückzahl pro Soundbar)

| Datei | Menge | Lage im Drucker | Stützen | Farbe | Gewicht je Stk (ca.) | Zeit je Stk (ca.) |
|---|---|---|---|---|---|---|
| `teil1_gehaeuse.stl` | 1× | Front nach unten (liegt schon so) | keine | Schwarz/Anthrazit | 235 g | 9.4 h |
| `teil2_gehaeuse.stl` | 1× | Front nach unten (liegt schon so) | Stützen nur am Atmos-Ring | Schwarz/Anthrazit | 270 g | 10.8 h |
| `teil3_gehaeuse.stl` | 1× | Front nach unten (liegt schon so) | keine | Schwarz/Anthrazit | 283 g | 11.3 h |
| `teil4_gehaeuse.stl` | 1× | Front nach unten (liegt schon so) | keine | Schwarz/Anthrazit | 284 g | 11.4 h |
| `teil5_gehaeuse.stl` | 1× | Front nach unten (liegt schon so) | Stützen nur am Atmos-Ring | Schwarz/Anthrazit | 270 g | 10.8 h |
| `teil6_gehaeuse.stl` | 1× | Front nach unten (liegt schon so) | keine | Schwarz/Anthrazit | 235 g | 9.4 h |
| `teil1_rueckplatte.stl` | 1× | flach | keine | Schwarz/Anthrazit | 47 g | 1.9 h |
| `teil2_rueckplatte.stl` | 1× | flach | keine | Schwarz/Anthrazit | 75 g | 3.0 h |
| `teil3_rueckplatte.stl` | 1× | flach | keine | Schwarz/Anthrazit | 71 g | 2.8 h |
| `teil4_rueckplatte.stl` | 1× | flach | keine | Schwarz/Anthrazit | 70 g | 2.8 h |
| `teil5_rueckplatte.stl` | 1× | flach | keine | Schwarz/Anthrazit | 75 g | 3.0 h |
| `teil6_rueckplatte.stl` | 1× | flach | keine | Schwarz/Anthrazit | 47 g | 1.9 h |
| `montageplatte_2x.stl` | 2× | flach | keine | egal | 42 g | 1.7 h |
| `gitter_3zoll_12x.stl` | 12× | flach, Außenseite oben | keine | Kupfer (Silk-PLA) | 7 g | 0.3 h |
| `gitter_hochtoener_2x.stl` | 2× | flach | keine | Kupfer (Silk-PLA) | 2 g | 0.1 h |

**Gesamt ca. 2.1 kg Filament und ca. 86 Stunden Druckzeit** (grobe Schätzung bei 0,2 mm / 4 Wände / 20 % Füllung – dein Slicer gibt genauere Werte). Reihenfolge-Tipp: zuerst **Teil 1 + Montageplatte** drucken und die gekauften Treiber probeweise einsetzen, dann den Rest.

## Reihenfolge / Kontrolle
1. **Treiber-Passprobe:** Teil 1 drucken, Bass-Treiber (3") und Passivmembran hineinhalten. Passt der Ausschnitt nicht, Maße in `cad/soundbar.py` oben ändern (`BB`, `TW`, `PR_CUT`, `PR_FLANGE`) und `python3 soundbar.py` ausführen.
2. Danach alle Gehäuseteile, dann Rückplatten, zuletzt die kupferfarbenen Gitter.
3. Entgraten: Kanten mit Schleifpapier 240, Schraublöcher mit 3-mm-Bohrer von Hand nachziehen.
4. **Teile 1 und 6 sind Spiegelbilder, Teile 2 und 5 sind baugleich**; alle 6 Teile trotzdem einzeln drucken (Dateinamen beachten).

## Oberfläche („edel“)
- Gehäuse mattschwarz drucken, optional 2 × Spachtel-/Füllgrundierung, Schleifen 400 und Mattlack (Sprühdose „Schwarz seidenmatt“).
- Gitter kupferfarben (Silk-PLA) oder mit Kupfer-Metallic-Spray lackieren; Rückseite der Gitter mit schwarzem Akustikstoff (Lautsprechervlies) hinterlegen – verhindert Staub und sieht hochwertiger aus.
- Licht-Streifen: 5-V-LED-Streifen (warmweiß oder Cyan) in die Rille an der Unterseite kleben; wirkt wie „schwebende“ Bar (4 Gummifüße 10 mm).
