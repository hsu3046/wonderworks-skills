---
name: wonder-blender-models
description: Reduce, bake, paint, rig and pack a 3D model, character or car for the web with scripted Blender. Turns pictures or a raw generated or scanned mesh into a light GLB. Covers clean-up, UV layout, skeleton and weights, near and far levels, hard surfaces, crowds, visual checks and Three.js loading. Use for one object or character. Not for paid generation, places or movement code. (블렌더, 3D 모델, 리깅, 베이크, 자동차 모델)
license: GPL-3.0-only
compatibility: Blender 5.2 or later for the Python scripts. pack_glb.mjs needs Node 22+, the npm package meshoptimizer, and sharp or cwebp. No Blender window is needed.
---

# Models that look good and load fast

A raw mesh from a generator or scanner is a source, never an asset: too heavy, badly unwrapped, unable to move. Keep its look by baking it onto a light mesh, build what must move separately, and judge pictures, not numbers.

## What to aim for

First values from our own works in 2026, not limits:

| Model | Triangles near / far | Pictures (colour, others) | Packed |
|---|---|---|---|
| Hero seen close | 20,000–40,000 / 4,000 | 2048, 1024 | 1.4–1.7 MB |
| Person in a small group | 19,000 / 3,900 | 1024 | 0.7 MB |
| Seated audience, three levels | 14,000 / 5,600 / 1,900 | 1024 for each person | 3 MB for ten people |
| Car walked around at 2 m | 258,000 | none; reflections do the work | 1.1 MB |

## Before the first command

Settle with the user, or choose and say so: closest camera distance, what must move, drawn or realistic look, phones or not, where the source came from and whether it may be published.

Blender runs without a window. Below, `B` stands for `blender --background --python scripts`, and everything after `--` goes to the script. On a Mac the program is `/Applications/Blender.app/Contents/MacOS/Blender`. Every script explains itself with `-- --help` and never overwrites its input.

## The route

1. **Measure and look.** Generators face any direction, so find out now.
   ```sh
   B/inspect_model.py -- raw.glb
   B/turnaround.py -- raw.glb --out look.png --rows color,clay,backlight --views front,left,back,right,bottom
   ```
   Which column shows the face? The second: use `--front=+x` from now on. The third: `--front=+y`. The fourth: `--front=-x`. The first: nothing to do.
2. **Decide what is separate.** Eyes that look, scarves, straps, tails, bags and held objects are built apart and moved by code. If they are fused into the sculpt, generate again without them; cutting them off costs more.
3. **Reduce, unwrap, bake.** Give the head and hands more triangles and more texture:
   ```sh
   B/reduce_and_bake.py -- raw.glb --out work --front=+x --height 1.75 --near 30000 --far 4000 \
     --region head sphere:0,0,1.6,.2 1.8 2 --region hands mirror-sphere:.6,0,.95,.15 1.5 1.5 --one-chart head
   ```
   Regions are in metres of the finished model, which stands on z = 0 and faces −Y.
4. **Look at the light model alone**, beside the source picture:
   ```sh
   B/turnaround.py -- work/near.glb --out near.png --rows color,clay,uv,normal --compare front=sheet.png@0/4
   ```
   Look from below too: that is where broken charts hide.
5. **Paint from the pictures** where they are sharper than the bake, usually the head: `project_views.py --only REGION`. Read the surface file first.
6. **Rig.** Let the script propose joints, correct them on the overlay picture, bind, and study the six test poses:
   ```sh
   B/rig_humanoid.py -- work/near.glb --guess joints.json
   B/rig_humanoid.py -- work/near.glb --joints joints.json --out rigged.glb --far work/far.glb --half elbow,knee
   ```
7. **Pack**, from inside the web project so that the packages are found, and inspect the result once more:
   ```sh
   node pack_glb.mjs rigged.glb public/hero.glb --texture 2048 --data-texture 1024
   ```
8. **Load it in Three.js** with `setMeshoptDecoder`, and look at it under the light of the real scene.

Work small first: `--texture 1024 --shade 8` finishes in about a minute. Raise both when the shape is right.

## Which file to open

| When you are about to | Read |
|---|---|
| choose a source, prepare views, or decide what the generator should not make; toon against realistic | [sources-and-looks.md](references/sources-and-looks.md) |
| reduce, unwrap, bake or project; or see stains, seams, blur | [surface.md](references/surface.md) |
| place joints, fix weights, dress a body, attach moving parts; or see tearing | [rigging.md](references/rigging.md) |
| build a car, a product, anything with panels, chrome and glass | [hard-surfaces.md](references/hard-surfaces.md) |
| need people or an audience, or use MakeHuman/MPFB | [people.md](references/people.md) |
| accept a model, pack it, load it, switch levels | [check-and-deliver.md](references/check-and-deliver.md) |

`scripts/common.py` is shared by the Python scripts; copy it along with them.

## Rules that save a day

- **A number never accepts a model.** Our worst faults, a sleeve in one flat colour and a hand with two thumbs, passed every measurement.
- **Let somebody new look.** Give a fresh agent the source picture and the turnaround, without your explanation, and ask for the five worst differences. Check each in the picture and repair the worst. Show old and new unlabelled: the new one stays only if it wins. Two rounds at most.
- **Change one stage, then look again.** After a new layout, bake again; after a new bake, check that the picture you look at is newer than the file.
- **Repair by region, not by colour.** "All dark pixels" also catches eyebrows and laces.
- **Soft limits, never on/off.** A hard border in weights or masks makes neighbouring points jump and shows as a dent or a line.
- **Smallest rotation from the rest pose.** Limbs set to absolute angles twist by half a turn sooner or later.
- **Keep the whole build scripted.** A better source then costs one run, and two sources can be compared through the same build.
- **No names, no brands.** Blank plates, abstract emblems, invented faces.

## Other skills

If installed: `wonder-tripo-higgsfield` generates the raw mesh (without it, model simple shapes in Blender or use a CC0 mesh); `wonder-threejs-games` makes the body walk and fall (without it, turn bones as shown in the delivery file); `wonder-3d-worlds` builds places; `wonder-3d-web-studio` runs the whole project.
