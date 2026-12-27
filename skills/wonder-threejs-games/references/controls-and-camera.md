# Controls and camera

## Aiming with arrow keys

A key is either down or up, yet has to serve two wishes: "a little to the left" and "turn round". Our first version turned at a constant speed. A short tap went 8 degrees, and the owner's verdict was that aiming jumped too far.

What works, in `controls.ts` as `AIM`:

| Held for | Turned, with `AIM` |
|---|---|
| 0.04 s, a tap | 0.5° |
| 0.1 s | 1.2° |
| 0.2 s | 5° |
| 0.5 s | 42° |
| half a turn | 1.5 s |

Every press gives a fixed small turn at once (`tap`), so that even a press between two frames counts. Then speed rises from slow to fast on a smooth curve. Up and down get 65% of it. When only looking round a place, use `LOOK`: nearly full speed at once.

At distance `d` a target of width `w` covers `w / d` radians. Half a metre at 20 m is 1.4°, so one tap has to be clearly below that.

Changing direction starts the curve again. When zoomed in, pass `zoom` to `look`, so that the same hand movement covers the same distance on screen.

## Mouse

- Capture it with `lock()` from a click. 0.001 radians for each count is a good start; offer a setting from a half to double.
- Ask for `unadjustedMovement`, and retry without it: not every system has it.
- After Escape, Chrome refuses a new capture for about a second. `lock()` tries for 2.2 s, or the resume button seems dead.
- Losing the capture means pause. Escape reaches the browser first, not your key listener.
- When capture is impossible, dragging turns the view.

## Traps with keys

| Symptom | Cause | In `controls.ts` |
|---|---|---|
| WASD does nothing in Korean, Japanese or on a French keyboard | letters compared with `event.key` | uses `event.code` |
| character walks on by itself | key-up went to another window; macOS also drops it for letters held with Command | releases all on blur, hidden tab, shortcut |
| Space starts the game again, or presses a button | the clicked button kept the focus | removes the focus after a click by mouse |
| holding fire stops when another key goes down | relied on the repeat of the system | asks `held`, the rules repeat |
| a quick jump press is lost | pressed and released between steps | kept until the next step |
| jump pressed just before landing is ignored | no buffer | `pressed('jump', 0.14)` looks back 0.14 s |
| jump pressed just after the edge is ignored | the rules ask only “on the ground?” | yours to add, see below |
| page scrolls, typing a name moves the player | no `preventDefault`, or it is everywhere | only for bound keys, never in text fields |

People press at the edge as they see it, and that is a moment too late. Let a jump count for 0.08–0.12 s after the ground has ended (rule of thumb). Ask for the ground first, because `pressed` uses the press up, and close the window with the jump, or one press jumps twice:

```ts
s.air = grounded ? 0 : s.air + dt;                 // seconds without ground
if (s.air <= 0.1 && intents.pressed('jump', 0.14)) { s.air = Infinity; s.rise = JUMP; }
```

On the first step after a jump the feet may still touch: count as grounded only while `rise <= 0`.

Shift **toggles** running. Holding it through a long walk tires the hand; offer holding as a setting. Say on screen which one is on, for a second.

## Touch

The stick appears where the left thumb lands, within the left 42% of the screen, with a dead zone of 14% and full speed at 52 pixels. The right thumb turns the view; slow drags are finer (0.0019 radians a pixel) than quick ones (0.0048). `touch-action: none` on the canvas, or the browser takes the finger. Buttons call `intents.press('TouchFire')`, with that name added to `bindings`.

## Camera

**First person.** Eye 1.6 m, slightly below the top of the head. In a shooter lower it to 1.45–1.5 m: at head height a level view hits heads without aiming, and in our simulation 33–67% of beginners' hits were headshots. Lowering it brought them to 4–25%. Field of view 70–77° upright; on portrait screens multiply by about 1.24. Head bob at most 5–9 cm, zero with reduced motion.

**Third person.** Direction follows the player's view at once. Only the position is soft:

```ts
eye.lerp(wanted, 1 - Math.exp(-frame * 16));   // same result at any frame rate
```

- `lerp(wanted, 0.1)` without the exponential changes with the frame rate.
- Stand 3 m behind and 0.6 m to the side, so that the character does not cover the target. Draw the crosshair where the shot of the rules goes, projected on the screen, not at its middle.
- For boards and vehicles look 1.4 m ahead of the subject and turn after its movement at about 10/s.
- Follow only part of a jump. A camera that rises with the jumper hides the height.
- Walls: cast from the head to the wanted place and stop 0.2 m before the hit (rule of thumb). In at once, out slowly. Fade leaves and thin things instead.
- Floors: sample the height at several points round the camera, not only below it.
- Speed: widen by about 6° when running, over 0.3 s.
- After a teleport or restart put the camera there at once. A long flight through walls makes people sick; a short fade does not.

**Motion sickness**: never turn or roll the view without the player's hand, keep the horizon level, let speed build up over 0.1–0.2 s, keep the frame rate even. Recoil and shake are the exceptions: short, small, and off with reduced motion.

## Walking through a place

Walk 3.1 m/s and run 6.8 m/s suit large rooms: true walking speed (1.4 m/s) feels like wading on a screen. Ease the speed at 9/s. Against walls try x and z separately, so that people slide along. Divide long frames into small steps, or a slow computer walks through walls.
