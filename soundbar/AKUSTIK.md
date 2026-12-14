# Akustik, Dichtheit, Strömungsgeräusche und Innenausbau

Quellen und Annahmen: Berechnungen nach Accuton-Formel ([Accuton](https://accuton.com/en-home/produkte/lautsprecher/passiv-strahler/Passiv-Strahler-Technologie)), [Wikipedia: Passive radiator](https://en.wikipedia.org/wiki/Passive_radiator_(speaker)), Forenberichte zu Zischen/Pfeifen ([hifireport](https://www.hifireport.com/the-warning-sign-of-a-port-thats-too-small-that-hissing-chuff/), [DIYAudio](https://www.diyaudio.com/community/posts/7625597)). Dämm- und Epoxid-Hinweise sind **Erfahrungswerte/Annahmen**, nicht gemessen.

## 1 Aufbau: dichte Kammern
- **4 Paar-Kammern** (Teile 2, 3, 5, 6): je 2 Breitband vorne + **1 große ovale Passivmembran quer** (160 × 90 mm) hinten. Innenvolumen je Kammer ca. **2,6 L** (192 × 112 × 146 mm), nach Abzug der Einbauten ca. 2,2–2,4 L.
- **2 Ambiente-Kammern** (Teile 1, 7): Seitentreiber + Atmos-Treiber, dicht, keine Passivmembran.
- **Elektronik-Segment** (Teil 4): **einzige belüftete** Kammer (Lüftungsschlitze oben/hinten), durch geschlossene Wände von allen Lautsprecherkammern getrennt.
- **Keine großen Löcher zwischen Kammern.** Verbindung nur über **2 Kabeldurchführungen Ø10** je Stoß bei y = 100 mm, **nach dem Verlegen mit Silikon/Heißkleber vollständig gefüllt**.

## 2 Passivmembran (PR) – Größe und Abstimmung
- Faustregel: PR-Fläche ≥ **2 ×** Fläche der aktiven Treiber der Kammer. 2 × 3,5"-Treiber ≈ 2 × 40 cm² = 80 cm² → PR **≥ 100–125 cm²**. Die ovale Öffnung 160 × 90 mm hat 126 cm² (nutzbare Fläche der Membran etwas weniger, ca. 100–110 cm²).
- Abstimmfrequenz (Rechenbeispiel, **Annahmen:** Kammer 2,6 L, Sd = 100 cm², Aufhängung Cms = 0,6 mm/N): `fb = 1/(2π·√(Mmt·Cmt))`, `Cmt = 1/(1/Cms + 1/Cmb)`, `Cmb = Vb/(ρc²·Sd²)`.
  - 30 g bewegte Masse → fb ≈ 77 Hz · 40 g → 67 Hz · 50 g → 60 Hz.
- Ziel **fb ≈ 70–80 Hz** (bei Breitbändern mit Hochpass 65–70 Hz im DSP). Feinabstimmung: **Zusatzmasse** (Münzen/Knete/Blei-Klebegewicht) mittig auf die Membran kleben, mit Impedanz-/Sweep-Messung oder nach Gehör.
- **Hub:** vor der Membran innen **≥ 10 mm freier Weg** (nichts dort einkleben, Dämmwatte fernhalten). Rückplatte um die Öffnung steif halten (Alubutyl, Epoxid; siehe unten).
- Ovale Passivmembranen in dieser Größe sind schwer zu finden. **Ausweichlösungen:** (a) beliebiges Rechteck/Oval mit gleichem Außenmaß, (b) 1 rundes 4"-PR je Kammer (z. B. [Dayton DSA115-PR](https://www.daytonaudio.com/product/1588/dsa115-pr-4-designer-series-aluminum-cone-passive-radiator): Sd 54 cm², Ausschnitt 93,7 mm) – dann `PR_CUT`/`PR_FLANGE` im Skript auf rund setzen (Breite = Höhe) und mit weniger Bass rechnen.

## 3 Strömungsgeräusche und Zischen vermeiden
Ursachen im Gehäuse: kleine Undichtigkeiten (Schraublöcher, Fugen, Kabeldurchführungen), Schlitze zu anderen Kammern, scharfe Kanten, anschlagende Membran. Echte Passivmembranen haben **keinen Port**, deshalb ist Zischen fast immer ein **Leck**.
1. **Stöße abdichten:** an jedem Segmentstoß umlaufend **EPDM-/Schaumstoff-Dichtband 3 × 6 mm** (selbstklebend) zwischen die Wände, danach 6 × M3 festziehen. Außen Fuge mit Silikon nachziehen.
2. **Rückplatten:** ebenfalls Dichtband (2–3 mm) rundum, 6 Schrauben, nichts „flattert“.
3. **Treiber/Tweeter:** Dichtschnur oder Silikon unter der Lippe, nur mit Schrauben anziehen, die sicher greifen (Lochbild vom Treiber übernehmen).
4. **Kabeldurchführungen:** Kabel locker durch Ø10, danach Silikon/Heißkleber **in das Loch** pressen (keine Hohlräume).
5. **Elektronik-Segment** getrennt halten; Lüftungsschlitze nur dort.
6. Innenkanten möglichst rund, kein loses Material im Hub von Membranen; Kabel mit Kabelbinder an der Wand fixieren (klappern sonst).
7. **Kein** Entlüftungsloch in den Lautsprecherkammern (würde zischen).
8. **Dichtigkeitstest:** Kammer verschließen (Treiber/PR ersetzt durch Blindplatten **oder** Membranen eingebaut), Schlauch an ein Kabeldurchführungsloch, mit 20-ml-Spritze Überdruck erzeugen – Druck muss mindestens 10 s stehen. Seifenlauge auf Nähte zeigt Blasen.

## 4 Innenausbau – Reihenfolge (pro Lautsprecherkammer)
1. **Schleifen** (Körnung 120) und **entfetten** (Isopropanol).
2. **Epoxid-Dichtschicht:** laminierfähiges 2K-Epoxid (z. B. L-/Laminierharz) mit Pinsel in 1–2 dünnen Schichten auf alle Innenflächen und Nähte (0,3–0,5 mm). Dichtet den 3D-Druck (Schichtporen) und **versteift** die Wände. Gut lüften, Handschuhe, 24–72 h aushärten lassen. **Nicht** in die Elektronik-Kammer streichen.
3. **Alubutyl (Dämpfung):** Butyl-/Alu-Dämmmatte 1,5–2,5 mm (butylbasiert, keine Bitumenmatte; geruchsärmer) auf die großen freien Flächen: **Rückplatte** (außerhalb des Membran-Hubwegs), **Deckel und Boden**, ca. **60–70 %** der Fläche, nicht bis in die Ecken. Auf entfettete, gut ausgehärtete Epoxidfläche mit der Rolle andrücken. **Nicht** in der Elektronik-Kammer und nicht an warmen Teilen (Bitumen/PLA werden ab ca. 55–60 °C weich).
4. **Dämmung:** **Polyesterwatte (Polyfill)** locker einlegen, ca. **20–40 g pro Liter**, bei 2,4 L also 50–90 g; nicht stopfen, nicht an Treiberrückseite/Magnet oder in den Membranweg. Optional zusätzlich 10–20 mm Akustikvlies an die Wände.
5. **Rippen:** In den langen Paar-Kammern 1 senkrechte Aussteifung bei Bedarf (Teile 2, 3, 5, 6 lassen die Mitte frei); wichtig ist das Epoxid.
6. **Wandstärke** ist 4 mm (Stirnwände 10 mm). Mehr Steifigkeit: Epoxid + Alubutyl + Glasfaser (80–160 g/m²) auf die Rückplatten; ggf. Wandstärke im Skript auf 5–6 mm (`T`) erhöhen (dann Treiberabstände prüfen).
7. **Pinselbare Dämpfungsmasse** (wasserbasiert, „Antidröhn-Farbe“, 1–2 mm) ist eine Alternative zu Alubutyl; **keine lösemittelhaltigen** Produkte (greifen PETG/PLA an, riechen lange). Vorher an einem Probestück testen.

## 5 Innendruck
Bei 200 W und Bass entstehen in einer 2,5-L-Kammer **Innendrücke von 1–3 kPa** (Annahme, Rechnung im Gespräch). Darum: dichte, steife Wände, 6 Schrauben je Stoß, gedichtete und verklebte Treiber, Hochpass im DSP.
