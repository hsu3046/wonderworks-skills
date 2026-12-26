# Walking, running and gliding computed in code

## When to compute instead of playing clips

Compute when speed changes freely, the ground is uneven, or there is no clip. Use clips for acting: sitting down, waving, dancing. Both together work well: legs from code, arms from a clip.

## How gait.ts works

You give a position, a heading, and whether the body is in the air. It gives back twenty joints. The order matters:

1. **Distance drives the cycle.** Phase grows by `distance / stride length`. When the body slows, legs slow by themselves.
2. **Stride grows with speed.** Length is 2.3 × leg length × Froude^0.3, with Froude = v² / (9.81 × leg length): Alexander's rule from animal studies. So a child and a giant step differently without tuning. An adult makes 2.0 steps a second at 1.4 m/s and 3.0 at 3.5 m/s.
3. **Running is another gait, not a quicker walk.** Between Froude 0.42 and 0.75 ground contact falls from 62% to 38% of the cycle, both feet leave the ground, elbows bend, and the bob turns over: a walker is highest over the standing leg, a runner lowest.
4. **A planted foot stays.** Its place is fixed in the world until it lifts. Then it flies to where the body will need it.
5. **Hips come from the feet.** If a leg cannot reach, first the heel rises, then the hips sink.
6. **Two-bone solving** places the knee (`bendLimb`): two lengths and a direction to bend.
7. The trunk adds sway, twist against the arms, lean into acceleration and into bends.

```ts
const gait = new Gait(buildFor(1.75), { ground: height, swagger: 1 });
const joints = gait.update(dt, { x, y, z, heading, air });
if (gait.landed.left) footstep(joints.ankleL);
```

`swagger` 0.6 is careful, 1.5 a cartoon. `squat` bends the knees before a jump. Use `landed` for steps, so sound and picture agree. Call `place` after a teleport.

Make neighbours differ: height ±6%, `swagger`, shoulder width, a bowed back, arms. Four differences are enough for a crowd that does not look cloned.

## Symptoms and causes

| Seen | Cause | Remedy |
|---|---|---|
| feet slide | cycle runs on time, or one stride length for all speeds | distance, and the stride rule |
| moonwalk when turning | the feet belong to the body, not to the world | plant them |
| floating | shadow or sole missing the ground by a centimetre; no bob | contact height 0, bob 1 cm walking, 8 cm running |
| stiff, like a doll | knees fully straight; arms and shoulders still | stay 1.5–7% below full leg length; twist hips against chest |
| bouncing like a ball | a run played slowly as a walk | separate gaits |
| knee flicks sideways | angle difference passed half a turn; direction to bend parallel to the limb | use the sine of the difference; a second direction |
| hips drop at every step | the landing foot counts only from contact | count it from the middle of its flight |
| legs stretch for a frame | the foot target jumped when the speed did | ease the target, not the foot |
| arms twitch after landing | the cycle began anew | keep the old value and let the difference fade in 0.1–0.2 s |
| nice on flat, wrong on stairs | the foot asks the height under the body | ask under the foot |

## On a rigged model

`rigPose(THREE, model, names)` reads limb lengths from the rig, so give `rig.build` to `Gait`. The model must stand in its bind pose, upright, facing +z, and its bones must form a chain from the hips; some of our own exports had all bones side by side, and `rigPose` refuses those with a sentence. Then `rig.apply(joints)` each frame.

On our test rig, hips, knees and ankles met the target exactly; hands were up to 5 cm off when walking, because shoulders differ from rig to rig. When a hand must hold something, solve that arm again with `bendLimb` after the gait. Clone rigged models with `SkeletonUtils.clone`; a plain `clone` shares the skeleton.

Scale in the armature is the usual trap: 0.01 there makes a stride of a metre into a centimetre. `rigPose` handles it. Your own code may not.

## Jump and land

Bend the knees 0.05–0.1 s before leaving, or at least in the first pictures. In flight let the legs trail when rising and reach for the ground when falling. On landing the knees take the speed and come back in about 0.3 s; `gait.ts` does this from `air`. Keep the horizontal speed. Setting it to zero at touchdown looks like glue.

## Gliding, swimming, wings

Chain the steering: key → tilt → turning speed → position, each following the one before at its own pace. Lean first, then turn. The head turns first and the tail last; that difference is most of the charm.

Hovering is a sum of slow sine waves at speeds that do not divide evenly. Fade it out before touchdown. When landing, look ahead along the path for the ground (we used 3 s), start to brake there, and keep steering alive until the feet touch.

If the path is a curve, move by length along it. A table with too few entries makes speed surge; 4,000 for a long flight was smooth.

## What swings along

Scarf, tail, hair, straps: `chain(links)` from `ragdoll.ts`, first point pinned to the body, `rests: false`, `air: 0.85–0.9`, and `push` to keep it out of the back. At 5 m/s ours streamed at 43°. Six points are enough.

For one stiff part such as an ear, a damped spring on the angle does it: stiffness 60–70, damping 6–7. Weight shows in the delay, not in the size of the movement.
