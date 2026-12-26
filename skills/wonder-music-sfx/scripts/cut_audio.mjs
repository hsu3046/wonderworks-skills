#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Cut recordings into hits, endless beds and looping music. Node 22+ and ffmpeg, no packages.
import {spawnSync} from 'node:child_process';
import {existsSync, mkdirSync, statSync} from 'node:fs';
import {dirname, extname, resolve} from 'node:path';

const help = `Cut a recording for a scene. The ending of the output file chooses its format (.wav .m4a .mp3 .ogg .webm).

  node cut_audio.mjs once    in out [--from 0] [--length 1] [--fade 0.08] [--no-snap]
      One event. It starts 1 ms before the first loud moment after --from, and fades at the end.

  node cut_audio.mjs bed     in out --from 1 --length 10 [--overlap 2]
      A steady sound that repeats. The first --overlap seconds are laid under the end,
      so the result is shorter by that much.

  node cut_audio.mjs texture in out --from 0.6 --length 0.9 --seconds 4
      A steady sound of several seconds made from less than one: a scrape, a hum, a roll.

  node cut_audio.mjs music   in out --start 2.62 --end 65.23 [--tail 1] [--gain 0] [--loop-only]
      Music with an introduction and a loop. The last 40 ms before --end run into the sound
      before --start. Find both times with loop_points.mjs. --loop-only leaves out the
      introduction and the tail, for players that repeat a whole file.

Common: --stereo keeps two channels (music always does). Levels, in dB:
  --peak -1.5   highest sample, the limit for all of them
  --rms -20     average of a bed or texture
  --loud -23    loudest 0.4 seconds (LUFS). Give all versions of one event the same value;
                "measure_audio.mjs --variants" says which value all of them can reach.
The last line gives the values to hand to the player.`;
const argv = process.argv.slice(2), flags = ['--stereo', '--no-snap', '--loop-only', '--help'];
const plain = argv.filter((a, i) => !a.startsWith('--') && (!argv[i - 1]?.startsWith('--') || flags.includes(argv[i - 1])));
const stop = text => { console.error(text); process.exit(1); };
const num = (name, fallback) => { const i = argv.indexOf('--' + name); if (i < 0) { if (fallback === undefined) stop(`--${name} is needed. See --help.`); return fallback; } const v = Number(argv[i + 1]); if (!Number.isFinite(v)) stop(`--${name} needs a number.`); return v; };
const [mode, input, output] = plain;
if (argv.includes('--help') || !output || !['once', 'bed', 'texture', 'music'].includes(mode)) { console.log(help); process.exit(argv.includes('--help') ? 0 : 1); }
if (!existsSync(input)) stop(`There is no file ${input}.`);
if (resolve(input) === resolve(output)) stop('The output would replace the recording. Choose another name.');

const C = mode === 'music' || argv.includes('--stereo') ? 2 : 1, R = 48000;
function ffmpeg(args, options) {
  const o = spawnSync('ffmpeg', ['-v', 'error', ...args], {maxBuffer: 2 ** 31 - 1, ...options});
  if (o.error) stop('ffmpeg did not start. Install it first.');
  if (o.status) stop(String(o.stderr).trim());
  return o.stdout;
}
/** Every channel as its own list of samples. */
function read(from, length) {
  const o = ffmpeg([...(from ? ['-ss', String(from)] : []), ...(length ? ['-t', String(length)] : []), '-i', input, '-map', '0:a:0', '-ac', String(C), '-ar', String(R), '-f', 'f32le', '-']);
  const all = new Float32Array(o.buffer.slice(o.byteOffset, o.byteOffset + (o.length & ~(4 * C - 1)))), n = all.length / C;
  if (!n) stop('There is no sound in that part of the recording.');
  if (length && n < length * R * .98) console.warn(`→ The recording ends early: ${(n / R).toFixed(2)} s instead of ${length} s.`);
  return Array.from({length: C}, (_, c) => Float32Array.from({length: n}, (_, i) => all[i * C + c]));
}
const linear = v => 10 ** (v / 20), db = v => 20 * Math.log10(Math.max(v, 1e-9));
const peak = x => x.reduce((m, side) => side.reduce((a, v) => Math.max(a, Math.abs(v)), m), 0);
const rms = x => Math.sqrt(x.reduce((s, side) => s + side.reduce((a, v) => a + v * v, 0), 0) / (x.length * x[0].length));
/** Loudness of the loudest 0.4 seconds, after ITU-R BS.1770. */
function moment(x) {
  const n = x[0].length, e = new Float64Array(n), w = .4 * R;
  for (const side of x) {
    let y = Float64Array.from(side);
    for (const [b0, b1, b2, a1, a2] of [[1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, .73248077421585], [1, -2, 1, -1.99004745483398, .99007225036621]]) { let x1 = 0, x2 = 0, y1 = 0, y2 = 0; y = y.map(v => { const o = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = v; y2 = y1; y1 = o; return o; }); }
    for (let i = 0; i < n; i++) e[i] += y[i] ** 2;
  }
  let s = 0, most = 0; for (let i = 0; i < n + w; i++) { s += (e[i] ?? 0) - (e[i - w] ?? 0); most = Math.max(most, s); }
  return -.691 + 10 * Math.log10(most / w + 1e-12);
}
const scale = (x, g) => x.map(side => side.map(v => v * g)), top = linear(num('peak', -1.5));

function once(x) {
  let begin = 0; const limit = peak(x) / 20, n = x[0].length;
  if (!argv.includes('--no-snap')) { while (begin < n && x.every(side => Math.abs(side[begin]) < limit)) begin++; begin = Math.max(0, begin - Math.round(.001 * R)); }
  const f = Math.min(n - begin, Math.round(num('fade', .08) * R));
  return x.map(side => { const o = side.slice(begin); for (let i = 0; i < Math.min(48, o.length); i++) o[i] *= i / 48; for (let i = 0; i < f; i++) o[o.length - 1 - i] *= Math.sin(i / f * Math.PI / 2); return o; });
}
function bed(x) {
  const m = Math.round(num('overlap', 2) * R), n = x[0].length - m;
  if (n < m) stop('--length must be at least twice --overlap.');
  // Equal power, because the two passages of a noisy sound have nothing in common.
  return x.map(side => { const o = side.slice(m); for (let i = 0; i < m; i++) { const t = i / m * Math.PI / 2; o[n - m + i] = side[n + i] * Math.cos(t) + side[i] * Math.sin(t); } return o; });
}
function texture(x) {
  const w = Math.round(.06 * R), target = rms(x), n = Math.round(num('seconds') * R), hop = Math.round(.12 * R), len = hop * 2, size = x[0].length;
  if (size < len * 1.4) stop('The passage must be at least 0.35 seconds long.');
  // First one loudness from start to end, then grains from different places laid end over end in a ring.
  const gain = new Float32Array(size); let e = 0; const p = i => x.reduce((s, side) => s + side[i] ** 2, 0) / C;
  for (let i = 0; i < w; i++) e += p(i);
  for (let i = 0; i < size; i++) { const a = i - (w >> 1), b = i + (w >> 1); if (a >= 0 && b < size) e += p(b) - p(a); gain[i] = Math.min(5, target / Math.sqrt(Math.max(e, 1e-9) / w)); }
  let seed = 11, last = 0; const dice = () => (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296, o = x.map(() => new Float32Array(n)), count = Math.max(2, Math.round(n / hop));
  for (let g = 0; g < count; g++) {
    const at = Math.round(g * n / count), speed = .97 + dice() * .06, room = size - len * 1.05; let from; do from = dice() * room; while (Math.abs(from - last) < room * .18); last = from;
    for (let i = 0; i < len; i++) { const q = from + i * speed, k = Math.floor(q), f = q - k, v = Math.sin(Math.PI * (i + .5) / len); x.forEach((side, c) => { o[c][(at + i) % n] += (side[k] * gain[k] * (1 - f) + side[k + 1] * gain[k + 1] * f) * v; }); }
  }
  return o;
}
function music(x) {
  const a = Math.round(num('start') * R), b = Math.round(num('end') * R), t = Math.round(num('tail', 1) * R), s = Math.round(.04 * R), g = linear(num('gain', 0)), n = x[0].length;
  if (a < s || b <= a + s || b > n) stop(`--start must be at least 0.04 and --end at most ${(n / R).toFixed(2)}.`);
  return x.map(side => {
    const o = new Float32Array(b + t);
    for (let i = 0; i < b; i++) o[i] = side[i];
    // At the end of the loop, run into what comes before its start.
    for (let i = 0; i < s; i++) { const k = i / s; o[b - s + i] = side[b - s + i] * (1 - k) + side[a - s + i] * k; }
    // A little of the loop follows the end, for browsers that read past it.
    for (let i = 0; i < t; i++) o[b + i] = (side[a + i] ?? 0) * Math.min(1, (t - i) / (.3 * R));
    return (argv.includes('--loop-only') ? o.slice(a, b) : o).map(v => v * g);
  });
}

let out;
if (mode === 'music') { out = music(read(0, 0)); if (peak(out) > .99) { console.warn(`→ The peak is ${db(peak(out)).toFixed(1)} dB. Lower --gain.`); } }
else {
  const x = read(num('from', 0), num('length', mode === 'once' ? 1 : undefined));
  out = mode === 'once' ? once(x) : mode === 'bed' ? bed(x) : texture(x);
  out = scale(out, mode === 'once' ? top / peak(out) : Math.min(linear(num('rms', -20)) / rms(out), top / peak(out)));
}
if (argv.includes('--loud')) {
  const want = num('loud'), g = linear(want - moment(out)), most = top / peak(out);
  if (g > most) console.warn(`→ ${want} LUFS would clip. It reaches ${(moment(out) + 20 * Math.log10(most)).toFixed(1)}. Lower --loud for all versions.`);
  out = scale(out, Math.min(g, most));
}
const n = out[0].length, flat = new Float32Array(n * C); for (let c = 0; c < C; c++) for (let i = 0; i < n; i++) flat[i * C + c] = out[c][i];
const kind = extname(output).toLowerCase(), codec = {'.wav': ['-c:a', 'pcm_s16le'], '.m4a': ['-c:a', 'aac', '-b:a', C === 2 ? '160k' : '96k', '-movflags', '+faststart'], '.mp3': ['-c:a', 'libmp3lame', '-b:a', '160k'], '.ogg': ['-c:a', 'libopus', '-b:a', '96k'], '.webm': ['-c:a', 'libopus', '-b:a', '96k']}[kind];
if (!codec) stop(`${kind || 'No ending'} is not a format this script writes.`);
if (kind === '.mp3' && (mode === 'bed' || mode === 'texture')) console.warn('→ An MP3 gets about 40 ms of silence in some browsers, so its loop has a gap. Use .m4a.');
mkdirSync(dirname(resolve(output)), {recursive: true});
ffmpeg(['-y', '-f', 'f32le', '-ar', String(R), '-ac', String(C), '-i', '-', '-map_metadata', '-1', ...codec, output], {input: Buffer.from(flat.buffer)});
console.log(`${output}  ${(n / R).toFixed(3)} s, loudest 0.4 s ${moment(out).toFixed(1)} LUFS, average ${db(rms(out)).toFixed(1)} dB, peak ${db(peak(out)).toFixed(1)} dB, ${(statSync(output).size / 1024).toFixed(0)} KB`);
if (argv.includes('--loop-only')) console.log(`The whole file repeats: ${(n / R).toFixed(4)} seconds. Use .wav, or give this length to the player.`);
else if (mode === 'music') console.log(`Play from 0, then repeat ${num('start')} to ${num('end')} seconds: {from: 0, loop: [${num('start')}, ${num('end')}]}`);
else if (mode !== 'once') console.log(`Repeat length: ${(n / R).toFixed(3)} seconds. ${kind === '.wav' ? 'The whole file repeats.' : 'Give it to the player, because AAC adds a little silence at the end.'}`);
