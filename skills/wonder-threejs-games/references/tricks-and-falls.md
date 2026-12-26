# Boards, tricks and falling bodies

## Boards and vehicles

Simulate what the player feels: speed, slope, grip, balance. Not the wheels one by one.

- State: position, speed along the board, heading, height, vertical speed, on the ground or not. 120 steps a second.
- **One height function** for physics, picture and shadow. Two versions, even with the same formula, drift apart after the first change.
- On the ground: gravity along the slope, rolling resistance, push as a short burst, and side grip that turns speed towards the heading. Turning costs a little speed.
- In the air: only gravity and rotation. Allow slight steering; none at all feels broken.
- Leaving a ramp: speed turns into height by the angle at the edge. Compare the slope a short way ahead with the slope under the wheels; when it falls away faster than gravity can follow, the board is flying.
- **Real gravity is often wrong for play.** With jumps at 1.4 m height and 0.89 s in the air there was no time for tricks. Gravity 14 and a take-off speed of 8 m/s gave 2.2 m and 1.14 s, and players called it natural. Choose air time first, then calculate: time = 2v/g, height = v²/2g.
- Bumping into an edge: turn speed aside along the edge (we turn by 1.5 times the angle of impact) before you let anybody fall.
- Balancing is an upside-down pendulum: lean grows by itself, keys push against it. Start gently, and let it become harder with time.

## Commands for tricks

People press keys roughly together, not exactly.

| Rule | Value |
|---|---|
| keys count as one chord | within 0.07 s |
| a direction is remembered | 0.3 s |
| a jump pressed too early still counts | 0.14 s before touchdown |
| trick lasts | 0.4–0.56 s, up to 1.35 times faster if the ground comes |
| time after landing to go on with a combo | 2.2 s |

A key that was already down **before** the jump does not count as a command, or steering turns into tricks nobody asked for.

**Predict the landing.** At each step run the flight forward (we look 2.6 s ahead) to the moment and slope of touchdown. With that you can refuse a trick that does not fit, speed up one that nearly fits, and turn the board to the slope in time. Before we did this, tricks were refused because the landing came sooner than assumed.

**Forgive in degrees.** Clean: under 0.25 radians off. Sketchy: landed, but half the points and a wobble. Fall: over 0.9–1.05 radians. Two results only, perfect or fallen, make people stop.

Points: combo multiplies up to 8, a repeated trick counts half. Otherwise everybody repeats the easiest.

Teach by slowing down: in the lesson, time runs at 0.2–0.7 until the right key is pressed. Leave 1.6 s to read a line.

After a fall: back on the board within 1.6 s at the last safe place, and move the camera there without gliding.

## Falling bodies

A fixed death animation is always wrong: against walls, on slopes, and at the third repetition. `ragdoll.ts` takes the last pose of the gait and lets it fall.

```ts
const fall = new Ragdoll(HUMAN, gait.joints, { speed, ground: height, push: outOfWalls });
fall.hit(point, { x: dir.x * 75, y: 6, z: dir.z * 75 });
// every step
if (fall.awake) { fall.update(dt); fall.read(joints); }
```

How it works: points with mass (Verlet), bones as fixed distances, braces that keep the trunk from folding, limits for knees, elbows, hips and neck, 240 steps a second.

**Impulse is mass times speed** in N·s. 8 is a nudge, 28 on the head or 75 on the chest topple a person of 75 kg, 200 throws. A real bullet has only 2–5 N·s; games exaggerate, because players want to see the hit.

What makes it look alive:

- **Legs give way within 0.16 s, not at once.** `brace: 0` drops like a sack.
- **Keep the walking speed**, or the body falls straight down in the middle of a stride.
- **Hit where the shot hit.** A shoulder turns the body, a shin trips it.
- A little randomness in the legs, from the seeded dice.

What we measured in 200 seeded falls on flat ground: at rest after 0.9 to 3.5 s, typically 1.4; bones changed length by at most 14 mm; at most 8 mm below the floor; no knee bent the wrong way by more than 3 cm. About 0.03 ms a frame for each body on an M1 Pro.

| Seen | Cause | Remedy |
|---|---|---|
| trembles on the floor | never put to sleep; bounce | calm down after about 1 s, then stop computing |
| explodes at the start | joints begin inside the floor or past a limit | lead them back at limited speed |
| knees bend forward | limit measured against the shin, not the trunk | take the front from hips and shoulders |
| folds like cloth | no braces in the trunk | hip–shoulder distances, also crossed |
| hands sink into a slope | floor asked at one point | ask under every point |
| slides like on ice | no friction | `grip` 0.7 |
| many at once are slow | everybody computed at full rate | sleep; keep 12–14 at most, remove the oldest; freeze far ones |

**Getting up**: `blendPose(out, fallen, wanted, share, bones)` mixes from the lying pose into an animation over 0.4–0.6 s (rule of thumb) and keeps bones at their length. Choose a clip that starts lying on the same side.

**Not covered**: bodies pushing each other, being dragged, or carrying each other. For piles and joints with motors use a physics engine such as Rapier, and expect to download a WebAssembly file.
