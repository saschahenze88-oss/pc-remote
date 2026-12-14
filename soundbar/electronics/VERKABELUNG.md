# Verkabelung – alle Verbindungen (Version 8 Breitband, 2 Hochtöner)

Farbregel: **rot = +, schwarz = −** (bei jedem Treiber gleiche Polarität, Pluspol = Seite mit Markierung/roter Punkt).
Lautsprecherkabel **2 × 1,0 mm²**. Alle Lötstellen mit Schrumpfschlauch.

## 1 Schaltung (je Seite, rechts spiegelbildlich)
```
Verstärker Kanal links ─┬─ Zweig A: Teil 2: Treiber 1 ─ Treiber 2   (Reihe = 16 Ω)
                        └─ Zweig C: Teil 1: Seitentreiber ─ Atmos    (Reihe = 16 Ω)
                                       zwei Zweige parallel = 8 Ω
Verstärker Kanal rechts: wie links mit Teil 4 (Paar) und Teil 5 (Seite + Atmos)

Hochtöner links:  Kanal links  ── 10 µF Folienkondensator ── 3,3 Ω / 10 W ── Hochtöner (parallel zu den Breitbändern)
Hochtöner rechts: Kanal rechts ── (ebenso)
```
- **Variante A (Dayton KABD-4100, DSP):** Hochtöner an CH3/CH4, Weiche im DSP (3 kHz), kein Kondensator nötig.
- **Variante B (günstiger Verstärker):** Weiche passiv: Kondensator in Reihe sperrt tiefe Töne (Grenzfrequenz ≈ 1/(2π·4 Ω·10 µF) ≈ 4 kHz), der 3,3-Ω-Widerstand senkt den Pegel (Hochtöner sind sonst zu laut).
- Treiber von links: 1 = x 250, 2 = x 370 (Teil 2), 3 = x 690, 4 = x 810 (Teil 4).

## 2 Kabelliste (Seite links; rechts R1–R5 spiegelbildlich)
| Nr | Von | Nach | Länge (ca.) |
|---|---|---|---|
| L1 | Verstärker Ausgang links + | WAGO „+“ (Teil 3) | 0,2 m |
| L2 | Verstärker Ausgang links − | WAGO „−“ (Teil 3) | 0,2 m |
| L3 | WAGO „+“ | Teil 2, Treiber 1 (+) | 0,6 m |
| L4 | Teil 2, Treiber 1 (−) | Teil 2, Treiber 2 (+) | 0,3 m |
| L5 | Teil 2, Treiber 2 (−) | WAGO „−“ | 0,6 m |
| L6 | WAGO „+“ | Teil 1, Seitentreiber (+) | 0,9 m |
| L7 | Teil 1, Seitentreiber (−) | Teil 1, Atmos (+) | 0,3 m |
| L8 | Teil 1, Atmos (−) | WAGO „−“ | 0,9 m |
| L9 | Kanal links + | Kondensator → Widerstand → Hochtöner links (+), Hochtöner (−) zurück | 0,3 m (Variante B) |

Durchführungen: Kabel durch die Ø10-Löcher der Stoßwände (y = 100, z = 38 und 112). **Nach dem Verlegen vollständig mit Silikon füllen.** Kabel nicht auf Zug, 5 cm Schlaufe vor dem Treiber.

## 3 Versorgung
- **Variante B:** Das mitgelieferte Netzteil des Verstärkers (z. B. 24 V) → DC-Buchse (Rückplatte) → Kippschalter (DC-tauglich) → Sicherung (Wert laut Verstärker, ca. 5 A) → Verstärker. Wandler 24 → 5 V (LM2596) für LED-Streifen, ARC-Modul (USB 5 V), Status-LED (150 Ω).
- **Variante A:** 36-V-Netzteil → Buchse → Schalter → 10 A → KABD; 2-A-Sicherung → Wandler 36 → 5 V (Eingang bis 60 V).
- DC-Kabel 2 × 1,5 mm², Polung prüfen (Mittelstift = +). **Erst alles verkabeln, dann einschalten.** Spannung vorher messen (Variante A max. 39 V).
- Alle Massen an einem Punkt am Verstärker.

## 4 Signal
ARC-Adapter (HDMI-Buchse an der Rückplatte) → 3,5-mm-Kabel (AUX) → Eingang des Verstärkers (Variante A: Header J5, Pinbelegung im Handbuch). Bluetooth im Verstärker. Lautstärke am Verstärker, per Handy oder TV-Fernbedienung.

## 5 Löten – Schritt für Schritt
1. Kabel abisolieren (5 mm), verzinnen. 2. Lötfahne am Treiber verzinnen, Kabel anlöten (≤ 3 s, 60 W). 3. Schrumpfschlauch. 4. Zugentlastung: Kabelbinder an einer Strebe. 5. Prüfen mit Multimeter: je Zweig ca. **15–16 Ω** (2 × 8 Ω), beide parallel am WAGO ca. **8 Ω**, Hochtöner ca. 3,5–4 Ω.
