// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Keyboard, mouse and touch turned into what the player wants: a direction, a turn of the view, and actions.
// No dependency. `Intents` holds the state and runs anywhere; `listen` connects it to a page.
//
//   const intents = new Intents();
//   const input = listen(intents, canvas, { ready: () => !menu.open });
//   each frame:  const turn = intents.look(frameSeconds); yaw += turn.x; pitch += turn.y;   // left and up are positive
//   each step:   intents.tick(step); const go = intents.move(); if (intents.pressed('jump', 0.14)) jump();
//   at the end:  input.dispose();

/** How a held arrow key turns the view. Angles are radians. */
export interface AimCurve {
  /** What every press turns at once, however short it is. */
  tap: number;
  /** Speed at first, for a small correction. */
  slow: number;
  /** Speed of a key that has been down for `wait` + `rise` seconds. */
  fast: number;
  wait: number;
  rise: number;
  /** Share of that when the view moves up or down. */
  nod: number;
}
/** For aiming at things: a tap moves a quarter of a degree, a held key turns half round in about 1.5 s. */
export const AIM: AimCurve = { tap: 0.0044, slow: 0.1, fast: 2.4, wait: 0.05, rise: 0.35, nod: 0.65 };
/** For looking around a place: almost full speed at once. */
export const LOOK: AimCurve = { tap: 0.012, slow: 0.7, fast: 1.4, wait: 0, rise: 0.12, nod: 0.72 };

/** Radians a second for an arrow key that has been down for `held` seconds. */
export function turnSpeed({ slow, fast, wait, rise }: AimCurve, held: number): number {
  const u = Math.min(1, Math.max(0, (held - wait) / rise));
  return slow + (fast - slow) * u * u * (3 - 2 * u);
}

/** Radians a pixel for a dragged view: slow drags are precise, quick ones carry the view round. */
export function dragGain(pixelsPerSecond: number): number {
  const u = Math.min(1, Math.max(0, (pixelsPerSecond - 90) / 1010));
  return 0.0019 + 0.0029 * u * u * (3 - 2 * u);
}

/** Physical key positions, `Mouse0`–`Mouse2`, or any name that an on-screen button passes to `press`. */
export type Bindings = Record<string, string[]>;
export const BINDINGS: Bindings = {
  ahead: ['KeyW'],
  back: ['KeyS'],
  left: ['KeyA'],
  right: ['KeyD'],
  lookLeft: ['ArrowLeft'],
  lookRight: ['ArrowRight'],
  lookUp: ['ArrowUp'],
  lookDown: ['ArrowDown'],
  run: ['ShiftLeft', 'ShiftRight'],
  main: ['Space', 'Mouse0'],
  aim: ['Mouse2'],
  use: ['KeyE'],
  reload: ['KeyR'],
  pause: ['Escape', 'KeyP'],
};

interface Point {
  x: number;
  y: number;
}

export class Intents {
  bindings: Bindings;
  curve: AimCurve;
  /** Shift turns the faster pace on and off. With `hold` it lasts as long as the key. */
  runMode: 'toggle' | 'hold' = 'toggle';
  /** Called when the pace changes, so that the page can say so. */
  onRun?: (fast: boolean) => void;
  private down = new Set<string>();
  /** Keys that no step has seen yet, and those of them that are already up again. */
  private fresh = new Set<string>();
  private late = new Set<string>();
  private clock = 0;
  private presses = new Map<string, number[]>();
  private turns = [
    { more: 'lookLeft', less: 'lookRight', taps: 0, way: 0, time: 0 },
    { more: 'lookUp', less: 'lookDown', taps: 0, way: 0, time: 0 },
  ];
  private swing: Point = { x: 0, y: 0 };
  private stick: Point = { x: 0, y: 0 };
  private goes: Point = { x: 0, y: 0 };
  private turned: Point = { x: 0, y: 0 };
  private fast = false;

  constructor(options: { bindings?: Partial<Bindings>; curve?: AimCurve } = {}) {
    this.bindings = { ...BINDINGS, ...(options.bindings as Bindings) };
    this.curve = options.curve ?? AIM;
  }

  /** Actions that a key belongs to. */
  actions(code: string): string[] {
    return Object.keys(this.bindings).filter((name) => this.bindings[name]!.includes(code));
  }

  press(code: string): void {
    if (this.down.has(code) && !this.late.has(code)) return;
    this.down.add(code);
    this.fresh.add(code);
    this.late.delete(code);
    for (const name of this.actions(code)) {
      const queue = this.presses.get(name) ?? [];
      queue.push(this.clock);
      this.presses.set(name, queue.slice(-4));
      // A tap can be over before the next frame asks, so the press itself is counted.
      for (const turn of this.turns) turn.taps += Number(name === turn.more) - Number(name === turn.less);
      if (name === 'run' && this.runMode === 'toggle') this.setRun(!this.fast);
    }
  }

  release(code: string): void {
    // Keep a very short press until one step has seen it.
    if (this.fresh.has(code)) this.late.add(code);
    else this.down.delete(code);
  }

  /** Focus lost, menu opened, tab hidden: nothing is held any more. The pace stays as it was. */
  releaseAll(): void {
    this.down.clear();
    this.fresh.clear();
    this.late.clear();
    this.presses.clear();
    for (const turn of this.turns) turn.taps = turn.way = turn.time = 0;
    this.swing.x = this.swing.y = this.stick.x = this.stick.y = 0;
  }

  setRun(fast: boolean): void {
    if (fast === this.fast) return;
    this.fast = fast;
    this.onRun?.(fast);
  }

  /** Radians from a mouse or a finger, added to what the keys turn. */
  turn(left: number, up: number): void {
    this.swing.x += left;
    this.swing.y += up;
  }

  /** The touch stick: right and ahead, −1 to 1. */
  push(x: number, y: number): void {
    this.stick.x = x;
    this.stick.y = y;
  }

  held(action: string): boolean {
    return (this.bindings[action] ?? []).some((code) => this.down.has(code));
  }

  get run(): boolean {
    return this.runMode === 'hold' ? this.held('run') : this.fast;
  }

  /**
   * True once for every press. `within` accepts a press that came up to that many seconds too early,
   * such as a jump asked for just before landing. Older presses are thrown away.
   */
  pressed(action: string, within = Infinity): boolean {
    const queue = this.presses.get(action);
    if (!queue) return false;
    while (queue.length && this.clock - queue[0]! > within) queue.shift();
    return queue.shift() !== undefined;
  }

  /** The way to go: `x` to the right, `y` ahead, never longer than 1. The same object every time. */
  move(): Readonly<Point> {
    const x = Number(this.held('right')) - Number(this.held('left')) + this.stick.x,
      y = Number(this.held('ahead')) - Number(this.held('back')) + this.stick.y,
      length = Math.max(1, Math.hypot(x, y));
    this.goes.x = x / length;
    this.goes.y = y / length;
    return this.goes;
  }

  /** Radians to turn left (`x`) and up (`y`) since the last call. Call it once a drawn frame. `zoom` slows it. */
  look(seconds: number, zoom = 1): Readonly<Point> {
    const [side, height] = this.turns;
    this.turned.x = (this.swing.x + this.gather(side!, seconds)) / zoom;
    this.turned.y = (this.swing.y + this.gather(height!, seconds) * this.curve.nod) / zoom;
    this.swing.x = this.swing.y = 0;
    return this.turned;
  }

  private gather(turn: { more: string; less: string; taps: number; way: number; time: number }, seconds: number): number {
    const way = Number(this.held(turn.more)) - Number(this.held(turn.less)),
      tapped = turn.taps * this.curve.tap;
    turn.taps = 0;
    if (way !== turn.way) turn.time = 0;
    turn.way = way;
    if (!way) return tapped;
    const speed = turnSpeed(this.curve, turn.time + seconds / 2);
    turn.time += seconds;
    return tapped + way * seconds * speed;
  }

  /** Call at the end of every simulation step. */
  tick(seconds: number): void {
    this.clock += seconds;
    for (const code of this.late) this.down.delete(code);
    this.late.clear();
    this.fresh.clear();
  }
}

/** The physical key, so that WASD works on every layout and while an Asian input method is on. */
function named(e: KeyboardEvent): string {
  if (e.code && e.code !== 'Unidentified') return e.code;
  if (e.key === ' ') return 'Space';
  if (e.key === 'Shift') return 'ShiftLeft';
  return /^[a-z]$/i.test(e.key) ? 'Key' + e.key.toUpperCase() : e.key;
}

/** Whether the focused control needs this key for itself. */
function taken(target: EventTarget | null, code: string): boolean {
  const at = (target as Element | null)?.closest?.('input,textarea,select,button,a,summary,[contenteditable]');
  if (!at) return false;
  const type = at.matches('input') ? (at as HTMLInputElement).type : '',
    arrow = code.startsWith('Arrow');
  if (type === 'range') return arrow;
  if (type === 'radio') return arrow || code === 'Space';
  if (type === 'checkbox' || at.matches('button,a,summary')) return code === 'Space' || code === 'Enter';
  return true;
}

export interface ListenOptions {
  /** False while a menu has the keyboard. */
  ready?: () => boolean;
  /** Mouse without lock, and touch: 1 if the view follows the drag, −1 if the picture is taken by the hand. */
  drag?: 1 | -1;
  /** Radians for one count of a locked mouse. */
  mouse?: number;
  /** Left share of the picture where a finger becomes the stick, 0 to 1. */
  stickZone?: number;
  /** Travel of the stick in CSS pixels. */
  stickSize?: number;
  /** For drawing the stick: where it began, and how far it is pushed. Null when the finger is gone. */
  onStick?: (at: Point | null, push: Point) => void;
  /** The mouse lock ended, usually by Escape: show the pause menu. */
  onUnlock?: () => void;
}

export function listen(intents: Intents, view: HTMLElement, options: ListenOptions = {}) {
  const { ready = () => true, drag = 1, mouse = 0.001, stickZone = 0.42, stickSize = 52, onStick, onUnlock } = options;
  const off = new AbortController(),
    { signal } = off,
    page = view.ownerDocument,
    frame = page.defaultView!;
  let shiftAlone = false,
    locked = false;

  frame.addEventListener(
    'keydown',
    (e) => {
      const code = named(e);
      if (e.metaKey || e.ctrlKey || e.altKey || code === 'Tab') {
        // Shift was part of a shortcut, such as a screenshot. macOS also drops the key-up of a letter held with Command.
        if (shiftAlone && intents.runMode === 'toggle') intents.setRun(!intents.run);
        shiftAlone = false;
        intents.releaseAll();
        return;
      }
      if (!ready() || taken(e.target, code) || !intents.actions(code).length) return;
      // Stops Space and the arrows from scrolling the page.
      if (!code.startsWith('Shift')) e.preventDefault();
      else shiftAlone = true;
      if (!e.repeat) intents.press(code);
    },
    { signal },
  );
  frame.addEventListener(
    'keyup',
    (e) => {
      const code = named(e);
      if (code.startsWith('Shift')) shiftAlone = false;
      intents.release(code);
    },
    { signal },
  );
  const leave = () => {
    shiftAlone = false;
    stickFinger = lookFinger = -1;
    onStick?.(null, { x: 0, y: 0 });
    intents.releaseAll();
  };
  frame.addEventListener('blur', leave, { signal });
  page.addEventListener('visibilitychange', leave, { signal });
  // A clicked button keeps the focus and would then take Space for itself. `detail` is 0 when a key pressed it.
  frame.addEventListener(
    'click',
    (e) => {
      if (e.detail) (e.target as Element | null)?.closest?.<HTMLElement>('button,a,summary,input:is([type=range],[type=checkbox],[type=radio])')?.blur();
    },
    { signal },
  );

  const touchAction = view.style.touchAction;
  view.style.touchAction = 'none';
  let stickFinger = -1,
    lookFinger = -1,
    lastTime = 0;
  const start: Point = { x: 0, y: 0 },
    last: Point = { x: 0, y: 0 },
    pushed: Point = { x: 0, y: 0 };

  view.addEventListener(
    'pointerdown',
    (e) => {
      if (!ready() || locked) return;
      const box = view.getBoundingClientRect(),
        left = (e.clientX - box.left) / box.width < stickZone;
      if (e.pointerType !== 'mouse' && left && stickFinger < 0) {
        stickFinger = e.pointerId;
        start.x = e.clientX;
        start.y = e.clientY;
        pushed.x = pushed.y = 0;
        onStick?.(start, pushed);
      } else if (lookFinger < 0) {
        lookFinger = e.pointerId;
        last.x = e.clientX;
        last.y = e.clientY;
        lastTime = e.timeStamp;
      } else return;
      view.setPointerCapture?.(e.pointerId);
    },
    { signal },
  );
  view.addEventListener(
    'pointermove',
    (e) => {
      if (e.pointerId === stickFinger) {
        const x = (e.clientX - start.x) / stickSize,
          y = (start.y - e.clientY) / stickSize,
          far = Math.hypot(x, y),
          // Nothing for a resting thumb, then up to 1 at the rim.
          share = far < 0.14 ? 0 : (Math.min(1, far) - 0.14) / 0.86 / far;
        pushed.x = x * share;
        pushed.y = y * share;
        intents.push(pushed.x, pushed.y);
        onStick?.(start, pushed);
      } else if (e.pointerId === lookFinger && !locked) {
        const x = e.clientX - last.x,
          y = e.clientY - last.y,
          gain = drag * dragGain((Math.hypot(x, y) * 1000) / Math.max(1, e.timeStamp - lastTime));
        last.x = e.clientX;
        last.y = e.clientY;
        lastTime = e.timeStamp;
        intents.turn(-x * gain, -y * gain);
      }
    },
    { signal },
  );
  const lift = (e: PointerEvent) => {
    if (e.pointerId === lookFinger) lookFinger = -1;
    if (e.pointerId !== stickFinger) return;
    stickFinger = -1;
    intents.push(0, 0);
    onStick?.(null, { x: 0, y: 0 });
  };
  for (const name of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) view.addEventListener(name, lift, { signal });

  // While locked, every button counts, and a second button sends no pointer event of its own: use the mouse events.
  frame.addEventListener(
    'mousemove',
    (e) => {
      if (locked && ready()) intents.turn(-e.movementX * mouse, -e.movementY * mouse);
    },
    { signal },
  );
  frame.addEventListener(
    'mousedown',
    (e) => {
      if (locked && ready()) intents.press('Mouse' + e.button);
    },
    { signal },
  );
  frame.addEventListener('mouseup', (e) => intents.release('Mouse' + e.button), { signal });
  view.addEventListener('contextmenu', (e) => e.preventDefault(), { signal });
  page.addEventListener(
    'pointerlockchange',
    () => {
      const now = page.pointerLockElement === view;
      if (locked && !now) {
        locked = false;
        leave();
        onUnlock?.();
      }
      locked = now;
    },
    { signal },
  );

  return {
    get locked() {
      return locked;
    },
    /**
     * Take the mouse, from a click. Chrome refuses for about a second after Escape, so keep trying for a while.
     * False means no lock: play on with dragging.
     */
    async lock(patience = 2200): Promise<boolean> {
      const until = performance.now() + patience;
      let options: { unadjustedMovement?: boolean } = { unadjustedMovement: true };
      if (!view.requestPointerLock) return false;
      while (!signal.aborted) {
        try {
          await view.requestPointerLock(options as never);
          return true;
        } catch (error) {
          // Not every system can give the mouse without its acceleration.
          if ((error as Error).name === 'NotSupportedError' && options.unadjustedMovement) options = {};
          else if (performance.now() > until) return false;
          else await new Promise((done) => setTimeout(done, 120));
        }
      }
      return false;
    },
    unlock(): void {
      if (locked) page.exitPointerLock();
    },
    dispose(): void {
      if (locked) page.exitPointerLock();
      off.abort();
      intents.releaseAll();
      view.style.touchAction = touchAction;
    },
  };
}
