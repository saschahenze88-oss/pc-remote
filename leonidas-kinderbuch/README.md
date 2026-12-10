# Leonidas und der Kompass im Nebelwald – Projektordner

| Datei | Inhalt |
|---|---|
| `01-geschichte.md` | Die komplette Geschichte in 10 Kapiteln (Quelle für alle Texte) |
| `02-marketing.md` | Marketing-Paket: Klappentext, Shop-Text, Preise, Social Media, Newsletter, Presse, 90-Tage-Plan, Checkliste |
| `03-buch.html` | Das Buch zum Lesen im Browser (Bild + Text pro Seite, druckbar) |
| `bilder/cover.svg` | Titelbild |
| `bilder/seite-01.svg` bis `seite-10.svg` | Illustrationen zu den Kapiteln 1 bis 10 |
| `bilder/erstellen.py` | Skript, das Bilder und `03-buch.html` neu erzeugt |

**Ändern:** Text in `01-geschichte.md` anpassen, dann im Ordner ausführen:
`python3 bilder/erstellen.py` (aktualisiert `03-buch.html`; die Bilder werden dabei mit neu erzeugt).

**Hinweis:** Die Illustrationen sind Vektorgrafiken aus Code (weicher Pastellstil). Für einen Druck lohnt sich eine Überarbeitung durch eine Illustratorin oder einen Illustrator.
