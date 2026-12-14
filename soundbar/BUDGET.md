# Kosten – 8 Breitband, 2 Hochtöner, 2 Passivmembranen, **mit DSP**

**Kurz:** Mit DSP und Dayton ND91-8 (volle Qualität) ≈ **860 €**. Wenn du 700 € nicht überschreiten willst: Visaton FRS 8 M statt Dayton (≈ **690 €**, gleiche Belastbarkeit 30 W, aber Maße nicht belegt).
Preise: **belegt** = in einer Händlerliste gefunden, **geschätzt** = Annahme (± 15 %).

## ★ Variante A – Dayton ND91-8 + KABD-4100 mit DSP ≈ 860 € (Liste: `BOM.csv`)
| Posten | Menge | Summe | Quelle / Hinweis |
|---|---|---|---|
| Breitband Dayton ND91-8 (30 W, 8 Ω, Alu) à 36,45 € | 8 | 292 € | [soundimports.eu](https://www.soundimports.eu/de/dayton-audio-nd91-8.html) belegt |
| Hochtöner Dayton ND25FA-4 à 15,95 € | 2 | 32 € | [soundimports.eu](https://www.soundimports.eu/en/dayton-audio-nd25fa-4.html) belegt |
| Passivmembran SB15SFCR-00 à 27,23 € (Angebot; sonst 32,95 €) | 2 | 54 € | [soundimports.eu](https://www.soundimports.eu/en/sb-acoustics-sb15sfcr-00.html) belegt |
| **Verstärker Dayton KABD-4100** (4 × 100 W, DSP, Bluetooth 5.0 aptX HD) | 1 | 130 € | [soundimports.eu](https://www.soundimports.eu/en/dayton-audio-kabd-4100.html) 129,95 € belegt |
| **Netzteil 36 V** Mean Well LRS-350-36 | 1 | 70 € | [Radiomag](https://radiomag.com.de/product/lrs-350-36_115701.html) 65–73 € netto belegt |
| DSP-Programmierstecker (ICP1/KPX) + SigmaStudio (gratis) | 1 | 25 € | geschätzt |
| HDMI-ARC-Adapter (nur ARC, Stereo/PCM) | 1 | 22 € | Newegg-Listing 21,99 $, kein Test |
| Filament ca. 2,9 kg + Silk-Kupfer | – | 50 € | geschätzt |
| Einsätze, Schrauben, Muttern | – | 35 € | geschätzt |
| Dichtband, Silikon, Heißkleber, Klebeband | – | 20 € | geschätzt |
| Kabel, WAGO, Schalter, Buchsen, Sicherungen, 5-V-Wandler, LED | – | 53 € | geschätzt |
| Epoxid 0,5 kg, Alubutyl (1 Rolle), Füllwatte | – | 53 € | [Reckhorn](https://www.testberichte.de/heimwerkerbedarf/reckhorn-alubutyl-daemmmatte-2mm.html) ca. 40 €, eBay ca. 26–30 € |
| Wandschiene + Dübel, Gummifüße | – | 23 € | geschätzt |
| **Summe** | | **ca. 860 €** | |

**Leistung:** KABD-4100: 4 × 100 W (laut Dayton, bei 36 V/4 Ω); die Breitbänder hängen als 2 Zweige à 16 Ω parallel = **8 Ω** je Seite, dort liefert das Board grob ca. 60–70 W je Kanal (gerechnet, nicht gemessen). Belastbarkeit der Treiber: 8 × 30 W = 240 W. DSP-Limiter schützt (siehe `electronics/DSP_EINSTELLUNGEN.md`).

## Variante D – wie A, aber Visaton FRS 8 M ≈ 690 € (Liste: `BOM_sparsam_FRS8M_mit_DSP.csv`)
8 × Visaton FRS 8 M (8 Ω, **30/50 W**, 88 dB, ca. 15 €, [Bürklin](https://buerklin.com/en/p/visaton/acoustic-signal-transmitters/frs-8-m-8-ohm/38M690), [soundimports](https://www.soundimports.eu/de/visaton-frs-8-m.html)): – 172 €. **Gleiche Belastbarkeit (30 W)** und höhere Empfindlichkeit (88 statt 82 dB), also nicht weniger Leistung/Lautstärke; aber Papier- statt Alu-Konus, **Maße nicht belegt** (Datenblatt nicht erreichbar). Dafür der **Adapterring** (`adapterring_breitband_8x_optional.stl`), Innenmaß `ADAPT` in `soundbar.py` muss mit dem gekauften Treiber stimmen. Erst Teil 2 als Probe drucken. Bass: FRS 8 M hat Fs ≈ 125 Hz laut Händlerangabe → weniger Tiefgang als ND91-8.

## Ohne DSP (nicht gewählt)
Günstiger Bluetooth-Verstärker mit Netzteil (ca. 90 €) statt KABD + Netzteil + Stecker (225 €): – 135 €, aber ohne Hochpass/Limiter.
