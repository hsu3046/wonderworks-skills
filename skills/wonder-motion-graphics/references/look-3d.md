# 3D shots on a budget

## Which engine

The same row of tiles at 640×360 on an Apple M1 Pro, measured with `blender_gl_film.py` and Blender 5.2.2:

| Route | Samples | Seconds a picture |
| --- | --- | --- |
| Shader shot (`GLSL`) | 96 | 1.3 |
| Scene shot, EEVEE | 32 | 0.9 |
| Scene shot, Cycles on the GPU, denoised | 64 | 2.8 |

The shader shot took 5.3 s at 1920×1080 with 64 samples. On heavier films with several materials we measured about 10 s a picture for shaders against 40 to 60 s for Cycles at that size. So: EEVEE when you have meshes, a shader when a formula gives the shape or when everything must melt, repeat or bend, Cycles when glass or indirect light is the subject. Time one picture on your machine before you promise anything.

Render without a window. The GPU module works in Blender's background mode from 5.2 on after `gpu.init()`; the script does this.

## Order of work

1. Grey shapes, final camera, final movement, 8 samples, 640 pixels wide. Judge the silhouette.
2. One key light. Then materials. Then blur, grain and grade.
3. Three finished stills at full size before the whole shot.
4. The shot with `--resume`, in parts of a minute or two. A stopped run loses one picture.

## Light

- One large soft key from the side and above, `radius` a sixth to a third of its distance. Small lights make hard, cheap shadows.
- The sky is the fill. Give it a direction: warm low, cool high, or a bright side that rounds edges reflect.
- Light the background separately from the subject, or let the floor pass into a glowing backdrop as in `assets/example_shot.py`. A visible horizon behind a small object makes it look like a test render.
- If an object seems to float, check that it really touches before you add light.

## Material

Real things are rarely pure: base colors between 0.04 and 0.85, roughness between 0.2 and 0.8 with a little variation (`noise(p * 40.)`), metal either 0 or 1. Every edge has a radius, 1 to 3 % of the size, because the bright line on it describes the shape.

## Lens

- 50 to 85 mm for objects and letters, 24 to 35 mm for spaces.
- Depth of field needs the true scale. `unit` is meters in one unit of the shot: tiles 12 cm high with `fstop=1.4` blur like toys. Keep the subject sharp and let the blur fall behind it.
- Keep the camera level unless the tilt tells something. Aim ahead of a moving subject, so there is room in front of it.

## Blur and samples

Each exposure takes its own moment, lens point and pixel offset, so motion blur, depth of field and smooth edges come from the same samples. 24 to 48 are enough for matte scenes with film grain on top, 64 to 128 for shiny ones. Before you raise the number, render one picture at both settings and compare: on one film 16 and 40 Cycles samples differed by less than half a level of 255.

Scene shots bake `pose()` into keyframes on every frame, because motion blur asks for moments between frames that a script handler does not provide reliably. Only location, rotation and scale of objects are baked. For other animated values insert keyframes in `build()`.

## Noise and grain

| You see | Cause | Do |
| --- | --- | --- |
| Single bright dots | A rare reflection that carries much light | Raise roughness a little or choose the reflection more often with less weight; more samples help slowly |
| Even noise in shadows | Large light, few samples | Smaller radius or 2× samples |
| Black or colored blocks that stay | A bad number (0/0, root of a negative) in the running average | The kit drops them; guard `normalize`, `pow` and `sqrt` in your own code |
| Noise frozen like dirt on the lens | Same random numbers each frame | Seed with the frame |
| Bands in a smooth backdrop | 8 bits | Grain or dither of half a level |

A little grain (0.008 to 0.015) ties 3D, letters and flat color together. Put it on last and once: the grain of a shot is already in its pictures.

## Grade

The shader route keeps your colors exact up to 70 % brightness and rolls off above it; scene shots use Blender's "Standard" view for the same reason. "AgX" is better for bright, realistic light, but it changes brand colors: compare the logo's color in the final file. Exposure first, then contrast, then a vignette nobody notices (0.15 to 0.25). Bloom only around things that shine in the story.

## Shader notes

- `map(p)` may overestimate when shapes are repeated or bent: return a shorter distance (`min(d, 0.4)`, or `d * 0.7`). Symptoms are holes, stair edges and rings.
- Repeat with a loop over the few nearest copies, not with a plain `mod`: neighbors that lean over the cell border get cut.
- Compute movement in Python (`values(t)`), draw in the shader. Python can be tested and the sound can use it too.
- `V(i)` gives 64 numbers. Blender prints a warning about push constants; with Metal it is harmless.
- When a shader does not compile, the message names the right word and the wrong line. Search for the word.
- A picture that takes over a second at once can freeze the whole computer's screen. The kit waits after every fourth sample; lower `STEPS` or the size if it still stutters.

## Words on 3D

Render the shot without words, then set them in `film.py` with `c.image(k.still("frames/%04d.png", t, FPS))`: words stay sharp and can be corrected without a new render. Import the shot's own file for its times and positions. If letters stand in the scene and take light, they belong in the render.
