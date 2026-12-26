# Loop, state and testing without a screen

## Two clocks

Rules advance by a fixed step; pictures come as fast as the screen asks. One loop with a variable `dt` makes jumps higher on slow computers and lets quick things pass through walls.

```ts
const loop = createLoop({
  step: 1 / 120,
  input: (frame) => { const t = intents.look(frame); yaw += t.x; pitch += t.y; },
  simulate: (dt) => { Object.assign(before, place(state)); step(state, read(intents), dt); intents.tick(dt); answer(state.events); },
  draw: (alpha, frame) => render(mix(before, state, alpha), frame),
});
```

- Step: 1/60 s for walking and shooting, 1/120 s for boards, vehicles and quick hits.
- Draw between the last two steps with `alpha`. Without it a 144 Hz screen shows a tremble.
- After a stall make up at most 0.1 s. Otherwise the game leaps, or never catches up again.
- Cameras, particles and shake use `frame`, not the step.
- A hidden tab gets no animation frames at all. The loop drops that time; sound has to be paused separately.

## One state object

Everything that decides the game lives in one plain object that `start(random)` returns. Restart is a new object, not a list of fields to clean: forgotten fields are the usual cause of "the second game is strange". Meshes, sounds and page elements are not state; give each a function that brings it in line with a fresh state, and clear pools, timers and held keys there too.

The rules report **events** (`shot`, `hit`, `down`, `wave`) in a list. Picture, sound and HUD read the list and empty it. The rules never call them, so they run in Node.

Random numbers come from `dice(seed)`, passed in. Decoration may use `Math.random`; anything that decides may not. Show or log the seed, so that a strange game can be repeated.

## Pausing

Count reasons, not a yes or no. `loop.hold('menu')` and `loop.hold('hidden')` can both be true, and closing the menu must not wake a hidden game. Pause when the mouse is released, the tab is hidden, or a dialog opens. Drop held keys on every change.

After the player dies, ignore the restart button for about 0.7 s: people are still firing with the same key.

## Switches in the address

Cheap to add on the first day, expensive to miss later:

| Switch | Does |
|---|---|
| `?seed=7` | repeats a game |
| `?wave=6` | starts late, to see what few reach |
| `?manual` | does not start the clock; the test turns it with `loop.advance(s)` |
| `?bot=usual` | the simulated player holds the controls: a playing demo, and frame times under load |
| `?nolock` | leaves the mouse free |

Put one object on `window` with state, loop and intents. Harmless in a game without money or ranking; leave it out where results count.

## Tests, from cheap to costly

1. **Rules in Node** (`node --test`): the same seed gives the same report; health never rises; a reload never makes rounds; restart equals a fresh start. Run them after every change.
2. **Balance** in Node, thousands of games: [shooting-and-balance.md](shooting-and-balance.md).
3. **Movement in Node**: `gait.ts` and `ragdoll.ts` need no page. Drive them with random speeds, turns and jumps for a minute of game time and check numbers: bone length constant, planted foot still, no joint more than about 20 m/s faster than the body. A foot that flips once in a minute shows here, hardly ever on screen.
4. **The real build with real keys**: `scripts/play_test.mjs`. It sends key, mouse and touch events through the browser, not calls into your code.

Break the thing that a test protects once, on purpose. A test that still passes is no test.

## Using play_test.mjs

- Test the **build**, not the development server. Layout and loading order can differ.
- Wait for a state, not for a time: `{"until": "game.state.wave >= 2", "within": 40}`.
- `click` takes what a person sees: `"START"`. It fails when the button is outside the window, covered, hidden or under 20 pixels.
- `fingers` moves several at once: one on the stick, one turning the view.
- `measure` prints middle, 95% and worst frame. Trust it only when the report names a real graphics card, and compare two builds one after the other on the same quiet machine.
- **Look at every picture.** The report knows an empty picture, not an ugly one, nor a camera inside a wall.
- Headless Chrome cannot capture the mouse; a stand-in answers the page. Try real capture once by hand, with Escape and a new start.
- It ends only the browser it started, by process number, at the end or after `--time`. Asking headless Chrome to close can hang for minutes.

For one movement in detail, load with `?manual`, call `loop.advance(0.08, 1/60, true)` between pictures, and put six side views next to each other. With the third argument every frame is drawn. Without it only the last one is, and a gait that is updated in `draw` sees one long jump.
