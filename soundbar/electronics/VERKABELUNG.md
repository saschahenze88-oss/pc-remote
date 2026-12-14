# Verkabelung – alle Verbindungen (Version 8 Breitband, 2 Hochtöner)

Farbregel: **rot = +, schwarz = −** (bei jedem Treiber gleiche Polarität, Pluspol = Seite mit Markierung/roter Punkt).
Lautsprecherkabel **2 × 1,0 mm²**. Alle Lötstellen mit Schrumpfschlauch.

## 1 Schaltung (je Seite, rechts spiegelbildlich)
```
Verstärker Kanal links ─┬─ Zweig A: Teil 2: Treiber 1 ─ Treiber 2   (Reihe = 16 Ω)
                        └─ Zweig C: Teil 1: Seitentreiber ─ Atmos    (Reihe = 16 Ω)
                                       zwei Zweige parallel = 8 Ω
Verstärker Kanal rechts: wie links mit Teil 4 (Paar) und Teil 5 (Seite + Atmos)

Hochtöner links:  KABD CH3 (4 Ω) ── Hochtöner links      (Weiche im DSP, siehe `DSP_EINSTELLUNGEN.md`)
Hochtöner rechts: KABD CH4 (4 Ω) ── Hochtöner rechts
```
- **Verstärker: Dayton KABD-4100 mit DSP.** Kanäle: CH1 = Breitband links, CH2 = Breitband rechts, CH3 = Hochtöner links, CH4 = Hochtöner rechts. Weiche/Hochpass/Limiter im DSP. Keine passiven Bauteile nötig.
- Treiber von links: 1 = x 250, 2 = x 370 (Teil 2), 3 = x 690, 4 = x 810 (Teil 4).

## 2 Kabelliste (Seite links; rechts R1–R5 spiegelbildlich)
| Nr | Von | Nach | Länge (ca.) |
|---|---|---|---|
| L1 | KABD CH1 + | WAGO „+“ (Teil 3) | 0,2 m |
| L2 | KABD CH1 − | WAGO „−“ (Teil 3) | 0,2 m |
| L3 | WAGO „+“ | Teil 2, Treiber 1 (+) | 0,6 m |
| L4 | Teil 2, Treiber 1 (−) | Teil 2, Treiber 2 (+) | 0,3 m |
| L5 | Teil 2, Treiber 2 (−) | WAGO „−“ | 0,6 m |
| L6 | WAGO „+“ | Teil 1, Seitentreiber (+) | 0,9 m |
| L7 | Teil 1, Seitentreiber (−) | Teil 1, Atmos (+) | 0,3 m |
| L8 | Teil 1, Atmos (−) | WAGO „−“ | 0,9 m |
| L9 | KABD CH3 + / CH3 − | Hochtöner links (+/−), Kabel 0,75 mm² | 0,3 m |

Durchführungen: Kabel durch die Ø10-Löcher der Stoßwände (y = 100, z = 38 und 112). **Nach dem Verlegen vollständig mit Silikon füllen.** Kabel nicht auf Zug, 5 cm Schlaufe vor dem Treiber.

## 3 Versorgung
- 36-V-Netzteil (Mean Well LRS-350-36 oder UHP-350-36) → DC-Buchse (Rückplatte) → Kippschalter (DC-tauglich, ≥ 10 A) → Sicherung 10 A → KABD-4100 (Versorgung). Abzweig: Sicherung 2 A → Wandler 36 → 5 V (Eingang bis 60 V, z. B. LM2596HV) → LED-Streifen, ARC-Adapter (USB 5 V), Status-LED (150 Ω).
- DC-Kabel 2 × 1,5 mm², Polung prüfen (Mittelstift = +). **Erst alles verkabeln, dann einschalten.** Spannung vorher messen (Board max. 39 V).
- Alle Massen an einem Punkt am Verstärker.

## 4 Signal
ARC-Adapter (HDMI-Buchse an der Rückplatte) → 3,5-mm-Kabel (AUX) → Eingang des Verstärkers (Header J5, Pinbelegung im Handbuch). Bluetooth im Verstärker. Lautstärke am Verstärker, per Handy oder TV-Fernbedienung.

## 5 Löten – Schritt für Schritt
1. Kabel abisolieren (5 mm), verzinnen. 2. Lötfahne am Treiber verzinnen, Kabel anlöten (≤ 3 s, 60 W). 3. Schrumpfschlauch. 4. Zugentlastung: Kabelbinder an einer Strebe. 5. Prüfen mit Multimeter: je Zweig ca. **15–16 Ω** (2 × 8 Ω), beide parallel am WAGO ca. **8 Ω**, Hochtöner ca. 3,5–4 Ω. Danach DSP programmieren: `DSP_EINSTELLUNGEN.md`.
