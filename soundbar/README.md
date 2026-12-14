# AURA – Soundbar mit Bluetooth, HDMI (ARC) und Atmos-Deckenlautsprechern

Eigener Ordner `soundbar/` (gehört nicht zum PC-Remote-Projekt).

## Daten auf einen Blick
| | |
|---|---|
| **Maße** | **1200 × 110 × 133 mm** (L × H × T), ca. 5–6 kg fertig |
| **Aufbau** | 6 Druckteile à 200 mm, verschraubt · abgerundete Kanten · matt Schwarz mit **Kupfer-Gittern** und **Licht-Streifen** an der Unterseite |
| **Lautsprecher** | **12 × Breitband 3" (alle gleich)**: 6 Front, 2 Bass (außen vorne), 2 seitlich, 2 nach oben **15° geneigt (Atmos)** · **2 × Hochtöner 1"** vorne · **4 × ovale Passivmembranen** hinten |
| **Anschlüsse** | HDMI (ARC zum TV), Bluetooth 5, AUX 3,5 mm, Netzteil 24 V |
| **Leistung** | 3 × (2 × 50 W) Verstärker, rechnerisch **ca. 150–190 W Spitze**, ca. 100–120 W Dauerton |
| **Preis** | ca. **310 €** komplett (`BOM.csv`) |
| **Drucker** | Bauraum ≥ **220 × 220 × 140 mm**; ca. 2,1 kg Filament, ca. 85 h (`DRUCKPLAN.md`) |

## Was liegt wo
| Datei / Ordner | Inhalt |
|---|---|
| `cad/stl/` | **Alle STL-Dateien, fertig zum Drucken** (15 Stück; auch als `soundbar_stl.zip`) |
| `DRUCKPLAN.md` | **Wie und was gedruckt wird**: Einstellungen, Mengen, Lage, Gewicht, Zeit |
| `BOM.csv` | Einkaufsliste mit Daten, worauf du beim Kauf achten musst |
| `electronics/SCHALTPLAN.md` | Platine W mit allen Werten, Anschlüsse, Lautsprecher-Verdrahtung |
| `sketches/01…12*.png` | Alle Zeichnungen **in Farbe** mit Maßen (siehe Liste unten) |
| `cad/soundbar.py` | Parametrisches Modell – Maße ändern, `python3 soundbar.py` erzeugt neue STL |

### Zeichnungen
01 Vorderansicht · 02 Draufsicht · 03 Rückansicht · 04 Seitenschnitt · 05 Atmos-Winkel · 06 Teile/Druckplan · **07 Teilzeichnung je Teil 1–6 mit allen Maßen** · 08 Blockschaltbild · 09 Schaltplan Platine W · 10 Lautsprecher-Verdrahtung · 11 Explosionszeichnung · 12 3D-Ansichten

## 1 · Einkaufen (wichtig!)
Die STL-Dateien passen auf **Standard-Maße**. Kaufe die Treiber **mit diesen Grenzen** (steht im Datenblatt/Angebot):
- **Breitband 3"**: Rahmen-Außen-Ø **max. 78 mm**, Einbautiefe **max. 38 mm**, 4 Ω, ≥ 30 W. Alle 12 gleich → nur ein Typ bestellen, am besten 13 Stück (1 Reserve).
- **Hochtöner 1"**: Rahmen-Ø max. 44 mm, Tiefe max. 25 mm, 8 Ω.
- **Passivmembran oval**: Ausschnitt ca. 44 × 90 mm. Das ist das am schwersten zu findende Teil. Findest du eine andere Größe: `PR_CUT` und `PR_FLANGE` oben in `soundbar.py` ändern (bei runder Membran Breite = Höhe).
- Weicht dein Treiber ab (Ausschnitt-Ø, Flansch-Ø), ändere `BB` / `TW` in `soundbar.py`.

## 2 · Drucken
Siehe **`DRUCKPLAN.md`** (alle Teile, Menge, Lage, Einstellungen). Kurz: PETG/PLA+ schwarz matt, 0,2 mm, **4 Wände**, 20 % Gyroid; Gehäuseteile liegen schon richtig (Front unten). **Zuerst nur Teil 1 drucken** und die Treiber probeweise einsetzen.

## 3 · Zusammenbau (Reihenfolge)
Werkzeug: Innensechskant-Winkelschlüssel 2,5 mm, kleiner Schraubendreher, Lötkolben, Heißklebepistole oder Silikon, Seitenschneider, Multimeter.

1. **Teile entgraten**, Löcher nachbohren (Ø3 mm), Schraub-Passprobe: je ein Teil an das nächste halten.
2. **Treiber einsetzen** (von innen): Silikon oder Heißkleber umlaufend auf den Flansch, in die Vertiefung drücken, **luftdicht** – 24 h trocknen. 3"-Treiber: Teile 1, 2, 5, 6 (vorne) · Seiten-Treiber in Stirnwand von Teil 1 und 6 · **Atmos-Treiber** von innen in den geneigten Ring von Teil 2 und 5 · Hochtöner in Teil 3 und 4. Anschlusskabel (+/−) vorher anlöten, Polung merken (rot = +).
3. **Passivmembranen** von innen in die Rückplatten 1 und 6 kleben (Ausschnitt oval). Tuning später (Schritt 9).
4. **Montageplatten** (2 ×) mit je 4 × M3×8 auf die Sockel in Teil 3 und 4 schrauben. Darauf nach Zeichnung 08/09 anordnen: Verstärker A, B, C, Platine W, Buck 5 V, Bluetooth, HDMI-ARC-Adapter. Mit Kabelbindern durch die Schlitze sichern.
5. **Elektronik verdrahten** (`electronics/SCHALTPLAN.md`, Zeichnung 10): zuerst 24 V → Sicherung → Schalter → Verteiler, **noch ohne Lautsprecher**. 5 V und 12 V messen. Dann Signalweg: ARC-Adapter/Bluetooth/AUX → Platine W → Verstärker.
6. **Lautsprecher anschließen**: A: je 3 Front in Reihe; B: je Seite+Oben in Reihe, Hochtöner mit 4,7 µF parallel; C: je 1 Bass.
7. **Teile verschrauben** (links → rechts): je Stoß **4 × M3×12** (Mutter liegt im Sechskantfach, Schrauben mit dem Winkelschlüssel von hinten). Kabel durch die Löcher (Ø20, Mitte Ø40) fädeln und **mit Heißkleber abdichten**.
8. **LED-Streifen** in die Unterseiten-Rille kleben (durchgehend über alle Teile), Anschluss durch das Loch in Teil 3 (5 V vom Buck).
9. **Rückplatten** mit 4 × M3×8 pro Platte anschrauben (zuerst Platte 3 + 4 mit den Anschlüssen). **Gitter**: Akustikstoff hinterlegen, Kupfer-Gitter in die Vertiefung klicken/kleben. Gummifüße 10 mm unter die Bar.
10. **Inbetriebnahme**: Lautstärke auf Minimum, Netzteil an, Musik per Bluetooth. Pegel der Module A/B ca. 70 %, C ca. 60 %. **Passivmembranen abstimmen**: klingt der Bass dünn/dröhnt es, Münzen oder Knete auf die Membran kleben (mehr Gewicht = tieferer, leiserer Bass).

## 4 · Bedienung
- **Eingänge** werden gemischt (eine Quelle gleichzeitig). **HDMI**: TV → ARC-Adapter; im TV „Audio-Ausgang: HDMI ARC“, Format **PCM/Stereo**. Dolby/DTS/eARC dekodiert diese günstige Lösung **nicht**, ebenso kein HDMI-Durchschleifen.
- **Atmos-Effekt** entsteht durch die 15° geneigten Deckenlautsprecher (Reflexion, kein echtes Dolby Atmos). Wirkt am besten bei glatter Decke 2,2–3 m und 2–3 m Hörabstand. Winkel in `soundbar.py` (`UP_TILT`).
- Lautstärke: Drehknopf vorne; LED zeigt Betrieb.

## 5 · Ehrlich: Was ist geprüft, was nicht
- ✅ Alle 15 Teile rechnen fehlerfrei durch (gültige Körper), passen in 200 × 120 × 130 mm; Zeichnungen stammen aus denselben Zahlen wie das Modell.
- ✅ Schutz-Hochpass (ca. 83 Hz) und die Schaltung sind rechnerisch bzw. per Netzliste geprüft, nicht aufgebaut.
- ⚠️ **Treiber-/Buchsen-Maße sind Standardwerte** – prüfe sie mit Teil 1 (siehe 1 und 2).
- ⚠️ **Nicht gedruckt, nicht gehört:** Klang, Passivmembran-Abstimmung, Atmos-Wirkung und die Druckbarkeit des geneigten Rings (Stützen!) sind nicht am echten Teil getestet.
- ⚠️ **Platine:** Schaltplan + Werte + Verdrahtung sind komplett (Lochraster). **Bestellbare Leiterplatten-Dateien (Gerber) liefere ich bewusst nicht**, weil ich sie hier nicht prüfen kann. Auf Wunsch bereite ich eine KiCad-Datei vor, die du dann kontrollierst.
- ⚠️ Das 24-V-Netzteil bleibt **extern** (keine Netzspannung im Gehäuse). Verstärker werden warm: Lüftungsschlitze in den Rückplatten 3 und 4 nicht zustellen.
- ⚠️ Die Elektronikplätze (Teil 3/4) sind nach Standard-Modulgrößen geplant; passt ein Modul nicht, anders anordnen oder mir die Maße nennen – ich passe die Montageplatte an.
