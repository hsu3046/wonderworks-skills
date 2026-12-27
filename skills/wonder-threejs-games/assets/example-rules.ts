// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Rules of a small wave game, as an example of the shape that is easy to test: no page, no Three.js, no Math.random.
// One state object, one `step`, and a list of events for the picture and the sound to answer.
// The last five exports let scripts/balance.mjs play it thousands of times:
//   node scripts/balance.mjs assets/example-rules.ts

export interface Input {
  /** To the right and ahead, −1 to 1, as seen by the player. */
  side: number;
  ahead: number;
  run: boolean;
  /** Where the player looks. 0 is +z, growing to the left; pitch grows upwards. */
  yaw: number;
  pitch: number;
  fire: boolean;
  reload: boolean;
}
export interface Foe {
  id: number;
  x: number;
  z: number;
  speed: number;
  hits: number;
  /** Seconds until it can strike again, and how long it still staggers. */
  strike: number;
  stagger: number;
}
export type Event =
  | { kind: 'wave'; wave: number; text: string }
  | { kind: 'shot'; yaw: number; pitch: number; far: number }
  | { kind: 'hit' | 'down'; id: number; x: number; y: number; z: number; head: boolean; yaw: number }
  | { kind: 'hurt' | 'empty' | 'reload' | 'ready' | 'pickup' | 'over' }
  | { kind: 'drop'; x: number; z: number };

export const RULES = {
  field: 15, eye: 1.5, walk: 3.4, sprint: 5.6,
  health: 100, bite: 14, reach: 1.05, biteEvery: 1.1,
  magazine: 12, spare: 3, most: 5, reload: 1.3, gap: 0.24,
  spread: 0.012, spreadMoving: 0.028, spreadHot: 0.03,
  rest: 2.4, count: 5, speed: 1.35,
};
export type Knobs = Partial<typeof RULES>;

/** One thing changes from wave to wave, and the screen can say which. */
export function waveOf(wave: number, rules = RULES) {
  const round = Math.floor((wave - 1) / 4),
    turn = (wave - 1) % 4;
  return {
    text: ['They are coming', 'More of them', 'They are faster', 'They take more'][turn]!,
    count: Math.min(18, rules.count + round * 3 + (turn === 1 ? 4 : turn > 1 ? 2 : 0)),
    speed: Math.min(rules.walk * 0.92, rules.speed + round * 0.25 + (turn === 2 ? 0.75 : 0)),
    hits: Math.min(5, 1 + Math.floor((round + 1) / 2) + (turn === 3 ? 1 : 0)),
  };
}

/** Full magazines nearly never appear, empty pockets are helped: the chance grows as rounds run out. */
export const luck = (left: number): number => Math.min(0.45, Math.max(0.04, 0.5 - left / 100));

export function start(random: () => number, knobs: Knobs = {}) {
  const rules = { ...RULES, ...knobs };
  return {
    rules, random, time: 0, over: false,
    x: 0, z: 0, yaw: 0, pitch: 0, health: rules.health, moving: 0,
    rounds: rules.magazine, spare: rules.spare, gap: 0, reload: 0, heat: 0,
    wave: 0, rest: 1, coming: 0, next: 0, ids: 0, score: 0,
    foes: [] as Foe[], drops: [] as { x: number; z: number }[], events: [] as Event[],
  };
}
export type State = ReturnType<typeof start>;

const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

export function step(s: State, input: Input, dt: number): void {
  if (s.over) return;
  const { rules } = s;
  s.time += dt;
  s.yaw = input.yaw;
  s.pitch = input.pitch;

  // The player.
  const sin = Math.sin(s.yaw),
    cos = Math.cos(s.yaw),
    speed = input.run ? rules.sprint : rules.walk;
  s.x += (sin * input.ahead - cos * input.side) * speed * dt;
  s.z += (cos * input.ahead + sin * input.side) * speed * dt;
  const out = Math.hypot(s.x, s.z) / rules.field;
  if (out > 1) ((s.x /= out), (s.z /= out));
  s.moving = Math.hypot(input.side, input.ahead);

  // The gun.
  s.gap = Math.max(0, s.gap - dt);
  s.heat = Math.max(0, s.heat - dt * 2.4);
  if (s.reload > 0) {
    s.reload -= dt;
    if (s.reload <= 0) {
      s.reload = 0;
      s.rounds = rules.magazine;
      s.spare--;
      s.events.push({ kind: 'ready' });
    }
  } else if (input.reload && s.rounds < rules.magazine && s.spare > 0) begin(s);
  else if (input.fire && s.gap <= 0) {
    s.gap = rules.gap;
    if (s.rounds > 0) shoot(s);
    else if (s.spare > 0) begin(s);
    else s.events.push({ kind: 'empty' });
  }

  // The waves.
  if (!s.foes.length && !s.coming) {
    s.rest -= dt;
    if (s.rest <= 0) {
      const { count, text } = waveOf(++s.wave, rules);
      s.coming = count;
      s.next = 0.4;
      s.rest = rules.rest;
      s.events.push({ kind: 'wave', wave: s.wave, text });
    }
  }
  s.next -= dt;
  if (s.coming && s.next <= 0) {
    const wave = waveOf(s.wave, rules),
      // At the edge of the field, away from the player and mostly in front.
      a = s.yaw + (s.random() - 0.5) * (s.wave < 3 ? 1.6 : 4.4);
    s.coming--;
    s.next = 0.5 + s.random() * 0.7;
    s.foes.push({ id: ++s.ids, x: Math.sin(a) * rules.field, z: Math.cos(a) * rules.field, speed: wave.speed * (0.85 + s.random() * 0.3), hits: wave.hits, strike: 0.35, stagger: 0 });
  }

  // The others.
  for (const f of s.foes) {
    const x = s.x - f.x,
      z = s.z - f.z,
      far = Math.hypot(x, z) || 1;
    f.stagger = Math.max(0, f.stagger - dt);
    if (far > rules.reach * 0.85 && !f.stagger) {
      f.x += (x / far) * f.speed * dt;
      f.z += (z / far) * f.speed * dt;
    }
    if (far < rules.reach && !f.stagger) {
      f.strike -= dt;
      if (f.strike <= 0) {
        f.strike = rules.biteEvery;
        s.health -= rules.bite;
        s.events.push({ kind: 'hurt' });
      }
    } else f.strike = Math.max(f.strike, 0.35);
  }
  // Nobody walks through anybody: push pairs apart by position, never by force.
  for (let i = 0; i < s.foes.length; i++)
    for (let j = i + 1; j < s.foes.length; j++) {
      const a = s.foes[i]!,
        b = s.foes[j]!;
      let x = b.x - a.x,
        z = b.z - a.z,
        far = Math.hypot(x, z);
      if (far >= 0.7) continue;
      // Two in the very same place still need a direction, and always the same one.
      if (far < 1e-6) ((x = Math.sin(a.id * 2.4)), (z = Math.cos(a.id * 2.4)), (far = 1));
      const push = (0.7 - Math.min(0.7, far)) / 2 / far;
      a.x -= x * push;
      a.z -= z * push;
      b.x += x * push;
      b.z += z * push;
    }

  s.drops = s.drops.filter((d) => {
    if (Math.hypot(d.x - s.x, d.z - s.z) > 1 || s.spare >= rules.most) return true;
    s.spare++;
    s.events.push({ kind: 'pickup' });
    return false;
  });
  // Never leave the player with nothing at all.
  if (!s.rounds && !s.spare && !s.drops.length && !s.reload) drop(s, s.x * 0.4 + (s.random() - 0.5) * 8, s.z * 0.4 + (s.random() - 0.5) * 8);
  if (s.health <= 0) {
    s.health = 0;
    s.over = true;
    s.events.push({ kind: 'over' });
  }
}

function begin(s: State): void {
  s.reload = s.rules.reload;
  s.events.push({ kind: 'reload' });
}
function drop(s: State, x: number, z: number): void {
  s.drops.push({ x, z });
  s.events.push({ kind: 'drop', x, z });
}
/** The half angle of the cone that shots fall into. The crosshair has to show exactly this. */
export const spreadOf = (s: State): number => s.rules.spread + s.rules.spreadMoving * s.moving + s.rules.spreadHot * s.heat;

function shoot(s: State): void {
  const { rules, random } = s,
    wide = spreadOf(s) * Math.sqrt(random()),
    round = random() * 2 * Math.PI,
    yaw = s.yaw + (wide * Math.cos(round)) / Math.max(0.3, Math.cos(s.pitch)),
    pitch = s.pitch + wide * Math.sin(round);
  s.rounds--;
  s.heat = Math.min(1, s.heat + 0.34);
  let best: Foe | undefined,
    near = 40,
    high = 0;
  for (const f of s.foes) {
    const x = f.x - s.x,
      z = f.z - s.z,
      along = x * Math.sin(yaw) + z * Math.cos(yaw),
      aside = Math.abs(x * Math.cos(yaw) - z * Math.sin(yaw)),
      y = rules.eye + Math.tan(pitch) * along;
    if (along < 0.2 || along > near || y < 0 || y > 1.75 || aside > (y > 1.5 ? 0.13 : 0.3)) continue;
    [best, near, high] = [f, along, y];
  }
  s.events.push({ kind: 'shot', yaw, pitch, far: near });
  if (!best) return;
  const head = high > 1.5;
  best.hits -= head ? 3 : 1;
  best.stagger = 0.35;
  s.score += head ? 20 : 10;
  const place = { id: best.id, x: best.x, y: high, z: best.z, head, yaw };
  if (best.hits > 0) s.events.push({ kind: 'hit', ...place });
  else {
    s.events.push({ kind: 'down', ...place });
    s.score += 50;
    s.foes.splice(s.foes.indexOf(best), 1);
    if (random() < luck(s.rounds + s.spare * rules.magazine)) drop(s, best.x, best.z);
  }
}

// ——— For scripts/balance.mjs ———

/** People, not machines: how long they need to notice, how fast they turn, and how far off they shoot (radians). */
export const skills = [
  { name: 'beginner', notice: 0.65, turn: 1.6, miss: 0.075, retreat: 0 },
  { name: 'usual', notice: 0.38, turn: 2.6, miss: 0.04, retreat: 2.6 },
  { name: 'good', notice: 0.2, turn: 4.2, miss: 0.018, retreat: 4 },
];
type Skill = (typeof skills)[number];
/** Nobody plays like these two. The first shows whether the rules are fair, the second whether playing well is worth anything. */
export const probes = {
  flawless: { name: 'flawless', notice: 0, turn: 40, miss: 0, retreat: 4 },
  random: { name: 'random', notice: 0, turn: 0, miss: 0, retreat: 0 },
};

/** Plays like a person of that skill. `memory` is an empty object at the start of each game. */
export function bot(s: State, skill: Skill, random: () => number, memory: { id?: number; wait?: number; off?: number; at?: number }, dt: number): Input {
  if (skill.name === 'random') {
    // A new handful of keys every half second.
    if (!memory.at || s.time > memory.at) ((memory.at = s.time + 0.5), (memory.off = random() * 2 - 1), (memory.wait = Math.floor(random() * 8)));
    const keys = memory.wait ?? 0;
    return { side: (keys & 1) * 2 - 1, ahead: (keys & 2) - 1, run: false, yaw: s.yaw + (memory.off ?? 0) * 3 * dt, pitch: 0, fire: (keys & 4) > 0, reload: false };
  }
  const near = [...s.foes].sort((a, b) => Math.hypot(a.x - s.x, a.z - s.z) - Math.hypot(b.x - s.x, b.z - s.z))[0],
    input: Input = { side: 0, ahead: 0, run: false, yaw: s.yaw, pitch: 0, fire: false, reload: !near && s.rounds < s.rules.magazine * 0.6 };
  if (!near) {
    const d = s.drops[0];
    if (d && s.spare < s.rules.most) ((input.yaw = Math.atan2(d.x - s.x, d.z - s.z)), (input.ahead = 1));
    return input;
  }
  const far = Math.hypot(near.x - s.x, near.z - s.z);
  if (memory.id !== near.id) ((memory.id = near.id), (memory.wait = skill.notice));
  memory.wait = Math.max(0, (memory.wait ?? 0) - dt);
  if (!memory.at || s.time > memory.at) {
    // The hand wanders: a new small error every third of a second.
    memory.at = s.time + 0.33;
    memory.off = (random() + random() + random() - 1.5) * 2 * skill.miss;
  }
  if (memory.wait > 0) return input;
  const off = wrap(Math.atan2(near.x - s.x, near.z - s.z) + (memory.off ?? 0) - s.yaw),
    turn = Math.max(-skill.turn * dt, Math.min(skill.turn * dt, off));
  input.yaw = s.yaw + turn;
  input.pitch = Math.atan2(1.1 - s.rules.eye, far);
  input.fire = Math.abs(off) < 0.05 && far < 12;
  if (far < skill.retreat) ((input.ahead = -1), (input.side = 0.5));
  return input;
}

/** What the table counts. `stage` and `over` are needed; every other number is averaged. */
export const report = (s: State) => ({ over: s.over, stage: s.wave, score: s.score, rounds: s.rounds + s.spare * s.rules.magazine });
