// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// What a hit does to the view: recoil that climbs and comes back, a shake that dies away, and a moment of stopped time.
// Numbers only, no dependency. Add the result to the camera when drawing, never to the player's real aim,
// except for `stays`, the part of the recoil that the player has to pull down again.
//
//   const feel = new HitFeedback({ calm: matchMedia('(prefers-reduced-motion: reduce)').matches });
//   on a shot:   aim.pitch += feel.kick(0.03, 0.01);
//   on a hit:    feel.shake(0.3); feel.stop(0.05);
//   each frame:  const v = feel.update(frame); loop.pace = v.pace; camera.rotation.set(pitch + v.pitch, yaw + v.yaw, v.roll, 'YXZ');

export interface FeedbackOptions {
  /** Reduced motion: a third of the movement and no stopped time. */
  calm?: boolean;
  /** How quickly recoil comes back. The peak is 1/rate seconds after the shot: 16 gives 0.06 s. */
  rate?: number;
  /** Share of the recoil that is not given back. */
  stays?: number;
  /** Largest shake: radians, and metres. */
  turn?: number;
  shift?: number;
  random?: () => number;
}

/** A spring that comes back without swinging past, exact for any frame time. */
class Spring {
  at = 0;
  speed = 0;
  push(peak: number, rate: number): void {
    this.speed += peak * rate * Math.E;
  }
  update(dt: number, rate: number): number {
    const drive = this.speed + rate * this.at,
      left = Math.exp(-rate * dt);
    this.at = (this.at + drive * dt) * left;
    this.speed = (this.speed - rate * drive * dt) * left;
    return this.at;
  }
}

export class HitFeedback {
  readonly view = { pitch: 0, yaw: 0, roll: 0, x: 0, y: 0, pace: 1 };
  private o: Required<FeedbackOptions>;
  private up = new Spring();
  private side = new Spring();
  private alarm = 0;
  private held = 0;
  private time = 0;

  constructor(options: FeedbackOptions = {}) {
    this.o = { calm: false, rate: 16, stays: 0.25, turn: 0.035, shift: 0.05, random: Math.random, ...options };
  }

  /** Recoil: how far the view climbs at its peak, and the most it may go to a side. Returns what stays. */
  kick(up: number, side = up * 0.3): number {
    const { calm, rate, stays, random } = this.o,
      k = calm ? 0.35 : 1;
    this.up.push(up * (1 - stays) * k, rate);
    this.side.push((random() * 2 - 1) * side * k, rate);
    return up * stays;
  }

  /** 0.2 a hit, 0.5 being hit, 1 an explosion. Several add up, and the movement grows with the square. */
  shake(amount: number): void {
    this.alarm = Math.min(1, this.alarm + amount);
  }

  /** Time stands almost still: 0.03 to 0.05 s for a hit, 0.08 s for the last one. More feels like a fault. */
  stop(seconds: number): void {
    if (!this.o.calm) this.held = Math.max(this.held, Math.min(0.12, seconds));
  }

  /** `frame` is real time, so that the stop itself ends. */
  update(frame: number): Readonly<HitFeedback['view']> {
    const { rate, calm, turn, shift } = this.o,
      { view } = this;
    this.time += frame;
    this.held = Math.max(0, this.held - frame);
    this.alarm = Math.max(0, this.alarm - frame * 1.6);
    const force = this.alarm ** 2 * (calm ? 0.35 : 1),
      // Sums of sines instead of random numbers: the same at 30 and 120 pictures a second.
      noise = (seed: number) => (Math.sin(this.time * 37 + seed * 7) + Math.sin(this.time * 61 + seed * 13) * 0.6 + Math.sin(this.time * 23 + seed * 29) * 0.8) / 2.4;
    view.pitch = this.up.update(frame, rate) + noise(1) * turn * force;
    view.yaw = this.side.update(frame, rate) + noise(2) * turn * force;
    view.roll = noise(3) * turn * force;
    view.x = noise(4) * shift * force;
    view.y = noise(5) * shift * force;
    view.pace = this.held > 0 ? 0.05 : 1;
    return view;
  }
}
