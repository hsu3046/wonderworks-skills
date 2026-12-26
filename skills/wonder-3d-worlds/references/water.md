# Water

## Which kind

| Water | Use |
|---|---|
| Pool, pond, canal, calm river, harbour | `assets/water.js` as it is |
| River with bends and stones | `assets/water.js` with a flow map |
| Rapids, a flood, water that visitors disturb | a height field solved on the graphics card, below |
| Open sea | sum of 20–60 Gerstner waves or an FFT ocean for the surface, the same shading |
| Waterfall | its own sheet, below |

## What makes it believable, in this order

1. **Reflection of the real place**, not only of the sky. At eye height most of the picture on far water is reflection.
2. **Loss of light by depth.** Water is not a blue film: red dies first, over the length of the ray. The bed is clear at the bank and disappears in the middle.
3. **Contact.** Darker wet ground above the line, no hard cut, no straight polygon edge.
4. **Ripples of two sizes** that move with wind and current. Broken-up reflections sell the scale: 0.05–0.1 slope for a pond, 0.15–0.25 for a brisk river.
5. **Light on the bed** (caustics) in shallow sunlit water.
6. Foam only where water breaks. Too much foam is the most common mistake.

## The module

```js
const water = new Water(new PlaneGeometry(40, 140).rotateX(-Math.PI / 2), wind, {absorb: [1.3, .55, .8], ripple: .1, flow: [0, .5], shore: .12});
water.position.set(0, 0, -60);
water.uniforms.uSunWay.value.copy(sunDirection); water.uniforms.uSunColour.value.setRGB(3.4, 3.2, 2.7);
frame.render(scene, camera, [water]); // the water is not in the scene
```

Give it a simple plane that runs under the banks: the ground cuts the outline. It needs `frame.js`, which hands it a copy of what lies behind.

Loss per metre in red, green, blue: clear pool .45 .09 .06, close to pure water; green pond 1.6 .75 1.1 and dark river 2.4 1.5 1.3, matched by eye. `body` is the light that the water itself sends back; at night take it down to a fifth, or the pond glows.

**Flow map.** Red and green are the speed along x and z, 0.5 is still, over a rectangle in metres. Paint it, or compute it: follow the middle line, give full speed there and zero at the bank, bend it round stones, and blur. Keep one pixel for each 0.3–0.5 m.

It is meant for level water seen from above. It does not draw waves that rise, water seen from below, or two waters that mirror each other. The construction took 0.15 s in our test. Water cost 2.8 ms of 8.6 at 1280 × 800 on an M1 Pro, mostly for drawing the place a second time. To save, lower `mirrorScale` first, then hide grass and small things while `reflect` runs.

## Moving water with a height field

For rapids and floods, solve the shallow-water equations on a grid: depth in the cells, speed on their edges (scheme of Stelling and Duinmeijer, 2003), with friction from the bed, 10–25 cm cells and a fixed time step. A moonlit river of ours runs this way (`projects/moonlit-river` in <https://github.com/hsu3046/WonderWorks>).

- Run at least 5 seconds of it before the visitor sees it.
- Foam is born where the surface breaks: where speed drops or the front is steep. The current then carries and tears it, and it dies in 2–6 seconds. A picture of foam that slides over the river is recognised at once.
- Carry foam with a sharp filter (Catmull-Rom) on a grid twice as fine; the ordinary linear one smears it within a metre.
- Stretching a pattern along the flow by more than its own grain gives “knitted” water.
- Skip dry cells, and read the far part with fewer samples: our rapids went from 18 to 14 ms a frame.

## Waterfall

Water speeds up as it falls, so draw it by the time since it left the lip, not by height: with 3 m/s at the lip and 5.4 m/s² for sheets that air slows down, patterns stretch and tear by themselves. A scrolling texture at constant speed looks frozen or like a conveyor belt. Let strands part towards the bottom, fade patterns before they are finer than a pixel, and hide the foot in spray that drifts with the wind.

## Things in the water

- A post, reed or stone must cross the surface, with a dark wet band above it and foam only on the upstream side.
- Fish and leaves below the surface belong to the solid scene, so that they are bent and dimmed. Leaves on it lie 2–5 mm above and move with the flow.

## When it looks wrong

| Symptom | Cause |
|---|---|
| Grey paint, plastic | no reflection of the place, or only one size of ripple |
| Milky | `body` too bright, or absorption the same in all colours |
| Curtains or stretched bed at the lower edge of the screen | refraction reads outside the picture; the module shortens the shift there |
| Objects in front smear into the water | samples nearer than the surface were not rejected |
| White closed line along the bank | foam without a torn pattern |
| Saw teeth at the bank | depth compared at coarse vertices instead of pixels |
| One wide white patch under sun or moon | roughness too high; it should break into many small glints |
| Mirror shows a halo or the wrong height | the plane's height differs from that of the mirrored camera, or the ground pokes through |

Compare with photographs of the same kind of water in the same light. Nobody remembers correctly how dark a pond is.
