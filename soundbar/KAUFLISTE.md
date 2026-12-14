# Kaufliste – wo kaufe ich was (Stand der Recherche)

> **Version jetzt: 8 Breitband, 2 Hochtöner, 2 Passivmembranen, günstiger Verstärker. Gesamtkosten ca. 560–730 € je nach Treiber – siehe `BUDGET.md`.** Der Abschnitt „Verstärker“ unten beschreibt die teurere Variante A (KABD-4100 mit DSP).

**Wichtig:** Preise und Maße stammen aus Suchergebnissen (Händlerseiten, Dayton, loudspeakerdatabase). Ich konnte die Original-Datenblätter nicht öffnen. **Vor dem Kauf/Druck die PDFs prüfen** (Links unten). Preise ändern sich.

## Verstärker (eine Platine für alles)
| Teil | Shop | Preis | Wichtig |
|---|---|---|---|
| **Dayton KABD-4100** (4×100 W, DSP, Bluetooth 5.0) | [soundimports.eu](https://www.soundimports.eu/en/dayton-audio-kabd-4100.html) · [Parts Express](https://parts-express.com/promo/kabd-line) | 129,95 € / ca. 90 $ | **10–39 V Gleichspannung, empfohlen 36 V**, 4–8 Ω pro Kanal, Platine ca. 122 × 92 mm, Löcher 111,76 × 81,28 mm. Handbuch: [PDF](https://www.daytonaudio.com/images/resources/325-434--dayton-audio-kabd-4100-user-manual-v1.pdf), DSP-Anleitung: [PDF](https://www.daytonaudio.com/images/resources/sigmastudio-programming-for-the-dayton-audio-kabd-series-of-amplifiers-v1.pdf) |
| **Netzteil 36 V** Mean Well UHP-350-36 (351 W) | [RS](https://de.rs-online.com/web/p/schaltnetzteile/1748141) · [Bürklin](https://www.buerklin.com/en/p/mean-well/built-in-power-supplies/uhp-350-36/62C2073) | ca. 97 € | Günstiger: Mean Well LRS-350-36 ca. 65–73 € ([Radiomag](https://radiomag.com.de/product/lrs-350-36_115701.html)). Dayton nennt 36 V / 5–10 A |
| **HDMI-ARC-Extractor** Avantree HAX06 | [Avantree](https://avantree.com/de/products/hax06-hdmi-arc-audio-extractor) | ca. 70 $ | ARC (kein eARC), Ausgang Optisch + 3,5 mm → 3,5-mm-Kabel auf KABD (Stecker J5). **Nicht** den Thomann Swissonic nehmen: bei ARC kommt kein Ton. |

## Lautsprecher (die besten Kandidaten – so im Modell eingebaut)
| Teil | Menge | Shop | Preis | Maße |
|---|---|---|---|---|
| **Breitband Dayton ND91-8** (Alu-Konus, **30 W RMS / 60 W**, 8 Ω, 82 dB, 65 Hz–17 kHz) | 8 | [soundimports.eu](https://www.soundimports.eu/de/dayton-audio-nd91-8.html) · [Audiophonics](https://www.audiophonics.fr/en/midrange-midbass-full-range/dayton-audio-nd91-8-speaker-driver-full-range-30w-8-ohm-82db-65hz-17khz-o10cm-p-13069.html) | 36,45 € | Rahmen Ø103,5, Ausschnitt 76,5–85 (Quellen widersprechen sich; im Modell 82), Tiefe 56,4, Lochkreis Ø93, Fs 70,7 Hz, Qts 0,47, Sd 30,4 cm², Xmax ca. 5 mm. [Datenblatt](https://daytonaudio.com/images/resources/290-226--dayton-audio-nd91-8-specifications.pdf) |
| **Hochtöner Dayton ND25FA-4** | 2 | [soundimports.eu](https://www.soundimports.eu/en/dayton-audio-nd25fa-4.html) | ca. 16 € | Ø66, Ausschnitt 45, Tiefe 36 mm |
| **Passivmembran SB Acoustics SB15SFCR-00** (5 × 8" oval/Racetrack, Sd 178 cm², Xmax ±11 mm, Mms 62 g) | 4 | [soundimports.eu](https://www.soundimports.eu/de/sb-acoustics-sb15sfcr-00.html) | Preis nicht belegt (ca. 40–60 € geschätzt) | **Ausschnitt/Tiefe nicht belegt**: im Modell 190 × 118 mm, Flansch 212 × 140 mm (Annahme!) – Datenblatt prüfen |

Gesamtleistung: 8 × 30 W = **240 W** Belastbarkeit der Breitbänder – mehr als der Verstärker liefert. Zwei ND91-8 nebeneinander brauchen 240-mm-Teile (Rahmen 103,5 mm).

## Dämmung / Abdichten
- **Alubutyl:** [Reckhorn Alubutyl 2 mm, 2 m²](https://www.testberichte.de/heimwerkerbedarf/reckhorn-alubutyl-daemmmatte-2mm.html), ca. 40 €.
- Epoxid-Laminierharz (ca. 1 kg), wasserbasiertes Dämm-/Antidröhn-Streichmittel, Polyesterwatte, EPDM-Dichtband, Silikon: Baumarkt/Bootsbedarf/Amazon (keine konkrete Empfehlung belegt).

## Kupfer-Gitter
Selbst gedruckt: Silk-Kupfer-PLA (Filament-Shop deiner Wahl). **Jetzt mit Spitze in der Mitte** (Kegel + 8 Mini-Spitzen) – Dateien `gitter_breitband_12x.stl`, `gitter_hochtoener_2x.stl`.
