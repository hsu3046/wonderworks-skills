#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Measure sounds before they go into a scene. Node 22+ and ffmpeg, no packages.
import {spawnSync} from 'node:child_process';
import {existsSync} from 'node:fs';
import {basename} from 'node:path';

const help = `Measure sound files and point out what a listener would notice.

  node measure_audio.mjs file [file ...] [--loop] [--loop-length seconds] [--variants] [--json]

  --loop         The files repeat: also check the join between end and start.
  --loop-length  Seconds that repeat, when the file is longer than its loop.
  --variants     The files are versions of one event: also check that they are equally loud.

loud     loudness of the whole file (LUFS), as in broadcasting
moment   loudness of its loudest 0.4 seconds: compare effects by this one
peak     highest sample (dBFS)
onset    when the sound really begins`;
const args = process.argv.slice(2), at = args.indexOf('--loop-length'), length = at < 0 ? 0 : Number(args[at + 1]);
const files = args.filter((a, i) => !a.startsWith('--') && (at < 0 || i !== at + 1)), looping = args.includes('--loop') || length > 0;
if (!files.length || args.includes('--help')) { console.log(help); process.exit(args.includes('--help') ? 0 : 1); }

const R = 48000, db = v => 20 * Math.log10(Math.max(v, 1e-9));
function decode(file) {
  if (!existsSync(file)) throw new Error('there is no such file');
  const info = spawnSync('ffprobe', ['-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=channels', '-of', 'csv=p=0', file]);
  const C = Math.min(2, Number(String(info.stdout).trim().split(/\D/)[0]) || 2);
  const o = spawnSync('ffmpeg', ['-v', 'error', '-i', file, '-map', '0:a:0', '-ac', String(C), '-ar', String(R), '-f', 'f32le', '-'], {maxBuffer: 2 ** 31 - 1});
  if (o.error) throw new Error('ffmpeg did not start. Install it first');
  if (o.status) throw new Error(String(o.stderr).trim().split('\n').at(-1));
  const all = new Float32Array(o.stdout.buffer.slice(o.stdout.byteOffset, o.stdout.byteOffset + (o.stdout.length & ~7)));
  return {C, x: C === 2 ? all : Float32Array.from({length: all.length * 2}, (_, i) => all[i >> 1])};
}
/** Loudness after ITU-R BS.1770: weighted power in steps of 0.1 seconds. */
function loudness(x, C) {
  const n = x.length / 2, power = new Float64Array(Math.ceil(n / 4800));
  const stages = [[1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, .73248077421585], [1, -2, 1, -1.99004745483398, .99007225036621]];
  for (let side = 0; side < C; side++) {
    let y = Float64Array.from({length: n}, (_, i) => x[2 * i + side]);
    for (const [b0, b1, b2, a1, a2] of stages) { let x1 = 0, x2 = 0, y1 = 0, y2 = 0; y = y.map(v => { const o = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = v; y2 = y1; y1 = o; return o; }); }
    for (let i = 0; i < n; i++) power[Math.floor(i / 4800)] += y[i] ** 2 / 4800;
  }
  // A sound shorter than 0.4 seconds is measured as if silence followed it.
  const blocks = []; for (let i = -3; i < power.length; i++) { let s = 0; for (let k = 0; k < 4; k++) s += power[i + k] ?? 0; blocks.push(s / 4); }
  const lufs = p => -.691 + 10 * Math.log10(p + 1e-12), whole = power.length < 4 ? blocks : blocks.slice(3, -3);
  const mean = list => list.reduce((a, b) => a + b, 0) / Math.max(1, list.length), heard = whole.filter(p => lufs(p) > -70), gate = lufs(mean(heard)) - 10;
  return {loud: lufs(mean(heard.filter(p => lufs(p) > gate))), moment: lufs(Math.max(...blocks))};
}
const level = (x, from, to) => { let s = 0; from = Math.max(0, from | 0); to = Math.min(x.length / 2, to | 0); for (let i = from * 2; i < to * 2; i++) s += x[i] ** 2; return db(Math.sqrt(s / Math.max(1, (to - from) * 2))); };

const rows = []; let failed = false;
for (const file of files) {
  try {
    const {x, C} = decode(file), n = x.length / 2; if (!n) throw new Error('it holds no sound');
    let peak = 0, dc = 0; for (const v of x) { peak = Math.max(peak, Math.abs(v)); dc += v / x.length; }
    let onset = 0; while (onset < n && Math.max(Math.abs(x[2 * onset]), Math.abs(x[2 * onset + 1])) < peak / 20) onset++;
    const r = {file: basename(file), seconds: n / R, ...loudness(x, C), peak: db(peak), onset: onset / R, notes: []};
    if (r.peak > -.9) r.notes.push('The peak is close to clipping. Bring it to -1 dB or lower.');
    if (Math.abs(dc) > .01) r.notes.push('The wave is off centre and will click when it starts and stops. Use a high-pass filter.');
    if (looping) {
      const end = Math.min(n, Math.round((length || n / R) * R)), w = Math.round(.25 * R);
      r.seam = level(x, 0, w) - level(x, end - w, end);
      let step = 0; for (let i = 1; i < Math.min(n, 5 * R); i++) step = Math.max(step, Math.abs(x[2 * i] - x[2 * i - 2]));
      r.jump = Math.max(Math.abs(x[0] - x[2 * end - 2]), Math.abs(x[1] - x[2 * end - 1]));
      if (Math.abs(r.seam) > 3) r.notes.push(`The start is ${Math.abs(r.seam).toFixed(1)} dB ${r.seam > 0 ? 'louder' : 'quieter'} than the end. In a steady sound this is heard as a pulse.`);
      if (r.jump > step) r.notes.push('The wave jumps at the join and will click.');
    } else {
      if (r.onset > .005) r.notes.push(`The main sound begins after ${(r.onset * 1000).toFixed(0)} ms. Cut what comes before, or it is heard late.`);
      const tail = level(x, n - .05 * R, n); if (tail > r.peak - 35 && tail > -55) r.notes.push('It stops before it has faded. Fade the end.');
    }
    rows.push(r);
  } catch (e) { failed = true; rows.push({file: basename(file), notes: [e.message]}); }
}
let common; const good = rows.filter(r => r.seconds !== undefined);
if (args.includes('--variants') && good.length > 1) {
  const m = good.map(r => r.moment), spread = Math.max(...m) - Math.min(...m);
  if (spread > 1.5) good[m.indexOf(Math.min(...m))].notes.push(`These versions differ by ${spread.toFixed(1)} LU. Equal peaks are not equal loudness.`);
  common = Math.floor((Math.min(...good.map(r => r.moment - r.peak)) - 1.5) * 10) / 10;
}
if (args.includes('--json')) console.log(JSON.stringify(rows, null, 1));
else {
  console.log('file'.padEnd(30), 'seconds'.padStart(8), 'loud'.padStart(7), 'moment'.padStart(7), 'peak'.padStart(7), 'onset'.padStart(7), looping ? '   seam' : '');
  for (const r of rows) {
    if (r.seconds !== undefined) console.log(r.file.slice(0, 30).padEnd(30), r.seconds.toFixed(3).padStart(8), r.loud.toFixed(1).padStart(7), r.moment.toFixed(1).padStart(7), r.peak.toFixed(1).padStart(7), r.onset.toFixed(3).padStart(7), looping ? `${r.seam.toFixed(1).padStart(5)} dB` : '');
    else console.log(r.file);
    for (const note of r.notes) console.log('  → ' + note);
  }
  if (common !== undefined) console.log(`All of them can reach ${common.toFixed(1)} LUFS without clipping: cut each with --loud ${common.toFixed(1)}`);
}
process.exitCode = failed ? 1 : 0;
