# Fog, haze, clouds, moonlight and visible air

## Three things that are often mixed up

| | What it does | Tool |
|---|---|---|
| Haze | far things take the colour of the horizon | distance term, everywhere |
| Ground fog | lies in a layer, drifts, hides feet and shows tops | ray march through a layer |
| Glow | damp air lights up around a lamp | closed formula for each lamp |

`assets/layered-fog.js` holds all three and is drawn by `frame.js`:

```js
const fog = new LayeredFog(wind, {base: 0, thickness: 1.2, density: .05, clear: .6, haze: .001, lamps: [{position, colour}]});
const frame = new Frame(renderer, {fog});
fog.uniforms.uSunWay.value.copy(sunDirection);
```

Turn off `scene.fog`, or distance is counted twice. `density` is the loss per metre at the ground: .02 veil, .05–.08 morning fog, .3 a wall. In .1 fog, half the light is gone after 7 m, so start low. `clear` opens gaps; without them fog is just grey glass. It marches at half resolution with 24 steps and cost about 2.2 ms at 1280 × 800 on an M1 Pro.

The four colours decide the picture. Take `uFogSky` from the sky overhead, `uFogSun` from the sun, and `uHazeColour` from the sky just above the horizon, measured in the same render before tone mapping.

## Near and far must be one air

- The backdrop must meet the horizon colour. If a painted mountain has its own haze, exclude it from yours or lower the strength; otherwise a seam runs where model and painting meet.
- Judge at three distances: 20, 100 and 500 m. Each step should be paler and bluer (warmer towards a low sun), with less contrast.
- Haze thins upwards, so the zenith keeps its colour. `uHazeTop` is the height at which it falls to a third.
- Fog reaches a slope as a level line. Base and thickness come from the terrain, not from taste.

## Why fog looks wrong

| Symptom | Cause | Cure |
|---|---|---|
| Halo around trees | half-resolution fog blended across depth | weigh neighbours by distance (done in the module) |
| Rings or steps | too few steps, all starting alike | a start that differs for each pixel; more steps only then |
| Slides over the screen like a film | sprites that face the viewer | a volume fixed in world space |
| Hard patches that never pass a trunk | flat cards | march against the depth picture |
| Even grey | no gaps, no direction of light | raise `clear`; brighten towards the sun |
| Boils on the spot | noise changes faster than it moves | let it drift with the wind and change slowly |
| Glows inside a house | the layer knows no walls | keep `base` below the floor, or mask rooms by box |

## Fog that collects and flows

For fog as the main subject, simulate its depth on the terrain with the same shallow-water solver as water, with a gravity of about 0.16 m/s² instead of 9.8: it pools in valleys and spills over saddles. March through that depth field, with soft noise only at the top. One mountain of ours used up to 76 steps, skipped clear air, and reused earlier frames with a limit on how far old values may differ. Without that limit, trails follow the camera. Example: `projects/fog-mountain` in the public repository <https://github.com/hsu3046/WonderWorks>.

## Clouds

- Seen from the ground: a dome with a painted or rendered sky, plus one slow layer that moves across. Shadows of clouds moving over the ground do more for the place than detail in the sky.
- Flown through or over: march a 3D noise of 64³–128³ that repeats, quarter resolution, blended over frames. Leave it out on phones.
- Two overlaid noises lose contrast where they mix. Divide by `sqrt(s*s + (1.-s)*(1.-s))` around the mean.

## Moonlight and night

- Night in pictures is not black. To start: sky (.03, .045, .09), the moon a slightly blue DirectionalLight of 0.2–0.5, exposure 1.4–1.8, lamps three to four stops above their surroundings. Keep some detail in every shadow.
- Colour fades in the dark except around lamps. Reduce saturation of unlit surfaces by a third.
- The moon needs a partner: wet stones, water, fog. On dry ground it reads as a dim day.
- Lamps: warm, few, with a reason, each with a pool on the ground from the bake. One bright lamp in fog beats ten.
- Many small lights, such as hundreds of lanterns, can be baked into one low-resolution ground picture; ours needed 256 × 272 pixels for 314 lanterns.

## Air flow as a view

To show heating, ventilation or smoke, compute first and draw second; do not animate what looks plausible.

1. Solve temperature and speed on a grid (20–30 cm cells for a room) in a worker, with walls, openings and sources of heat. Let it settle for some minutes of simulated time before showing it.
2. Write the assumptions beside the picture: temperatures, powers, open doors, cell size. A 30 cm grid cannot tell a gap of 5 cm from one of 10, so do not claim it.
3. Draw specks of dust carried by the solved speed: life 2–8 s, a trail of the last second limited to about 1.2 m, brightness rising with speed. Add one coloured section that the visitor can place, with a scale in degrees and a fixed range.
4. Draw the room quietly: pale, little contrast. The air is the subject.
5. Offer “before and after” with the same camera, colours and range.
