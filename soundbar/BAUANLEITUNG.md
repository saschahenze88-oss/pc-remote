# Bauanleitung AURA – Schritt für Schritt

Vorher lesen: `HARDWARE.md` (alle Teile), `electronics/VERKABELUNG.md` (Kabel), `AKUSTIK.md` (Dichtheit/Dämmung), `DRUCKPLAN.md` (Druck).
Zeit: ca. 3 Wochen Druck + 2–3 Wochenenden Aufbau. Alles **zuerst am Teil 2 (Paar) als Probe** testen.

## Schritt 0 – Maße prüfen
Wenn die Lautsprecher da sind: mit Messschieber **Rahmen-Ø, Ausschnitt, Lochkreis, Tiefe** prüfen. Abweichungen oben in `cad/soundbar.py` (`BB`, `BB_PCD`, `TW`, `PR_CUT`, `BOARD`) ändern, `python3 soundbar.py` neu starten. Dann erst alles drucken.

## Schritt 1 – Drucken
Nach `DRUCKPLAN.md`. Gehäuse mit Front nach unten, Atmos-Ringe (Teil 1 + 5) mit Stützen.

## Schritt 2 – Nacharbeiten
Brim entfernen, Stützen am Atmos-Ring weg, Kanten (Schleifpapier 240), Fugen innen glätten, Löcher mit 3-mm-Bohrer nachziehen. Alle Durchbrüche (Ø10 Kabel, Ø4,0 Einsatzlöcher) von Fäden befreien.

## Schritt 3 – Gewindeeinsätze einschmelzen
Lötkolben mit Einsatz-Aufsatz, **200–230 °C**. Einsatz aufsetzen, senkrecht eindrücken, bis bündig (≈ 3–5 s), nicht nachdrehen.
- **Rückplatten-Pfosten:** 6 Stück je Gehäuse, M3 × 5,7 (Loch 8,5 mm).
- **Treiber-Befestigung:** 4 je Breitband (8 × 4), M3 × 4. Löcher liegen im Boden der Lippe (4-fach 45° versetzt).
- **Teil 4:** 4 Sockel für die Montageplatte (M3 × 5,7).
Test: M3-Schraube einschrauben – sie muss leichtgängig fest sitzen.

## Schritt 4 – Innen versiegeln (Epoxid)
Nur die **Lautsprecherkammern** (Teil 1, 2, 4, 5). Innen anschleifen (120), entstauben, **Epoxid dünn mit Pinsel** auf alle Innenflächen und Kanten (Nähte und Ecken doppelt), 24 h härten, 2. Anstrich. Einsatzlöcher mit Klebeband abdecken. **Nicht** in Teil 4.

## Schritt 5 – Alubutyl
Auf **Decke, Boden (nicht auf die Membran-Öffnung) und Rückplatte** jeder Lautsprecherkammer aufkleben (ca. 60 % der Fläche, fest andrücken, Rolle). Nicht auf Wände mit Kabellöchern und nicht in Teil 4. Mit Heißluft leicht erwärmen, damit es haftet.

## Schritt 6 – Treiber verdrahten und einbauen
1. **Zuerst löten**: Treiber-Anschlüsse mit Kabel nach `VERKABELUNG.md` (Reihenschaltung 2 Treiber je Zweig). Kabel vorher ca. 5 cm länger lassen.
2. Dichtband (3 × 6 mm) in die Lippe kleben, Treiber von vorne in die Tasche setzen, mit **M3 × 8** (4 Stück) in die Einsätze schrauben (Kreuzmuster).
3. Hochtöner (Teil 4) mit Blechschrauben (Lochbild messen, vorbohren 2,2 mm).
4. Kabel durch die Ø10-Löcher führen und **mit Silikon vollständig verschließen**, 24 h härten lassen.
5. Kupfer-Gitter einsetzen: je 4 Punkte VHB-Band oder Heißkleber auf dem Rahmen, Spitze nach vorn.

## Schritt 7 – Teile verbinden
Von Teil 1 nach rechts (4 Stöße): EPDM-Dichtband auf die Stoßfläche, **M3 × 12** von der linken Kammer aus durch beide Wände, **M3-Mutter** in das Sechskant-Fach des rechten Teils. 6 Schrauben je Stoß, über Kreuz anziehen. Kabel vorher durchführen.

## Schritt 8 – Passivmembranen
Im Boden jeder Paar-Kammer (Teile 2 und 4): Membran von unten auflegen, Dichtband unter den Flansch, mit M4 × 16 (Löcher nach Datenblatt bohren) und Mutter + Scheibe verschrauben. **Gummifüße (12 mm)** unten, damit die Membran frei bleibt. Bewegung von Hand (federnd, ohne Streifen) prüfen.

## Schritt 9 – Füllwatte und Rückplatten
Füllwatte locker in jede Kammer (100–150 g), nicht gegen Membran/Treiber drücken. EPDM-Dichtband auf den Rahmen, Rückplatte mit **6 × M3 × 8** (nur handfest, nicht überdrehen!).

## Schritt 10 – Elektronik (Teil 4)
1. Montageplatte auf die 4 Sockel (M3 × 6). 2. KABD-4100 mit M3 + Abstandshülsen auf die Platte. 3. Regal mit ARC-Modul einlegen (HDMI-Buchse an den Ausschnitt der Rückplatte). 4. **Versorgung nach `VERKABELUNG.md` § 3** (Buchse, Schalter, Sicherung 10 A, DC-DC-Wandler). 5. Signal: ARC → AUX → J5. 6. LED-Streifen in die Rille, Status-LED, Regler.
7. **Erst messen** (Multimeter): 36 V an der Buchse, 5 V am Wandler, kein Kurzschluss an den Lautsprecherklemmen.
8. **DSP programmieren** (SigmaStudio, Filter laut `ELEKTRONIK.md`): Breitband Hochpass 65–70 Hz LR 24 dB, Hochtöner Hochpass 3 kHz, Limiter.
9. Rückplatte Teil 4 anschrauben (offen lassen für Lüftung).

## Schritt 11 – Test
Erst leise (Pegel −30 dB) mit Testton und Musik, auf Klappern/Zischen hören. Dichtheit: Finger in die Kabelstelle, Konus langsam bewegen. Messen (Handy-App, optional): Abstimmfrequenz der Membran 60–75 Hz; Zusatzgewicht an der Membran senkt sie. Dann Lautstärke steigern.

## Schritt 12 – Wand
**Alu-Hängeschiene** an die Wand dübeln (Wasserwaage, ≥ 6 Punkte). Gegenschiene mit **M4 × 12** und großen Scheiben an die 10 Löcher der Rückplatten (Silikon um die Schrauben). Bar einhängen. Kabel (36 V) hinter dem Fernseher nach unten führen.

## Schritt 13 – Feinschliff
Gummifüße, Kupfer-Gitter prüfen, LED-Helligkeit. Letzter Test mit Film (ARC einschalten am TV: „HDMI-ARC" / „Digital Audio: PCM").

## Bekannte Grenzen
Kein Dolby-Atmos-Decoder (nur Stereo-/PCM), kein eARC, kein HDMI-Durchschleifen. Atmos-Effekt = Deckenreflexion der 2 oberen Lautsprecher.
