// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// A body that falls: points with weight, bones that keep their length, joints that do not bend the wrong way,
// legs that give way within a fraction of a second, and sleep when it lies still. No dependency.
// Metres, seconds, kilograms, y up. The body is described by a table; HUMAN fits the joints of gait.ts.
//
//   const fall = new Ragdoll(HUMAN, gait.joints, { speed: { x: vx, y: 0, z: vz }, ground: (x, z) => 0, random });
//   fall.hit({ x, y, z }, { x: 0, y: 8, z: 60 });        // where, and mass times speed in N·s
//   each step:  if (fall.awake) fall.update(dt), fall.read(joints);
//
// The same solver hangs a scarf, a tail or a strap: see `chain`.

export interface Vec {
  x: number;
  y: number;
  z: number;
}
/** Side to side, up, and to the front, as the trunk lies at that moment. */
type Direction = readonly [left: number, up: number, front: number];

export interface BodyTable {
  /** Mass and radius of every point. The radius is what touches the floor. */
  points: Record<string, readonly [mass: number, radius: number]>;
  /** Fixed lengths, taken from the pose at the start. From the trunk outwards. */
  bones: readonly (readonly [string, string])[];
  /** Distances that may shrink and grow a little: shares of the starting length. These keep the trunk in shape. */
  braces?: readonly (readonly [string, string, least: number, most: number])[];
  /** Points that give the trunk its directions. Hips and shoulders together, because either alone can twist. */
  trunk?: { right: readonly string[]; left: readonly string[]; low: string; high: string };
  /** Angle at a joint between its two bones, π being straight. `front` forbids bending the wrong way, as in a knee. */
  bends?: readonly { at: string; from: string; to: string; least: number; most: number; front?: boolean }[];
  /** A limb stays within `most` radians of a direction. */
  cones?: readonly { from: string; to: string; about: Direction; most: number }[];
  /** Pairs that must not come closer, in metres. */
  apart?: readonly (readonly [string, string, number])[];
  /** Distances that muscles hold for a moment, so that the body tips over before it folds up. */
  hold?: readonly (readonly [string, string])[];
}

const both = <T>(make: (side: 'L' | 'R', sign: 1 | -1) => T[]): T[] => [...make('L', 1), ...make('R', -1)];
/** An adult of about 75 kg, for the joint names of gait.ts. Scale the radii with the figure. */
export const HUMAN: BodyTable = {
  points: {
    pelvis: [13, 0.11], chest: [17, 0.12], neck: [2, 0.06], head: [5, 0.1],
    ...Object.fromEntries(
      both((s) => [
        ['shoulder' + s, [3.5, 0.07]], ['elbow' + s, [2, 0.045]], ['hand' + s, [1.2, 0.045]],
        ['hip' + s, [4, 0.09]], ['knee' + s, [4.5, 0.06]], ['ankle' + s, [2.2, 0.05]], ['toe' + s, [1.4, 0.03]],
      ] as [string, [number, number]][]),
    ),
  },
  bones: [
    ['pelvis', 'chest'], ['chest', 'neck'], ['neck', 'head'],
    ...both((s): [string, string][] => [
      ['pelvis', 'hip' + s], ['chest', 'shoulder' + s],
      ['hip' + s, 'knee' + s], ['knee' + s, 'ankle' + s], ['ankle' + s, 'toe' + s],
      ['shoulder' + s, 'elbow' + s], ['elbow' + s, 'hand' + s],
    ]),
  ],
  braces: [
    ['hipL', 'hipR', 1, 1], ['shoulderL', 'shoulderR', 0.96, 1],
    ...both((s): [string, string, number, number][] => [
      ['neck', 'shoulder' + s, 0.95, 1.05], ['chest', 'hip' + s, 0.88, 1.05], ['pelvis', 'shoulder' + s, 0.88, 1.05],
      ['hip' + s, 'shoulder' + s, 0.84, 1.015], ['hip' + s, 'shoulder' + (s === 'L' ? 'R' : 'L'), 0.96, 1.03],
    ]),
  ],
  trunk: { right: ['hipR', 'shoulderR'], left: ['hipL', 'shoulderL'], low: 'pelvis', high: 'chest' },
  bends: both((s) => [
    { at: 'knee' + s, from: 'hip' + s, to: 'ankle' + s, least: 0.6, most: 3.1, front: true },
    { at: 'elbow' + s, from: 'shoulder' + s, to: 'hand' + s, least: 0.6, most: 3.08 },
    { at: 'ankle' + s, from: 'knee' + s, to: 'toe' + s, least: 1.35, most: 2.6 },
  ]),
  cones: [
    { from: 'neck', to: 'head', about: [0, 0.98, 0.2], most: 0.75 },
    ...both((s, sign) => [
      { from: 'hip' + s, to: 'knee' + s, about: [0.15 * sign, -0.8, 0.58] as Direction, most: 1.15 },
      { from: 'shoulder' + s, to: 'elbow' + s, about: [0.62 * sign, -0.35, 0.7] as Direction, most: 1.75 },
    ]),
  ],
  apart: [
    ['kneeL', 'kneeR', 0.12], ['ankleL', 'ankleR', 0.1], ['handL', 'pelvis', 0.16], ['handR', 'pelvis', 0.16],
    ['handL', 'chest', 0.17], ['handR', 'chest', 0.17], ['elbowL', 'chest', 0.19], ['elbowR', 'chest', 0.19], ['head', 'chest', 0.16],
  ],
  hold: both((s): [string, string][] => [
    ['hip' + s, 'ankle' + s], ['chest', 'knee' + s], ['shoulder' + s, 'hand' + s], ['knee' + s, 'toe' + s],
  ]),
};

/** A hanging row of points `p0`, `p1` …: scarf, tail, strap, rope. Pin `p0` to the wearer every step. */
export const chain = (links: number, mass = 0.05, radius = 0.02): BodyTable => ({
  points: Object.fromEntries(Array.from({ length: links + 1 }, (_, i) => ['p' + i, [mass, radius] as [number, number]])),
  bones: Array.from({ length: links }, (_, i) => ['p' + i, 'p' + (i + 1)] as [string, string]),
  // Every other point: how sharply the cloth may fold.
  braces: Array.from({ length: Math.max(0, links - 1) }, (_, i) => ['p' + i, 'p' + (i + 2), 0.55, 1.01] as [string, string, number, number]),
});

export interface FallOptions {
  /** Speed of the whole body when it starts to fall. */
  speed?: Vec;
  ground?: (x: number, z: number) => number;
  /** For walls, furniture and other bodies: move the point out of them. `radius` is its size. */
  push?: (point: Vec, radius: number) => void;
  gravity?: number;
  /** Seconds until the legs have given way. 0 drops like a sack. */
  brace?: number;
  /** Grip of the floor: 0.2 ice, 0.7 ordinary, 1 carpet. */
  grip?: number;
  /** Share of the speed lost in a second of air. Cloth wants about 0.9. */
  air?: number;
  /** False for a scarf, which never goes to sleep. */
  rests?: boolean;
  random?: () => number;
}

const STEP = 1 / 240,
  PASSES = 3,
  FASTEST = 14,
  /** A body that starts inside the floor is lifted out at this speed, not thrown out. */
  RISE = 0.6,
  /** The same for a joint that is past its limit, in m/s: it is led back, not snapped back. */
  LEAD = 6;
/** Kinds of distance rule. */
interface Link {
  a: number;
  b: number;
  least: number;
  most: number;
  stiff: number;
  fade: number;
}

export class Ragdoll {
  awake = true;
  age = 0;
  readonly names: string[];
  private n: number;
  private at: Float64Array;
  private was: Float64Array;
  private light: Float64Array;
  private radius: Float64Array;
  private links: Link[] = [];
  private held: Link[] = [];
  private table: BodyTable;
  private o: Required<Omit<FallOptions, 'push'>> & Pick<FallOptions, 'push'>;
  private rest = 0;
  private quiet = 0;
  private axes = new Float64Array(9);
  private index: Map<string, number>;
  private probe: Vec = { x: 0, y: 0, z: 0 };

  constructor(table: BodyTable, pose: Record<string, Vec>, options: FallOptions = {}) {
    this.table = table;
    this.o = { speed: { x: 0, y: 0, z: 0 }, ground: () => 0, gravity: 9.81, brace: 0.16, grip: 0.7, air: 0.06, rests: true, random: Math.random, ...options };
    this.names = Object.keys(table.points);
    this.n = this.names.length;
    this.index = new Map(this.names.map((name, i) => [name, i]));
    this.at = new Float64Array(this.n * 3);
    this.was = new Float64Array(this.n * 3);
    this.light = new Float64Array(this.n);
    this.radius = new Float64Array(this.n);
    this.names.forEach((name, i) => {
      const p = pose[name];
      if (!p) throw new Error(`The pose has no point named "${name}", which the body table asks for.`);
      this.at.set([p.x, p.y, p.z], i * 3);
      this.light[i] = 1 / table.points[name]![0];
      this.radius[i] = table.points[name]![1];
      const { x, y, z } = this.o.speed;
      this.was.set([p.x - x * STEP, p.y - y * STEP, p.z - z * STEP], i * 3);
    });
    const link = (from: string, to: string, least: number, most: number, stiff = 1, fade = 0): Link => ({ a: this.id(from), b: this.id(to), least, most, stiff, fade });
    for (const [a, b] of table.bones) this.links.push(link(a, b, this.gap(a, b), this.gap(a, b)));
    for (const [a, b, least, most] of table.braces ?? []) this.links.push(link(a, b, this.gap(a, b) * least, this.gap(a, b) * most, 0.8));
    // An angle between two bones of known length is a distance between their far ends.
    for (const { at, from, to, least, most } of table.bends ?? []) {
      const u = this.gap(at, from),
        v = this.gap(at, to),
        far = (angle: number) => Math.sqrt(Math.max(0, u * u + v * v - 2 * u * v * Math.cos(angle)));
      this.links.push(link(from, to, Math.min(far(least), this.gap(from, to)), Math.max(far(most), this.gap(from, to)), 0.3));
    }
    for (const [a, b, least] of table.apart ?? []) this.links.push(link(a, b, Math.min(least, this.gap(a, b)), Infinity, 0.5));
    // One side gives way before the other, so that no two falls look alike.
    for (const [a, b] of table.hold ?? []) this.held.push(link(a, b, this.gap(a, b), this.gap(a, b), 0.35, Math.max(1e-3, this.o.brace * (0.5 + this.o.random()))));
  }

  private id(name: string): number {
    const i = this.index.get(name);
    if (i === undefined) throw new Error(`The body table uses "${name}" but has no point of that name.`);
    return i;
  }
  private gap(from: string, to: string): number {
    const a = this.id(from) * 3,
      b = this.id(to) * 3,
      p = this.at;
    return Math.hypot(p[a]! - p[b]!, p[a + 1]! - p[b + 1]!, p[a + 2]! - p[b + 2]!);
  }

  /** A blow of `impulse` (N·s) at a place, or at a named point. It is shared by the ends of the nearest bone. */
  hit(where: Vec | string, impulse: Vec): void {
    this.awake = true;
    this.quiet = 0;
    if (typeof where === 'string') return this.kick(this.id(where), impulse, 1);
    const p = this.at;
    let best = Infinity,
      one = 0,
      two = 0,
      share = 0;
    for (const [from, to] of this.table.bones) {
      const a = this.id(from) * 3,
        b = this.id(to) * 3,
        x = p[b]! - p[a]!,
        y = p[b + 1]! - p[a + 1]!,
        z = p[b + 2]! - p[a + 2]!,
        t = Math.min(1, Math.max(0, ((where.x - p[a]!) * x + (where.y - p[a + 1]!) * y + (where.z - p[a + 2]!) * z) / (x * x + y * y + z * z || 1))),
        d = Math.hypot(p[a]! + x * t - where.x, p[a + 1]! + y * t - where.y, p[a + 2]! + z * t - where.z);
      if (d < best) [best, one, two, share] = [d, a / 3, b / 3, t];
    }
    this.kick(one, impulse, 1 - share);
    this.kick(two, impulse, share);
  }
  private kick(i: number, { x, y, z }: Vec, share: number): void {
    const k = share * this.light[i]! * STEP;
    this.was[i * 3]! -= x * k;
    this.was[i * 3 + 1]! -= y * k;
    this.was[i * 3 + 2]! -= z * k;
  }

  /** Hold a point in place, for a scarf at the neck or a body carried by the hand. `free` lets it go. */
  pin(name: string, { x, y, z }: Vec): void {
    const i = this.id(name);
    this.light[i] = 0;
    this.at.set([x, y, z], i * 3);
    this.was.set([x, y, z], i * 3);
  }
  free(name: string): void {
    this.light[this.id(name)] = 1 / this.table.points[name]![0];
  }

  update(dt: number): boolean {
    if (!this.awake) return false;
    for (this.rest += Math.min(dt, 0.1); this.rest >= STEP - 1e-9; this.rest -= STEP) this.step();
    return this.awake;
  }

  /** Copy the points to joints that the drawing uses. */
  read(out: Record<string, Vec>): void {
    for (let i = 0; i < this.n; i++) {
      const joint = out[this.names[i]!]!;
      joint.x = this.at[i * 3]!;
      joint.y = this.at[i * 3 + 1]!;
      joint.z = this.at[i * 3 + 2]!;
    }
  }

  private step(): void {
    const { at, was, light, o } = this;
    this.age += STEP;
    // Air first, then a calm that grows after a second, so that nothing trembles for ever.
    const calm = o.rests ? Math.max(0, this.age - 1.2) * 5 : 0,
      keep = Math.exp(-STEP * (-Math.log(1 - o.air) + calm)),
      fall = o.gravity * STEP * STEP;
    for (let i = 0; i < this.n; i++) {
      if (!light[i]) continue;
      const k = i * 3;
      let x = (at[k]! - was[k]!) * keep,
        y = (at[k + 1]! - was[k + 1]!) * keep - fall,
        z = (at[k + 2]! - was[k + 2]!) * keep;
      const quick = Math.hypot(x, y, z) / (FASTEST * STEP);
      if (quick > 1) {
        x /= quick;
        y /= quick;
        z /= quick;
      }
      was[k] = at[k]!;
      was[k + 1] = at[k + 1]!;
      was[k + 2] = at[k + 2]!;
      at[k]! += x;
      at[k + 1]! += y;
      at[k + 2]! += z;
    }
    for (let pass = 0; pass < PASSES; pass++) {
      for (const link of this.held) {
        const stiff = link.stiff * Math.exp(-this.age / link.fade);
        if (stiff > 0.005) this.distance(link, stiff);
      }
      if (this.table.trunk) this.angles();
      for (const link of this.links) this.distance(link, link.stiff);
      this.touch(pass === PASSES - 1);
    }
    if (o.rests) this.settle();
  }

  private distance({ a, b, least, most }: Link, stiff: number): void {
    const { at, light } = this,
      i = a * 3,
      j = b * 3,
      x = at[j]! - at[i]!,
      y = at[j + 1]! - at[i + 1]!,
      z = at[j + 2]! - at[i + 2]!,
      now = Math.sqrt(x * x + y * y + z * z) || 1e-9,
      want = now < least ? least : now > most ? most : now,
      weight = light[a]! + light[b]!;
    if (want === now || !weight) return;
    const k = ((now - want) / now / weight) * stiff,
      m = k * light[a]!,
      n = k * light[b]!;
    at[i]! += x * m;
    at[i + 1]! += y * m;
    at[i + 2]! += z * m;
    at[j]! -= x * n;
    at[j + 1]! -= y * n;
    at[j + 2]! -= z * n;
  }

  /** Left, up and front of the trunk, then the joints that depend on them. */
  private angles(): void {
    const { at, light, table, axes } = this,
      trunk = table.trunk!,
      low = this.id(trunk.low) * 3,
      high = this.id(trunk.high) * 3;
    let lx = 0,
      ly = 0,
      lz = 0,
      ux = at[high]! - at[low]!,
      uy = at[high + 1]! - at[low + 1]!,
      uz = at[high + 2]! - at[low + 2]!;
    for (const [names, sign] of [[trunk.left, 1], [trunk.right, -1]] as const)
      for (const name of names) {
        const k = this.id(name) * 3;
        lx += at[k]! * sign;
        ly += at[k + 1]! * sign;
        lz += at[k + 2]! * sign;
      }
    let size = Math.hypot(ux, uy, uz) || 1;
    ux /= size;
    uy /= size;
    uz /= size;
    const lean = lx * ux + ly * uy + lz * uz;
    lx -= lean * ux;
    ly -= lean * uy;
    lz -= lean * uz;
    size = Math.hypot(lx, ly, lz) || 1;
    lx /= size;
    ly /= size;
    lz /= size;
    const fx = ly * uz - lz * uy,
      fy = lz * ux - lx * uz,
      fz = lx * uy - ly * ux;
    axes.set([lx, ly, lz, ux, uy, uz, fx, fy, fz]);

    for (const { at: mid, from, to, front } of table.bends ?? []) {
      if (!front) continue;
      const m = this.id(mid) * 3,
        a = this.id(from) * 3,
        b = this.id(to) * 3,
        x = at[b]! - at[a]!,
        y = at[b + 1]! - at[a + 1]!,
        z = at[b + 2]! - at[a + 2]!,
        t = ((at[m]! - at[a]!) * x + (at[m + 1]! - at[a + 1]!) * y + (at[m + 2]! - at[a + 2]!) * z) / (x * x + y * y + z * z || 1),
        behind = (at[m]! - at[a]! - x * t) * fx + (at[m + 1]! - at[a + 1]! - y * t) * fy + (at[m + 2]! - at[a + 2]! - z * t) * fz;
      if (behind >= 0) continue;
      const wrong = Math.min(-behind, (LEAD * STEP) / PASSES);
      const all = light[m / 3]! + (light[a / 3]! + light[b / 3]!) / 4 || 1;
      const push = (k: number, share: number) => {
        const by = (wrong * share * light[k / 3]!) / all;
        at[k]! += fx * by;
        at[k + 1]! += fy * by;
        at[k + 2]! += fz * by;
      };
      push(m, 1);
      push(a, -0.5);
      push(b, -0.5);
    }
    for (const { from, to, about, most } of table.cones ?? []) {
      const a = this.id(from) * 3,
        b = this.id(to) * 3,
        cx = lx * about[0] + ux * about[1] + fx * about[2],
        cy = ly * about[0] + uy * about[1] + fy * about[2],
        cz = lz * about[0] + uz * about[1] + fz * about[2],
        long = Math.hypot(cx, cy, cz),
        x = at[b]! - at[a]!,
        y = at[b + 1]! - at[a + 1]!,
        z = at[b + 2]! - at[a + 2]!,
        length = Math.hypot(x, y, z) || 1e-9,
        along = (x * cx + y * cy + z * cz) / long;
      if (along / length >= Math.cos(most)) continue;
      // The nearest direction on the rim of the cone.
      let px = x - (along * cx) / long,
        py = y - (along * cy) / long,
        pz = z - (along * cz) / long;
      const side = Math.hypot(px, py, pz) || 1,
        c = (Math.cos(most) * length) / long,
        s = (Math.sin(most) * length) / side;
      px = cx * c + px * s - x;
      py = cy * c + py * s - y;
      pz = cz * c + pz * s - z;
      const weight = light[a / 3]! + light[b / 3]! || 1,
        soft = Math.min(0.4, (LEAD * STEP) / PASSES / (Math.hypot(px, py, pz) || 1)),
        n = (soft * light[b / 3]!) / weight,
        m = (soft * light[a / 3]!) / weight;
      at[b]! += px * n;
      at[b + 1]! += py * n;
      at[b + 2]! += pz * n;
      at[a]! -= px * m;
      at[a + 1]! -= py * m;
      at[a + 2]! -= pz * m;
    }
  }

  private touch(last: boolean): void {
    const { at, was, light, radius, o, probe } = this;
    for (let i = 0; i < this.n; i++) {
      if (!light[i]) continue;
      const k = i * 3;
      if (o.push) {
        probe.x = at[k]!;
        probe.y = at[k + 1]!;
        probe.z = at[k + 2]!;
        o.push(probe, radius[i]!);
        const x = probe.x - at[k]!,
          y = probe.y - at[k + 1]!,
          z = probe.z - at[k + 2]!;
        if (x || y || z) this.stop(k, x, y, z);
      }
      const floor = o.ground(at[k]!, at[k + 2]!),
        depth = floor + radius[i]! - at[k + 1]!;
      if (depth <= 0) continue;
      // The slope under the point, from two more looks at the ground.
      const sx = (floor - o.ground(at[k]! + 0.05, at[k + 2]!)) * 20,
        sz = (floor - o.ground(at[k]!, at[k + 2]! + 0.05)) * 20,
        steep = Math.hypot(sx, 1, sz),
        d = depth / steep / steep;
      this.stop(k, sx * d, d, sz * d);
      if (!last) continue;
      // Rolling and sliding lose speed on the floor.
      was[k]! += (at[k]! - was[k]!) * 0.012;
      was[k + 2]! += (at[k + 2]! - was[k + 2]!) * 0.012;
    }
  }

  /** Push a point out by (x, y, z), take away the speed into the surface, and rub along it. */
  private stop(k: number, x: number, y: number, z: number): void {
    const { at, was, o } = this,
      depth = Math.hypot(x, y, z),
      nx = x / depth,
      ny = y / depth,
      nz = z / depth,
      vx = at[k]! - was[k]!,
      vy = at[k + 1]! - was[k + 1]!,
      vz = at[k + 2]! - was[k + 2]!,
      into = vx * nx + vy * ny + vz * nz,
      // All of what came in during this step, but only a little of what was inside before.
      out = Math.min(depth, Math.max(RISE * STEP, -into));
    let tx = vx - into * nx,
      ty = vy - into * ny,
      tz = vz - into * nz;
    const slip = Math.hypot(tx, ty, tz),
      rub = slip > 0 ? Math.max(0, 1 - (o.grip * out) / slip) : 0;
    tx *= rub;
    ty *= rub;
    tz *= rub;
    at[k]! += nx * out;
    at[k + 1]! += ny * out;
    at[k + 2]! += nz * out;
    const leave = Math.max(0, into);
    was[k] = at[k]! - tx - nx * leave;
    was[k + 1] = at[k + 1]! - ty - ny * leave;
    was[k + 2] = at[k + 2]! - tz - nz * leave;
  }

  private settle(): void {
    const { at, was } = this;
    let sum = 0;
    for (let k = 0; k < at.length; k++) sum += (at[k]! - was[k]!) ** 2;
    const speed = Math.sqrt(sum / this.n) / STEP;
    this.quiet = speed < 0.09 ? this.quiet + STEP : 0;
    if ((this.quiet > 0.2 && this.age > 0.6) || this.age > 5) this.awake = false;
  }
}

/**
 * Between a fallen pose and the pose that the animation wants, with every bone at its proper length.
 * Give `share` 0 to 1 over 0.6 to 1 s to stand up, or over 0.15 s to take over from a stumble.
 */
export function blendPose(out: Record<string, Vec>, fallen: Record<string, Vec>, wanted: Record<string, Vec>, share: number, bones: BodyTable['bones']): void {
  const u = share * share * (3 - 2 * share);
  for (const name of Object.keys(out)) {
    const a = fallen[name]!,
      b = wanted[name]!,
      p = out[name]!;
    p.x = a.x + (b.x - a.x) * u;
    p.y = a.y + (b.y - a.y) * u;
    p.z = a.z + (b.z - a.z) * u;
  }
  for (const [from, to] of bones) {
    const a = out[from]!,
      b = out[to]!,
      k = Math.hypot(wanted[to]!.x - wanted[from]!.x, wanted[to]!.y - wanted[from]!.y, wanted[to]!.z - wanted[from]!.z) / (Math.hypot(b.x - a.x, b.y - a.y, b.z - a.z) || 1);
    b.x = a.x + (b.x - a.x) * k;
    b.y = a.y + (b.y - a.y) * k;
    b.z = a.z + (b.z - a.z) * k;
  }
}
