# Hard surfaces: vehicles and products

A car or a product is judged by its reflections, and one wrong curve shows at once. Image-to-3D services round everything off. The numbers come from two cars of about 258,000 triangles each, built by script and walked around at 2 m; both together took 2.3 MB. Widths of gaps and trims and the paint values are rules of thumb.

## Two ways to the skin

- **Products, furniture, simple vehicles:** curves in Blender. Few control points, bevels on every edge (nothing real has a radius of zero), boolean cuts, then triangles.
- **Car bodies:** one smooth surface for the whole half body, cut afterwards. Describe it by its profile, plan and cross-sections or as an implicit function, extract a mesh, relax it, refine where it bends, reduce it while keeping points on the exact surface, then mirror. Panels made one by one never line up in the reflections.

A crease must be mesh edges. Triangles that cross a shoulder line break its reflection into saw teeth, so imprint the line first. A crisp crease in sheet metal still has a radius; 7.5 mm looked right on ours.

## What makes it believable

| Detail | How | Fault when missing |
|---|---|---|
| Panel gaps | Real slots 3–5 mm wide, edges rolled inwards, dark floor behind | Painted lines vanish or flicker |
| Openings and vents | Real depth. A slot 45 mm deep with a rolled edge of 3.6 mm | A flat black plate looks like a sticker |
| Glass | Own surface, dark tint, slightly inside the frame | Windows look painted on |
| Interior | Seats, dashboard and wheel, dark and simple | The car looks hollow |
| Chrome and trims | A profile swept along the body, 3–8 mm | Lines float or sink in |
| Lamps | Housing, light element, clear cover, each separate | White patches |
| Wheels | Spokes with depth, black barrel, disc, caliper that does not turn | A disc with a picture |
| Tyres | Rounded shoulder, 2 mm below the floor | The car hovers |
| Arches | Often long ellipses with a flat lip, not circles | Looks like a toy |
| Contact | A baked shadow picture on the floor and shade per point | No weight |

The right wheels are the left ones turned by half a turn, not mirrored, when spokes lean to one side. Put the origin of a wheel in its hub.

Triangles went to paint 38 %, chrome 12 %, gloss black 11 %, tyres 10 %, hidden matte parts 7 %, wheels 6 %, glass 5 %. Curvature needs them, flat parts do not.

## Compare with photographs

Working by eye drifts. Our side view was wrong by 2–5 cm in places before this:

1. Take several photographs, at least a pure side and two three-quarter views, that the user may use as reference.
2. **Solve the camera** of each: mark the wheel rims or other known circles and corners, and search position, direction and field of view until the model's points land on them. An error of 1–3 pixels is possible.
3. Render with that camera and lay both over each other, half transparent or as difference of the outlines.
4. Carry points of the photograph back onto the body and note them as coordinates. Two photographs should agree within about 5 mm before you believe a value.
5. Correct in the order outline, main lines, openings, details. Then compare again side by side: photograph, before, after.

`turnaround.py --compare` does this for pictures without perspective.

## Reflections as a test

Look at the `zebra` row of `turnaround.py` from several sides:

- stripes that flow through: good;
- a kink in a stripe: a kink in the surface, even when the clay looks smooth;
- wobbling stripes: too many control points, or points moved by hand;
- stripes that end at a panel gap and go on shifted: panels are not from one surface.

Repair the surface; more subdivision hides nothing.

Clear signs of bad triangles: red in the `clay` row (flipped), sparkling points (tiny folded triangles), flicker (two faces in one place), loose bits. Count them after every build.

## Materials and light

- Paint: base colour, roughness 0.3–0.5 for the coloured layer, and a clear coat of 1 with roughness near 0. Three.js: `MeshPhysicalMaterial`, `clearcoat`.
- Brushed or turned metal: `anisotropy` in the direction of machining. Wheels looked dull until they had this and something bright to reflect.
- **A black car is drawn by its surroundings.** Under an even sky it is a hole. Give it long bright strips above and beside it, and a dark floor. Move the strips instead of raising the exposure.
- Only glass is two-sided. Two-sided paint hides flipped faces and costs time.
- Steep little ribs and crystal facets sparkle when they become smaller than a pixel. Make them shallow, or fade them into a normal map.
- Store vertex normals of paint with 16 bits (`pack_glb.mjs --normal-bits 16`); 8 bits show rings in reflections.

## Brands

A shape seen in a photograph may be protected. Ask what the model is for. Leave plates blank, build an abstract emblem without letters, give materials and nodes neutral names, and do not put reference photographs into the project or upload them to a service.

## Structure for the web

One mesh per material for the body, separate nodes for whatever moves: four wheels, calipers, doors, lamps. Origin on the floor midway between the axles. Name lamps so that code can switch them on.
