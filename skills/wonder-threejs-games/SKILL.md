---
name: wonder-threejs-games
description: "Build or fix a Three.js game: controls, aiming, camera, walking, falling, shooting, difficulty, HUD. Covers walkable spaces, keyboard, mouse and touch, walking and running without clips, waves, balance by simulation, and playing the finished build without a screen. Use when controls feel wrong, feet slide or a game is too hard or too easy. Not for modelling, scenery, sound or page layout. (게임 조작, 조준, 캐릭터 걷기, 래그돌, 난이도)"
license: GPL-3.0-only
compatibility: Scripts need Node 22.18+; play_test.mjs also needs Chrome, Chromium or Edge. The assets are TypeScript without dependencies.
---

# Games and walkable spaces in Three.js

A game feels good when the character answers at once, movement has weight, and difficulty was measured. None of that comes from better models, so build it with capsules first.

## Order of work

1. **Write the rules without Three.js.** One state object, one `step(state, input, dt)`, a list of events. No page, clock or `Math.random` inside. Shape to copy: `assets/example-rules.ts`.
2. **Connect loop and controls.** Copy `assets/fixed-step.ts` and `assets/controls.ts`. Play with a capsule until moving about is pleasant.
3. **Add the body.** `assets/gait.ts` walks, runs, jumps and lands from the position alone; `assets/ragdoll.ts` takes over when somebody falls; `assets/rig-pose.ts` puts both on a rigged model.
4. **Add the answer to every action** within 100 ms: `assets/hit-feedback.ts`, sound, a mark on the target.
5. **Measure difficulty** with `scripts/balance.mjs`, then let a person play.
6. **Dress it**: model, place, light, sound. Change no rules in this step.
7. **Play the finished build** with `scripts/play_test.mjs` on a desktop and a phone size, and look at every picture.

Copy the assets into the project and change them there. They need no package; `rig-pose.ts` is handed your copy of Three.js. For boards, gliding and aim help there is text, no code.

## Which file to open

| When you are about to | Read |
|---|---|
| set up loop, pause, restart, seeds, or tests | [loop-and-testing.md](references/loop-and-testing.md) |
| do keys, mouse, touch or the camera; aiming or motion sickness complaints | [controls-and-camera.md](references/controls-and-camera.md) |
| make somebody walk, run, fly, or wear something that swings | [movement.md](references/movement.md) |
| do boards, vehicles, jumps, tricks, or falling bodies | [tricks-and-falls.md](references/tricks-and-falls.md) |
| do shooting, recoil, enemies, waves, supplies, difficulty | [shooting-and-balance.md](references/shooting-and-balance.md) |
| lay out start screen, HUD, touch buttons; or frames are slow | [interface-and-cost.md](references/interface-and-cost.md) |

Numbers in these files were measured or settled by play in our own works in 2026 unless a line says otherwise. They are good first values, not laws.

## Decisions to settle first

Ask, or choose and say so: first or third person; what one minute of play looks like; what ends a game; keyboard only, or phones too; how long until a new player should lose for the first time.

## Controls everybody already knows

Use the same scheme in every place that can be walked, so nobody learns twice:

WASD moves, arrow keys turn the view, Shift switches between walking and running, Space does the main thing, mouse turns the view, Esc or P pauses, R reloads, E uses. Touch: left thumb is a stick wherever it lands, right thumb turns the view, buttons for the rest.

`controls.ts` does all of this, including the traps: physical key codes for other keyboard layouts, keys that stay down after the window loses focus, Space pressing the last clicked button, presses shorter than a frame.

## Rules that save a day

- **Turn the view per frame, simulate per step.** Aim that waits for a step feels heavy.
- **A tapped arrow key must turn less than one degree, and a held one must speed up.** One constant speed is always too coarse for aiming or too slow for turning round.
- **Feet follow distance, never time.** Otherwise they slide.
- **Physics and picture use the same height function**, or wheels and feet sink and float.
- **Aim where the crosshair is drawn.** Recoil that moves only the picture teaches the player to miss.
- **Change one thing per wave and say which**, or players feel only "harder".
- **A script that clicks by selector proves nothing.** Ours passed while the start button was outside the window. `play_test.mjs` refuses to click what a person could not.
- **Reduced motion** gets a third of the shake and no stopped time.

## Commands

```bash
node scripts/balance.mjs assets/example-rules.ts --games 300
node scripts/balance.mjs src/rules.ts --sweep speed=1.2,1.5,1.8
node scripts/play_test.mjs --serve dist --page "index.html?seed=7" --steps steps.json --out shots
node scripts/play_test.mjs --serve dist --phone --steps phone.json --out shots
```

Both explain themselves with `--help`. A first `steps.json`:

```json
[ {"click": "START"}, {"down": "KeyW"}, {"wait": 1}, {"shot": "walk"}, {"up": "KeyW"},
  {"measure": 3, "as": "standing"}, {"expect": "!document.hidden", "say": "visible"} ]
```

## Finished means

- Starts, pauses, resumes, ends and restarts three times in a row without a reload.
- Same seed, same input, same result.
- Weak, usual and strong simulated players end in clearly different stages, with no wall. A flawless one is not lost early.
- No frame over 50 ms while the most enemies are on screen, no error in the report.
- Works with keyboard only, and with two thumbs.
- Somebody who did not build it has played it. Ask what they tried to do, not whether they liked it. Before that, give a fresh agent only the goal of the game and the pictures of `play_test.mjs`: does it know what to do, and what kills the player? Repair the worst true fault, two rounds at most. It cannot tell whether play feels good.

## Neighbours, if installed

`wonder-blender-models` for characters and rigs, `wonder-3d-worlds` for places and floors, `wonder-music-sfx` for sound, `wonder-3d-web-studio` for the whole project and speed comparison. `web-3d-interaction` turns objects by dragging, `web-realtime-performance` covers the frame loop of a page. Without them: a capsule, a flat floor and short generated tones are enough to judge play.
