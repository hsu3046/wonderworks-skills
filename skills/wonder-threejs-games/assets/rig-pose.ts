// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Turns the bones of a rigged model so that it takes the pose that gait.ts or ragdoll.ts computed.
// Three.js is passed in, so this file works with whatever copy the project uses.
//
//   const rig = rigPose(THREE, gltf.scene, { pelvis: 'Hips', spine: ['Spine', 'Spine1'], hipL: 'LeftUpLeg', … });
//   const gait = new Gait(rig.build);               // legs and arms as long as this model's
//   each frame:  rig.apply(gait.joints);
//
// The model must be in its bind pose, upright, with its front towards +z, when rigPose is called.
// Any bone axes will do: only directions are used. The scene root of the model has to stay unturned and unmoved.

import type * as Three from 'three';
import type { Build, Joints, Vec } from './gait.ts';

/** Bone names as the model has them. Fingers, clavicles and anything else follow their parents. */
export interface BoneNames {
  pelvis: string;
  /** From the lowest to the one that carries the shoulders. */
  spine: string[];
  neck?: string;
  head: string;
  shoulderL: string;
  elbowL: string;
  handL: string;
  hipL: string;
  kneeL: string;
  ankleL: string;
  toeL?: string;
  shoulderR: string;
  elbowR: string;
  handR: string;
  hipR: string;
  kneeR: string;
  ankleR: string;
  toeR?: string;
}

export function rigPose(T: typeof Three, model: Three.Object3D, names: BoneNames) {
  model.updateWorldMatrix(true, true);
  const find = (name: string): Three.Object3D => {
    const bone = model.getObjectByName(name);
    if (!bone) {
      const known: string[] = [];
      model.traverse((o) => void ((o as Three.Bone).isBone && known.push(o.name)));
      throw new Error(`The model has no bone "${name}". It has: ${known.join(', ')}`);
    }
    return bone;
  };
  // Only turning is written, so every bone has to hang from the one before it. Some exports lay all bones side by side.
  const below = (name: string | undefined, above: string | undefined) => {
    if (!name || !above) return;
    for (let o = find(name).parent; o; o = o.parent) if (o.name === above) return;
    throw new Error(`Bone "${name}" does not hang from "${above}", so it would stay behind. Parent the bones in Blender, keeping their places, and export again.`);
  };
  names.spine.forEach((name, i) => below(name, i ? names.spine[i - 1] : names.pelvis));
  const trunk = names.spine.at(-1) ?? names.pelvis;
  below(names.neck, trunk);
  below(names.head, names.neck ?? trunk);
  for (const s of ['L', 'R'] as const) {
    below(names[`shoulder${s}`], trunk);
    below(names[`elbow${s}`], names[`shoulder${s}`]);
    below(names[`hand${s}`], names[`elbow${s}`]);
    below(names[`hip${s}`], names.pelvis);
    below(names[`knee${s}`], names[`hip${s}`]);
    below(names[`ankle${s}`], names[`knee${s}`]);
    below(names[`toe${s}`], names[`ankle${s}`]);
  }
  const place = (name: string) => find(name).getWorldPosition(new T.Vector3());
  const middle = (a: string, b: string) => place(a).add(place(b)).multiplyScalar(0.5);
  const hips = middle(names.hipL, names.hipR),
    chest = middle(names.shoulderL, names.shoulderR),
    skull = place(names.head),
    ankle = place(names.ankleL),
    size = new T.Box3().setFromObject(model),
    floor = size.isEmpty() ? 0 : size.min.y,
    far = (a: string, b: string) => place(a).distanceTo(place(b)),
    toes = names.toeL ? place(names.toeL) : ankle.clone().add(new T.Vector3(0, 0, 0.6 * far(names.kneeL, names.ankleL) * 0.45));
  const build: Build = {
    thigh: far(names.hipL, names.kneeL),
    shin: far(names.kneeL, names.ankleL),
    ankle: Math.max(0.01, ankle.y - floor),
    foot: Math.hypot(toes.x - ankle.x, toes.z - ankle.z) / 0.7,
    hip: far(names.hipL, names.hipR) / 2,
    spine: chest.distanceTo(hips),
    neck: Math.max(0.01, skull.y - chest.y),
    head: size.isEmpty() ? 0.15 : Math.max(0.05, (size.max.y - skull.y) * 0.6),
    shoulder: far(names.shoulderL, names.shoulderR) / 2,
    upperArm: far(names.shoulderL, names.elbowL),
    foreArm: far(names.elbowL, names.handL),
  };

  /** Left, up and front from two points beside each other and one above. */
  const basis = (() => {
    const left = new T.Vector3(),
      up = new T.Vector3(),
      front = new T.Vector3(),
      turn = new T.Matrix4();
    return (out: Three.Quaternion, l: Vec, r: Vec, low: Vec, high: Vec) => {
      // The line between the two points is kept exactly, so that the legs start where the gait has them.
      left.set(l.x - r.x, l.y - r.y, l.z - r.z).normalize();
      up.set(high.x - low.x, high.y - low.y, high.z - low.z);
      up.addScaledVector(left, -up.dot(left)).normalize();
      return out.setFromRotationMatrix(turn.makeBasis(left, up, front.crossVectors(left, up)));
    };
  })();

  const state = (bone: Three.Object3D) => ({ bone, local: bone.quaternion.clone(), world: bone.getWorldQuaternion(new T.Quaternion()) });
  const pelvis = state(find(names.pelvis)),
    spine = names.spine.map((name) => state(find(name))),
    restHips = basis(new T.Quaternion(), place(names.hipL), place(names.hipR), hips, chest).invert(),
    restChest = basis(new T.Quaternion(), place(names.shoulderL), place(names.shoulderR), hips, chest).invert(),
    // Many models carry the pelvis bone a little above the line between the legs.
    offset = pelvis.bone.getWorldPosition(new T.Vector3()).sub(hips);

  /** Bones that point from one joint to the next: they turn by the smallest angle, seen from their parent. */
  const limb = (name: string | undefined, from: keyof Joints, to: keyof Joints, towards: Three.Vector3) => {
    if (!name) return [];
    const held = state(find(name));
    return [{ ...held, from, to, along: towards.clone().sub(held.bone.getWorldPosition(new T.Vector3())).normalize().applyQuaternion(held.world.clone().invert()) }];
  };
  const above = (name: string, ahead: number) => place(name).add(new T.Vector3(0, 1, ahead));
  const limbs = [
    ...limb(names.neck, 'chest', 'neck', names.neck ? above(names.neck, 0) : skull),
    ...limb(names.head, 'neck', 'head', above(names.head, 0.16)),
    ...(['L', 'R'] as const).flatMap((s) => [
      ...limb(names[`shoulder${s}`], `shoulder${s}`, `elbow${s}`, place(names[`elbow${s}`])),
      ...limb(names[`elbow${s}`], `elbow${s}`, `hand${s}`, place(names[`hand${s}`])),
      ...limb(names[`hip${s}`], `hip${s}`, `knee${s}`, place(names[`knee${s}`])),
      ...limb(names[`knee${s}`], `knee${s}`, `ankle${s}`, place(names[`ankle${s}`])),
      ...(names[`toe${s}`] ? limb(names[`ankle${s}`], `ankle${s}`, `toe${s}`, place(names[`toe${s}`]!)) : []),
    ]),
  ];

  const low = new T.Quaternion(),
    high = new T.Quaternion(),
    parent = new T.Quaternion(),
    goal = new T.Quaternion(),
    least = new T.Quaternion(),
    now = new T.Vector3(),
    want = new T.Vector3(),
    spot = new T.Vector3();
  const setWorld = (bone: Three.Object3D, world: Three.Quaternion) => {
    bone.parent!.getWorldQuaternion(parent);
    bone.quaternion.copy(parent.invert()).multiply(world);
  };

  return {
    /** Measured from the model: give it to `new Gait(build)`. */
    build,
    apply(joints: Joints): void {
      basis(low, joints.hipL, joints.hipR, joints.pelvis, joints.chest).multiply(restHips);
      basis(high, joints.shoulderL, joints.shoulderR, joints.pelvis, joints.chest).multiply(restChest);
      spot.copy(offset).applyQuaternion(low);
      spot.x += (joints.hipL.x + joints.hipR.x) / 2;
      spot.y += (joints.hipL.y + joints.hipR.y) / 2;
      spot.z += (joints.hipL.z + joints.hipR.z) / 2;
      pelvis.bone.parent!.updateWorldMatrix(true, false);
      pelvis.bone.position.copy(pelvis.bone.parent!.worldToLocal(spot));
      setWorld(pelvis.bone, goal.copy(low).multiply(pelvis.world));
      spine.forEach(({ bone, world }, i) => setWorld(bone, goal.slerpQuaternions(low, high, (i + 1) / spine.length).multiply(world)));
      for (const { bone, local, along, from, to } of limbs) {
        const a = joints[from],
          b = joints[to];
        bone.parent!.getWorldQuaternion(parent);
        goal.copy(parent).multiply(local);
        now.copy(along).applyQuaternion(goal);
        want.set(b.x - a.x, b.y - a.y, b.z - a.z).normalize();
        goal.premultiply(least.setFromUnitVectors(now, want));
        bone.quaternion.copy(parent.invert()).multiply(goal);
      }
    },
  };
}
