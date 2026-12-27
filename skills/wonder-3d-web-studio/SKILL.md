---
name: wonder-3d-web-studio
description: "Plan, direct and check a 3D web work: look, loading, frame rate before and after, screenshots, video. From idea to release, with scripts that take pictures, compare speed and record preview films. Use to start an interactive 3D project, when a scene looks cheap, stutters or loads slowly, and before showing it. Not for ordinary websites. (3D 웹 작품, 인터랙티브 3D, Three.js 프로젝트, 성능 비교, 미리보기 영상)"
license: GPL-3.0-only
compatibility: Scripts need Node 22+ and Chrome or Chromium; recording also needs ffmpeg.
---

# A 3D web work from idea to release

This skill holds the whole together: what to decide first, in which order to build, and how to know that it is good. The parts have their own skills. Load one when you reach its step, not before:

| Step | Skill, if installed |
|---|---|
| Characters, props, cleaning meshes, rigs | `wonder-blender-models` |
| Generated models, pictures, credits | `wonder-tripo-higgsfield` |
| Places, light, water, fog, walking | `wonder-3d-worlds` |
| Play, controls, bodies, levels | `wonder-threejs-games` |
| Music and sound | `wonder-music-sfx` |
| Films rendered in Blender | `wonder-motion-graphics` |

Without them, go on with what is here.

A project may have skills or documents of its own for adding, filming and releasing works. Read those first: their lengths, sizes and names win over the values here.

## 1. Agree on the picture

Write down in five lines: what the visitor sees first, what they can do, how it feels, what it must not become, and where it will be published. The last line decides rights, file sizes and phones.

Offer **two or three directions that differ in idea**, each with one sentence about the cost. Show pictures when the look is open. Let the user choose before you build. Redoing a chosen model later costs more than all sketches together.

## 2. Build in this order

1. **A grey version that moves**: scale, camera, controls, with boxes. Play it. If it is no fun or no pleasure in grey, detail will not save it.
2. **Light and horizon**: one sun or key light, sky, fog, tone mapping. Judge every material in this light only.
3. **The one thing people will look at**: hero, car, building. Put a third of the effort here.
4. **Surroundings**, in falling detail with distance.
5. **Motion**: weight, contact, wind. Nothing in a living scene stands completely still.
6. **Sound.**
7. **The page around it**: start, loading, errors, phone, keyboard.
8. **Speed**, measured before and after each change.

Show the user something that runs after steps 2, 3 and 5. Read [process.md](references/process.md) for sketches, dividing the work between agents, and handing over.

## 3. Look at it as a visitor

```sh
node scripts/shot.mjs http://localhost:5173 out/ --sizes 1280x720,390x844 --do "click:#start;wait:3"
```

It photographs every size and lists errors, blank pictures, overflow, unnamed and tiny buttons. **Open the pictures and look.** Then compare with the reference side by side and name three differences, largest first. Repair these three, take new pictures, and repeat until the largest difference is a matter of taste. Details: [art-direction.md](references/art-direction.md).

You stop seeing your own work. Before the user sees it, give a fresh agent only the brief and the pictures, repair the worst fault it finds, and keep the new version only if it wins against the old one unlabelled. Two rounds at most. The request to copy is in [review.md](references/review.md).

Check motion in a film, not in single pictures: feet that slide, objects that pop up, flicker.

```sh
node scripts/record.mjs http://localhost:5173 look.mp4 --seconds 8 --before "click:#start;wait:1"
```

That films in real time, which is right for finding faults. Draw a film for others one frame at a time, at 60 fps: `--draw`, with `--blur` for fast motion and `--still` for one picture, explained in [check-and-film.md](references/check-and-film.md).

## 4. Measure instead of guessing

```sh
node scripts/measure.mjs http://localhost:5173 --do "click:#start" --pause "click:#pause"
node scripts/measure.mjs http://localhost:5174 --against http://localhost:5173 --do "click:#start"
```

The second line lets the old and the new version take turns, because a laptop that grows warm makes whichever ran second look slower. Causes and remedies: [performance.md](references/performance.md).

Turn repeated complaints into a number: how far a planted foot moves, how many shots hit the visible body, how many objects appear within 50 metres. A number stays repaired; an impression comes back.

## 5. Before you call it finished

- It starts with a picture, not with an empty screen, and START is there with the first picture.
- It works with keyboard, mouse and touch, and says how in one line.
- Paused or hidden, it draws nothing and is silent.
- Missing files or missing WebGL lead to a sentence and not to a black page.
- With reduced motion set, the camera does not sway.
- Every asset has an origin and a licence in a notice beside the work.
- Someone has played it on a real phone. If not, say so.

The page around the canvas is described in [page-and-controls.md](references/page-and-controls.md). Making the preview film and the traps of measuring are in [check-and-film.md](references/check-and-film.md).

## Report

Say what changed for the visitor first, then numbers with the machine they were taken on, then what you did not test. Do not claim that it looks or sounds good because a script passed. Publishing, pushing and spending credits need the user's clear yes each time.

## Neighbours

`web-realtime-performance` covers the life of the frame loop and GPU budgets, `web-reference-analysis` the study of an existing site, `web-3d-interaction` dragging and touch arbitration, `web-glow-postprocessing` bloom. Use them if they are installed.
