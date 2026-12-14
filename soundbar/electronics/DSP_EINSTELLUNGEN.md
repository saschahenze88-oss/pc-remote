# DSP (ADAU1701 im KABD-4100) – Signalfluss und Startwerte

Programmierung: **SigmaStudio** (gratis, Windows) mit Programmierstecker ICP1/KPX (oder USBi-Clone), Anleitung von Dayton: [SigmaStudio-Guide (PDF)](https://www.daytonaudio.com/images/resources/sigmastudio-programming-for-the-dayton-audio-kabd-series-of-amplifiers-v1.pdf), Handbuch: [KABD-4100 (PDF)](https://www.daytonaudio.com/images/resources/325-434--dayton-audio-kabd-4100-user-manual-v1.pdf). Laut Dayton: Bluetooth läuft über I²S (SigmaStudio-Eingang 4/5), der analoge Eingang (Stecker J5) an ADC 0/1.
Alle Werte unten sind **Startwerte aus Rechnung/Erfahrung, nicht gemessen** – nach dem Aufbau mit Messmikrofon/Handy-App verfeinern.

## Signalfluss
```
Bluetooth (I²S) ─┐
                 ├─► Eingangswahl/Mix ─► Lautstärke (Master) ─► Parametrischer EQ (Raum)
AUX/ARC (J5)  ───┘                                               │
                              ┌──────────────────────────────────┴───────────────────────────┐
                              ▼                                                              ▼
              Breitband-Pfad (L und R)                                          Hochtöner-Pfad (L und R)
   Hochpass 65 Hz Linkwitz-Riley 24 dB                              Hochpass 3 kHz Linkwitz-Riley 24 dB
   EQ (Bass-Anhebung optional)                                      Pegel −8 dB (Startwert)
   Limiter                                                          Limiter
              ▼                                                              ▼
        CH1 (links) / CH2 (rechts)                                    CH3 (links) / CH4 (rechts)
```

## Filter (Startwerte)
| Block | Wert | Begründung |
|---|---|---|
| Breitband Hochpass | **65 Hz, Linkwitz-Riley 24 dB/Okt.** | schützt die Treiber (ND91-8: Fs ≈ 70 Hz) unterhalb der Passivmembran-Abstimmung (ca. 63–75 Hz, siehe `AKUSTIK.md`); nach der Messung 55–80 Hz |
| Breitband Tiefpass | **keiner** | Breitbänder spielen bis ca. 17 kHz; die Hochtöner ergänzen oben |
| Hochtöner Hochpass | **3 kHz, Linkwitz-Riley 24 dB/Okt.** | ND25FA-4 ist ein 1"-Soft-Dome; Weiche gegen Überlastung |
| Hochtöner Pegel | **−8 dB** (Bereich −6…−10 dB) | Hochtöner sind empfindlicher als Breitbänder (nach Gehör/Messung) |
| Laufzeit (Delay) | zunächst 0; Tweeter ggf. 0,05–0,15 ms später | Einbautiefe unterschiedlich, per Messung |
| EQ Raum | 3–5 parametrische Bänder nach Messung | nicht vorher festlegen |
| Bass-Anhebung | optional +2…+3 dB bei 80–100 Hz | nur wenn Passivmembran-Bass dünn ist; Limiter einhalten |

## Schutz (Limiter) – wichtig, weil du „Dampf" willst
- **Breitband (CH1/CH2):** je 4 Treiber in Reihen-/Parallelschaltung = **8 Ω**; ND91-8 verträgt 30 W RMS je Stück, also bis 120 W je Kanal. Das Board liefert an 8 Ω weniger als 100 W (grobe Rechnung bei 36 V: ca. 60–70 W). Limiter so einstellen, dass am Ausgang bei Sinus **nicht mehr als ca. 24 V AC (≈ 72 W an 8 Ω)** anliegen (Multimeter AC an den Klemmen, Testton 1 kHz).
- **Hochtöner (CH3/CH4):** Belastbarkeit des ND25FA-4 im Datenblatt prüfen (hier **nicht belegt**). Bis dahin Limiter bei **6 V AC (≈ 9 W an 4 Ω)**.
- **Lautstärke-Anschlag** im DSP setzen, damit der Poti/Handy nie das Maximum fährt.
- Eingang nicht übersteuern: ARC-Adapter liefert Line-Pegel, im DSP Eingangsverstärkung auf 0 dB, Master auf ca. −6 dB lassen.

## Messung und Feintuning (ca. 1 Stunde)
1. Handy-App oder Messmikrofon (z. B. UMIK-1) + REW (gratis). Mikro 2–3 m vor der Bar, Höhe Ohr.
2. Frequenzgang messen ohne EQ → Raummoden nicht „wegregeln", nur breite Anhebungen/Senken.
3. Abstimmfrequenz der Passivmembran: Impedanzminimum bzw. Pegelabfall; Hochpass 10 % über fb legen.
4. Tweeter-Pegel nach Gehör ändern, bis Stimmen natürlich sind.
5. Testton 1 kHz bei steigender Lautstärke: bei Verzerrung/Zischen/Klappern sofort stoppen (Leckage, siehe `AKUSTIK.md`).
6. Fertiges Programm im Board speichern („Write to EEPROM"/Self-boot), sonst ist nach dem Ausschalten alles weg.
