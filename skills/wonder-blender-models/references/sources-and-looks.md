# Sources and looks

Numbers come from our own works in 2026 unless marked as a rule of thumb.

## Choose a source

| Subject | Best start | Why |
|---|---|---|
| Invented character, animal, organic prop | Image-to-3D from four views | Shape and colour in one go; everything else is repaired |
| Vehicle, product, furniture, tool | Curves and scripts | Generators round off edges and guess panel gaps. See `hard-surfaces.md` |
| Ordinary people, a crowd | MakeHuman/MPFB bodies | Correct anatomy, one topology, clear licence. See `people.md` |
| Real object at hand | Scan | Same clean-up as a generated mesh; remove baked light first |
| Simple stylised prop | Primitives in code | Lighter and sharper than any reduced mesh |

Ask an image-to-3D service for 300,000–400,000 faces with colour. More does not survive reduction; much less leaves nothing to bake.

## Four views that give a good mesh

Repair faults in the pictures, because the generator copies them. The `wonder-tripo-higgsfield` skill holds prompts if it is installed. The conditions:

- Front, left, back, right at one scale, no perspective, eyes and feet at the same heights in all of them.
- A-pose: arms about 45 degrees down, background visible between arm and body, between the legs, between the fingers. An animal stands with clear gaps between all legs. Where no gap is drawn, the mesh is fused.
- Flat, even light. A shadow in the picture becomes brown paint in the armpit.
- Plain grey background, no text, no logo, no floor shadow.
- The bare body: no scarf, bag, straps, cape, membrane, tail or held object.
- Mirror the left view to get the right one. Two drawn sides never agree, and the mesh averages them.

## What generators do badly

| Part | What you get | Do instead |
|---|---|---|
| Eyes | Iris embossed as a ring, uneven eyeballs, painted highlights | Push the sculpted ball back into the head and set a sphere of your own in front of it; eyelid from the colour of the skin around it |
| Mouth | Teeth as one blurred lump, open edges inside | Closed mouth in the sheet. For one that opens: a dark cavity, teeth and tongue as own parts, a jaw bone |
| Fingers | Fused, a second thumb, a loose tip | Fingers apart in the sheet. Otherwise make one good hand alone from its own picture and join it at the cuff |
| Hand with an object | Fingers sunk into it | Give the generator a picture of the hand around a plain bar of the right thickness, then cut the bar out |
| Scarf, straps, cape, tail, wings | Fused to the skin, cannot swing | Leave out; build as strips or tubes that code moves |
| Weapon, tool | Wrong proportions; ours was 1.8 times too wide and had no trigger | Build from real measurements |
| Thin parts: hair strands, laces, glasses | Lumps or holes | Few thick shapes, or cards of your own |
| Two sides | Different left and right | Mirror the better half if no asymmetry is wanted |

**Two candidates?** Run both through the whole build and compare the light results. Finer relief in the raw mesh was invisible in ours, while an embossed pupil was not.

## Drawn, storybook and toon looks

The colour picture carries the look, light only supports it.

- Few clear colours with soft changes; two or three steps of the same colour instead of noise. Remove speckles and baked shadows; keep a little darkness in folds.
- Roughness almost constant: 0.7–0.9 for cloth and fur, 0.4–0.6 for skin, 0.1 for eyes. Rule of thumb.
- Normal map weak (0.3–0.6) or none. Pores and weave break the illusion.
- Silhouette is worth more than surface: thick lashes, big hands, tufts of hair as geometry.
- For cel shading take the colour picture without shade, a gradient of two or three steps, and check the shadow border on the face; smoothed normals around nose and cheeks avoid ragged borders.
- Large shiny eyes with one highlight make the character alive. Do them first.

## Realistic looks

- Colour without light in it. Look at the `flat` row of `turnaround.py`: shadows seen there will be wrong under every other light.
- Roughness must differ between materials and within one: skin 0.35–0.55 with a glossier nose and lips, denim 0.8–0.95, leather 0.4–0.6 with worn edges. Rule of thumb.
- Smooth cloth looks like plastic. Add a fine weave in the normals, repeated by the shader and not stored in the baked picture, and a faint bright rim (`sheen` in Three.js).
- Skin shadows stay reddish. Tint the shade: red falls slower than green and blue.
- Dirt sits in folds and at hems. Use the baked shade as a mask.
- Metal needs something to reflect. Fix the environment before the material.
- Nearly black texels still give a grey shine under a flashlight. Switch specular off below about 2 % brightness.

## Fur

A shell or strands over a baked coat looks soft, but strands thinner than half a pixel glitter. Keep a width of half a pixel at any distance and draw fewer of them from afar; ours drew 42 % at the flight camera.

## Rights

Write down for every source: service or author, plan or licence, date, and what you changed. A design "in the style of" a known character is a risk even when a generator drew it. Never use the face of a real person without consent.
