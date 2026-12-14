# Akustik, Dichtheit, Strömungsgeräusche und Innenausbau

Quellen: Berechnungen nach der [Accuton-Formel](https://accuton.com/en-home/produkte/lautsprecher/passiv-strahler/Passiv-Strahler-Technologie), [Wikipedia: Passive radiator](https://en.wikipedia.org/wiki/Passive_radiator_(speaker)), Forenberichte zu Zischen/Pfeifen ([hifireport](https://www.hifireport.com/the-warning-sign-of-a-port-thats-too-small-that-hissing-chuff/)). Dämm- und Epoxid-Hinweise sind **Erfahrungswerte**, nicht gemessen.

## 1 Aufbau: dichte Kammern
- **4 Paar-Kammern** (Teile 2, 3, 5, 6): je 2 × Dayton ND91-8 vorne + **1 große ovale Passivmembran im Boden** (SB Acoustics SB15SFCR-00, 5 × 8", Ausschnitt 190 × 118 mm angenommen, **strahlt nach unten** – darum kein Anschlagen an der Wand). Innenvolumen je Kammer ca. **4,8 L** (232 × 146 × 142 mm), nach Abzug der Treiber ca. **4,2–4,4 L**.
- **2 Ambiente-Kammern** (Teile 1, 7): Seitentreiber + Atmos-Treiber (30° nach vorn), dicht, ohne Passivmembran.
- **Elektronik-Segment** (Teil 4): **einzige belüftete** Kammer, durch geschlossene Wände von allen Lautsprecherkammern getrennt.
- **Keine großen Löcher zwischen Kammern**: nur 2 Kabeldurchführungen Ø10 je Stoß (y = 100 mm, z = 38 und 112), nach dem Verlegen vollständig mit Silikon gefüllt.

## 2 Passivmembran – Größe und Abstimmung
- Faustregel: Membranfläche ≥ **2 ×** Fläche der aktiven Treiber. 2 × ND91-8 = 2 × 30,4 = 61 cm² → Membran ≥ 120 cm². Die SB15SFCR hat **Sd = 178 cm²** (ca. 2,9-fach) und **Xmax ±11 mm**: ausreichend, kein „Anschlag" bei Bass.
- Abstimmfrequenz: `fb = 1 / (2π·√(Mmt·Cmt))`, `Cmt = 1/(1/Cms + 1/Cmb)`, `Cmb = Vb / (ρ·c²·Sd²)`.
- **Rechenbeispiel** (Mms 62 g aus Händlerangabe, **Cms angenommen**, nicht belegt):

| Vb | Cms | bewegte Masse | fb |
|---|---|---|---|
| 4,0 l | 0,4 mm/N | 62 g | 75 Hz |
| 4,0 l | 0,8 mm/N | 62 g | 71 Hz |
| 4,4 l | 0,4 mm/N | 62 g | 72 Hz |
| 4,4 l | 0,4 mm/N | 82 g (+20 g) | 63 Hz |
| 4,4 l | 0,8 mm/N | 102 g (+40 g) | 53 Hz |

- **Ziel fb ≈ 60–70 Hz** (Hochpass der Breitband-Treiber bei 55–65 Hz, Linkwitz-Riley 24 dB im DSP). Mit der Standardmasse liegt man ca. bei 70–75 Hz; **Zusatzmassen (Münzen/Blei-Pads am Membranrand, +10…20 g) senken fb**. Zum Messen: Test-Sinus, Impedanzminimum, oder mit Handy-App („Room EQ Wizard"/Sweep) zum Abstimmen.

## 3 Strömungsgeräusche – was wirklich zählt
- Geräusche kommen fast immer von **Lecks**, nicht von der Passivmembran. Deshalb: alle Fugen innen mit **Epoxid** verschließen, an den Stößen **EPDM-Dichtband 3 × 6 mm**, Rückplatten mit Dichtband, Treiber mit Dichtband unter dem Rahmen.
- Kabeldurchführungen mit Silikon/Heißkleber füllen. **Keine Lüftungslöcher in Lautsprecherkammern.**
- Membran nach unten: **≥ 10 mm Platz unter der Membran** (Gummifüße 12 mm), nichts darf sie berühren.
- Innen-Überdruck ca. 1–3 kPa bei Volllast: die gedruckten Wände (4–5 Perimeter, 25 % Füllung) sind dafür ausreichend steif, Epoxid erhöht die Steifigkeit.

## 4 Dämmung / Steifigkeit / Streichmasse
1. Innen anschleifen (Körnung 120), entstauben.
2. **Epoxid-Laminierharz** dünn mit Pinsel auf **alle Innenflächen** (dichtet die Schichtlinien, steift, ca. 150–200 g je Kammer). Aushärten lassen.
3. **Alubutyl 2 mm** auf 60–70 % der großen Flächen (Decke, Boden, Rückplatte, nicht auf die Öffnung der Passivmembran und nicht in der Elektronik-Kammer).
4. **Polyester-Füllwatte** 20–40 g/l locker einlegen, nicht vor die Membran/Treiberrückseite stopfen.
5. **Streichmasse zum Pinseln** (Antidröhn/Dämmstreichmasse): **nur wasserbasierte** Produkte, keine Lösungsmittel (greifen PETG/PLA an). Wirkt als Zusatzdämpfung auf Flächen, ersetzt aber kein Epoxid.

## 5 Dichtheitstest
- Kammer verschlossen, Treiber/Membran eingebaut, **Finger in die Kabelstelle**: Wenn der Konus sich nur langsam bewegt, ist sie dicht. Alternativ mit Rauch (Räucherstäbchen) an den Fugen prüfen.
