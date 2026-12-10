# Bild-Vorlage für hochwertige Illustrationen (Leonidas)

Diese Texte sind für einen Bildgenerator (z. B. Midjourney, DALL·E, Adobe Firefly) oder für eine Illustratorin oder einen Illustrator gedacht. Die englischen Prompts funktionieren in den meisten Generatoren besser.

## 1. Figur (Charakterbogen, immer gleich verwenden)

**Deutsch:** Leonidas, 7 Jahre alt, blonde, leicht zerzauste Haare mit einem Pony, große blaue Augen, sommersprossige Nase, runde Wangen, schmale Schultern, kleiner, schlanker Körper.

**English (prompt):**
> Leonidas, a 7-year-old boy, tousled blond hair with a fringe, big bright blue eyes, freckles across his nose, rounded cheeks, slim build, gentle expressive face, children's picture book character design, consistent character

## 2. Stil (an jeden Prompt anhängen)

**English (style suffix):**
> soft watercolor and gouache children's book illustration, warm pastel palette, gentle painterly brushstrokes, soft diffused light, cozy and magical atmosphere, detailed background, storybook style, high quality, no text, no watermark

## 3. Trikot-Version (schwarz-gelb, ohne Vereinswappen)

**English (outfit):**
> wearing a black football jersey with yellow trim and the number 7, black shorts with yellow stripes, yellow socks, no club logo

## 4. Szenen (Prompt = Figur + Szene + Stil)

| Seite | Szene | Prompt (English) |
|---|---|---|
| Titel | Leonidas mit Kompass, Ida und Glimmer | Leonidas holding a silver compass with a star engraving, a small hedgehog Ida at his feet, a glowing firefly Glimmer above, misty forest edge at dawn, golden light, [Stil] |
| 1 | Der Junge am Fenster | Sad blond boy sitting at a rainy window in a cozy room, grey autumn light, a small silver compass in the grandfather's hand, the grandfather sitting beside him, [Stil] |
| 2 | Waldrand | Boy at the edge of a misty forest, compass slipping from his hand, sunlight through fog, [Stil] |
| 3 | Verirrt | Lost boy in thick fog between tall pines, a small hedgehog crying at his feet, soft grey-green tones, [Stil] |
| 4 | Der eiskalte Bach | Boy sitting soaking wet on a stone in a cold stream, hedgehog on the bank looking at him kindly, splashes, [Stil] |
| 5 | Das kleine Licht | Dusk in the forest, a glowing firefly Glimmer leads the boy and hedgehog, violet and peach sky, [Stil] |
| 6 | Die wackelige Brücke | Boy hanging onto a rope over a broken wooden bridge above a deep ravine, hedgehog pulling at his sleeve, dramatic but gentle, [Stil] |
| 7 | Die dunkle Höhle | Boy and hedgehog at the entrance of a dark cave, firefly lighting the way, soft blue shadows, [Stil] |
| 8 | Das Rätsel der Eule | Big golden-eyed owl Ferdinand on a branch in a clearing, boy and hedgehog listening, bright green forest, [Stil] |
| 9 | Die Dornenhecke | Boy carefully reaching through a thorny hedge toward a silver compass under a huge old oak, sunbeams, [Stil] |
| 10 | Der Weg nach Hause | Happy boy running into the arms of his mother, grandfather with a thermos, dog Pips barking, hedgehog mother and child reunited, golden sunset, [Stil] |

**Trikot-Szenen:** Bei den Szenen 1, 2, 3 und 9 kannst du den Outfit-Text aus Abschnitt 3 nehmen. Für eigene Bilder im Trikot (Porträt, Dribbeln, Jubel, Kompass) gelten dieselben Regeln.

## 5. Tipps für konsistente Bilder

- Immer dasselbe Figur-Beschreibung und denselben Stil-Suffix verwenden.
- Pro Bild mehrere Versionen erzeugen und die beste auswählen, dann mit dem gewählten Bild als Vorlage weitere Szenen erzeugen (falls der Generator das unterstützt).
- Die fertigen Bilder als PNG mit mindestens 2000 px Breite speichern.
- Für den Druck: Bildrechte und Lizenz des Generators prüfen, bevor du die Bilder verkaufst.

## 6. Einbinden in das Buch

Wenn du die Bilder hast, lege sie in `bilder/` mit den Namen `cover.png` und `seite-01.png` bis `seite-10.png`. Dann muss in `bilder/erstellen.py` nur noch die Endung von `.svg` auf `.png` geändert werden, und das Buch wird neu erzeugt.
