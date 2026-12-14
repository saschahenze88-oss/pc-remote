# Elektronik – eine Verstärkerplatine statt fünf

## Ergebnis der Recherche (ehrlich)
- Eine **einzige** fertige Platine mit 8+ Kanälen, 24 V, Bluetooth **und** DSP gibt es nach unseren Recherchen **nicht** (Quellen/Details siehe unten). Eigenbau-Leiterplatten mit Class-D-Chips sind ohne Messtechnik zu riskant (Layout, EMV, Wärme) – deshalb **keine** selbst entworfene Endstufe.
- **Lösung: nur EINE Platine – das Dayton KABD-4100** (4 × 100 W Class-D, ADAU1701-DSP, Bluetooth 5.0 aptX HD, analoger Eingang J5, bis 4 Ω, [Dayton-Seite](https://daytonaudio.com/product/1870/kabd-4100-4-x-100w-all-in-one-amplifier-board-with-dsp-and-bluetooth-5-0-aptx-hd)). Es ersetzt: Verstärker, Bluetooth, Weiche/EQ, Lautstärke-Verarbeitung.
- **Dazu nur noch** ein kleines **HDMI-ARC-Extractor-Modul** (Fertigteil, PCM-Stereo, liefert analog/optisch) – die einzige zweite Elektronik im Gehäuse. Eine ARC-Einsteckplatine gibt es nicht fertig zu kaufen.
- Die frühere selbstgebaute „Platine W“ ist **gestrichen** (das DSP des KABD erledigt Mischen/Weichen/Pegel).

## Wichtig vor dem Kauf (nicht belegt – im Handbuch prüfen)
Handbuch: [KABD-4100 User Manual](https://www.parts-express.com/pedocs/manuals/325-434--dayton-audio-kabd-4100-user-manual-v1.pdf), Seite „Specifications“.
1. **Versorgungsspannung:** laut Dayton-Seite **10–39 V Gleichspannung, empfohlen 36 V, 5–10 A** (Handbuch-Zusammenfassung: 12–39 V). Leistung hängt von der Spannung ab: bei 36 V ist die Volllast 4 × 100 W an 4 Ω erreichbar. Im Handbuch gegenprüfen.
2. **Maße/Montagelöcher:** laut Dayton 4,8 × 3,6 × 1,5 Zoll ≈ **122 × 92 × 38 mm**, Befestigungslöcher 111,76 × 81,28 mm, Ø3,8 (soundimports nennt eine andere Höhe: nachmessen). Im Modell `BOARD = (122, 92)` in `soundbar.py`.
3. **Programmierung des DSP:** per SigmaStudio (ICP1/KPX-Programmierstecker). Ohne Programmierung läuft das Werksprofil – für Hochtöner-Weiche und Schutzfilter ist sie nötig.
4. Analoger Eingang J5 (Pinbelegung im Handbuch; 3,5-mm-Kabel-Kit von Dayton verfügbar).

## Kanalplan (je Seite, links = rechts gespiegelt)
| Kanal | Last | Treiber |
|---|---|---|
| CH1 (links) | 3 Zweige parallel × 2 Breitband in Reihe (8 Ω + 8 Ω = 16 Ω; 16/3 ≈ **5,3 Ω**) | Zweig A: Paar L1 (Teil 2) · Zweig B: Paar L2 (Teil 3) · Zweig C: Seite + Atmos (Teil 1) |
| CH2 (rechts) | wie CH1 | Teile 5, 6, 7 |
| CH3 (links) | 4 Ω | Hochtöner links |
| CH4 (rechts) | 4 Ω | Hochtöner rechts |

- **Keine 12-Ω-Reihenschaltungen mehr.** 5,3 Ω liegt über der 4-Ω-Grenze des Boards.
- Leistung je Breitband: bei 100 W an CH1 ≈ 16 W (der ND91-8 verträgt 30 W RMS, 60 W Programm). 12 × 30 W RMS = **360 W** Treiberleistung, die Verstärker (2 × 100 W + Hochtöner) werden die Treiber nicht überlasten.
- Atmos- und Seitentreiber hängen am selben Kanal wie die Front: Quelle ist Stereo (2.0), daher spielen alle Treiber einer Seite das gleiche Signal – der Effekt entsteht durch Richtung und Reflexion.

## DSP-Einstellungen (SigmaStudio, Richtwerte – Messung/Hörtest verfeinert)
| Kanal | Filter |
|---|---|
| CH1/CH2 Breitband | **Hochpass 65–70 Hz, 24 dB/Okt. (Linkwitz-Riley)** – schützt vor Membran-Übersteuerung unterhalb der Passivmembran-Abstimmung (~70–80 Hz); Tiefpass **nicht** nötig |
| CH3/CH4 Hochtöner | Hochpass **3 kHz** 24 dB/Okt. (ND25FA-4 ist ein 1"-Soft-Dome); Pegel ca. −6…−10 dB gegenüber Breitband, Laufzeitabgleich nach Hörtest |
| Alle | Limiter (Schutz), EQ für Raum und Geschmack, Lautstärke-Anschlag, Bass-Boost optional |

## Anschlüsse am Gehäuse (Teil 4, Rückplatte)
24-V-Buchse (5,5/2,1), Kippschalter, HDMI (ARC-Modul auf Regal), AUX 3,5 mm (zu J5), Lüftungsschlitze. Vorne: Lautstärke-Poti/Drehgeber (laut KABD-Handbuch anschließen, falls das Board einen Pot-/Encoder-Eingang hat – sonst per Handy/Fernbedienung) und Status-LED.

## Netzteil
Extern, CE-geprüft, **36 V (laut Dayton empfohlen)**, z. B. Mean Well UHP-350-36 oder LRS-350-36 (ca. 9,7 A / 350 W), Leistung mind. 300 W Dauerleistung (Dauerlast bei 200 W Verstärkung + Reserve), Hohlstecker 5,5/2,1, 10-A-Feinsicherung vor dem Board. **Keine Netzspannung im Gehäuse.**

## Wie wir auf das Board kamen (Recherche)
- Wondom JAB5: 4 × 100 W, aber nur an **6 Ω** (nicht 4 Ω) [Datenblatt](https://files.sure-electronics.com/download/JAB5_Datasheet.pdf); JAB4: nur 4 × 30 W; JAB3+: 2 × 50 W.
- Dayton KABD-4100: 4 × 100 W, stabil bis 4 Ω (laut Handbuch), koppelbar zu 8 Kanälen, Bluetooth 5.0 aptX HD, ADAU1701 – **bestes belegtes Ein-Platinen-Board**.
- Louder-ESP32 (TAS5805M): nur 2 × 32 W, laut Forum nicht mehr erhältlich.
- 8-Kanal-Boards mit Endstufen und Bluetooth: **nicht gefunden**. Wer 8 getrennte Kanäle will, koppelt 2 × KABD-4100 (dann zwei Boards; Mehrplatz nötig – Teil 4 bietet das nicht).
- HDMI-ARC: fertige Extractor-Module (z. B. [J-Tech](https://www.bestbuy.com/product/j-tech-digital-4k-60hz-420-hdmi-audio-extractor-with-arc-function-black/J3GW77479G/sku/10180413)); ARC liegt dort am optischen Ausgang → Optisch-Analog-Wandler nötig, falls das Modul keinen analogen Ausgang hat.
