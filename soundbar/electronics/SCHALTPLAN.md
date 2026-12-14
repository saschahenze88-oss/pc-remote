# Schaltplan der Platine W  (Zeichnung: `sketches/09_schaltplan_platine_w.png`, Verdrahtung: `sketches/10_verdrahtung.png`) (Mischer, Lautstärke, Puffer, Schutzfilter)

Da jetzt **alle** aktiven Lautsprecher Breitband sind, gibt es **keine Weiche mehr** – nur Eingangs-Mischer, Lautstärke und einen Schutz-Hochpass.
Platine ca. 100 × 60 mm, Lochraster. Alle Opamps **NE5532** (Fassung DIP-8). Alles für **links und rechts gleich** (zweimal aufbauen).
Versorgung: 24 V → **LM7812** (je 100 nF + 10 µF) → **+12 V**. Mittelpunkt **VREF = 6 V**: 2 × 10 kΩ von +12 V nach GND, 100 µF parallel zur unteren. Je Opamp 100 nF +12 V–GND am Chip.

## Stufe 1 – Mischer + Lautstärke + Puffer (U1)
| Teil | Wert | Verbindung |
|---|---|---|
| C1,C2,C3 | 2,2 µF | je Quelle (HDMI-Adapter, Bluetooth, AUX) → R1…R3 |
| R1,R2,R3 | 10 kΩ | → gemeinsamer Mischpunkt M |
| RV1 | **Doppel-Poti 50 kΩ log** | oben = M, unten = VREF, Schleifer → C4 |
| C4 / R4 | 2,2 µF / 100 kΩ | Schleifer → C4 → Pin 3; R4 Pin 3 → VREF |
| R5 | 10 kΩ | Pin 2 → Pin 1 |
| R6 + C5 | 10 kΩ + 22 µF | Pin 2 → R6 → C5 → VREF (Verstärkung 2) |
Ausgang Pin 1 = Signal **S**. Lötbrücken JP1–JP3 vor R1–R3 trennen, wenn eine Quelle aus sein soll.

## Ausgang C (Bass-Breitbänder 3"): S → C8 (4,7 µF) → Verstärker C. **Ungefiltert.**

## Stufe 2 – Schutz-Hochpass ca. 80 Hz für Verstärker A und B (U2)
Schützt die Front-, Seiten- und Deckentreiber vor zu tiefem Bass (die 2 Bass-Treiber mit den 4 Passivmembranen machen den Bass). 12 dB/Okt.
| Teil | Wert |
|---|---|
| C6, C7 (im Signalweg) | 100 nF Folie |
| R7 (Knoten zwischen C6/C7 → Ausgang Pin 1) | 15 kΩ |
| R8 (Pin 3 → VREF) | 27 kΩ |
S → C6 → Knoten → C7 → Pin 3; Pin 2 direkt an Pin 1. Ausgang → C9 4,7 µF → **Verstärker A und B**. (Frequenzgang: `sketches/07_schutzfilter.png`, −3 dB bei 83 Hz.)

## Anschlüsse
J1 Eingänge: GND, HDMI-L/R, BT-L/R, AUX-L/R · J2 Poti (geschirmtes Kabel) · J3 Ausgang A/B (HP-L/R) · J4 Ausgang C (L/R) · J5 +24 V/GND.

## Verstärker (3 fertige TPA3116D2-Module, 2 × 50 W, 24 V) und Lautsprecher (alle Breitband 4 Ω, Hochtöner 8 Ω)
Pegelregler der Module = Feinabgleich (A ca. 70 %, B ca. 70 %, C ca. 60 %).
- **A links/rechts:** je **3 Breitband-Front 3" in Reihe** (12 Ω).
- **B links/rechts:** je **Seiten-3" + Oben-3" in Reihe** (8 Ω) **und parallel dazu** der **Hochtöner** (8 Ω) mit **4,7 µF Folienkondensator in Reihe** (Hochpass ca. 4 kHz). Gesamt ≥ 4 Ω – das ist die Grenze des Moduls, nicht kleinere Treiber/Kondensatoren nehmen.
- **C links/rechts:** je 1 Breitband 3" (4 Ω), Phase normal.
„In Reihe“: + des Verstärkers → + Treiber 1 → − Treiber 1 → + Treiber 2 → … → − letzter → − Verstärker.
