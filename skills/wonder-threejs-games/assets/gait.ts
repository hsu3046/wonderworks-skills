// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// A person who walks, runs, stops, turns, jumps and lands, computed from where the body is. No clips, no dependency.
// Metres and radians, y up. Heading 0 faces +z and grows to the left, like `rotation.y` in Three.js.
//
//   const gait = new Gait(buildFor(1.75), { ground: (x, z) => 0 });
//   each step:  const joints = gait.update(dt, { x, y, z, heading, air });
//   Draw a limb between two joints, or turn the bones of a rig with rig-pose.ts. ragdoll.ts starts from the same joints.
//
// The feet follow the distance covered, never a clock, so they cannot slide: whatever moves the body, the legs answer.

export interface Vec {
  x: number;
  y: number;
  z: number;
}
export const JOINTS = [
  'pelvis', 'chest', 'neck', 'head',
  'shoulderL', 'elbowL', 'handL', 'hipL', 'kneeL', 'ankleL', 'toeL',
  'shoulderR', 'elbowR', 'handR', 'hipR', 'kneeR', 'ankleR', 'toeR',
] as const;
export type Joint = (typeof JOINTS)[number];
export type Joints = Record<Joint, Vec>;
export const newJoints = (): Joints => Object.fromEntries(JOINTS.map((name) => [name, { x: 0, y: 0, z: 0 }])) as Joints;

/** Lengths in metres. Widths are measured from the middle of the body. */
export interface Build {
  thigh: number;
  shin: number;
  /** Ankle above the sole. */
  ankle: number;
  foot: number;
  hip: number;
  spine: number;
  neck: number;
  head: number;
  shoulder: number;
  upperArm: number;
  foreArm: number;
}
/** Average adult proportions. For a cartoon body, change the lengths and leave the rest alone. */
export const buildFor = (height: number): Build => ({
  thigh: 0.245 * height,
  shin: 0.246 * height,
  ankle: 0.039 * height,
  foot: 0.152 * height,
  hip: 0.052 * height,
  spine: 0.27 * height,
  neck: 0.055 * height,
  head: 0.085 * height,
  shoulder: 0.115 * height,
  upperArm: 0.186 * height,
  foreArm: 0.17 * height,
});

export interface Body {
  x: number;
  /** Height of the soles: the floor while standing, more during a jump. */
  y: number;
  z: number;
  /** Where the chest looks. The hips turn towards the way walked by themselves. */
  heading: number;
  air?: boolean;
}

export interface Character {
  ground: (x: number, z: number) => number;
  /** 0.6 is stiff and careful, 1 ordinary, 1.5 cartoon: bob, sway, twist and arms together. */
  swagger: number;
  /** Seconds of one settling step on the spot. */
  settle: number;
}

const clamp = (v: number, low: number, high: number) => Math.min(high, Math.max(low, v));
const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const smooth = (low: number, high: number, v: number) => {
  const t = clamp((v - low) / (high - low), 0, 1);
  return t * t * (3 - 2 * t);
};
const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle));

/** A value that follows another without overshoot, whatever the frame time. `rate` 10 arrives in about 0.4 s. */
export class Follow {
  at = 0;
  speed = 0;
  rate: number;
  constructor(rate: number) {
    this.rate = rate;
  }
  to(goal: number, dt: number): number {
    const off = this.at - goal,
      drive = this.speed + this.rate * off,
      left = Math.exp(-this.rate * dt);
    this.at = goal + (off + drive * dt) * left;
    this.speed = (this.speed - this.rate * drive * dt) * left;
    return this.at;
  }
}

/**
 * Two bones from `root` towards `end`. Writes the middle joint, and moves `end` back when it is out of reach.
 * `pole` is the direction in which the middle joint points: forward for a knee, back and down for an elbow.
 */
export function bendLimb(root: Vec, middle: Vec, end: Vec, upper: number, lower: number, poleX: number, poleY: number, poleZ: number): void {
  let x = end.x - root.x,
    y = end.y - root.y,
    z = end.z - root.z;
  const full = Math.hypot(x, y, z) || 1e-6,
    far = clamp(full, Math.abs(upper - lower) + 1e-4, (upper + lower) * 0.9995);
  x /= full;
  y /= full;
  z /= full;
  end.x = root.x + x * far;
  end.y = root.y + y * far;
  end.z = root.z + z * far;
  // The part of the pole that is square to the limb.
  const along = poleX * x + poleY * y + poleZ * z;
  let sx = poleX - along * x,
    sy = poleY - along * y,
    sz = poleZ - along * z,
    size = Math.hypot(sx, sy, sz);
  if (size < 1e-5) {
    // The limb points along the pole: any square direction will do.
    sx = Math.abs(y) < 0.9 ? -x * y : 1 - x * x;
    sy = Math.abs(y) < 0.9 ? 1 - y * y : -x * y;
    sz = Math.abs(y) < 0.9 ? -z * y : -x * z;
    size = Math.hypot(sx, sy, sz);
  }
  const reach = (upper * upper - lower * lower + far * far) / (2 * far),
    out = Math.sqrt(Math.max(0, upper * upper - reach * reach)) / size;
  middle.x = root.x + x * reach + sx * out;
  middle.y = root.y + y * reach + sy * out;
  middle.z = root.z + z * reach + sz * out;
}

interface Foot {
  side: 1 | -1;
  /** The sole under the ankle, its direction, and how far the heel is up (+) or the toes are up (−). */
  at: Vec;
  yaw: number;
  pitch: number;
  air: boolean;
  /** Progress of a step from 0 to 1, where in the cycle it began, and from where. */
  step: number;
  left: number;
  from: Vec;
  /** Where it will come down, and the height of this step. Both change softly when the walker does. */
  to: Vec;
  height: number;
  /** How much of the turn of this step is done. */
  done: number;
  fromPitch: number;
}

export class Gait {
  readonly joints = newJoints();
  /** 0 to 1: bent knees that the game asks for, such as sneaking or charging a jump. */
  squat = 0;
  /** Where the cycle is (whole number = left foot touches down), and 0 walking to 1 running. */
  phase = 0;
  running = 0;
  /** Set for one update when that foot takes the weight: play a footstep here. */
  landed = { left: false, right: false };
  readonly build: Build;
  readonly character: Character;
  private feet: Foot[];
  private last = { x: 0, y: 0, z: 0, heading: 0 };
  private started = false;
  private way: Vec = { x: 0, y: 0, z: 0 };
  private moving = false;
  private floating = false;
  private rise = 0;
  private time = 0;
  private quickX = 0;
  private quickZ = 0;
  private lean = new Follow(9);
  private bank = new Follow(8);
  private hips = new Follow(9);
  private floor = new Follow(16);
  private sink = new Follow(13);
  private low = 0;
  private stir = 0;
  private flying = 0;
  /** The waves that move the trunk and the arms, and what is left of the jump after a new start of the cycle. */
  private wave = { step: 0, side: 0, bob: 0, stepOff: 0, sideOff: 0, bobOff: 0 };
  private leg: number;

  constructor(build: Build, character: Partial<Character> = {}) {
    this.build = build;
    this.character = { ground: () => 0, swagger: 1, settle: 0.24, ...character };
    this.leg = build.thigh + build.shin;
    this.feet = ([1, -1] as const).map((side) => ({
      side, at: { x: 0, y: 0, z: 0 }, yaw: 0, pitch: 0, air: false, step: 0, left: 0, from: { x: 0, y: 0, z: 0 }, to: { x: 0, y: 0, z: 0 }, height: 0, done: 0, fromPitch: 0,
    }));
  }

  /** Stand at a place at once: a new start, or a teleport. */
  place({ x, y, z, heading }: Body): void {
    Object.assign(this.last, { x, y, z, heading });
    this.way.x = this.way.z = this.quickX = this.quickZ = this.low = this.rise = 0;
    for (const spring of [this.lean, this.bank, this.hips, this.sink]) spring.at = spring.speed = 0;
    this.floor.at = y;
    this.floor.speed = 0;
    this.moving = this.floating = false;
    for (const foot of this.feet) {
      this.home(foot, x, z, heading, foot.at);
      foot.yaw = heading;
      foot.pitch = 0;
      foot.air = false;
    }
    this.started = true;
    this.update(1e-4, { x, y, z, heading });
  }

  private home(foot: Foot, x: number, z: number, heading: number, out: Vec): void {
    const wide = this.build.hip * 1.15 * foot.side;
    out.x = x + Math.cos(heading) * wide;
    out.z = z - Math.sin(heading) * wide;
    out.y = this.character.ground(out.x, out.z);
  }
  private lift(foot: Foot, cycle: number): void {
    foot.air = true;
    foot.step = 0;
    foot.left = cycle;
    foot.from.x = foot.at.x;
    foot.from.y = foot.at.y;
    foot.from.z = foot.at.z;
    foot.done = 0;
    foot.fromPitch = foot.pitch;
    foot.height = -1;
  }

  update(dt: number, body: Body): Joints {
    const { build, character, feet, last, way, leg, joints } = this,
      { swagger } = character;
    if (!this.started || Math.hypot(body.x - last.x, body.z - last.z) > 1.5 * leg) this.place(body);
    this.landed.left = this.landed.right = false;
    if (dt <= 0) return joints;
    this.time += dt;

    // What the body really did.
    const dx = body.x - last.x,
      dz = body.z - last.z,
      covered = Math.hypot(dx, dz),
      turned = wrap(body.heading - last.heading) / dt,
      ease = 1 - Math.exp(-dt * 18);
    way.x += (dx / dt - way.x) * ease;
    way.z += (dz / dt - way.z) * ease;
    const slow = 1 - Math.exp(-dt * 7),
      speedUpX = (way.x - this.quickX) * 7,
      speedUpZ = (way.z - this.quickZ) * 7;
    this.quickX += (way.x - this.quickX) * slow;
    this.quickZ += (way.z - this.quickZ) * slow;
    if (body.air) this.rise = (body.y - last.y) / dt;
    last.x = body.x;
    last.y = body.y;
    last.z = body.z;
    last.heading = body.heading;

    const speed = Math.hypot(way.x, way.z),
      // Alexander's rule for animals of any size: strides lengthen with the 0.6th power of speed.
      tall = leg + build.ankle,
      froude = (speed * speed) / (9.81 * tall),
      run = (this.running += (smooth(0.42, 0.75, froude) - this.running) * (1 - Math.exp(-dt * 12))),
      ahead = Math.sin(body.heading) * way.x + Math.cos(body.heading) * way.z,
      stride = Math.max(0.4 * leg, 2.3 * tall * froude ** 0.3) * (ahead < -0.3 * speed ? 0.75 : 1),
      onGround = mix(0.62, 0.38, run) - 0.1 * smooth(0.8, 4, froude),
      dirX = speed > 1e-3 ? way.x / speed : 0,
      dirZ = speed > 1e-3 ? way.z / speed : 0;

    // Hips face the way walked, or its opposite when backing up; the chest keeps the heading.
    let sideways = speed > 0.3 ? wrap(Math.atan2(way.x, way.z) - body.heading) : 0;
    if (Math.abs(sideways) > 1.75) sideways -= Math.sign(sideways) * Math.PI;
    const hipTurn = this.hips.to(clamp(sideways, -0.9, 0.9), dt),
      facing = body.heading + hipTurn;

    let restart = false;
    if (body.air && !this.floating) {
      this.floating = true;
      for (const foot of feet) this.lift(foot, 0);
    } else if (!body.air && this.floating) {
      this.floating = false;
      this.sink.speed += clamp(-this.rise, 0, 9) * 1.5;
      this.floor.at = body.y;
      for (const foot of feet) {
        foot.air = false;
        foot.at.y = character.ground(foot.at.x, foot.at.z);
        this.landed[foot.side > 0 ? 'left' : 'right'] = true;
      }
      // The leading foot takes the weight and the cycle goes on from there.
      this.phase = 0;
      restart = this.moving = speed > 0.12;
    }

    const go = speed > 0.12;
    if (go && !this.moving && !this.floating) {
      // The foot that is farther behind takes the first step.
      const behind = (foot: Foot) => (foot.air ? -9 : (foot.at.x - body.x) * dirX + (foot.at.z - body.z) * dirZ),
        first = behind(feet[0]!) <= behind(feet[1]!) ? feet[0]! : feet[1]!;
      this.phase = onGround + (first.air ? Math.min(1, first.step) * (1 - onGround) : 0) + (first.side > 0 ? 0 : 0.5);
      first.left = onGround;
      restart = true;
    }
    this.moving = go && !this.floating;
    if (this.moving) this.phase = (this.phase + covered / stride) % 1;

    for (const foot of feet) {
      const cycle = (this.phase + (foot.side > 0 ? 0 : 0.5)) % 1;
      if (this.floating) {
        // Pushing off leaves one leg behind; coming down, both reach for the floor.
        const falling = smooth(1.5, -2.5, this.rise),
          reach = mix(foot.side > 0 ? 0.24 : -0.3, foot.side > 0 ? 0.13 : -0.02, falling) * leg,
          tuck = mix(foot.side > 0 ? 0.34 : 0.12, 0.07, falling) * leg,
          sinF = Math.sin(facing),
          cosF = Math.cos(facing),
          wide = build.hip * 1.1 * foot.side,
          near = 1 - Math.exp(-dt * 13);
        foot.step = Math.min(1, foot.step + dt / 0.2);
        // Follow the body exactly and ease only the difference.
        foot.at.x += dx + (body.x + sinF * reach + cosF * wide - foot.at.x) * near;
        foot.at.z += dz + (body.z + cosF * reach - sinF * wide - foot.at.z) * near;
        foot.at.y += this.rise * dt + (body.y + tuck - foot.at.y) * near;
        foot.at.y = Math.max(foot.at.y, character.ground(foot.at.x, foot.at.z));
        foot.pitch += (mix(0.75, 0.25, falling) - foot.pitch) * near;
        foot.yaw += wrap(facing - foot.yaw) * near;
        continue;
      }
      if (this.moving) {
        if (!foot.air && cycle >= onGround) this.lift(foot, cycle);
        else if (foot.air) foot.step = cycle < foot.left ? 1 : Math.max(foot.step, (cycle - foot.left) / (1 - foot.left));
      } else if (foot.air) foot.step += dt / character.settle;
      else {
        // Standing: a foot that is in a poor place goes home, one at a time.
        this.home(foot, body.x, body.z, body.heading, scratch);
        const other = feet[foot.side > 0 ? 1 : 0]!,
          off = Math.hypot(scratch.x - foot.at.x, scratch.z - foot.at.z);
        if (!other.air && (off > 0.09 * leg || Math.abs(wrap(foot.yaw - body.heading)) > 0.6)) this.lift(foot, 0);
      }
      if (foot.air) {
        // Where the foot will be needed: the body gets there while the rest of the step passes.
        if (this.moving) {
          const wide = build.hip * mix(1, 0.55, run) * foot.side,
            reach = (cycle < foot.left ? 0 : 1 - cycle) * stride + onGround * stride * 0.385;
          scratch.x = body.x + dirX * reach + Math.cos(facing) * wide;
          scratch.z = body.z + dirZ * reach - Math.sin(facing) * wide;
        } else this.home(foot, body.x, body.z, body.heading, scratch);
        const t = Math.min(1, foot.step),
          u = t * t * (3 - 2 * t),
          high = (this.moving ? mix(0.085, 0.28, run) : 0.07) * leg,
          near = foot.height < 0 ? 1 : 1 - Math.exp(-dt * 24);
        foot.to.x += (scratch.x - foot.to.x) * near;
        foot.to.z += (scratch.z - foot.to.z) * near;
        foot.height += (high - foot.height) * near;
        foot.at.x = mix(foot.from.x, foot.to.x, u);
        foot.at.z = mix(foot.from.z, foot.to.z, u);
        foot.to.y = character.ground(foot.to.x, foot.to.z);
        foot.at.y = Math.max(mix(foot.from.y, foot.to.y, u), character.ground(foot.at.x, foot.at.z)) + foot.height * Math.sin(Math.PI * t ** 0.8) ** 1.3;
        // By the shortest way from where it points now: measured from the start of the step, it would flip at half a turn.
        foot.yaw += wrap((this.moving ? facing : body.heading) - foot.yaw) * (u >= 1 ? 1 : (u - foot.done) / (1 - foot.done));
        foot.done = Math.min(u, 0.999);
        const toesUp = this.moving ? -0.32 * (1 - run) * smooth(0.45, 0.85, t) : 0;
        foot.pitch = foot.fromPitch * (1 - smooth(0, 0.6, t)) + 0.85 * run * Math.sin(Math.PI * t) * (1 - t) + toesUp;
        if (t >= 1) {
          foot.air = false;
          foot.at.y = foot.to.y;
          this.landed[foot.side > 0 ? 'left' : 'right'] = true;
        }
      } else if (this.moving) {
        // Heel first, flat, then over the ball of the foot.
        const t = cycle / onGround;
        foot.pitch = t < 0.5 ? foot.pitch * Math.exp(-dt * 22) : Math.max(foot.pitch, smooth(0.62, 1, t) * mix(0.42, 0.7, run));
      } else foot.pitch *= Math.exp(-dt * 12);
    }

    // The body rides highest over the standing leg when walking and lowest when running.
    const half = 2 * Math.PI * (this.phase - onGround / 2),
      stir = (this.stir += ((this.moving ? smooth(0.1, 0.9, speed) : 0) - this.stir) * (1 - Math.exp(-dt * 14))) * swagger,
      wave = this.ripple(Math.cos(2 * Math.PI * this.phase), Math.cos(half), Math.cos(2 * half), restart, dt),
      bob = wave.bob * mix(0.006, -0.045, run) * leg * stir,
      sway = wave.side * mix(0.028, 0.012, run) * leg * stir + 0.004 * Math.sin(this.time * 0.9),
      drop = clamp(this.sink.to(0, dt), -0.1, 0.42) * leg + this.squat * 0.35 * leg,
      sinH = Math.sin(facing),
      cosH = Math.cos(facing),
      floor = this.floating ? (this.floor.at = body.y) : this.floor.to(body.y, dt);
    const wanted = floor + build.ankle + leg * mix(0.985, 0.93, Math.max(run, 0.35 * stir)) + bob - drop;
    const { pelvis } = joints;
    pelvis.x = body.x + cosH * sway;
    pelvis.z = body.z - sinH * sway;
    pelvis.y = wanted;

    this.flying += ((this.floating ? 1 : 0) - this.flying) * (1 - Math.exp(-dt * 12));

    // Side tilt and twist of the hips, then the hip joints.
    const roll = wave.side * mix(0.06, 0.05, run) * stir,
      twist = wave.step * mix(0.11, 0.18, run) * stir;
    const sinP = Math.sin(facing - twist),
      cosP = Math.cos(facing - twist);
    let need = 0;
    for (const foot of feet) {
      const left = foot.side > 0,
        hip = left ? joints.hipL : joints.hipR,
        ankle = left ? joints.ankleL : joints.ankleR;
      hip.x = pelvis.x + cosP * build.hip * foot.side;
      hip.z = pelvis.z - sinP * build.hip * foot.side;
      hip.y = pelvis.y + roll * build.hip * foot.side;
      this.stand(foot, ankle);
      // A leg that is left behind and too short lifts its heel; only what is still missing pulls the hips down.
      const reach = leg * 0.997,
        behind = (hip.x - ankle.x) * Math.sin(foot.yaw) + (hip.z - ankle.z) * Math.cos(foot.yaw);
      if (!foot.air && behind > 0 && apart(hip, ankle) > reach) {
        let short = Math.max(0, foot.pitch),
          enough = 1.1;
        for (let i = 0; i < 9; i++) {
          foot.pitch = (short + enough) / 2;
          this.stand(foot, ankle);
          if (apart(hip, ankle) > reach) short = foot.pitch;
          else enough = foot.pitch;
        }
        foot.pitch = enough;
        this.stand(foot, ankle);
      }
      const flat = Math.hypot(hip.x - ankle.x, hip.z - ankle.z);
      // The body moves away from a foot that is far off already, as in a sudden start: take the step now.
      if (!foot.air && flat > reach * 0.72 && (hip.x - ankle.x) * way.x + (hip.z - ankle.z) * way.z > 0) this.lift(foot, this.moving ? (this.phase + (left ? 0 : 0.5)) % 1 : 0);
      // A foot about to touch down counts already, so that the hips do not drop at the contact.
      const share = foot.air ? (this.floating ? 0 : smooth(0.5, 1, foot.step)) : 1,
        under = Math.min(flat, reach * 0.72);
      need = Math.max(need, (hip.y - ankle.y - Math.sqrt(reach * reach - under * under)) * share);
    }
    // Down at once, because a foot must not float; up again gently.
    this.low = Math.max(need, this.low * Math.exp(-dt * 9));
    pelvis.y -= this.low;
    joints.hipL.y -= this.low;
    joints.hipR.y -= this.low;
    for (const foot of feet) {
      const left = foot.side > 0,
        hip = left ? joints.hipL : joints.hipR,
        ankle = left ? joints.ankleL : joints.ankleR,
        toe = left ? joints.toeL : joints.toeR,
        kneeYaw = facing + Math.sin(foot.yaw - facing) * 0.6 + 0.06 * foot.side;
      bendLimb(hip, left ? joints.kneeL : joints.kneeR, ankle, build.thigh, build.shin, Math.sin(kneeYaw), 0.15, Math.cos(kneeYaw));
      const forward = Math.cos(foot.pitch) * build.foot * 0.7,
        down = Math.sin(foot.pitch) * build.foot * 0.7 + Math.cos(foot.pitch) * build.ankle * 0.75;
      toe.x = ankle.x + Math.sin(foot.yaw) * (forward - Math.sin(foot.pitch) * build.ankle * 0.75);
      toe.z = ankle.z + Math.cos(foot.yaw) * (forward - Math.sin(foot.pitch) * build.ankle * 0.75);
      toe.y = Math.max(ankle.y - down, character.ground(toe.x, toe.z) + build.ankle * 0.25);
    }

    // The back leans into a start, a stop and a bend; the chest turns against the hips.
    const push = Math.sin(body.heading) * speedUpX + Math.cos(body.heading) * speedUpZ,
      lean = this.lean.to(clamp(0.035 * push + 0.11 * run + 0.02 * ahead * run + this.squat * 0.3 + drop / leg * 0.5, -0.32, 0.55), dt),
      bank = this.bank.to(clamp((speed * turned) / 9.81, -0.5, 0.5) * 0.55, dt),
      breath = Math.sin(this.time * 1.7) * 0.004 * leg;
    const chestYaw = body.heading + twist * 1.15,
      sinC = Math.sin(chestYaw),
      cosC = Math.cos(chestYaw),
      side = bank - roll * 0.5,
      { chest, neck, head } = joints;
    chest.x = pelvis.x + (sinC * Math.sin(lean) + cosC * Math.sin(side)) * build.spine;
    chest.z = pelvis.z + (cosC * Math.sin(lean) - sinC * Math.sin(side)) * build.spine;
    chest.y = pelvis.y + Math.cos(lean) * Math.cos(side) * build.spine + breath;
    // The head stays level and looks where the body is going to turn.
    const nod = lean * 0.45,
      look = body.heading + clamp(turned * 0.08, -0.45, 0.45),
      sinN = Math.sin(look),
      cosN = Math.cos(look);
    neck.x = chest.x + sinC * Math.sin(lean) * build.neck;
    neck.z = chest.z + cosC * Math.sin(lean) * build.neck;
    neck.y = chest.y + Math.cos(lean) * build.neck;
    head.x = neck.x + sinN * (Math.sin(nod) + 0.16) * build.head;
    head.z = neck.z + cosN * (Math.sin(nod) + 0.16) * build.head;
    head.y = neck.y + Math.cos(nod) * build.head;

    for (const foot of feet) {
      const left = foot.side > 0,
        shoulder = left ? joints.shoulderL : joints.shoulderR,
        elbow = left ? joints.elbowL : joints.elbowR,
        hand = left ? joints.handL : joints.handR,
        // Each arm goes back when the leg on its side goes forward.
        swing = -wave.step * foot.side * mix(0.42, 0.85, run) * stir,
        flying = this.flying,
        angle = swing + lean * 0.4 - 0.12 * run + flying * 0.35 + drop / leg * 0.7,
        bend = 0.22 + mix(0.12, 1.35, run) * stir + Math.max(0, swing) * 0.4 + flying * 0.5,
        wide = 0.1 + 0.06 * run + flying * 0.75;
      shoulder.x = chest.x + cosC * build.shoulder * foot.side;
      shoulder.z = chest.z - sinC * build.shoulder * foot.side;
      shoulder.y = chest.y - Math.sin(side) * build.shoulder * foot.side - 0.1 * build.shoulder;
      const reach = (joint: Vec, from: Vec, length: number, a: number, w: number) => {
        const f = Math.sin(a) * Math.cos(w) * length,
          s = Math.sin(w) * foot.side * length;
        joint.x = from.x + sinC * f + cosC * s;
        joint.z = from.z + cosC * f - sinC * s;
        joint.y = from.y - Math.cos(a) * Math.cos(w) * length;
      };
      reach(elbow, shoulder, build.upperArm, angle, wide);
      reach(hand, elbow, build.foreArm, angle + bend, wide * 0.4 - 0.12 * run);
    }
    return joints;
  }

  private ripple(step: number, side: number, bob: number, restart: boolean, dt: number) {
    const { wave } = this,
      left = Math.exp(-dt * 10);
    // What was shown stays, and only the difference dies away.
    if (restart) ((wave.stepOff = wave.step - step), (wave.sideOff = wave.side - side), (wave.bobOff = wave.bob - bob));
    wave.step = step + (wave.stepOff *= left);
    wave.side = side + (wave.sideOff *= left);
    wave.bob = bob + (wave.bobOff *= left);
    return wave;
  }

  /** The ankle over a sole that is tipped over the ball of the foot, or over the heel. */
  private stand(foot: Foot, ankle: Vec): void {
    const { build } = this,
      tip = foot.pitch,
      // Distance from the ankle to the point that stays on the floor.
      pivot = tip > 0 ? build.foot * 0.6 : -build.foot * 0.22,
      along = pivot - Math.cos(tip) * pivot + Math.sin(tip) * build.ankle,
      up = Math.sin(tip) * pivot + Math.cos(tip) * build.ankle;
    ankle.x = foot.at.x + Math.sin(foot.yaw) * along;
    ankle.z = foot.at.z + Math.cos(foot.yaw) * along;
    ankle.y = foot.at.y + up;
  }
}

const scratch: Vec = { x: 0, y: 0, z: 0 };
const apart = (a: Vec, b: Vec) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
