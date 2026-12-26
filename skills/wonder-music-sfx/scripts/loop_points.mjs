#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Find where a piece of music can repeat without being noticed. Node 22+ and ffmpeg, no packages.
import {spawnSync} from 'node:child_process';
import {existsSync} from 'node:fs';

const help = `Find loop points in music, a whole number of bars apart.

  node loop_points.mjs music.mp3 --bpm 92 [--beats 4] [--min 20] [--max 0] [--from 0] [--to 0] [--top 5]
                       [--one 0.01] [--any-beat]

  --bpm    Tempo that was asked for. The script corrects it by up to 3 percent.
  --beats  Beats in a bar: 4, or 3 for a waltz.
  --min    Shortest loop in seconds. --max 0 means as long as possible.
  --from, --to  Look only at this part of the piece.
  --one         Time of any first beat, when the bar lines below are wrong.
  --any-beat    Loops may begin inside a bar. By default they begin on a bar line.

"match" says how alike the music is around both points (1 = the same). Above 0.9 the join is
usually not heard. Below 0.5 the piece has moved on, and the join sounds like the start of a new
section: that can work in action music, where a phrase ends anyway, but only listening decides.`;
const argv = process.argv.slice(2), num = (name, fallback) => { const i = argv.indexOf('--' + name); return i < 0 ? fallback : Number(argv[i + 1]); };
const file = argv.find((a, i) => !a.startsWith('--') && !argv[i - 1]?.startsWith('--')), bpm = num('bpm', 0), beats = num('beats', 4);
if (argv.includes('--help') || !file || !(bpm > 0)) { console.log(help); process.exit(argv.includes('--help') ? 0 : 1); }
if (!existsSync(file)) { console.error(`There is no file ${file}.`); process.exit(1); }
const R = 22050, run = spawnSync('ffmpeg', ['-v', 'error', '-i', file, '-map', '0:a:0', '-ac', '1', '-ar', String(R), '-f', 'f32le', '-'], {maxBuffer: 2 ** 31 - 1});
if (run.error || run.status) { console.error(run.error ? 'ffmpeg did not start. Install it first.' : String(run.stderr).trim()); process.exit(1); }
const x = new Float32Array(run.stdout.buffer.slice(run.stdout.byteOffset, run.stdout.byteOffset + (run.stdout.length & ~3))), total = x.length / R;

// Energy in 28 bands, 43 times a second.
const N = 2048, hop = 512, frames = Math.floor((x.length - N) / hop), B = 28, bands = new Float32Array(frames * B), flux = new Float32Array(frames), low = new Float32Array(frames), re = new Float64Array(N), im = new Float64Array(N);
const win = Float64Array.from({length: N}, (_, i) => .5 - .5 * Math.cos(2 * Math.PI * i / N)), cosine = Float64Array.from({length: N / 2}, (_, i) => Math.cos(2 * Math.PI * i / N)), sine = Float64Array.from({length: N / 2}, (_, i) => -Math.sin(2 * Math.PI * i / N));
const flip = new Uint16Array(N); for (let i = 0; i < N; i++) { let r = 0; for (let b = 0; b < 11; b++) r = r << 1 | (i >> b & 1); flip[i] = r; }
const edge = Int32Array.from({length: B + 1}, (_, b) => Math.round(3 * (N / 2 * .9 / 3) ** (b / B))); for (let b = 1; b <= B; b++) edge[b] = Math.max(edge[b], edge[b - 1] + 1);
for (let f = 0; f < frames; f++) {
  for (let i = 0; i < N; i++) { re[flip[i]] = x[f * hop + i] * win[i]; im[i] = 0; }
  for (let size = 2; size <= N; size *= 2) { const half = size / 2, step = N / size; for (let i = 0; i < N; i += size) for (let k = 0; k < half; k++) { const c = cosine[k * step], s = sine[k * step], p = i + k, q = p + half, a = re[q] * c - im[q] * s, d = re[q] * s + im[q] * c; re[q] = re[p] - a; im[q] = im[p] - d; re[p] += a; im[p] += d; } }
  for (let b = 0; b < B; b++) { let e = 0; for (let k = edge[b]; k < edge[b + 1]; k++) e += re[k] ** 2 + im[k] ** 2; const v = Math.log(1 + e / (edge[b + 1] - edge[b]) * 40); bands[f * B + b] = v; if (f) { const rise = Math.max(0, v - bands[(f - 1) * B + b]); flux[f] += rise; if (b < 5) low[f] += rise; } }
}
// Centre every band, so that a likeness means the same music and not only the same mix.
for (let b = 0; b < B; b++) { let m = 0; for (let f = 0; f < frames; f++) m += bands[f * B + b] / frames; for (let f = 0; f < frames; f++) bands[f * B + b] -= m; }
const fps = R / hop, mean = flux.reduce((a, v) => a + v, 0) / frames;
/** Likeness of the strokes `lag` frames apart; it peaks at a whole number of beats. */
const repeat = lag => { let s = 0; const k = Math.floor(lag), t = lag - k; for (let f = 0; f + k + 1 < frames; f++) s += (flux[f] - mean) * (flux[f + k] * (1 - t) + flux[f + k + 1] * t - mean); return s / (frames - k); };
/** Short lags find the tempo without mistaking one beat for the next, long ones then make it exact. */
function search(from, to, step, lags) { let best = -Infinity, at = from; for (let t = from; t <= to; t += step) { let s = 0; for (const n of lags) { const lag = n * 60 / t * fps; if (lag < frames * .7) s += repeat(lag); } if (s > best) { best = s; at = t; } } return at; }
let tempo = search(bpm * .97, bpm * 1.03, bpm * .001, [4, 8, 16]);
if (Math.abs(tempo - bpm) < bpm * .006) tempo = bpm;
tempo = search(tempo * .996, tempo * 1.004, bpm * .0001, [32, 48, 64]);
if (Math.abs(tempo - bpm) < bpm * .0012) tempo = bpm;
const bar = beats * 60 / tempo, first = Math.max(num('from', 0), .1), last = num('to', 0) || total, least = num('min', 20), most = num('max', 0) || last;
/** Most pieces begin on the first beat of a bar. Otherwise take the place where the bass comes in most often. */
let line = 0, top = 0, head = 0; for (const v of x) top = Math.max(top, Math.abs(v)); while (Math.abs(x[head]) < top / 20) head++;
if (num('one', -1) >= 0) line = num('one') * fps - N / 2 / hop;
else if (head / R < .5) line = head / hop - N / 2 / hop;
else { let most = -1; for (let p = 0; p < bar * fps; p++) { let s = 0; for (let f = p; f < frames; f += bar * fps) { const k = Math.round(f); s += (low[k] ?? 0) * 2 + (flux[k] ?? 0) * .5; } if (s > most) { most = s; line = p; } } }
const offBar = f => { const d = ((f - line) / fps) % bar; return Math.min(Math.abs(d), bar - Math.abs(d)); };
const w0 = Math.round(1 * fps), w1 = Math.round(Math.min(2 * bar, 4) * fps), found = [];
const like = (a, b) => { let s = 0, p = 0, q = 0; for (let k = -w0; k < w1; k++) { const i = (a + k) * B, j = (b + k) * B; if (i < 0 || j + B > bands.length) continue; for (let c = 0; c < B; c++) { const u = bands[i + c], v = bands[j + c]; s += u * v; p += u * u; q += v * v; } } return s / Math.sqrt(p * q + 1e-9); };
for (let bars = Math.ceil(least / bar); bars * bar <= Math.min(most, last - first); bars++) {
  const lag = bars * bar;
  for (let a = Math.ceil(first * fps); (a / fps + lag + 1) < last && a / fps + lag < total - .3; a++) {
    // Only strokes on a bar line: they hide the join, and the music goes on where a phrase begins.
    if (!argv.includes('--any-beat') && offBar(a) > .04) continue;
    if (flux[a] < mean * 1.3 || flux[a] < flux[a - 1] || flux[a] < flux[a + 1]) continue;
    found.push({a: a / fps, lag, bars, match: like(a, Math.round(a + lag * fps)), stroke: flux[a] / mean});
  }
}
found.sort((p, q) => (q.match + Math.min(q.stroke, 6) * .004 + q.lag * .0004) - (p.match + Math.min(p.stroke, 6) * .004 + p.lag * .0004));
/** Move the start to just before its stroke, then the end by a few samples until both waves agree. */
function refine(c) {
  let i = Math.round((c.a + N / 2 / R) * R), sharp = -1, at = i;
  for (let k = i - 1400; k < i + 1000; k += 32) { let before = 1e-6, after = 1e-6; for (let j = 0; j < 220; j++) { before += (x[k - j] ?? 0) ** 2; after += (x[k + j] ?? 0) ** 2; } if (after / before * Math.sqrt(after) > sharp) { sharp = after / before * Math.sqrt(after); at = k; } }
  const a = Math.max(Math.round(.05 * R), at - Math.round(.004 * R)); let top = -Infinity, b = Math.round(a + c.lag * R); const guess = b;
  for (let d = -260; d <= 260; d++) { let s = 0, p = 1e-9; for (let j = -1500; j < 3000; j += 2) { const v = x[guess + d + j] ?? 0; s += (x[a + j] ?? 0) * v; p += v * v; } if (s / Math.sqrt(p) > top) { top = s / Math.sqrt(p); b = guess + d; } }
  return {...c, start: a / R, end: b / R};
}
const chosen = []; for (const c of found) { if (chosen.length >= num('top', 5)) break; if (chosen.every(o => Math.abs(o.a - c.a) > bar / beats * .6 || Math.abs(o.lag - c.lag) > .1)) chosen.push(c); }
console.log(`${total.toFixed(1)} s, tempo ${tempo.toFixed(2)} BPM, one bar ${bar.toFixed(4)} s, bar lines near ${(line / fps + N / 2 / R).toFixed(3)} s + n bars`);
if (!chosen.length) console.log('No loop found. Try a smaller --min, --any-beat, or check --bpm and --beats.');
for (const c of chosen.map(refine)) console.log(`--start ${c.start.toFixed(4)} --end ${c.end.toFixed(4)}   ${c.bars} bars, ${(c.end - c.start).toFixed(2)} s, match ${c.match.toFixed(3)}`);
if (chosen.length) console.log('Cut with: node cut_audio.mjs music in.mp3 out.m4a --start … --end …   Then listen across the join.');
