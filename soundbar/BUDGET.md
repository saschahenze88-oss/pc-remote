# Kosten – Version mit 8 Breitband, 2 Hochtönern, 2 Passivmembranen

**Kurz: C ≈ 560 € (empfohlen, unter 700 €, aber Treibermaße nicht belegt) · B ≈ 730 € (Dayton ND91-8, Maße belegt) · A ≈ 865 € (mit DSP).**

**Aufbau jetzt:** 5 Teile, **1060 × 150 × 160 mm**, 8 × Breitband (4 vorne, 2 seitlich, 2 oben/Atmos 30°), 2 Hochtöner, **2 Passivmembranen im Boden** (je eine pro Lautsprecher-Paar vorne). Weniger Teile → weniger Filament, 24 statt 36 Stoß-Schrauben.

Preise: **belegt** = in einer Händlerliste gefunden (Stand der Recherche), **geschätzt** = meine Annahme (± 15 %).

## Variante B – mit Dayton ND91-8 ≈ 730 € (Liste: `BOM_ND91-8_Alu.csv`) – knapp über deinem Limit
| Posten | Menge | Summe | Quelle / Hinweis |
|---|---|---|---|
| Breitband Dayton ND91-8 (30 W, 8 Ω, Alu) à 36,45 € | 8 | 292 € | [soundimports.eu](https://www.soundimports.eu/de/dayton-audio-nd91-8.html) belegt |
| Hochtöner Dayton ND25FA-4 à 15,95 € | 2 | 32 € | [soundimports.eu](https://www.soundimports.eu/en/dayton-audio-nd25fa-4.html) belegt |
| Passivmembran SB15SFCR-00 à 27,23 € (Angebot; sonst 32,95 €) | 2 | 54 € | [soundimports.eu](https://www.soundimports.eu/en/sb-acoustics-sb15sfcr-00.html) belegt |
| Bluetooth-Verstärker 2 × ca. 50–100 W **mit Netzteil** (z. B. Fosi BT30D) | 1 | 90 € | [Fosi](https://fosiaudio.com/de/products/fosi-audio-bt30d-pro-bluetooth-5-0-2-1-channel-540w-power-amplifier) „ab 89,99“; Händlerangaben widersprüchlich → **Etikett prüfen** |
| HDMI-ARC-Adapter (nur ARC, Stereo/PCM) | 1 | 22 € | Newegg-Listing 21,99 $, kein Test |
| Hochtöner-Weiche (Kondensator 10 µF + Widerstand 3,3 Ω) | 2 | 6 € | geschätzt |
| Filament ca. 2,9 kg + Silk-Kupfer | – | 50 € | geschätzt |
| Einsätze, Schrauben, Muttern | – | 35 € | geschätzt |
| Dichtband, Silikon, Heißkleber, Klebeband | – | 20 € | geschätzt |
| Kabel, WAGO, Schalter, Buchsen, Sicherung, 5-V-Wandler, LED | – | 53 € | geschätzt |
| Epoxid 0,5 kg, Alubutyl 2 m² (nur ca. 0,35 m² nötig), Füllwatte | – | 53 € | Alubutyl: [Reckhorn](https://www.testberichte.de/heimwerkerbedarf/reckhorn-alubutyl-daemmmatte-2mm.html) ca. 40 €, eBay ca. 26–30 € |
| Wandschiene + Dübel, Gummifüße | – | 23 € | geschätzt |
| **Summe** | | **ca. 730 €** | ca. 30 € über 700 €; Preise ± 15 % |

Kein DSP in dieser Variante (Hochtöner-Weiche passiv). **Lautstärke nicht bis zum Anschlag**, da kein Hochpass für die Breitbänder unter 70 Hz.

## ★ Variante C – sparsam ≈ 560 € (empfohlen für dein Limit, Liste: `BOM.csv`)
8 × Visaton FRS 8 M (8 Ω, 30/50 W, 88 dB, ca. 15 €, [Bürklin](https://buerklin.com/en/p/visaton/acoustic-signal-transmitters/frs-8-m-8-ohm/38M690), [soundimports](https://www.soundimports.eu/de/visaton-frs-8-m.html)) statt ND91-8: **– ca. 170 €**. Aber: **Maße nicht belegt** (Datenblatt war nicht erreichbar), Papierkonus statt Alu. Der **Adapterring** (`adapterring_breitband_8x_optional.stl`, 8 Stück) setzt ihn in die Tasche; sein Innenmaß (`ADAPT` in `soundbar.py`) ist eine Annahme und muss mit dem gekauften Treiber angepasst werden. **Erst Teil 2 als Probe drucken.**

## Variante A – mit DSP (≈ 865 €)
Verstärker Dayton KABD-4100 (129,95 €) + 36-V-Netzteil (ca. 70 €) + DSP-Stecker (ca. 25 €) statt 90 €: **+ ca. 135 € gegenüber B**. Vorteil: DSP mit Hochpass, Weiche, Limiter. Überschreitet dein Limit.

## Was ich gegenüber vorher weggelassen habe
4 statt 2 Passivmembranen (−66 €), 12 statt 8 Breitband (−145 €), DSP-Board (−135 €), 2 statt 7 Teile weniger Druck. Bass etwas schwächer, dafür günstiger und kürzer (1060 statt 1540 mm).
