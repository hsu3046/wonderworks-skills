#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
import { existsSync } from 'node:fs';

const help = `Plays a game's rules thousands of times without a screen and shows how hard every stage is.

  node balance.mjs <rules.ts|rules.mjs> [options]

  --games 400        games for each skill level
  --seed 1           first seed; the same seed gives the same table
  --limit 900        longest game in seconds of game time
  --step 0.0333      seconds of one step; use the game's own step if quick things matter
  --stages 12        last stage to show
  --set name=value   change a number for this run, for example --set speed=1.6 (repeat as needed)
  --sweep name=a,b,c run once for each value and compare
  --json             print the numbers instead of the table

The rules file is a module with these exports. Nothing in it may use the page, the clock or Math.random.

  start(random, knobs)                    a new game; "random" gives 0 to 1, "knobs" holds the --set values
  step(state, input, dt)                  advances the game
  bot(state, skill, random, memory, dt)   what a person of that skill would do now: the input for step
  report(state)                           { over: true|false, stage: 1, 2, 3 …, any other numbers }
  skills                                  [{ name: 'beginner', … }, … ] from weakest to strongest
  probes                                  optional: { flawless: skill, random: skill }, two players that nobody is.
                                          If flawless loses early, the rules leave no way out. If random does as
                                          well as the beginner, it does not matter what the player does.

assets/example-rules.ts of this skill is a complete example:

  node scripts/balance.mjs assets/example-rules.ts --games 300
  node scripts/balance.mjs assets/example-rules.ts --sweep speed=1.2,1.5,1.8

Node 22.18 or newer runs .ts rules directly, as long as the file has no enums, namespaces or parameter properties.`;

const stop = (message) => {
  console.error(message);
  process.exit(1);
};
const args = process.argv.slice(2);
if (!args.length || args.includes('--help') || args.includes('-h')) {
  console.log(help);
  process.exit(args.length ? 0 : 1);
}
const options = { games: 400, seed: 1, limit: 900, step: 1 / 30, stages: 12, json: false };
const knobs = {};
let file, sweep;
const pair = (text, name) => {
  const at = text?.indexOf('=') ?? -1;
  if (at < 1) stop(`${name} needs name=value, for example ${name} speed=1.5`);
  return [text.slice(0, at), text.slice(at + 1)];
};
const number = (text, name) => {
  if (text === undefined || text === '' || !Number.isFinite(+text)) stop(`"${text ?? ''}" is not a number for ${name}.`);
  return +text;
};
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '--json') options.json = true;
  else if (a === '--set') {
    const [name, value] = pair(args[++i], a);
    knobs[name] = number(value, name);
  } else if (a === '--sweep') {
    const [name, values] = pair(args[++i], a);
    sweep = { name, values: values.split(',').map((v) => number(v, name)) };
  } else if (a.startsWith('--')) {
    if (!(a.slice(2) in options)) stop(`Unknown option ${a}. Run with --help for the list.`);
    options[a.slice(2)] = number(args[++i], a);
  } else if (file) stop(`Two rules files were given: ${file} and ${a}. Give one.`);
  else file = a;
}
if (!file) stop('Name the rules file, for example: node balance.mjs src/rules.ts');
if (!existsSync(file)) stop(`There is no file ${file}.`);
let rules;
try {
  rules = await import(pathToFileURL(resolve(file)).href);
} catch (error) {
  stop(`The rules file could not be loaded: ${error.message}\nIt has to run in Node: no page, no images, and in .ts no enums or parameter properties.`);
}
for (const name of ['start', 'step', 'bot', 'report']) if (typeof rules[name] !== 'function') stop(`The rules file has no exported function "${name}". Run with --help for what it needs.`);
const skills = rules.skills;
if (!Array.isArray(skills) || !skills.length) stop('The rules file has to export "skills", a list such as [{ name: "beginner" }, { name: "good" }].');
const probes = Object.entries(rules.probes ?? {});
for (const [name] of probes) if (!['flawless', 'random'].includes(name)) stop(`"probes" knows flawless and random, not "${name}".`);

/** The same row of numbers for the same seed. */
function dice(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = Math.imul(state ^ (state >>> 15), state | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const quantile = (list, share) => {
  const sorted = [...list].sort((a, b) => a - b);
  return sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * share))];
};
const mean = (list) => (list.length ? list.reduce((a, b) => a + b, 0) / list.length : 0);

function play(skill, seed, set) {
  // Two rows of dice: changing how the player behaves must not change what the game throws at them.
  const world = dice(seed * 2 + 1),
    person = dice(seed * 7919 + 13),
    state = rules.start(world, set),
    memory = {},
    began = {};
  let time = 0,
    now = rules.report(state);
  if (typeof now?.stage !== 'number' || typeof now.over !== 'boolean') stop('report(state) has to return at least { over: true or false, stage: a number }.');
  while (!now.over && time < options.limit) {
    rules.step(state, rules.bot(state, skill, person, memory, options.step), options.step);
    if (Array.isArray(state.events)) state.events.length = 0;
    time += options.step;
    now = rules.report(state);
    began[now.stage] ??= time;
    if (!Number.isFinite(now.stage)) stop(`The stage became ${now.stage} in game ${seed}.`);
  }
  return { ...now, time, began, seed };
}

function run(set) {
  const result = skills.map((skill, k) => {
    const games = Array.from({ length: options.games }, (_, i) => play(skill, options.seed + i, set)),
      first = Math.min(...games.flatMap((g) => Object.keys(g.began).map(Number).filter((n) => n > 0))),
      last = Math.max(...games.map((g) => g.stage)),
      stages = [];
    for (let n = first; n <= last; n++) {
      const entered = games.filter((g) => g.stage >= n).length,
        fell = games.filter((g) => g.stage === n && g.over).length,
        lengths = games.filter((g) => g.began[n] !== undefined && g.began[n + 1] !== undefined).map((g) => g.began[n + 1] - g.began[n]);
      stages.push({ stage: n, entered, fell, share: entered ? fell / entered : 0, seconds: mean(lengths) });
    }
    const extra = {};
    for (const [name, value] of Object.entries(games[0])) if (typeof value === 'number' && !['stage', 'time', 'seed'].includes(name)) extra[name] = mean(games.map((g) => g[name]));
    return {
      name: skill.name ?? `skill ${k + 1}`,
      low: quantile(games.map((g) => g.stage), 0.1),
      middle: quantile(games.map((g) => g.stage), 0.5),
      high: quantile(games.map((g) => g.stage), 0.9),
      minutes: quantile(games.map((g) => g.time), 0.5) / 60,
      endless: games.filter((g) => !g.over).length / games.length,
      stages,
      extra,
    };
  });
  // A hundred games are enough here: these two answer yes or no.
  for (const [name, skill] of probes) {
    const games = Array.from({ length: Math.min(100, options.games) }, (_, i) => play(skill, options.seed + i, set)),
      lost = games.filter((g) => g.over && g.stage <= result[0].middle).sort((a, b) => a.stage - b.stage);
    (result.probes ??= {})[name] = { middle: quantile(games.map((g) => g.stage), 0.5), early: lost.length / games.length, first: lost[0] && { seed: lost[0].seed, stage: lost[0].stage, seconds: lost[0].time } };
  }
  return result;
}

/** What a designer should look at. The limits are rules of thumb, not laws. */
function warnings(result) {
  const out = [],
    weak = result[0],
    strong = result.at(-1),
    percent = (v) => `${Math.round(v * 100)}%`;
  const opening = weak.stages[0];
  if (opening && opening.share > 0.15) out.push(`Hard start: ${percent(opening.share)} of the ${weak.name} games end in stage ${opening.stage}. Under 15% lets people learn.`);
  for (const r of result) {
    const seen = r.stages.filter((s) => s.entered >= 30);
    for (let i = 1; i < seen.length; i++) {
      const jump = seen[i].share - seen[i - 1].share;
      if (jump > 0.35) out.push(`Wall for ${r.name}: stage ${seen[i].stage} ends ${percent(seen[i].share)} of the games that reach it, the one before ${percent(seen[i - 1].share)}.`);
    }
    if (r.endless > 0.2) out.push(`Endless for ${r.name}: ${percent(r.endless)} of the games were still going after ${options.limit} s. Nothing gets harder, or the bot is too good.`);
    if (seen.length >= 6) {
      const half = Math.floor(seen.length / 2),
        early = mean(seen.slice(0, half).map((s) => s.share)),
        late = mean(seen.slice(half).map((s) => s.share));
      if (late - early < 0.03) out.push(`Flat for ${r.name}: later stages end ${percent(late)} of the games, earlier ones ${percent(early)}. Playing on brings nothing new.`);
    }
  }
  const blocked = strong.stages.find((s) => s.entered >= 30 && s.share > 0.8);
  if (blocked) out.push(`Impossible: stage ${blocked.stage} ends ${percent(blocked.share)} of the games even for ${strong.name}.`);
  if (result.length > 1 && strong.middle - weak.middle < 1) out.push(`Skill does not matter: the middle game ends in stage ${weak.middle} for ${weak.name} and ${strong.middle} for ${strong.name}.`);
  for (let i = 1; i < result.length; i++) if (result[i].middle < result[i - 1].middle) out.push(`${result[i].name} does worse than ${result[i - 1].name}: check the bot before the game.`);
  const { flawless, random } = result.probes ?? {};
  if (flawless?.early > 0.02) out.push(`No way out: ${percent(flawless.early)} of the games without a single mistake are lost by stage ${weak.middle}, which half of the ${weak.name} games get to. Watch one: --seed ${flawless.first.seed}, stage ${flawless.first.stage}, after ${flawless.first.seconds.toFixed(0)} s.`);
  else if (flawless?.middle < strong.middle - 1) out.push(`Flawless does worse than ${strong.name} (stage ${flawless.middle} against ${strong.middle}): its plan is poor. Mend that bot before you believe it.`);
  if (random && random.middle >= weak.middle) out.push(`Choices do not matter: random input gets to stage ${random.middle}, ${weak.name} to ${weak.middle}.`);
  return out;
}

function show(result) {
  const bar = (share) => '#'.repeat(Math.round(share * 20)).padEnd(20, '.');
  for (const r of result) {
    console.log(`\n${r.name}: half of the games end by stage ${r.middle} (10% by ${r.low}, 90% by ${r.high}), after ${r.minutes.toFixed(1)} min` + Object.entries(r.extra).map(([k, v]) => `, ${k} ${v.toFixed(1)}`).join(''));
    console.log('  stage  reached  ends here                    seconds');
    for (const s of r.stages.slice(0, options.stages)) console.log(`  ${String(s.stage).padStart(5)}  ${String(s.entered).padStart(7)}  ${bar(s.share)} ${String(Math.round(s.share * 100)).padStart(3)}%  ${s.seconds ? s.seconds.toFixed(0).padStart(7) : '      –'}`);
    if (r.stages.length > options.stages) console.log(`  … ${r.stages.length - options.stages} more stages, see --stages`);
  }
  for (const [name, p] of Object.entries(result.probes ?? {})) console.log(`\n${name}: half of the games end by stage ${p.middle}`);
}

/** A misspelt name changes nothing, and a table does not show that. */
for (const [name, value] of [...Object.entries(knobs), ...(sweep ? sweep.values.map((v) => [sweep.name, v]) : [])]) {
  const same = [1, 2, 3, 4, 5].every((seed) => JSON.stringify(play(skills.at(-1), seed, {})) === JSON.stringify(play(skills.at(-1), seed, { [name]: value })));
  if (same) console.error(`Note: ${name}=${value} plays exactly like the game without it. Either that is its value already, or start() does not use the name.`);
}

const clock = performance.now();
if (sweep) {
  const rows = sweep.values.map((value) => ({ value, result: run({ ...knobs, [sweep.name]: value }) }));
  if (options.json) console.log(JSON.stringify(rows));
  else {
    console.log(`${sweep.name}: middle stage reached (10% to 90%), ${options.games} games each`);
    console.log('value'.padStart(8) + skills.map((s) => String(s.name).padStart(18)).join('') + '   warnings');
    for (const { value, result } of rows) console.log(String(value).padStart(8) + result.map((r) => `${r.middle} (${r.low}–${r.high})`.padStart(18)).join('') + `   ${warnings(result).map((w) => w.split(':')[0]).join('; ') || 'none'}`);
  }
} else {
  const result = run(knobs),
    found = warnings(result);
  if (options.json) console.log(JSON.stringify({ result, probes: result.probes, warnings: found }));
  else {
    show(result);
    console.log(found.length ? `\nLook at this:\n${found.map((w) => `  - ${w}`).join('\n')}` : '\nNo warnings.');
  }
}
const seconds = (performance.now() - clock) / 1000,
  played = options.games * skills.length * (sweep ? sweep.values.length : 1);
if (!options.json) console.log(`\n${played} games in ${seconds.toFixed(1)} s.`);
