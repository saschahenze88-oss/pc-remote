# Kaufliste – wo kaufe ich was (Stand der Recherche)

**Wichtig:** Preise und Maße stammen aus Suchergebnissen (Händlerseiten, Dayton, loudspeakerdatabase). Ich konnte die Original-Datenblätter nicht öffnen. **Vor dem Kauf/Druck die PDFs prüfen** (Links unten). Preise ändern sich.

## Verstärker (eine Platine für alles)
| Teil | Shop | Preis | Wichtig |
|---|---|---|---|
| **Dayton KABD-4100** (4×100 W, DSP, Bluetooth 5.0) | [soundimports.eu](https://www.soundimports.eu/en/dayton-audio-kabd-4100.html) · [Parts Express](https://parts-express.com/promo/kabd-line) | 129,95 € / ca. 90 $ | **10–39 V Gleichspannung, empfohlen 36 V**, 4–8 Ω pro Kanal, Platine ca. 122 × 92 mm, Löcher 111,76 × 81,28 mm. Handbuch: [PDF](https://www.daytonaudio.com/images/resources/325-434--dayton-audio-kabd-4100-user-manual-v1.pdf), DSP-Anleitung: [PDF](https://www.daytonaudio.com/images/resources/sigmastudio-programming-for-the-dayton-audio-kabd-series-of-amplifiers-v1.pdf) |
| **Netzteil 36 V** Mean Well UHP-350-36 (351 W) | [RS](https://de.rs-online.com/web/p/schaltnetzteile/1748141) · [Bürklin](https://www.buerklin.com/en/p/mean-well/built-in-power-supplies/uhp-350-36/62C2073) | ca. 97 € | Günstiger: Mean Well LRS-350-36 ca. 65–73 € ([Radiomag](https://radiomag.com.de/product/lrs-350-36_115701.html)). Dayton nennt 36 V / 5–10 A |
| **HDMI-ARC-Extractor** Avantree HAX06 | [Avantree](https://avantree.com/de/products/hax06-hdmi-arc-audio-extractor) | ca. 70 $ | ARC (kein eARC), Ausgang Optisch + 3,5 mm → 3,5-mm-Kabel auf KABD (Stecker J5). **Nicht** den Thomann Swissonic nehmen: bei ARC kommt kein Ton. |

## Lautsprecher
| Teil | Menge | Shop | Preis | Maße |
|---|---|---|---|---|
| **Breitband Dayton DSA90-8** (Alu-Konus, 20 W RMS / 40 W, 8 Ω) – **im Modell eingebaut** | 12 | [Parts Express](https://www.parts-express.com/Dayton-Audio-DSA90-8-3-Designer-Series-Aluminum-Cone-Full-Range-Driver-8-Ohm-295-522) · [Audiophonics](https://www.audiophonics.fr/en/hifi-dayton-audio/dayton-audio-dsa90-8-designer-series-speaker-full-range-7cm-8-ohms-p-12713.html) | Preis nicht belegt (ca. 30–40 €) | Rahmen ca. 92 mm, Ausschnitt ca. 70 mm, Tiefe ca. 45 mm, Fs 66,6 Hz, Qts 0,37, Sd 31,2 cm², Xmax 2,5 mm, Frontmontage |
| **Hochtöner Dayton ND25FA-4** | 2 | [soundimports.eu](https://www.soundimports.eu/en/dayton-audio-nd25fa-4.html) | ca. 16 € | Ø66, Ausschnitt 45, Tiefe 36 mm |
| **Passivmembran** | 4 | siehe unten | – | – |

**Warum nicht der stärkere ND91-8 (30 W, [soundimports 36,45 €](https://www.soundimports.eu/de/dayton-audio-nd91-8.html))?** Er hat 103,5 mm Außendurchmesser, zwei nebeneinander (Abstand 96–100 mm) passen nicht in ein 200-mm-Teil. Mit 220-mm-Teilen ginge es, dann passt der Druck nicht mehr in 220-mm-Drucker. DSA90-8: 12 × 20 W = 240 W, das reicht für deine 200 W.

### Passivmembran – das ist das Problem
Ovale Passivmembranen in der gewünschten Größe (ca. 160 × 90 mm) habe ich **nicht als Kaufteil gefunden**. Gefunden:
- [SB Acoustics SB15SFCR-00](https://www.soundimports.eu/de/sb-acoustics-sb15sfcr-00.html) (5×8 Zoll, oval/„Racetrack", Sd 178 cm², Xmax 11 mm): technisch perfekt, aber ca. 200 × 127 mm. Das passt **nicht** in 120 mm Höhe. Ginge nur mit höherer Bar (ca. 150 mm). Ausschnittmaß nicht belegt, Preis nicht belegt.
- [Dayton DS215-PR](https://www.soundimports.eu/de/dayton-audio-ds215-pr.html) (8 Zoll rund, 33,45 €): zu groß für 120 mm Höhe.
- **Machbar mit aktueller Bar:** pro Paar **2 × Dayton DSA115-PR** (4 Zoll rund, Sd 54 cm², Ausschnitt 93,7 mm; zusammen 108 cm²) → 8 Stück statt 4.

## Dämmung / Abdichten
- **Alubutyl:** [Reckhorn Alubutyl 2 mm, 2 m²](https://www.testberichte.de/heimwerkerbedarf/reckhorn-alubutyl-daemmmatte-2mm.html), ca. 40 €.
- Epoxid-Laminierharz (ca. 1 kg), wasserbasiertes Dämm-/Antidröhn-Streichmittel, Polyesterwatte, EPDM-Dichtband, Silikon: Baumarkt/Bootsbedarf/Amazon (keine konkrete Empfehlung belegt).

## Kupfer-Gitter
Selbst gedruckt: Silk-Kupfer-PLA (Filament-Shop deiner Wahl). **Jetzt mit Spitze in der Mitte** (Kegel + 8 Mini-Spitzen) – Dateien `gitter_breitband_12x.stl`, `gitter_hochtoener_2x.stl`.
