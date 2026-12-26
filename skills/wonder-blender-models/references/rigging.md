# Rigging: joints, weights, moving parts

For `rig_humanoid.py`, and for what it leaves to you. Bone counts, weight shares and percentages come from our works in 2026; the rest are rules of thumb.

## How many bones

| Use | Bones |
|---|---|
| Walks, runs, falls | 18–21: hips, spine, chest, neck, head, shoulder, upper arm, lower arm, hand, thigh, shin, foot, toe |
| Seen close while elbows and knees bend deeply | plus half bones (below) |
| Speaks, bites | plus a jaw |
| Holds things | plus a grip bone in the palm, without weights |
| Moving fingers | only when the camera is on the hands; otherwise sculpt a relaxed hand |

A body on a single trunk bone slides like a plank. Hips, spine and chest must turn against each other.

## Joints

`--guess` finds them from cross-sections of an A-pose or T-pose and writes `joints.json` and an overlay picture. It was right on three different bodies, but check:

- Shoulder: a hand's width inside the outline of the arm, not at the sleeve seam.
- Hip joint: at the height of the crotch or slightly above, over the knee.
- Knee and elbow: a little in front of and behind the straight line, or bending has no direction.
- Under loose clothes, joints go where the bone would be, not mid-cloth.

**Four-legged animals:** `--guess` cannot do them. Write the joints by hand under the same names, front legs as arms; ears, jaw and tail go into `"extra"`. Of the test poses only stride and look round mean anything. Front legs drag the belly along, so give the middle of the belly to the trunk with a script of your own. Our finished squirrel had 18 bones.

## Weights

The order, in the script and by hand:

1. **Heat** on the joined surface. It fails on models made of loose pieces, so those get a closed voxel copy as helper, and weights are carried over.
2. **Fill** points without weight from their neighbours.
3. **Rules**: no weight for the other side of the body, none for bones far off in the skeleton. All rules fade; a hard border makes neighbours jump.
4. **Smooth**: 4 rounds for tight skin, 8 normal, 10–20 for loose clothes.
5. **Rigid parts** follow one bone: skull with hair and glasses, helmet, shoe, watch. `--rigid head=box:…`
6. **Four bones for each point.** Subtract the fifth weight from all others instead of cutting it off, or dents appear where the choice changes.
7. **Tie points that almost touch.** Thin triangles between points 1 mm apart fold and look like dirt or dents. The script averages them by closeness.

Clothes that worked: a hoodie hem follows the thigh by a third, a trouser hem the foot by half, a hood the chest by 0.85 and the head by the rest, a belt the hips alone. Torso and sleeve get nothing from the hand.

## Keep the volume of a joint

A bent elbow gets thin like a folded straw. `--half elbow,knee` adds a bone `<bone>Half` that code turns by half the angle, and gives it the zone around the joint.

## Levels

`--far far.glb` puts the light level into the same file, with weights taken from the near surface. Both hang on the same bones, so one animation drives them and switching is a change of `visible`.

## Parts that move by themselves

| Part | Build | Drive |
|---|---|---|
| Eye | Sphere in the socket, child of the head | Turn towards the target, at most 25–30 degrees, small jumps now and then |
| Eyelid | Copy of the skin above the eye, slightly outside the ball | Morph or rotation about the eye's axis, 0.15 s to blink |
| Jaw | Bone in front of the ear; weights only below the lip line and in front of the hinge | Rotation |
| Scarf, strap, cord | Strip or tube along a chain of 5–9 points | Points follow with delay and gravity, held outside a few spheres around the body |
| Tail | 5–8 bones or a tube | Each joint repeats the one before it, later |
| Membrane, cape | Grid spanned between points on the limbs | Bulge from speed; short loose hair along the edge hides the outline |
| Held object | Own mesh on the grip bone | Test from the player's camera, not from the side |

Plain parts can use a small patch in a free corner of the texture instead of a further material.

## Read the test poses

The sheet shows rest, arms up, stride, sit, crouch and look round, textured and as grey clay from behind. The report prints how many edges more than double: below 1 % was clean in ours, and the place of the worst one says where to look.

| You see | Cause | Do |
|---|---|---|
| Part of the trunk goes with the arm | Arm touches the body in the mesh, heat ran across | Repair the source; or a rigid region for the ribs |
| Trousers come through the hem | Hem weights differ from the leg | Match them, or push the hidden cloth inwards by 5–10 mm |
| Teeth along a hem or shoe edge | Neighbours belong to different parts by a hard rule | Classify by region, then smooth |
| Dents, dark specks in every pose but rest | Points close together with different weights | Step 7 |
| Shoulder collapses when the arm is up | Upper arm carries it alone | Turn the shoulder bone by a third of the angle; `--half shoulder` |
| Head stretches at the jaw line | Neck weight in the face | `--rigid head=…` down to the chin |
| Foot bends like rubber | Shin weight in the shoe | Rigid shoe |
| Arm twisted by half a turn | Absolute rotation | Smallest rotation from the rest direction |
