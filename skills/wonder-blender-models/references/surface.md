# Surface: reduce, unwrap, bake, project

What the options of `reduce_and_bake.py` and `project_views.py` do, and what each fault means. `B` as in `SKILL.md`.

## Reduce

- Spend triangles where eyes and bending are: face, hands, outline, joints. `--region NAME SHAPE KEEP TEXTURE` with KEEP 1.5–2 does it. A head with KEEP 1.6 took over half the budget of our squirrel; read the count that the script prints, and lower KEEP when the body turns angular.
- The report gives the distance to the dense mesh. For a person of 1.76 m at 24,000 triangles it was 0.17 mm on average and 1.5 mm at worst; at 4,000 triangles 0.9 mm. A worst value beyond 1 % of the height means that a thin part collapsed. Find it in the `clay` row.
- **Many loose thin pieces** (planks, leaves, roof tiles) hardly go below a quarter of their triangles without holes. Rebuild such a model from boxes, or accept the count.
- Fingers, lips, eyelids and open hems break first. Protect them with a region.

## Unwrap

Good charts are few, large and flat; hundreds of small ones waste space and bleed at small sizes. The script went from 194 to 53 for a person and from 91 to 31 for an animal.

- `--one-chart head` gives a head one chart with the cut down its back. No seam crosses the face, and it can be painted by hand.
- TEXTURE 1.5–2 for head and hands. More starves the clothes.
- Read the `uv` row: equal squares everywhere, larger where you allowed less. Slanted squares mean stretch.
- **A chart that closes on itself**, such as a sleeve tube, can collapse to a point. The whole sleeve then has one flat colour, seen only from below or with raised arms. The script tests each chart for this and falls back; still look from below.
- Filled area of 40–70 % is normal. Below 35 % raise the picture size or move seams.

## Bake

- The start distance of the rays (cage) follows from the measured distance between the surfaces. Too short: black or grey spots. Too long: rays hit the neighbour, so a sleeve appears on the ribs. Change `--reach` before `--cage`.
- Misses below 0.3 % are filled from around. More means that the meshes do not lie on each other.
- Where shin and instep or arm and chest nearly touch, normals turn inside out. The script flattens them; the number should stay below 1 %.
- Bake shade (`--shade`) into its own channel, never into the colour.
- Colour is sRGB, all others are data. Normal maps are for +Y up, as glTF wants.
- Check at the size of delivery. 2048 often looks like 1024 at the real camera distance and costs four times the memory.

## Paint from pictures

`project_views.py` is for a drawing that is better than the baked colour: blurred face, muddy pattern, lost knit and seams.

- Pictures: flat light, plain mid-grey background, one figure each, nothing cut off. A transparent background is safest; white shoes on a white floor vanish.
- The pose must match. Compare first with `turnaround.py --compare front=sheet.png@0/4`. Parts that land beside the drawn figure are skipped, but an arm in another pose still paints the hip.
- So paint part by part with `--only REGION`; the baked texture stays elsewhere.
- **For a face, do not mix front and side.** Eyes never sit at the same height in two drawings, and the white of one eye lands on the cheek. First front and back on the whole head, then the side view only behind the cheeks:
  ```sh
  B/project_views.py -- near.glb --out p1.glb --view front=f.png --view back=b.png --only box:-.25,-.3,1.5,.25,.3,1.85
  B/project_views.py -- p1.glb --out p2.glb --view left=l.png --only box:.02,-.04,1.5,.25,.3,1.85
  ```
- A fifth to a third of a body is in no picture: armpits, inner legs, soles. Use `--keep-old`, or let colours flow in from around.
- Use `--one-scale` when an arm differs, so that the width is not fitted to the wrong outline.
- To test a setup, make a sheet from the model itself (`--rows flat --views front,left,back,right`) and project it back. Ours returned within 1 of 255, from below within 5.

## Repair

Repair in a script that works on the pictures and a position map, so that the next build repeats it.

- Choose places by region in space, or by chart, not by colour.
- Bright specks near outlines: replace what differs strongly from a 5-pixel median, but never on a face, where they are highlights and teeth.
- Stripes and marks: paint them from the position map, across seams.
- Always extend colour beyond chart edges, as the script does.

## Symptoms

| You see | Cause | Do |
|---|---|---|
| Thin dark lines along seams from afar | No colour beyond the chart edge, or data picture scaled with a sharp filter | Fill the picture; keep 4 px or more between charts |
| Steps in the light at every seam | Normals recomputed after points were split at seams | Keep the stored normals or join the points first |
| One part in one flat colour | Chart collapsed | `uv` row from below; unwrap that part with a cut along the inside |
| Patch of another colour | Ray hit the wrong layer | Shorter `--reach`, or bake the layers apart |
| Dark stain on instep, armpit, neck | Inverted relief, or shade of the rest pose | Flatten there; lighten the shade |
| Face blurred, body sharp | Even texel density | TEXTURE 2 for the head |
| Blocks on smooth skin or paint | Normal map packed too hard | `--normal-quality 90` in `pack_glb.mjs` |
| Shine crawls on black hair | Very dark texels with low roughness | Roughness above 0.6 there |
