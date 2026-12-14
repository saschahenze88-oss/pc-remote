# Soundbar „Bar-14“ – Bluetooth + HDMI, 14 aktive Treiber, 4 ovale Passivmembranen

**Kein Teil des PC-Remote-Projekts** – eigener Ordner `soundbar/`.

## Was es ist
- **Maße:** 960 × 100 × 120 mm (L × H × T), in **4 Teilen à 240 mm** gedruckt (Druckbett mindestens 250 × 250 mm), danach verschraubt.
- **Treiber:** **alle aktiven Lautsprecher sind Breitband** (keine Weiche zwischen Bass und Höhen): 6 × Breitband 2" vorne, 2 × Breitband 2" seitlich (Stirnseiten), 2 × Breitband 2" **nach oben, 15° zum Hörer geneigt** (Atmos-Effekt über die Decke), 2 × Breitband 3" als Bass-Treiber, dazu **2 Hochtöner 1" vorne** und **4 ovale Passivmembranen hinten** (je 2 pro Bass-Treiber, strahlen nach hinten).
- **Anschlüsse:** HDMI (ARC zum TV), Bluetooth 5, AUX 3,5 mm, 24-V-Netzteil.
- **Form:** abgerundete Vorderkanten (6 mm), flache Front mit Gitter, nur die Atmos-Ringe ragen ca. 14 mm über die Oberseite.
- **Leistung:** 3 Verstärkermodule × 2 × 50 W. Rechnerisch ca. **150–190 W Spitze** (Front 2×18 W, Seite/Oben/Hochtöner 2×28 W, Bass 2×30 W) und ca. 100–120 W Dauerton. Die ≥150 W sind **Musik-/Spitzenleistung**, kein Dauerwert; bei Billigtreibern sind Watt-Angaben oft geschönt.
- **Preis:** ca. **240 €** komplett inkl. Filament (siehe `BOM.csv`; Preise geschätzt, schwanken).

## Ordner
| Pfad | Inhalt |
|---|---|
| `cad/stl/` | **Fertig zum Drucken** (13 STL-Dateien) |
| `cad/soundbar.py` | Parametrisches Modell (Python/build123d) – Maße ändern, `python3 soundbar.py` erzeugt die STL neu |
| `sketches/` | Skizzen 01–07 (Vorder-, Draufsicht, Rück, Schnitt, **4b Atmos-Winkel**, Blockschaltbild, 3D, Schutzfilter) |
| `electronics/SCHALTPLAN.md` | Platine W (Mischer/Lautstärke/Schutzfilter) komplett mit Werten + Verdrahtung |
| `electronics/filter_calc.py` | Rechenprüfung des Schutzfilters |
| `BOM.csv` | Einkaufsliste |

## Drucken
Teile (je 1×, außer wo angegeben): `seg1…seg4` (4 Gehäuseteile), `rueckplatte_1…4`, `frontgitter_1…4`, `montageplatte_2x_drucken` (**2×**).
- Gehäuseteile liegen schon **Front nach unten** (kein Stützmaterial nötig). Rückplatten/Gitter/Montageplatte liegen flach.
- PETG oder PLA+, Düse 0,4, Schichthöhe 0,2, **Wände 4 Linien**, Füllung 25 % Gyroid (Gehäuse soll dicht sein, damit der Bass sauber klingt).
- Teil 1 und Teil 4 sind Spiegelbilder – bitte nicht verwechseln.
- **Atmos-Ringe (Teil 1 und 4):** Die geneigte Öffnung braucht **Stützmaterial nur an diesen Ringen** (im Slicer „Stützen“ auf *nur Auflageplatte/Support Enforcers* oder automatisch). Alternativ Teil auf den Rücken (offene Seite nach oben) legen.

## Zusammenbau
1. Treiber von **innen** an die Front setzen (Flansch sitzt in der Vertiefung), mit Silikon oder Heißkleber **luftdicht** festkleben. Seitliche Treiber in die Stirnwand (Teile 1 und 4), die **oberen Treiber von innen in die geneigten Ringe** (Gitter bei Bedarf mit Gaze/Lautsprecherstoff abdecken). Hochtöner (Teil 2/3) mit 4,7 µF in Reihe nach Schaltplan.
2. Ovale Passivmembranen von innen in die Rückplatten 1 und 4 kleben. **Wichtig:** Tuning – wenn der Bass wummert/zu dünn ist, Münzen oder Knetmasse auf die Passivmembran kleben (mehr Gewicht = tiefer, aber leiser).
3. Stoßstellen: Teile 1+2, 2+3, 3+4 mit je **4 × M3×12** verschrauben (Mutter liegt im Sechskantfach, Schraubenkopf zeigt in das linke Teil – mit **Winkel-Sechskantschlüssel** von hinten). Kabeldurchgänge (Ø16 bzw. Ø30 mm) nach dem Verlegen mit Heißkleber abdichten (bei Teil 1/4 wichtig).
4. Montageplatten auf die 4 Sockel in Teil 2 und 3 schrauben. Darauf: Verstärker A, B, C, Platine W, Buck 5 V, Bluetooth, HDMI-ARC-Adapter (mit Kabelbindern durch die Schlitze befestigen).
5. Rückplatte 2: DC-Buchse, Schalter, HDMI-Buchse des Adapters (Ausschnitt 16 × 7 mm); Rückplatte 3: AUX-Buchse. Vorne: Poti (Ø7,2) und LED in Teil 2.
6. Rückplatten mit je 4 × M3×8 selbstschneidend. Frontgitter in die Vertiefung kleben (Klebeband oder Heißklebepunkte).

## Bedienung / Hinweise
- Quelle wird **nicht umgeschaltet**, alle drei werden gemischt (nur eine spielt gleichzeitig). Zur Not Lötbrücken JP1–JP3 trennen.
- **HDMI:** TV → ARC-Adapter. Im TV-Menü „Audio-Ausgang: HDMI-ARC“ und Format **PCM/Stereo** wählen. Dolby/DTS/eARC und Atmos-Dekodierung **kann diese günstige Lösung nicht** – das „Atmos-Gefühl“ entsteht nur über die geneigten Deckenlautsprecher (Reflexion, Raumeffekt). Das wirkt am besten bei einer glatten, nicht zu hohen Decke (ca. 2,2–3 m) und 2–3 m Hörabstand; der Neigungswinkel (15°) lässt sich oben in `soundbar.py` (`UP_TILT`) ändern. Echtes Dolby-Atmos-Decoding gibt es nicht. HDMI-Durchschleifen ist nicht eingebaut.
- Bass-Treiber nicht übersteuern: Pegel an Modul C zurückdrehen, wenn es klirrt.

## Ehrlich: Was ist geprüft, was nicht
- ✅ Gehäuse-Modell rechnet fehlerfrei durch, alle Teile gültig und ≤ 240 × 117 mm; Skizzen sind aus denselben Zahlen erzeugt.
- ✅ Schutz-Hochpass (ca. 83 Hz) rechnerisch geprüft.
- ⚠️ **Treiber-Maße sind Standardwerte** (2": Ausschnitt Ø45, Flansch Ø55,5; 3": Ausschnitt Ø66, Flansch Ø78; Hochtöner Ø34/Ø44; Passivmembran oval 40×84/50×94). Vor dem Druck **mit dem Datenblatt der gekauften Treiber vergleichen** und oben in `soundbar.py` anpassen. Ebenso Buchsen und Moduleinbauten.
- ⚠️ **Platine:** Ich habe Schaltplan, Werte und Berechnung geliefert, aber **keine bestellbaren Leiterplatten-Dateien (Gerber)** – die kann ich hier nicht prüfen, und ungeprüfte Fertigungsdaten zu bestellen wäre Geldverschwendung. Die Schaltung ist einfach genug für Lochraster. Wenn du eine echte Leiterplatte willst: ich kann als nächsten Schritt eine KiCad-Datei vorbereiten (du müsstest sie dann in KiCad prüfen).
- ⚠️ **Klang, Atmos-Wirkung und Passivmembran-Abstimmung nicht gemessen** – das geht nur am echten Aufbau (siehe Tuning oben).
- ⚠️ 24-V-Netzteil und Verstärker werden warm; der Lüftungsschlitz-Bereich in den Rückplatten 2/3 nicht zustellen. Netzteil extern (CE-geprüft) – **keine Netzspannung im Gehäuse**.
