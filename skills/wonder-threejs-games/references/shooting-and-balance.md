# Shooting, enemies and difficulty

## A shot

Use a ray, not a flying bullet, for anything too fast to dodge. Test it against simple shapes in the rules (a capsule for the body, a sphere for the head), never against the drawn mesh: quicker, testable in Node, and the same for every model.

- **Spread** is a cone. Ours: 0.8° standing, +1.4° walking, +1.1° running, up to +1.8° after quick shots, times 0.15 through sights. The gap of the crosshair is the tangent of that angle in pixels, so the player reads the truth.
- **Heat**: each shot adds 0.34, and 3.2 a second drains. That alone rewards short bursts.
- **Recoil** peaks after 0.06 s and comes back; about a quarter stays, and the player pulls it down again. The aim itself must climb, not only the picture.
- **Early clicks**: a press up to 0.14 s before the weapon is ready fires as soon as it is.
- **Held key**: the rules repeat, not the key repeat of the system, which stops when another key goes down. That bug gave us 4 shots in 3 s in place of 11.
- **Aim help**: slow the turn by up to 45% over a target, for arrow keys and touch only, and only at low turning speed. No pulling: it is felt as someone else's hand.
- **Reload** 1.25 s with a round left, 1.75 s when empty. Start by itself when empty, and say so.

## The first 100 ms

| When | What |
|---|---|
| same frame | flash, sound, crosshair opens, recoil starts |
| same frame, on a hit | mark at the crosshair, bits flying from the point, second sound |
| 0–50 ms | time stops for 0.03 s on a hit, 0.05 s on a last hit |
| 60 ms | recoil at its highest |
| within 250 ms | everything over; the next shot must be readable |

Give a head hit another sound and another mark. Shake about 0.12 for a hit, 0.45 when the player is hurt. Always more for what is done to the player than for what the player does.

## Supplies: luck that knows the need

Pure chance lets some players run dry and drowns others in rounds. Tie the chance to what is left, spare rounds included:

```ts
const chance = Math.min(0.45, Math.max(0.04, 0.5 - left / 100));
```

With nothing left nearly every second enemy drops a magazine; with 60 rounds hardly one in 25. If nobody can shoot and nothing lies about for 1.2 s, put a magazine 3–12 m away: a game that cannot be won or lost is the worst result.

Pickups have to be seen: ours were invisible at 6 m until they got an outline, a ring pulsing every 1.5 s, and a mark above.

## Enemies and waves

- **One change per wave, named on screen**: more of them, faster, tougher. Repeat the round at a higher level.
- Caps: at most 18 at once, always slower than the walking player, at most 5–6 hits.
- **Appear out of sight**, at least 5.5 m away, or walk in from an edge. Nobody forgives an enemy popping up in the picture.
- Keep them apart: push pairs closer than 0.7 m away from each other. If two stand on the same spot, choose the direction from their numbers, or they tremble.
- Attack in turn: a pause of about 1 s for each, and a visible reach before the bite.
- **Voices**: at most two at a time, the nearest most often, each silent for 7 s after speaking. All at once is noise; a single voice behind you is frightening.
- **Detail**: full mesh within a few metres, a fifth of the triangles beyond, bodies at rest no longer computed. Hide the change of mesh behind a turn or a step.

## Balance by simulation

Guessing takes a day of play for each number. A simulated player does thousands of games in seconds, without a page.

Write a `bot` for each skill level that uses **the same input as a person** and has human weaknesses:

| | beginner | usual | good |
|---|---|---|---|
| time between shots | 0.75 s | 0.5 s | 0.36 s |
| shots that hit | 55% | 70% | 85% |
| of those, head | 12% | 25% | 45% |

Those are from one shooter. For other games: reaction 0.35 / 0.25 / 0.18 s, an aiming error that shrinks, and how often a wrong decision is made (rules of thumb). Check them against two or three real people, then trust the comparison more than the absolute numbers.

```bash
node scripts/balance.mjs src/rules.ts --games 300
node scripts/balance.mjs src/rules.ts --sweep speed=1,1.35,2.2
```

The table shows for each level how many games reach a stage and how many end there. The example rules: middle game ends in wave 4 for beginners (1.2 min), 7 for usual (2.6 min), 11 for good players (5.2 min).

Reading the warnings:

| Warning | Meaning | First remedy |
|---|---|---|
| Hard start | many lose in stage 1 | fewer, slower; later first contact |
| Wall | one stage ends far more games than the one before | two changes at once? divide them |
| Endless | strong players never lose | growth without a cap, but slow |
| Flat | difficulty does not rise | the change of the wave has no effect |
| Skill does not matter | levels end alike | luck or a timer decides |
| Impossible | nobody passes a stage | an error in the rules, usually |
| No way out | even the flawless bot is lost early | watch that seed; leave a gap, a warning or time |
| Choices do not matter | random keys do as well as a beginner | make a good decision pay |

The last two need `probes`: a bot without mistakes and one that presses anything. No person plays like the first, so its losses are the fault of the rules, or of its plan.

Change one number at a time, with `--sweep`, and keep the seed, so that differences come from the number and not from the dice. The script notes when a name changes nothing.

What it cannot tell: whether it is fun, whether players understand it, whether a hit feels like one. People do that, after the numbers are right.
