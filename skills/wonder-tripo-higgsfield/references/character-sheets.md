# Prompts for concepts, sheets and surfaces

## Concept

Ask for one figure in one characteristic pose, full body, plain background. Vary the **idea** between pictures: costume, age, attitude, material. State the style by what is seen (“soft rounded shapes, short groomed fur, warm rim of evening light”), not by the name of a studio, an artist or a film.

Keep the figure original. Do not work from the photograph of a real person or from an existing character.

## Four-view sheet

Give the chosen concept as reference and use this frame. Replace the parts in angle brackets.

```text
Character model sheet for 3D modelling: the SAME <subject> as in the reference picture, redrawn in a strict symmetrical A-pose, four orthographic full-body views side by side on one row, same scale, feet on the same baseline, evenly spaced, nothing overlapping. View 1: exact FRONT. View 2: exact LEFT SIDE profile, facing the left edge of the picture. View 3: exact BACK. View 4: exact RIGHT SIDE profile, facing the right edge of the picture.

Pose: standing upright, both arms straight and raised away from the body at 45 degrees, elbows straight, a wide clear gap of background between each sleeve and the torso, palms facing down, relaxed open hand with five clearly separated fingers. Legs straight and parallel, feet shoulder-width apart and pointing straight forward, a clear gap of background between the two legs. Head level, looking straight ahead. In the two side profiles the arms point toward and away from the viewer.

Identity: <age, proportions in heads, build, face, hair, every garment with colour and material>. NO <parts that will be separate: drawstrings, scarf, bag, straps, weapon>. <Shoes, badges, prints> are completely plain: no stripe, no logo, no text.

Style: <look>, clean simple shapes, same materials as the reference. Perfectly flat even studio lighting, no cast shadows, no rim light, no dark shading, plain light grey background. No text, no labels, no props, no logos.
```

Use 21:9 or 16:9 at 2K or more. Models exaggerate youth and large heads, so state the adult proportions you want (“seven heads tall, legs half of the height”).

**Animals.** Neutral stance on four legs, clear gaps between all legs, undressed, short groomed coat. Leave out tail, membrane and whiskers when they will move. For a sharper face, ask again for one view alone: “From the first image take ONLY the left figure, show it alone, large and centred. Keep silhouette, pose, proportions and expression EXACTLY the same.”

**Props and buildings.** One object, slightly from above, whole outline visible, no ground, no neighbours, flat light. Ask for four views when the back will be seen: from one picture the back is invented.

## Check before you pay for a mesh

- Count limbs and fingers in every view. One of our concept pictures had six legs.
- All views have the same height; soles stand on one line. `split_views.mjs` reports differences.
- Background is visible under both arms and between the legs.
- The back shows the same garment as the front: hem height, pockets, hood.
- No letters, badges, stripes or shadows on the ground.
- Colours agree between the views. If one differs, correct it now; a projected seam is harder to remove.

Repair small faults with an edit request that names the fault and says that everything else stays the same.

## Surface for a material

```text
Straight-on photograph of a flat <material> wall, camera exactly perpendicular, even overcast light without shadows or highlights, sharp from edge to edge, about <two> metres wide, no objects, no edges, no text, no strong single feature that would be recognised when it repeats.
```

Generators do not make a truly seamless edge, whatever the prompt says. Make it tile afterwards.

## Panorama for a horizon

Say where the eye is, where the horizon lies in percent of the height, from where the sun shines, and that the outer nine percent on both sides are empty sky and sea. Then neighbouring sectors overlap without a visible join. Ask for deep focus and no foreground.
