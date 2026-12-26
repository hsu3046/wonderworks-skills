# Speed: loading and running

Measure, change one thing, measure again. Counts (draw calls, triangles, bytes) can be compared between computers; frame rates cannot.

## Budgets to start with

| | Desktop | Phone |
|---|---|---|
| Frame | 16.6 ms, better 8 | 16.6 ms |
| Draw calls | up to 300 | up to 100 |
| Triangles on screen | 1–2 million | 200,000–400,000 |
| Hero character | 30,000–60,000 | 15,000–30,000 |
| First download | 5 MB | 3 MB |
| Longest standstill while loading | 1 s | 1 s |

These are rules of thumb to start from, not limits of the hardware. The other numbers on this page were measured in our works, on one laptop (M1 Pro, Chrome).

## The first visit stands still

On a first visit the browser has to compile every shader. One of our scenes stood still for 47 seconds, and 1.9 afterwards. What helped:

1. Show a loading screen that is not drawn by the same thread's heavy work: CSS animation on `transform` or `opacity`.
2. Build the scene, then `await renderer.compileAsync(scene, camera)` before the first frame. It uses `KHR_parallel_shader_compile` where the browser has it.
3. Compile **all** materials that will come: other weather, the enemy that appears later, both shadow states. Put them into the scene while it compiles.
4. Render the target of each post-processing pass once behind the loading screen.
5. Fewer variants: lights that switch on and off, fog, and shadows on or off create new programs. Keep the light and set its strength to zero.

Generating terrain or trees also blocks. Move it to workers, or spread it over frames in portions of 8 ms. Writing 8-bit texture data directly saved us 48 MB of temporary arrays.

macOS remembers compiled shaders even after the browser cache is emptied. To measure a true first visit, add a random constant to each shader in the test, or a fresh machine is needed.

## Too many draw calls

- Still objects: merge by material.
- Equal objects: `InstancedMesh`, one matrix each. Set a bounding sphere, or they vanish at the border of the picture.
- Shadows double the calls. Freeze the shadow map when the sun stands still (`shadowMap.autoUpdate = false`), keep small things out of it.
- Reflections draw the scene again. Use lower resolution, every second frame, and only large things.

Merging and instancing brought one shot of a film from 668 calls to 342 and another from 417 to 110.

## Too many pixels

- Cap the pixel ratio: 1.5 on desktop, 1.25 on phones, less in full-screen effects.
- Half resolution for fog, glow, light shafts and reflections.
- Many transparent layers are the usual reason for a slow phone. Draw smaller sprites and fewer of them, and cut leaves out with alpha test.
- With post-processing the `antialias` of the canvas has no effect. Give the scene buffer four samples. In our works that cost 0–26% of the frame rate; we leave it off below 650 px width.

## Too much data

- Textures dominate. 1K for props, 2K for a hero, and KTX2 when there are many. WebP is small to download but takes the full size in memory.
- Models: quantise, then meshopt or Draco. Reduce before compressing.
- Send only the part of an instance buffer that is used, and textures only when they change.
- Load the second place, sounds and voices after the first picture.

## Garbage and small costs

No `new Vector3()`, no array literals and no closures in the frame. Write to the page only when a value changed. Do not read layout in the frame. Fixed simulation step, for example 120 Hz, with a limit on catching up.

## Draw only when needed

A scene that rests should not draw. Keep a flag “something changed”, set it from input, loading, resizing and animation, and ask for the next frame only then. Paused scenes of ours went from tens of thousands of calls in half a second to zero. Stop as well when the tab is hidden and when the canvas is scrolled out of sight.

## When the graphics card gives up

Listen for `webglcontextlost`, prevent the default, stop the loop and show a sentence with a button to reload. Test without WebGL: the page must say so.
