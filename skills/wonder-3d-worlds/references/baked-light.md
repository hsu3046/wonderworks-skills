# Baked light

Bounced light in corners, under eaves and in rooms is what makes a place believable, and it is too expensive to compute in the browser. Bake it once. Keep the sun itself, moving things and small highlights live.

## Vertex or lightmap

| | `bake_vertex_light.py` | `bake_lightmap.py` |
|---|---|---|
| Stores light | in the vertices | in a second set of UVs and a picture |
| Good for | many small parts, terrain, rocks, roofs, large streets | flat walls and floors, rooms, lamps near walls |
| Weak at | lamp pools and contact shadows on large faces: needs cuts every 0.2–0.3 m | very many small parts: islands need gaps |
| Costs | bytes for each vertex; no texture | one picture; 1024² holds about 480 m² at 35 texels per metre |
| Test place, 49 objects | 2 s at 96 samples, 16,600 points | 10 s at 64 samples, 0.56 MB |

Both write sky, lamps (and bounced sun in the lightmap) apart, so that one bake serves day, dusk and night. A whole alley of ours took about 11 minutes at 160 samples for each point. Times are from an M1 Pro GPU with Blender 5.2.

```
blender --background --python scripts/bake_lightmap.py -- --in place.blend --out place.glb --size 2048 --samples 256 --density "floor=2,roof=0.5" --blockers "crown,neighbour"
blender --background --python scripts/bake_vertex_light.py -- --in place.blend --out place.glb --samples 160 --max-edge 0.3
```

Start at 512 pixels and 32 samples. Look, repair, repeat; bake the final once.

- **`--mode packed`** keeps three grey channels in one picture: small, and any lamp colour later. The bounce loses its colour, so a red wall does not tint the floor. **`--mode colour`** keeps it with three pictures, 1.3 MB for the test place, and came visibly closer to the Blender render. Use it for rooms with strong colours.
- **`--blockers`** shade without being baked or exported: a cloud of leaf cards for the tree that the page draws itself, or the house across the street.
- **`--density`** gives texels to what is near the route. A distant wall needs 0.1–0.5.
- Packed and vertex light see a white sky of strength 1 and a white sun of strength 1; colour and brightness come later, on the page. Colour mode keeps the sky and the lamp colours of the file, so use greys for `sky` and `lamp` there.

## On the page

```js
const baked = new BakedLight(await loadBakedLight('/place.json')); // new BakedLight() for vertex light
const without = baked.apply(gltf.scene);  // meshes that carry no baked light
baked.sky.setRGB(.55, .68, .92); baked.sun.setRGB(3.4, 3.1, 2.6); baked.lamp.setRGB(.2, .13, .06);
```

`baked.sun` is the colour times the intensity of the DirectionalLight, whose direction must be that of the bake. Change the three colours for the hour. Values that worked for dusk: sky (.07, .08, .14), sun 0, lamp (1.8, 1.1, .5), exposure 1.5. By day keep lamps low; at night strength they turn a sunlit wall orange.

`apply` replaces ambient light and the diffuse half of the environment map for these meshes. Add no AmbientLight for them. Things that move carry no bake: light them with the same sky colour through a HemisphereLight, and darken it under roofs.

The module changes the shaders of WebGLRenderer. WebGPURenderer does not run `onBeforeCompile` (three.js documentation, December 2026); port the lines to its node materials.

## What the scripts report, and what it means

| Message or symptom | Cause | Cure |
|---|---|---|
| “look at X: 68 % black” | sunk into another part, turned faces, closed room | hide or cut buried faces; a foot below ground is harmless |
| A dark or bright line where wall meets floor | light leaks between islands | larger `--gap`; run walls 5 cm into the ground |
| Blotches | too few samples, or denoiser off | 128 samples and more |
| Steps in a lamp pool | texels too large | `--density` 2–4 for that wall |
| Black faces everywhere | the same faces twice, or coplanar | move one by 5 mm |
| Room is black by day | glass blocks the sky | Transmission Weight above 0.5 lets it through, or put the pane in `--skip` |
| Lamp shines through a wall | one-sided or open wall | close it, or give it thickness |
| Everything lit twice | AmbientLight or lightMap still on | remove it |

Another program can reset the graphics card during a long bake, and the last part then holds rubbish. Bake long places in parts, read the report for each, and look at the picture before you go on.

## Traps in Blender 5.2 when you write your own bake

- An object whose ray visibility is switched off entirely bakes black. Leave camera visibility on for helper meshes.
- `bpy.data.meshes.new_from_object(obj, preserve_all_data_layers=True)` needs `depsgraph=` too, or the mesh is empty.
- Call `view_layer.update()` after linking an object, before selecting it.
- Join objects before baking: thousands of single bakes spend their time on starting. `uv.pack_islands` with the box shape took 0.1 s where the exact shapes took 13–23 s, and filled the picture just as well.
- Store light as its square root in 8 bits, lossless. A lossy picture shows blocks on smooth walls.

## Leave live

Sun and its shadow map, reflections, lamps that a visitor switches one by one (or bake each into its own channel), emissive surfaces, everything that moves. As a rule of thumb, a desktop bears three or four shadow maps and a phone one.
