#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Cut a character sheet into single views of one scale. Node 22+ and ffmpeg, no packages.
import {spawnSync} from 'node:child_process';
import {existsSync, mkdirSync} from 'node:fs';
import {join, resolve} from 'node:path';

const help = `Cut a sheet with several views side by side into square pictures of one scale.

  node split_views.mjs sheet.png out/ [--views front,left,back,right] [--mirror-right] [--pad 0.06] [--size 2048] [--step 6]

  --views         Names from left to right as they stand in the sheet. Default: front,left,back,right.
                  Leave a view out with "-", for example front,left,back,-
  --mirror-right  Make "right" from the mirrored left view. Both sides then agree.
  --pad           Free border around the tallest figure, as a share of its height.
  --size          Side of the pictures in pixels. Smaller figures are enlarged, which adds no detail.
  --step          Largest change from one pixel to the next (0-255) that still counts as background.
                  Lower it when a pale figure is swallowed, raise it when a shadow counts as figure.

The background must be plain; a soft floor shadow is fine. The script prints the size of every figure and warns when the views
do not share one height or one ground line, or when a figure touches the edge.`;

const argv = process.argv.slice(2), option = (name, fallback) => { const i = argv.indexOf('--' + name); return i < 0 ? fallback : argv[i + 1]; };
const plain = argv.filter((a, i) => !a.startsWith('--') && !['--views', '--pad', '--size', '--step'].includes(argv[i - 1]));
const stop = text => { console.error(text); process.exit(1); };
if (plain.length !== 2 || argv.includes('--help')) { console.log(help); process.exit(argv.includes('--help') ? 0 : 1); }
const [sheet, out] = plain, names = option('views', 'front,left,back,right').split(','), pad = Number(option('pad', .06)), size = Number(option('size', 2048)), step = Number(option('step', 6));
if (!existsSync(sheet)) stop(`There is no file ${sheet}.`);
if (![pad, size, step].every(Number.isFinite)) stop('--pad, --size and --step need numbers.');
const run = (tool, args, options = {}) => { const r = spawnSync(tool, args, {maxBuffer: 2 ** 31 - 1, ...options}); if (r.error) stop(`${tool} did not start. Install ffmpeg first.`); if (r.status) stop(String(r.stderr).trim() || `${tool} failed.`); return r.stdout; };

const [W, H] = String(run('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', sheet])).trim().split(',').map(Number);
// Measure on a small copy. Soft shadows and a floor that turns lighter are background too, so the
// background grows in from the border as long as the colour changes only a little from pixel to pixel.
const w = Math.min(1200, W), h = Math.round(H * w / W), k = W / w;
const px = run('ffmpeg', ['-v', 'error', '-i', sheet, '-frames:v', '1', '-vf', `scale=${w}:${h}:flags=area`, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']);
const empty = new Uint8Array(w * h), queue = new Int32Array(w * h); let head = 0, tail = 0;
const far = (i, j) => Math.max(Math.abs(px[i * 3] - px[j * 3]), Math.abs(px[i * 3 + 1] - px[j * 3 + 1]), Math.abs(px[i * 3 + 2] - px[j * 3 + 2]));
const add = i => { if (!empty[i]) { empty[i] = 1; queue[tail++] = i; } };
const median = list => list.sort((a, b) => a - b)[list.length >> 1];
const border = []; for (let x = 0; x < w; x++) border.push(x, (h - 1) * w + x); for (let y = 0; y < h; y++) border.push(y * w, y * w + w - 1);
const tone = [0, 1, 2].map(c => median(border.map(i => px[i * 3 + c]))), offTone = i => Math.max(...tone.map((v, c) => Math.abs(px[i * 3 + c] - v)));
for (const i of border) if (offTone(i) < 90) add(i);
while (head < tail) {
  const i = queue[head++], x = i % w, y = (i - x) / w;
  for (const j of [x > 0 ? i - 1 : -1, x < w - 1 ? i + 1 : -1, y > 0 ? i - w : -1, y < h - 1 ? i + w : -1]) if (j >= 0 && !empty[j] && far(i, j) <= step && offTone(j) < 90) add(j);
}
const columns = new Uint32Array(w);
for (let i = 0; i < w * h; i++) if (!empty[i]) columns[i % w]++;
let runs = []; const least = Math.max(2, h * .006), gap = Math.max(1, w * .003);
for (let x = 0, from = -1; x <= w; x++) {
  const on = x < w && columns[x] >= least;
  if (on && from < 0) from = x;
  if (!on && from >= 0) { const last = runs.at(-1); if (last && from - last[1] < gap) last[1] = x; else runs.push([from, x]); from = -1; }
}
runs = runs.filter(([a, b]) => b - a > w * .02);
if (runs.length !== names.length) stop(`Found ${runs.length} separate figure(s) but ${names.length} view name(s). Figures may touch, or the background may not be plain. Found at x = ${runs.map(r => r.map(v => Math.round(v * k)).join('–')).join(', ') || 'nowhere'}. Change --views or --step, or repair the sheet.`);

const boxes = runs.map(([a, b], n) => {
  let top = h, bottom = 0;
  for (let y = 0; y < h; y++) { let c = 0; for (let x = a; x < b; x++) c += empty[y * w + x] ? 0 : 1; if (c >= Math.max(2, (b - a) * .02)) { top = Math.min(top, y); bottom = Math.max(bottom, y + 1); } }
  const [A, B, C, D] = [a, b, top, bottom].map(v => Math.round(v * k));
  return {name: names[n].trim(), a: A, b: B, top: C, bottom: D, w: B - A, h: D - C};
});
const tall = Math.max(...boxes.map(b => b.h)), wide = Math.max(...boxes.map(b => b.w)), side = Math.ceil(Math.max(tall, wide) * (1 + 2 * pad)), ground = Math.max(...boxes.map(b => b.bottom)), warnings = [];
const spread = (tall - Math.min(...boxes.map(b => b.h))) / tall, floor = (ground - Math.min(...boxes.map(b => b.bottom))) / tall;
if (spread > .02) warnings.push(`Heights differ by ${(spread * 100).toFixed(1)}%. The views do not have one scale, or hair or a foot is cut. Repair the sheet, or the mesh gets two sizes at once.`);
if (floor > .02) warnings.push(`The feet stand ${(floor * 100).toFixed(1)}% apart in height. Ask for one ground line.`);
for (const b of boxes) if (b.top <= k || b.bottom >= H - k || b.a <= k || b.b >= W - k) warnings.push(`“${b.name}” touches the edge of the sheet and may be cut.`);

mkdirSync(out, {recursive: true});
function save(box, name, mirror) {
  const x0 = Math.round((box.a + box.b) / 2 - side / 2), y0 = Math.round(ground + side * pad / (1 + 2 * pad) - side);
  // Keep only this figure's share of the sheet, so that a neighbour never enters the picture.
  const n = boxes.indexOf(box), left = n ? Math.ceil((boxes[n - 1].b + box.a) / 2) : 0, right = n < boxes.length - 1 ? Math.floor((box.b + boxes[n + 1].a) / 2) : W;
  const l = Math.max(left, x0), r = Math.min(right, x0 + side), t = Math.max(0, y0), u = Math.min(H, y0 + side), file = join(out, name + '.png');
  if (resolve(file) === resolve(sheet)) stop('The output would replace the sheet. Choose another folder.');
  run('ffmpeg', ['-v', 'error', '-y', '-i', sheet, '-frames:v', '1', '-vf', `crop=${r - l}:${u - t}:${l}:${t},pad=${side}:${side}:${l - x0}:${t - y0},fillborders=left=${l - x0}:right=${x0 + side - r}:top=${t - y0}:bottom=${y0 + side - u}:mode=smear${mirror ? ',hflip' : ''},scale=${size}:${size}:flags=lanczos`, file]);
  console.log(`${file}  figure ${box.w}×${box.h} px in the sheet${mirror ? ', mirrored' : ''}`);
}
for (const b of boxes) if (b.name && b.name !== '-' && !(b.name === 'right' && argv.includes('--mirror-right'))) save(b, b.name, false);
if (argv.includes('--mirror-right')) { const l = boxes.find(b => b.name === 'left'); if (!l) stop('--mirror-right needs a view named "left".'); save(l, 'right', true); }
if (size / side > 1.5) warnings.push(`The figures are only ${tall} px tall. A sheet at 2K or 4K gives the generator more to work with.`);
for (const w of warnings) console.log('→ ' + w);
