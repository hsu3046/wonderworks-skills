# Check, pack, load

How to accept a model, make it small and bring it into Three.js. Tested in December 2026 with Blender 5.2.2, meshoptimizer 1.1.1 and Three.js r186.

## Look before you accept

`turnaround.py` puts views in columns and ways of looking in rows. Each row answers one question:

| Row | Question |
|---|---|
| `color` | Does it look like the picture? |
| `flat` | Is light painted into the colour? |
| `clay` | Is the shape right without the help of the picture? Red marks flipped faces |
| `silhouette` | Can you tell who it is from the outline alone? Are the gaps open? |
| `backlight` | Are there slits, thin places, unclosed collars? |
| `wire` | Do triangles sit where it bends and where people look? |
| `uv` | Even squares, no seam over the face? |
| `normal` | Stains, steps at seams, dents? |
| `zebra` | Smooth bodywork? |

Look from below (`--views bottom`), close to the face (`--close top`), and once at the size at which it appears in the page. Say what is wrong before you say what is right. A useful order: outline, proportions, face, hands, joints, surface.

Compare with the source picture, then with the version before. Put pictures side by side at one scale; memory is unreliable. Judge the light model without the dense one behind it.

`inspect_model.py` ends with a list of things worth fixing. Aim for none, or know why one stays.

## Pack

```sh
cd my-web-project
node path/to/pack_glb.mjs work/rigged.glb public/hero.glb --texture 2048 --data-texture 1024
```

It converts pictures to WebP, stores numbers in small types and compresses with meshopt. A rigged person with two levels went from 4.6 MB to 0.5 MB, with points moved by 0.03 mm on average and 0.5 mm at worst in a bent pose.

- Blender 5.2 can export meshopt and WebP itself. The script adds sizes for each kind of picture, a report, and `--plain` to undo it for older programs.
- Memory on the graphics card depends on pixels, not on file size: a picture of 2048 takes about 22 MB with its smaller copies. Three pictures at 2048 for each person end a phone. Use 1024 for data, 512 for the far level.
- Draco files are a little smaller but slower to unpack. Do not combine both.
- Name nodes without dots; Three.js removes them, and `arm.L` becomes `armL`.
- Origin on the floor between the feet, metres, facing +Z in the file (−Y in Blender).

Keep the work folder, joints file and commands in the repository; keep raw downloads out.

## Load

```js
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';

const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('hero.glb');
const model = clone(gltf.scene);                 // a plain .clone() breaks skinned meshes
const near = model.getObjectByName('near'), far = model.getObjectByName('far');
model.traverse(o => { if (o.isMesh) o.frustumCulled = false; }); // or keep a sphere that fits every pose
```

- **Vanishes at the edge of the screen:** the bounding sphere is from the rest pose. See the last line.
- **Switch levels** with a dead zone, or the model flickers at the border: far beyond 3.2 m, near below 2.8 m.
- **Too dark or like plastic:** no environment. Set `scene.environment`; metal and clear coat show nothing without it.
- **Stutter when it first appears:** `await renderer.compileAsync(scene, camera)` behind the loading screen, with the model visible.

## Turn bones from code

Bones have rest rotations of their own, so setting `rotation.x` bends in a strange direction. Turn around the axes of the model instead:

```js
model.updateMatrixWorld(true);                    // once, in rest pose, model itself not rotated
const rest = new Map();
model.traverse(b => { if (b.isBone) rest.set(b.name,
  { bone: b, own: b.quaternion.clone(), world: b.getWorldQuaternion(new THREE.Quaternion()) }); });

function turn(name, q) {                          // q: rotation in model axes, x = its left, y = up, z = front
  const { bone, own, world } = rest.get(name);
  bone.quaternion.copy(own).multiply(world.clone().invert()).multiply(q).multiply(world);
}
const X = new THREE.Vector3(1, 0, 0), q = new THREE.Quaternion();
turn('thighL', q.setFromAxisAngle(X, -1.4));      // thigh forwards
turn('shinL', q.setFromAxisAngle(X, 1.4));        // knee bends, relative to the thigh
turn('shinLHalf', q.setFromAxisAngle(X, 0.7));    // half bone: half the angle
```

To aim a limb at a direction, use `setFromUnitVectors(restDirection, wantedDirection)`: the smallest rotation, which never twists. Movement itself belongs to the `wonder-threejs-games` skill, if it is installed.

## Last check, in the page

- The real scene light, a phone size, and the nearest camera a visitor can reach.
- Bend it as far as the work does; test poses are gentler than a fall.
- Compare speed with and without the model, in turns, several times. Near the body, the shader costs more than triangles.
- Nothing red in the console, file served with status 200 and the right size.
- Notice of origin and licence next to the file.
