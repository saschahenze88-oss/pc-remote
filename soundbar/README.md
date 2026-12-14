# Soundbar AURA (Version 3)

Eine Soundbar, 1400 × 120 × 160 mm, in **7 Teilen à 200 mm** – jedes Teil passt einzeln in einen 220×220×160-Drucker.

## Was drin ist
- **12 Breitband-Lautsprecher** (alle gleich, 3,5 Zoll, 8 Ω, z. B. Dayton DSA90-8)
- **2 Hochtöner** vorn (Dayton ND25FA-4)
- **2 Atmos-Lautsprecher** oben, **30° nach vorn geneigt** (reflektieren von der Decke zum Hörer)
- **2 Seitenlautsprecher** in den Stirnseiten
- **4 große ovale Passivmembranen** (quer, nach hinten) – je eine pro Lautsprecher-Paar
- **Eine einzige Platine:** Dayton KABD-4100 (4×100 W, 36 V, DSP, Bluetooth) + kleines HDMI-ARC-Modul
- Kupfer-Gitter mit Spitze in der Mitte, LED-Streifen unten, mattschwarzes Gehäuse

## Dateien
- `cad/soundbar.py` – erzeugt alle STL-Dateien (Maße oben ändern, dann `python3 soundbar.py`)
- `cad/check_fit.py` – prüft Kollisionen
- `cad/stl/` und `soundbar_stl.zip` – alle Druckteile
- `DRUCKPLAN.md` – was wie gedruckt wird
- `AKUSTIK.md` – Kammern, Passivmembran, Strömungsgeräusche, Dämmung (Epoxid, Alubutyl, Füllwatte)
- `electronics/ELEKTRONIK.md` – Platine, Verkabelung, Einstellungen
- `KAUFLISTE.md` – wo kaufen, mit Links
- `BOM.csv` – Einkaufsliste (ca. 1000 €, Schätzung)
- `sketches/01…11` – alle Zeichnungen in Farbe

## Aufbau
1. Teile drucken (Teil 2 zuerst als Probe).
2. Innen mit Epoxid pinseln, Alubutyl aufkleben, Polyesterwatte einlegen (siehe `AKUSTIK.md`).
3. Treiber einsetzen und abdichten, Kabel nach `09_verdrahtung`.
4. Teile mit M3-Schrauben verbinden, Dichtband an allen Stößen, Rückplatten aufschrauben.

## Ehrlich: noch nicht geprüft
- Treibermaße (Ausschnitt, Tiefe) sind Annahmen – vor dem Druck nachmessen.
- Ovale Passivmembranen sind schwer zu finden; Ersatz ist eine runde 4-Zoll-Membran (Maße in `soundbar.py`).
- KABD-4100: Versorgungsspannung, Größe und Eingang im Handbuch prüfen.
- Klang, Atmos-Wirkung und Abstimmung sind nicht gemessen.
- Atmos-Ringe (Teil 1 und 7) brauchen beim Druck Stützen.
- Kein echtes Dolby/eARC, kein HDMI-Durchschleifen.
