# Surfaces

## A photograph that repeats

Take or choose a picture straight on, in shade or under cloud: a shadow in the picture is baked in for ever. Make it tile, then look at the 3 × 3 sheet before anything else.

```
blender --background --python scripts/seamless_texture.py -- --in wall.png --out plaster --size 1024 --overlap 0.25
```

The script lets a cut wander between the stones, removes slow changes of brightness, and writes colour, height, normal (OpenGL, +Y up), roughness and the sheet. On a test with pebbles, the step across the edge fell from about 15 times to the same as between any two pixels. Read three of its lines:

- **SLOW CHANGE** above 5 % shows as a chessboard on a large wall.
- **LANDMARK** names the oddest patch. One dark knot repeats on every tile and gives the trick away; paint it out.
- **MEAN colour** tells how to tint: divide the wanted colour by it, in linear light. When that factor leaves 0.7–1.4, take another picture, because the contrast will be wrong.

Height comes from brightness, which is a guess: stains become dents, painted lines become ridges. It works for joints, gravel, bark and plaster. For planks, bricks and tiles, model the joint and use the picture only for the grain. Use `--bright-is-low` for pale mortar.

## Three distances

A surface needs something to see at each of them. If one is missing, it looks right in pictures and wrong in the walk.

| Seen from | Give it | How |
|---|---|---|
| over 15 m | broad stains, colour drift over 3–10 m | vertex colour or one large noise |
| 2–15 m | the picture itself | tile of 1–3 m |
| under 2 m | grain, pores, scratches | a second small tile (10–30 cm) on roughness and normal that fades out by 4 m |

Hide the repetition: turn or shift each board and tile; mix two scales of the same picture whose ratio is not a whole number; let the broad layer move brightness by ± 10 %.

**Texture density** decides sharpness. At eye height 200–400 pixels per metre suffice for floors and façades; what the visitor leans over wants 1,000 (rule of thumb). A shop front opposite the route at 57 pixels per metre was mush, and at 220 it was fine. Density should not jump between neighbours.

## Mapping

- UVs in metres, so that one repeat setting serves all meshes with that material.
- Triplanar projection for terrain, rocks and roots: three reads, blended by the normal to the power of 4–8. Use world position for what never moves, object position for the rest. On boxes it wastes two reads; a box projection chosen by face is enough.
- Many materials on one mesh: a texture array with an index for each vertex or face, and a table of metres per tile. One draw call instead of ten.

## Wear by place

Put it where weather and hands put it (see `buildings-and-interiors.md`). In a shader, build it from height above ground, the direction of the normal, the baked sky channel (little sky means damp and dirt) and one broad noise. Water stains: vertical streaks, narrow at the top, that begin at a real sill or joint, 15–40 % darker, smoother than the wall. Do not spread them evenly.

## Wet ground

Rain changes three things at once: colour darkens to 50–70 % on porous ground, roughness falls to 0.05–0.2 in puddles and 0.3–0.5 where it is only damp, and the normal map flattens where water stands. Take puddles from a low-frequency height so that they lie in hollows and beside kerbs. Sharp reflections need the environment map or a mirrored drawing; without either, wet asphalt is just black. Stone and gravel at a bank darken for 5–15 cm above the water line.

## Glass

- Clear pane: alpha 0.08–0.15, roughness 0.05, environment reflection, drawn after solid things, both faces of a real box. `transmission` in three.js draws the whole scene once more; keep it for one hero object.
- Rooms behind a window need light and two depths, or a dark picture with a lamp. A black window looks closed.
- Old glass bends the reflection: a very weak normal map with waves of 20–50 cm.

## Texture budget

Graphics memory counts pixels, not megabytes of the file. With mipmaps, one 2048² map takes 22 MB uncompressed and 5.6 MB as KTX2 at one byte per pixel. JPEG, WebP and AVIF arrive small but unpack to the full size.

| Device | All textures and render targets (rule of thumb) |
|---|---|
| Desktop | up to 1 GB |
| Phone | 200–300 MB; the tab is closed without a message above it |

- Colour, normal and roughness for what is near; colour alone for what is far. Pack roughness, metalness and occlusion into one picture.
- 2048² only for surfaces that fill the view. Most are fine at 1024², a detail tile at 512².
- Load each picture once. A model that arrives in several GLB files often brings the same texture each time: compare hashes.
- Keep lightmaps, normals and height maps out of lossy formats.
- Anisotropy 4–8 on ground, 1–2 elsewhere.
- Mipmaps can silently fail to be made when the graphics card is overloaded: near walls look bleached and far ones black. Read back a pixel of the smallest level after loading, and upload again if it is empty.

## Checks

1. Look along the wall, not at it: repetition and seams show at a flat angle.
2. Turn the light by 90°. If the relief still points the old way, the picture carries its own shadow.
3. Stand 1 m, 5 m and 30 m away and take a picture of each.
4. Show the plain colour without light. No surface should be brighter than fresh paper (sRGB 230) or darker than coal (sRGB 40).
