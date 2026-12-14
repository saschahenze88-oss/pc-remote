# Soundbar AURA (Version 4)

**1060 × 150 × 160 mm**, 5 Druckteile, Wandmontage möglich. Kupfer-Gitter mit Spitze in der Mitte.

## Was drin ist
- **8 × Breitband Dayton ND91-8** (30 W, 8 Ω, Alu-Konus): 4 vorne, 2 seitlich, 2 oben
- **2 × Hochtöner** Dayton ND25FA-4 vorne
- **2 Atmos-Lautsprecher** oben, **30° nach vorn** geneigt
- **2 große ovale Passivmembranen** (SB Acoustics SB15SFCR-00) im **Boden, strahlen nach unten** (an der Wand nichts im Weg)
- **Eine Platine mit DSP:** Dayton KABD-4100 (4 × 100 W, ADAU1701-DSP, Bluetooth 5.0 aptX HD), 36-V-Netzteil, HDMI-ARC-Adapter
- LED-Streifen unten, mattschwarzes Gehäuse, Kupfer-Gitter

## Dateien
- `3d_render/` – echte 3D-Bilder (8 Ansichten) · `AURA_Soundbar_Bauplan.pdf` – alles in einer Datei
- **`BAUANLEITUNG.md` – Schritt für Schritt aufbauen** · `HARDWARE.md` – alle Schrauben, Einsätze, Dichtung, Dämmstoffe, Kabel mit Mengen · `electronics/VERKABELUNG.md` – alle Verbindungen, Löten
- **`BUDGET.md` – Kosten: ≈ 860 € (Variante A: Dayton + DSP) · ≈ 690 € (D: Visaton + DSP)**
- `electronics/DSP_EINSTELLUNGEN.md` – DSP-Signalfluss, Filter, Limiter, Messung
- `KAUFLISTE.md` – wo kaufen (mit Links) · `BOM.csv` – Liste mit Preisen
- `DRUCKPLAN.md` – Druckreihenfolge/Einstellungen · `AKUSTIK.md` – Kammern, Passivmembran, Dämmung
- `electronics/ELEKTRONIK.md` – Platine, Verkabelung, Einstellungen
- `cad/soundbar.py` – erzeugt alle STL-Dateien (`python3 soundbar.py`), `cad/check_fit.py` – Kollisionsprüfung
- `soundbar_stl.zip`, `cad/stl/` – alle Druckteile
- `sketches/` – Zeichnungen 01–09 (Maße), `render/` – Render-Programm

## Aufbau
1. Teil 2 + Rückplatte als Probe drucken, Treiber einsetzen. 2. Alle Teile drucken. 3. Innen Epoxid, Alubutyl, Füllwatte (siehe AKUSTIK.md). 4. Treiber/Membranen einbauen, Kabel nach `09_verdrahtung`. 5. Teile mit M3-Schrauben verbinden, Dichtband an allen Stößen, Rückplatten aufschrauben.

## Ehrlich: noch nicht geprüft
- Maße von Treibern und Membran stammen aus Suchergebnissen. **Ausschnitt/Tiefe der SB15SFCR-00 sind Annahmen**, ND91-8-Ausschnitt widersprüchlich (76,5–85) – vor dem Druck nachmessen.
- KABD-4100: Spannung 10–39 V (36 V empfohlen) und Maße laut Dayton – Handbuch prüfen.
- Klang, Atmos-Wirkung, Abstimmung der Passivmembranen nicht gemessen (nur gerechnet).
- Atmos-Ringe (Teil 1 + 7) brauchen Stützen beim Druck. Druckbett mind. 250 × 210 mm.
- Kein echtes Dolby/eARC, kein HDMI-Durchschleifen.
