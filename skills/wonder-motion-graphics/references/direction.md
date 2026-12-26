# Direction: idea, script, frames

## One idea

A good idea for a short film is an event with a consequence, shown by one thing the viewer can follow. Three ways to find it:

- **Take the word literally.** "Everybody falls for it" becomes a row of falling tiles.
- **Let the material tell it.** A bakery logo rises; a bank's number is counted by its own digits.
- **Start from the last picture** and ask what must happen just before it.

Write five sentences, drop the first two (everyone has those), and draw the best two as stills.

| Length | Room for |
| --- | --- |
| 5–8 s | One event, one turn, one line |
| 10–15 s | Set-up, two steps, turn, line |
| 20–30 s | Three scenes that hand one object on, then the line |

## Script

Lines of two to six words, one on screen at a time. Read them without the picture: they should still make sense. Then read the last line alone, as it will be quoted, and check idioms with care: "shown the door" means thrown out. With sound off the film must still work, so nothing important is only spoken.

Films with numbers: find the figure in the original publication, show the unit and what it is a share of, draw lengths in true proportion, and mark invented figures "demo data" in the picture.

## Beat sheet

| Beat | Time | Picture | Sound | Words |
| --- | --- | --- | --- | --- |
| 0 | 0.0 | 9,999 stands; a small 1 looks in from above | soft bed | |
| 2 3 4 5 | 1.0–2.5 | the 1 lands on a digit each beat, the column turns to 0 | a hit each, climbing | |
| 7 | 3.5 | it lands as the first digit of 10,000 | thud, chord | |
| 8, 9 | 4.0 | everything rests | small ticks | All it took / was one more. |
| 10–15 | 5.0 | the next 1 looks in, pulls up to jump | swing | hold |

This is `assets/example_film.py`. Frames in a beat:

| fps | 80 BPM | 90 | 96 | 100 | 120 | 150 |
| --- | --- | --- | --- | --- | --- | --- |
| 24 | 18 | 16 | 15 | | 12 | |
| 30 | | 20 | | 18 | 15 | 12 |
| 60 | 45 | 40 | | 36 | 30 | 24 |

Leave the empty ones: hits would drift against the picture. Quiet beats make the loud one loud.

Choose 24 fps for a cinematic 3D look, 30 for ordinary social clips, 60 for fast flat graphics and screens.

## Style frames

Make the opening, the turn and the end at full size. Test each: at 200 pixels there is one clear shape, in grey there is contrast, and without words it still says something. The first frame is the cover in many feeds, so it is never empty or black.

## Away from the generic look

Generated films look alike because each choice is the most likely one. Change at least four of these on purpose:

| Expected | Instead |
| --- | --- |
| Words centered in the middle | Baseline near an edge; letters so large that the frame cuts them; words that stand on an object |
| Purple to blue gradient on black | Flat colors from one real thing (a ticket, a fruit, a stamp): paper, ink, one hot color |
| Everything fades in and floats up | Drop, turn over, unroll, be pushed, be cut out, be revealed by what passes in front |
| Glowing particles and grids in space | One object with weight, a shadow and a rough edge |
| Every element arrives the same way | One way of moving for each character: heavy, nervous, lazy |
| Even spacing, similar sizes | One huge thing, one tiny thing, an empty third of the frame |
| Glass cards | Material you could touch: paper, enamel, rubber, thread |
| Logo grows out of a flash | Logo assembled from the parts the film was about |
| Same tempo from start to end | A stop just before the hit |

Do not swap one uniform for another: several films for one client may share type and color, but if breadth is wanted, change the technique and not only the palette.

## Color

Choose the ground first, since it fills most of the frame, then ink, then the hero color, then one or two helpers. Give each a job and keep it. Check pairs that touch: orange on orange and pink on pink have both slipped through in our work because each looked fine alone. Mix in linear light (`k.blend`); a mix of display values turns muddy in the middle. Reds and pinks in soft round shapes soon look like flesh; move toward gold or blue if that is not wanted.

## Learning from a reference film

Measure instead of admiring: cut points, length of holds, how many things move together, size of the letters, how the light and the ground change. In the reference films we measured, first movement starts within a second, a small part of one scene becomes the material of the next, light and dark scenes alternate, and the last two seconds belong to a single thing. Take the structure, never pictures, words or music.

## What code does well

Very well: letters, logos, numbers, exact repetition, patterns, transformations, simple solids with good light. With effort: water, clouds, glass, cloth. Badly: faces, hands, acting, rich music. Write the script around the first group, or plan footage for the last.
