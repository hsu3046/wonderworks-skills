# Movement

## Ease with a reason

| Situation | In `film.py` | Time |
| --- | --- | --- |
| Something arrives | `"out"`, `"snap"` | 0.25–0.5 s |
| Something leaves | `"in"` | about two thirds of the arrival |
| Travel between two rests, camera | `"inout"` | 0.6–1.5 s |
| A jump, a throw, a push | `"windup"`, or keys that pull back first | pull back 4–10 frames |
| Light, rubbery or proud | `"back"`, `spring(damping=0.35)` | settles in 0.5–0.8 s |
| Heavy | `spring(damping=0.7)`, small squash, dust, a low sound | |
| Machines, clocks, reels | `"hold"` or a fast step and a stop | 2–5 frames |

The times are rules of thumb; move them until the action lands on its beat. Constant speed is right only for things that really have it: belts, planets, scrolling paper. A thrown thing follows a parabola: even sideways, `4*p*(1-p)` in height.

## Make it one event

- **Overlap.** Parts start and stop at different moments: the body first, then what hangs on it. Offset letters by 0.02 s, larger parts by 2 to 6 frames.
- **Anticipate.** Before a big move go a little the other way.
- **Follow the hit.** On contact: squash for 2 or 3 frames keeping the volume (`scale=(1/sqrt(s), s)`), neighbors hop with a delay for their distance, the camera shakes 5 to 10 pixels and is still again within 0.2 s.
- **Hold.** After each event leave at least 8 to 12 frames in which nothing new starts.
- **Contrast.** Fast after slow, still after busy. A stop of 4 to 8 frames before the loudest hit does more than any extra effect.

## Transitions that say something

Pick one where the last thing of scene A does a job in scene B: a counter's hole becomes a window, a wiped line becomes the horizon, a falling column carries the new color with it, a thing passes close to the lens and the world behind it has changed. Match direction and speed over the change, so that the eye arrives where the next thing begins. Reserve hard cuts for the beat, and list them in `CUTS`, or motion blur will mix the two scenes.

## Camera

Move it for a reason: to make room, to follow, to reveal. One move at a time, eased at both ends, and never at the moment when words must be read. Zoom about the point of interest rather than the middle of the frame. When things must appear or leave, let the camera's own frame do it: a lamp or a wall that pops up inside the picture is the most common fault in 3D films.

## Loops

Everything repeats a whole number of times in the length of the film: angles use `TAU * t * n / SECONDS`, wandering comes from `k.sway`, particles are born and die inside the period. Set `LOOP = True` so that blur wraps, and mix with `out(loop=True)` so that the ring of the last sound is heard at the start. Draw frames 0 to N−1; a frame N equal to frame 0 makes a stutter.

## Motion blur

The kit averages several sub-frames in linear light. `SHUTTER = 0.5` is the look of film; 0.25 is crisp; above 0.8 turns to smear. Use enough `SAMPLES`: speed in pixels a frame × shutter ÷ samples should stay under about 6 (rule of thumb), or you see separate copies. Eight serve most films. Still frames cost only two drawings.

Fast rotation is the exception: a needle or spoke that turns more than about 15 degrees a frame (rule of thumb) becomes a grey fan. Slow it down or show it in positions.

## Physical things

If a real tool or machine appears, look up how it works before you draw it. Scissors cross at a pivot, one blade goes under the paper, and the paper is whole until the blades meet it. A needle passes through the cloth. A hand could do it at that speed. A reel stops with its digit in the window, not between two. Then enlarge ten frames around the contact and check that things touch and do not pass through each other. For falling, rolling and leaning, solve the contact and not the look: in `assets/example_shot.py` the lean of each tile follows from its neighbor in one line.

## When it looks wrong

| You see | Cause | Do |
| --- | --- | --- |
| Floats, has no weight | Same ease everywhere, no contact | Faster fall, squash, sound and shadow at the contact |
| Mechanical | All parts start and stop together | Offset them, vary lengths by 10–20 % |
| Restless | Something always starts | Remove a third of the moves, lengthen holds |
| Eye arrives late | Two actions at once, or no anticipation | Separate by 6 frames, lead with a small move |
| One frame flashes or jumps | Two conditions overlap at a change, or a time before 0 | `review_film.py --strip SECOND`; compare every sudden change with the plan |
| Thing vanishes just before a hit | Its color changed before its new ground arrived | Tie the color to the edge of the ground (`clip`), not to a time |
| Old and new words mix | One still fades while the next arrives | Let the first be gone for 3 frames |
| Stutters on some frames | Position rounded to pixels, or `int(t * fps)` just below a whole number | Keep floats; add 1e-6 before `int` |
| Dead in the hold | Exactly equal frames for over half a second | A sway, a blink, the next thing looking in |
