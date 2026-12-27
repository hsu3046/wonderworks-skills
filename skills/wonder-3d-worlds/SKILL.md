---
name: wonder-3d-worlds
description: Build streets, rooms, gardens, rivers and foggy hills that look real in the browser and can be walked. With Blender and Three.js. Covers scale from photographs, modular building, baked light for day and night, surfaces, vegetation, water, fog and visible air. Use it when a place must look real or be visited. Not for a single object, a character or game rules. (공간, 건물, 실내, 풍경, 물, 안개)
license: GPL-3.0-only
compatibility: Scripts need Blender (tested with 5.2 LTS); scale_from_photo.py needs only Python 3. Browser modules need three.js with WebGLRenderer (written against 0.186).
---

# Places for the web

A place convinces through four things, in this order: true proportions, light that bounces, things that sit in or on each other, and variation with a reason. Fine textures come fifth. Work in that order, and look at every stage in the browser at eye height.

## Route

1. **Brief.** Which place, which hour, what the visitor sees first, how far they may walk, which devices. Choose one main thing (the water, the eaves, the fog) and spend half the effort there.
2. **Layout.** Collect photographs, plan and map outline. Get the scale from known things with `scripts/scale_from_photo.py`. Keep a list that separates measured from estimated values. Build grey boxes and walk through them.
3. **Parts.** Build a kit with real thickness, bevels and joints, then instance it.
4. **First bake, small.** Light shows wrong proportions and turned faces while they are cheap to repair.
5. **Surfaces, plants, water, fog**, main thing first. After each, take a picture from the same three cameras and compare it with a photograph.
6. **Wear and clutter**, each with a cause.
7. **Final bake, walk grid, loading order.**
8. **Measure** on the weakest device that counts, then cut.

Before a bake longer than a few minutes, collect all geometry changes and do them at once. The bake is the only step that a late change makes you repeat in full.

## Open when

| File | When |
|---|---|
| `references/layout-and-visit.md` | working from photographs, a plan or a map; setting spawn, route, walkable floor, loading order |
| `references/buildings-and-interiors.md` | modelling houses, streets, rooms, roofs, signs; or it looks like clean CG |
| `references/baked-light.md` | before the first bake, for day and night, or when a bake shows black, blotches or seams |
| `references/surfaces.md` | repeating textures, wear, wet ground, glass, texture memory |
| `references/landscape-and-foliage.md` | terrain, rocks, trees, grass, wind, levels that pop |
| `references/water.md` | any water, or water that looks like plastic |
| `references/fog-and-air.md` | haze, fog, clouds, moonlight, air flow or smoke as a view |

## Tools

Run Blender scripts as `blender --background --python scripts/NAME.py -- --help`. None of them changes its input.

| Script | Gives |
|---|---|
| `scale_from_photo.py` | lengths on a wall or floor from one known rectangle, with their error |
| `seamless_texture.py` | a tile with height, normal, roughness and a 3 × 3 check sheet |
| `bake_vertex_light.py` | sky and lamp light in the vertices: streets, terrain, many small parts |
| `bake_lightmap.py` | sky, bounced sun and lamps in one lightmap: rooms, flat walls |
| `bake_cards.py` | an atlas of boughs, tufts and whole trees with direction and thickness |
| `walk_grid.py` | where a visitor can stand, and whether the route can be walked |

Copy from `assets/` what you need: `baked-light.js`, `foliage.js`, `wind.js`, `water.js`, `layered-fog.js`, `frame.js`. Water and fog need `frame.js`; foliage and water share one `Wind`.

```js
const wind = new Wind(4), baked = new BakedLight(await loadBakedLight('/place.json'));
baked.apply(place); scene.add(place);
const water = new Water(plane, wind, {shore: .1}), fog = new LayeredFog(wind, {density: .04});
const frame = new Frame(renderer, {fog});           // renderer made with antialias: false
frame.resize(innerWidth, innerHeight);              // again on every resize
let last = performance.now();
renderer.setAnimationLoop(now => {
  wind.update(Math.min((now - last) / 1000, .05)); last = now;
  for (const f of foliage) f.update(camera);
  frame.render(scene, camera, [water]);             // water stays outside the scene
});
```

`Frame` applies the tone mapping and colour space of the renderer at the end, so set them there. Bloom belongs in its last pass, after fog and before tone mapping; the `web-glow-postprocessing` skill covers it, if it is installed.

## Budget

Targets for a desktop at 60 frames a second, from our works on an M1 Pro. We have not measured phones: start at half and test on one.

| | Desktop | First thing to cut |
|---|---|---|
| Draw calls | under 300 | merge by material and area; InstancedMesh for repeats |
| Triangles over all passes | 1–3 million | far levels, shadow casters, what the mirror draws |
| Drawn pixels | 3.2 million | `maxPixels` in `Frame` |
| Samples | 4 | 0 on small phones, with `smooth: false` in Foliage |
| Water, fog | about 3 ms and 2 ms at 1280 × 800 | mirror scale, fog steps |
| Download | 40 MB in all, 5 MB before the first picture | texture size, then lightmap |

Canvas `antialias` does nothing for a scene that is drawn into a target first. Stop drawing when the page is hidden; `web-realtime-performance` has the rest, if it is installed.

## Rules that save days

- Look at the picture. A bake can finish without an error and be wrong; the reports name suspects, your eyes decide.
- Change one thing at a time in light and fog, and keep the previous picture beside it.
- Fix the cause in the model. A tint that hides a wrong bake returns at night.
- Never use real shop names, faces, licence plates, or images taken from commercial street views.
- Say in the delivery what is measured, what is estimated and what was not tested.

## Neighbours

One object, vehicle or character: `wonder-blender-models`. Generated models and pictures: `wonder-tripo-higgsfield`. Controls, camera and play: `wonder-threejs-games`. Planning and checking a whole site: `wonder-3d-web-studio`. Sound of the place: `wonder-music-sfx`. Each only if it is installed; this skill works alone.

## Done when

- The first view, seen for five seconds by someone who does not know the project, is named as the right kind of place. If no person is there, ask a fresh agent that gets only the brief and pictures. Repair its worst true fault; two rounds at most.
- Every stop of the route is reachable, and nothing floats, flickers or pops along it.
- Day and night both work, if both were asked for.
- The estimates list, the sources with their licences, and the measured frame time are written down.
