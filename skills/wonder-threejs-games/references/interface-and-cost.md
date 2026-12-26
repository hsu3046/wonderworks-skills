# Interface, phones and frame time

## Start

- One large START button in the middle or lower middle, inside the window at every size, reachable with Enter. RESTART later stands in the same place.
- Show the character or the place behind it, with the controls in one line. For touch, show the touch controls instead.
- Compile before the first picture: lights and environment first, then `await renderer.compileAsync(scene, camera)`, with one of everything that appears later in the scene. Otherwise the first shot or first enemy costs a long frame. In Three.js r186 this covers hidden objects, but counts only visible lights: a lamp switched on later through `visible` rebuilds every material, so keep it in the scene with intensity 0. Pictures still load to the card on first use; `renderer.initTexture` does that early.
- The click on START is also the permission for sound and mouse capture. Do both there.

## During play

Show only what changes a decision: life, rounds, wave or goal, score. In our works every correction of the HUD asked for less, never for more.

- Corners for numbers, middle for the crosshair, a line in the upper third for messages of 1–2 s.
- Text 16 px and more, on a plate of its own at 80% or more: the scene behind it changes.
- `font-variant-numeric: tabular-nums`, or the score jumps about.
- Change page text only when the value changed. Writing `textContent` 60 times a second costs layout.
- Do not rely on colour alone: a low bar is also shorter, a warning also has a word or a sound.
- Settings at the bottom right, closed. Volume, sensitivity, reduced motion, keys.

**Changing keys**: store `action → codes` and pass them as `bindings`. Catch the next key press, refuse Escape, and swap when a key is taken. Show the name printed on the user's keyboard with `navigator.keyboard?.getLayoutMap()` where it exists.

**Languages**: no text in the rules, only names of events; give one table for each language. Korean and Japanese need `word-break: keep-all` or normal respectively, and room: check the longest at 390 px.

**Best score**: `localStorage` inside `try`, because private windows can refuse. Store a version number next to it, and start again when the rules change.

**Reduced motion** (`prefers-reduced-motion`): `HitFeedback({ calm: true })`, no bob, no widening of the view, no flashing. Offer the same as a setting.

## Phones

- Buttons 44 px at least, the fire button 80 or more, 8 px apart. Thumbs reach the lower third.
- `env(safe-area-inset-…)` with `viewport-fit=cover`, or buttons lie under the home bar.
- `touch-action: none` and `user-select: none` on game elements, `-webkit-tap-highlight-color: transparent`, or a grey square flashes round every button.
- `100dvh`, not `100vh`: the address bar comes and goes.
- Portrait: widen the field of view by about a quarter, and move the character to the side.
- Life and rounds go to the top; hands cover the bottom.
- Test with real fingers. The simulator of the desktop browser knows neither heat nor a palm at the edge.

## Frame time

16.7 ms for 60 pictures a second, 8.3 for 120. On a phone aim for 10 on a fresh start, since it slows down when warm.

Look for the cause in this order:

1. **Pixels.** Make the window half as large. Much quicker? Then lower the pixel ratio (at most 2, about 2.2 million pixels in all), shadow size, effects on the whole picture.
2. **Draw calls.** `renderer.info.render.calls`. Up to about 100 on phones and a few hundred on desktops (rule of thumb). Join still things, instance equal ones.
3. **Rules.** The processor time of `simulate`. Usually enemies compared with each other, or rays against meshes.
4. **Garbage.** Regular long frames every few seconds: something new is created in every frame.

**Adapting**: every 100 frames compare the average. Over 24 ms lower the resolution by a tenth, under 18 ms raise it by a twentieth, between 0.6 and 1. Lower quickly, raise slowly, or it swings.

**Instancing** (Three.js documentation, December 2026): after `setMatrixAt` set `instanceMatrix.needsUpdate = true`; for moving instances use `setUsage(DynamicDrawUsage)`, and either call `computeBoundingSphere()` or turn culling off, since otherwise they vanish or cannot be hit by rays. Our test game draws up to 40 people from three instanced meshes: 14 draw calls. On an M1 Pro a frame took 8.3 ms in the middle case, and in a crowded wave 95% stayed under 16 ms.

**Pools**: bits, flashes, boxes and sounds are created once, and reused in a ring. 64–72 bits are plenty. Create vectors outside the function that runs in every frame; `gait.ts` and `ragdoll.ts` write into the objects they were given.

**Shadows**: one light, the map fitted to the play field, 2048 on a desktop and 1024 on phones. Distant figures get a dark disc.

**Leaving**: stop the loop, call `dispose()` of the input, geometries, materials and textures. A second visit without that doubles listeners, and every key counts twice.
