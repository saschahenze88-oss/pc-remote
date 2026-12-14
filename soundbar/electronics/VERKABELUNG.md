# Verkabelung – alle Verbindungen

Farbregel: **rot = +, schwarz = −** (bei jedem Treiber gleiche Polarität, Pluspol des Treibers = Seite mit Markierung/roter Punkt).
Lautsprecherkabel **2 × 1,0 mm²**. Alle Lötstellen mit Schrumpfschlauch.

## 1 Kanalplan (Zahlen = Reihe/Parallel)
```
CH1 (links):  ┌─ Zweig A: Teil 2: Treiber 1 ─ Treiber 2  (Reihe, 16 Ω)
              ├─ Zweig B: Teil 3: Treiber 3 ─ Treiber 4  (Reihe, 16 Ω)
 Board ───────┴─ Zweig C: Teil 1: Seitentreiber ─ Atmos  (Reihe, 16 Ω)     3 × 16 Ω parallel = 5,3 Ω
CH2 (rechts): wie CH1 mit Teil 5, 6, 7
CH3 (links):  Hochtöner links (4 Ω)   CH4 (rechts): Hochtöner rechts (4 Ω)
```
Treiber-Nummern von links: 1 = x 250, 2 = x 370, 3 = x 490, 4 = x 610 (Teil 3), 5 = x 930, 6 = x 1050, 7 = x 1170, 8 = x 1290.

## 2 Kabelliste (Seite links; rechts spiegelbildlich)
| Nr | Von | Nach | Kabel | Länge (ca.) | Anschluss |
|---|---|---|---|---|---|
| L1 | WAGO „+“ (Teil 4) | Teil 2, Treiber 1 (+) | rot, 1,0 mm² | 0,9 m | Treiber löten |
| L2 | Teil 2, Treiber 1 (−) | Teil 2, Treiber 2 (+) | 2 × 1,0 mm² | 0,3 m | beide löten (Reihe) |
| L3 | Teil 2, Treiber 2 (−) | WAGO „−“ (Teil 4) | schwarz, 1,0 mm² | 0,9 m | |
| L4 | WAGO „+“ | Teil 3, Treiber 3 (+) | rot | 0,6 m | |
| L5 | Teil 3, Treiber 3 (−) | Teil 3, Treiber 4 (+) | 1,0 mm² | 0,3 m | |
| L6 | Teil 3, Treiber 4 (−) | WAGO „−“ | schwarz | 0,6 m | |
| L7 | WAGO „+“ | Teil 1, Seitentreiber (+) | rot | 1,2 m | |
| L8 | Teil 1, Seitentreiber (−) | Teil 1, Atmos (+) | 1,0 mm² | 0,3 m | Seitentreiber Pluspol = Atmos Plus |
| L9 | Teil 1, Atmos (−) | WAGO „−“ | schwarz | 1,2 m | |
| L10 | Board CH1+ | WAGO „+“ (5-fach) | rot | 0,2 m | Aderendhülse |
| L11 | Board CH1− | WAGO „−“ (5-fach) | schwarz | 0,2 m | Aderendhülse |
| L12 | Board CH3+ / CH3− | Hochtöner links | 0,75 mm² | 0,3 m | |
Rechts analog: R1–R9 (Teile 5, 6, 7), Board CH2, Hochtöner rechts an CH4.

Durchführungen: Kabel gehen durch die Ø10-Löcher der Stoßwände (y = 100; z = 38 und 112). Alle Löcher nach dem Verlegen **mit Silikon vollständig füllen**. Kabel nicht auf Zug, mit Schlaufe 5 cm vor dem Treiber.

## 3 Versorgung
```
Netzteil 36 V ── DC-Buchse (Rückplatte) ── Kippschalter ── Sicherung 10 A ── Board (Versorgung +/−)
                                                      └── Sicherung 2 A ── DC-DC 36→5 V ──┬─ LED-Streifen 5 V
                                                                                          ├─ ARC-Modul (USB 5 V)
                                                                                          └─ Status-LED (150 Ω)
```
- DC-Kabel 2 × 1,5 mm², Polung prüfen (Mittelstift der Buchse = +). **Erst alles verkabeln, dann einschalten.** Spannung vor dem Anschluss mit Multimeter messen (Board max. 39 V).
- Alle Massen (GND) von Board, Wandler und ARC-Modul an einem Punkt am Board.

## 4 Signal
- ARC-Modul (HDMI-Buchse an der Rückplatte) → 3,5-mm-Kabel (AUX-Ausgang) → **J5** am KABD (Pinbelegung im Handbuch). Bluetooth läuft im Board.
- Lautstärke-Regler: laut Handbuch an die 3-poligen Header (Pot/Encoder), sonst Lautstärke per Handy/Fernbedienung.
- DSP: SigmaStudio über ICP1/KPX-Programmierstecker (siehe `ELEKTRONIK.md`, Filterwerte).

## 5 Löten – Schritt für Schritt
1. Kabel abisolieren (5 mm), verzinnen. 2. Treiber-Lötfahne verzinnen, Kabel anlöten (≤ 3 s, 60 W). 3. Schrumpfschlauch über die Stelle. 4. Zugentlastung: Kabel mit Kabelbinder an einer Strebe festbinden. 5. Durchgangsprüfung: Multimeter, Kette je Zweig = ca. **15–16 Ω** (2 × 8 Ω), alle drei parallel am WAGO = ca. **5,3 Ω**, Hochtöner ca. 3,5–4 Ω.
