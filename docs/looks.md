# Look / art-history engine

Looks use the same scene's character, motion, wardrobe, and weather when the required runtime asset pack is available. Material looks change shading; painted looks are procedural approximations inspired by historical pigments, tonal structure, marks, and supports. They are not certified reconstructions of the techniques or visual results of historic artworks. Without the binary mesh pack, actual rendered character comparisons remain unavailable. See [Studio quality and references](studio-quality.md).

Machine-readable notes live in `schema/looks.json`.

## Study

- `photoreal` — PBR skin, eyes, hair, and cloth under studio or daylight
- `ecorche` — academic écorché: ivory bone, crimson muscle, warm fat, landmark accents, raking studio light

## Classical sculpture

- `sculpture_marble` — warm ivory marble, museum daylight
- `sculpture_bronze` — cast bronze with green-brown patina

## Ecclesiastical / church art (教会美術)

- `byzantine_icon` — egg tempera on a gessoed panel. Gold leaf is laid over red bole and burnished. Flesh is built dark to light: olive sankir, yellow-ochre vokhreniye, then drawn ozhyvki lights. Drapery is linear. Chrysography lays thin gold on lit folds. The ground is gold, not atmosphere. Alias: `sacred`, `icon`.
- `byzantine_mosaic` — Ravenna and Hagia Sophia. Gold-leaf tesserae and colored smalti (cobalt, copper red, copper green) set at a slight angle in lime mortar. Alias: `mosaic`.
- `fresco` — buon fresco on lime intonaco, as at the Scrovegni Chapel. Sinopia underdrawing, terre-verte verdaccio, yellow ochre, umber, lime white. Azurite and lead white belong to a secco and stay out of the wet plaster. Giornata seams and plaster grain remain visible. Alias: `church`.
- `stained_glass` — Gothic pot-metal glass: Chartres cobalt, copper ruby, silver-stain yellow, iron green, flesh grisaille, H-section lead cames, transmitted light. Alias: `glass`.

## Renaissance

- `renaissance_sanguine` — Michelangelo’s Sistine studies: hematite red chalk on beige laid paper, diagonal bracelet hatching, reserved paper lights
- `renaissance_sfumato` — Leonardo: soft transitions, umber warmth, no hard contour

## Baroque

- `baroque` — Caravaggio tenebrism: one hard source, bone-black ground, lead white, vermilion, ochre, red lake. Most of the field stays in shadow. Alias: `oil`.

## Later painting and drawing

- `ukiyoe` — nishiki-e: sumi keyblock, ai, beni, orpiment, bokashi, sized kozo washi
- `impressionism` — broken color, high key, violet shadows, linen tooth
- `pointillism` — Seurat divisionism: separated complementaries and optical mixture
- `watercolor` — transparent wash, reserved paper whites, edge blooms
- `dessin_graphite` / `dessin_charcoal` — laid paper, contour, graded hatch. Aliases: `sketch`, `dessin`.
- `illustration` — modern cel bands and ink contour

Church presets: `presets/church_fresco.json`, `presets/byzantine_icon.json`, `presets/byzantine_mosaic.json`, `presets/stained_glass.json`.
