# People and crowds

For figures who sit, stand and look, not for a hero. Counts, times and faults come from an audience of ten invented people in two poses each, built in December 2026; other values are rules of thumb.

## Where bodies come from

**MakeHuman through MPFB**, an add-on for Blender, was the best free source we found. It gives one topology for all bodies, so weights, blink and layout made once fit everybody.

- Licences, checked in December 2026: the add-on is GPL-3.0-or-later, bodies exported with it are CC0. Read its page again before you publish.
- Clothes, hair and poses come in packs on files.makehumancommunity.org. Each pack lists its licence. **Do not trust the list alone:** four hair styles were listed as CC0 while the header inside the file said AGPL3. Open every `.mhclo`, `.obj` and `.json` that you use, search for "license" and leave out what contradicts itself.
- Leave out clothes that carry a logo.
- Keep a notice with file, author, licence, date and checksum. Raw packs (640 MB in our case) stay out of the repository.

Install the add-on into a separate folder with `BLENDER_USER_RESOURCES=<folder>`, so that your scripts do not change the user's own Blender. Its services (`HumanService`, `TargetService`) can be called from a script: create the body, set age, weight and proportions as targets, add the `default` rig, then clothes. Names change between versions, so list them before you write the script.

Generated or scanned people are possible too, but every one brings another topology and another set of faults. Never use the likeness of a real person without consent.

## From body to audience

1. **Cast.** Write a table: age, build, height, skin, hair, clothes, colours. Ten bodies in two poses gave twenty faces, and with own colours for each seat nobody noticed repeats.
2. **Pose** by rotations from rest; the same values then fit short and tall bodies. Put hands on thighs and feet on the floor with two-bone inverse kinematics afterwards, because proportions differ.
3. **Seat.** Move the pelvis until the thighs touch the chair. Show the light from behind: hovering is visible at once.
4. **Clothes.** Skinned cloth stretches over a bent hip. Run a short cloth simulation from rest to pose, and keep the result as mesh.
5. **Remove what is hidden**: skin under cloth, inner layers. Then reduce.
6. **Bake** shade into the texture or per point: eye sockets, under the chin, between arm and body, lap.
7. **Three levels** by distance. A seated person had about 14,000 triangles up to 2.4 m, 5,600 up to 6 m and 1,900 beyond, with a third of them in the head. Standing figures with a rig had 19,000 and 3,900; the change at 3 m was not noticeable.

## Faces

People forgive a simple coat and see every fault in a face. Render all faces from the front at near and middle distance after each build and look at them one by one.

| You see | Cause | Do |
|---|---|---|
| Lips and lower lids like saw teeth from some metres away | Reduction ate the border between two colours | Keep the points on lip line and lid at the near and middle level |
| Angry or startled look | Inner ends of the eyebrows too low, too dark | Lift them, lighten, draw hairs along the arch |
| Dark, sunken eyes | Shade baked at full strength into the socket | A third of the strength there, and keep it reddish |
| Hair like a cap | One even colour, hard border on the forehead | Strands in the picture, soft transition at the hairline, a few loose tufts |
| White hair glows | Colour near 1 | Stay below 0.75; darker roots |
| Fingers like wires | Reduction pulled thin parts together | Push the points outwards by 1–2 mm at the lower levels, or keep more |
| Black holes at a skirt hem | A step removed triangles | Count triangles after each step to find which one; guessing cost us three attempts |
| Skin showing through collar and cuffs | Cloth and body reduced independently | Remove hidden skin with a margin, push the rest inwards |
| A handkerchief or badge draws the eye | Brightest spot of the picture | Mute it |

## Small movement

Stiff people look like dolls, even far away. All of this ran in the vertex shader from one clock and a random number per person, and raised the load on the graphics card by 1–5 %:

- **Breath:** chest and shoulders by 5 mm, one breath in 3–4 s.
- **Blink:** every 3–7 s, about 0.15 s, as a morph of the lids.
- **Head:** choose a new direction every 7–14 s, move there in 0.9 s, hold. Cube the random number, so that most turns are small and few are large. A steady sway looks like seaweed.
- **Weight:** the trunk leans or shifts by up to 3 cm every 13–25 s, within 2 s.
- **Attention:** when something happens, most heads turn to it, each with its own delay. This does more than all the rest.
- Every person has an own phase and speed. Two that blink together are noticed.
- Leave arms and legs still unless you have real motion for them.
- Honour `prefers-reduced-motion`: keep breath, drop the rest.

## Drawing many

Instance people who share a body. Give each instance position, turn, colours and phase. Pick the level by distance and move people between the lists only when the camera has moved. With WebGPU, count the vertex buffers: the standard limit is 8, and every attribute in its own buffer uses one, so pack small values together.

A person far away is an outline and two colours. Vary height, hair and jacket first; detail comes last.
