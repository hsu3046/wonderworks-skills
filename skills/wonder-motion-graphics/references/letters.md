# Letters

## Outlines, not text boxes

`k.layout()` gives each letter as its own outline with its place on the line, so that letters can fall, turn and be cut. `c.text()` draws the same outlines in one go. `k.bend(outline, move)` changes the shape itself: `move(x, y)` gives each point its new place, so letters can swell, melt or be pressed flat. Positions come from the font's own kerning through uharfbuzz; without that package "AV" and "To" stand visibly apart (a fifth too wide in one heavy condensed face we measured), and Arabic, Indic and Thai come out wrong.

- **Center by ink, not by advance.** A 1 or a J has unequal space on its sides. `k.ink()` returns the visible box.
- **Large type is set tighter:** tracking −0.01 to −0.03 above a tenth of the frame's height, 0 for text, +0.05 to +0.12 for small capitals.
- **Variable fonts:** `k.Font("Face.ttf", wght=700)`. Their strokes overlap; the kit joins them. If you extract outlines another way, join them before you give them thickness or a line, or inner edges appear.
- Animating weight changes every width. Fix the position of each letter from the heaviest state, or the line trembles.
- **Numbers that count:** give every digit a cell as wide as the widest one and center the digit in it. A counter whose width breathes cannot be read. Let the last digit slow down over at least 0.5 s and stop exactly.

## Reading

| | Rule of thumb |
| --- | --- |
| Smallest text | 4 % of the frame's shorter side; 5 to 6 % for phones |
| Main line | 10 to 20 %, or so large that it is a picture |
| Time | Read it aloud twice, or 0.35 s a word plus 0.7 s, whichever is longer. Count from the moment the last letter rests |
| Final line, name, address | At least 2 s |
| Contrast | 4.5 : 1 against the actual ground behind it, 3 : 1 for very large type |
| Line | Up to about 28 Latin or 14 Korean characters, two lines at most |

In one of our films a final line held for 0.9 s was too short; six beats were right.

Words over a busy picture need a quiet place in the picture itself: darken or empty that area while the line stands, keep the action elsewhere.  Nothing important crosses the letters, and letters do not cover a face.

## Movement for words

Match the move to the meaning and to the reading order.

- Rise from behind an edge, letter by letter, 0.02 s apart: quiet and clear (`assets/example_film.py`).
- Turn over on a reel or a flap: change, counting, choice.
- Fall and pile up: weight, too much.
- Be drawn as one line (`k.trim`): handwriting, routes, neon.
- Be cut, folded, sewn, stamped: the material is the message.

Each letter's legible state comes before its trick or after it, never during. Whole words read faster than single letters, so for long lines move words.

## Letters as objects

For depth, join the outline, thicken it, and give the edge a small round (1 to 3 % of the height) that can catch light. Thick strokes close the holes of e, a and s: use a lighter cut, or offset the outline less there. Keep descenders in the clear: a q whose tail sank into its pedestal became an a. In Blender a text object takes the font file and does this without a shader; use a scene shot.

## Korean, Japanese, Chinese and others

- Choose a face made for the script and test the exact words. `film.py` stops and names the missing letters; other tools print empty boxes.
- Korean syllable blocks look larger and denser than Latin at the same size. Beside Latin set them at about 92 to 95 %, line height 1.3 or more, tracking −0.02 to −0.04.
- Break Korean lines between words, never inside one. Japanese and Chinese may break almost anywhere, but not before 、。」 or a small kana.
- Move syllable blocks or words. Taking a block apart into its letters is a strong effect, and it hides the word until it is whole again.
- Arabic letters join: animate words, or reveal with a mask from right to left.
- Give Japanese text a Japanese face and Chinese a Chinese one. A shared fallback shows the wrong form of the same character.
- Let a native reader check short lines.

## Licenses

A film shows pictures of letters, but you still need a font license that covers video or broadcast, and the right to hand over the font file if you deliver sources. Fonts under the SIL Open Font License can be used in films, bundled and changed; keep the license text with the file and do not sell the font alone. Fonts that come with an operating system may be limited to that machine: read their terms. Name the faces and licenses in the report. Do not put font files into the delivery unless the license allows it.

## When it looks wrong

| You see | Cause | Do |
| --- | --- | --- |
| Letters after a space are wrong or on top of each other | The library left out empty outlines, so names and shapes no longer match | Ask for one outline at a time |
| Boxes instead of letters | The face lacks the script | Another face; check glyph 0 |
| Edges crawl in slow moves | Positions snap to pixels, or hinting is on | No hinting, positions with fractions |
| Ink disappears on one ground | Words cross fields of different color | Split the color at the edge with `clip`, or move the words |
