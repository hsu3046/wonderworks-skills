# Buildings and interiors

## Order of work

1. Grey boxes at true size, seen at eye height in the browser.
2. A kit of parts: wall bay, post, beam, rafter, tile, window, door, step, gutter, railing. One mesh each, many instances.
3. Joints and thickness.
4. Large surfaces (see `surfaces.md`), then a first quick bake. Light shows proportion mistakes that grey hides.
5. Wear and clutter.
6. Mesh check, final bake.

Build from code when parts repeat or measurements will change; every number then lives in one table at the top. Model by hand what is irregular and seen from near.

## Why a model looks like clean CG

| Symptom | Cause | Cure |
|---|---|---|
| Paper walls | openings without depth | true thickness: 10–15 cm partition, 20–35 cm outer wall, visible reveals and sills |
| Toy edges | knife-sharp corners | 2–5 mm bevel on wood and metal, 10–20 mm on plaster and stone, normals weighted by face area |
| Parts float or melt together | they only touch | real joinery: the beam sits in the post, the board overlaps, a dark 3–8 mm gap between separate things |
| Ruler-straight | no tolerance | turn 0.2–0.8°, shift 2–6 mm, vary length by 1 %. More looks ruined |
| Printed walls | one tint | vary each board and tile by ± 6 % brightness, broad stains over many parts |
| Empty | nobody lives there | things with a reason: a meter and its pipe, a doormat, a broom, a cable that ends somewhere |
| Flat light | no baked light | bake; it does more than any texture |

The figures are rules of thumb that held in our works.

**Wear has a place.** Rain hits the lowest 40 cm of a wall and greys the wood there. Paint survives under the eaves. Water runs in streaks below sills, screws and gutter ends. Soot sits above a flame, hand grease around a handle, moss at the north foot. Noise that is spread evenly reads as dirt on the lens.

**Clutter needs a story and an end.** Follow every wire, pipe and rope to both ends: loose wire ends and boxes that hang 2 cm off the wall were among our most frequent finds. Put things in groups of uneven size, and leave some surfaces empty.

## Roofs

- Lay tiles as instances along each slope from the eaves up, each course lying on the one below; give the end tile, ridge and verge their own parts. Turn each tile by a degree or less.
- Beyond about 25 m, change to one ribbed surface with a normal map and the same colour.
- Give rafters and boards an underside. Visitors look up.
- Measure the ridge from two or more photographs. A roof that is 5° too flat changes the building more than any texture.

## Façades and thin gaps

- An open gap of a few millimetres shows the sky through the wall and flickers with distance. Put a dark lining behind it.
- Panel joints narrower than a pixel crawl. Close the real gap between 3 and 8 m and draw a line in the shader that keeps its darkness as it gets thinner than a pixel: `smoothstep(h+p/2., h-p/2., d) * clamp(w/p, 0., 1.)`, with `d` the distance to the joint, `w` its width, `p` the size of a pixel, both in metres, and `h = max(p, w) / 2.`.
- Two outlines that miss each other by some centimetres leave slivers. Snap them before the walls are raised.

## Rooms

- Ceiling, skirting, switch, socket, lamp with a flex, curtain with folds: the eye counts these before it looks at furniture.
- Glass blocks the baked sky unless the bake treats it as open; our scripts do that for transmissive materials. Give a pane two sides and a little dirt at the edge. A view through a window needs depth: two or three flat pictures at different distances beat one.
- A dark doorway next to daylight looks like a hole. Give it a faint light at the edge, and let exposure rise by about half a stop as the visitor steps in.
- A flat mirror costs one more drawing of the room. Share one mirrored camera between panes in the same plane, use half resolution, and draw only when the mirror is in view.
- Put the light exactly at the lamp's lens. A centre that is off by a hand's width shows on the wall.

## Signs and lettering

Draw lettering as a texture with 2–4 pixels for each millimetre that the visitor can approach, or as thin geometry. Invent the names (see `layout-and-visit.md`). Check every sign for mirrored text from the visitor's side.

## Mesh check before the long bake

- Faces turned inside out, faces without area, double faces, loose vertices. One place of ours had 19 turned and 9 empty faces among 223,000; each showed as a black patch after the bake.
- Coplanar faces of two objects: they flicker, and the bake turns one of them black. Sink one by 5 mm, or lift it.
- Hollow backs that the route can reach.
- Trees and wires that pierce glass or roofs. Test all vertices, not the bounding box; a bough went half a metre through a pane.
- Scale applied, metres, origin on the floor.

## Export for the browser

- One mesh used 1,000 times must arrive as one InstancedMesh, not as 1,000 nodes: the file format allows sharing, but the loader still makes one draw call for each node. Merging them took one place from 580 to 249 calls.
- Merge the static rest by material and by area, so that rooms out of view can be skipped.
- Look for textures loaded twice under different names; removing 24 to 29 of them saved 300 MB of graphics memory in one place.
