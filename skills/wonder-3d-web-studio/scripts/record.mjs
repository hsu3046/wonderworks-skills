#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Record a page as a video for a preview card or a review. Node 22+, Chrome and ffmpeg, no packages.
import {spawn, spawnSync} from 'node:child_process';
import {once} from 'node:events';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {ACTIONS, address, openPage, options, perform, size, sleep} from './lib/browser.mjs';

const help = `Record a page as an MP4.

  node record.mjs http://localhost:5173 preview.mp4 [--size 1280x800] [--seconds 6] [--fps 30]
                  [--before "actions"] [--do "actions"] [--script file.mjs] [--warm 1] [--crf 20]
      Films the page as it runs. --before happens unseen, for example to press START; --do and
      --script are filmed. A script exports: default async (page, {sleep}) => { ... }

  node record.mjs page.html film.mp4 --draw renderAt --seconds 12 --fps 60 [--blur 8] [--check 2]
      Draws every frame alone, however slow the scene is. The page offers renderAt(seconds),
      which draws that moment and may return a promise. Use this for finished films.
      --blur   Motion blur: draws each frame that many times while the shutter is open, and mixes
               them in linear light. --shutter 0.5 is the share of a frame that it stays open.
      --check  Then opens the page anew and draws that many moments alone. They have to look as
               they do in the film. If not, something is carried from frame to frame. 0: no check.

  node record.mjs page.html look.png --draw renderAt --still 2.5 [--blur 8]
      Saves one moment as a picture.

The video has no sound. Look at the start, the middle and the end before you use it.

${ACTIONS}`;
const o = options(); if (o.help || o.plain.length !== 2) { console.log(help); process.exit(o.help ? 0 : 1); }
const [target, out] = o.plain, s = size(o.size ?? '1280x800'), seconds = Number(o.seconds ?? 6), fps = Number(o.fps ?? 30), warm = Number(o.warm ?? 1), still = o.still === undefined ? undefined : Number(o.still), total = still === undefined ? Math.round(seconds * fps) : 1;
const blur = Number(o.blur ?? 1), shutter = Number(o.shutter ?? .5), check = still === undefined ? Number(o.check ?? 2) : 0;
if (!o.draw && ['blur', 'shutter', 'check', 'still'].some(k => o[k] !== undefined)) { console.error('--blur, --shutter, --check and --still need --draw.'); process.exit(1); }
if (![seconds, fps, shutter, still ?? 0].every(Number.isFinite) || !Number.isInteger(blur) || blur < 1 || blur > 128 || shutter <= 0 || shutter > 1 || !Number.isInteger(check) || check < 0) { console.error('--blur takes 1 to 128, --shutter more than 0 and up to 1, --check a whole number.'); process.exit(1); }
if (still !== undefined && !/\.png$/i.test(out)) { console.error('--still saves a .png file.'); process.exit(1); }
if (s.width % 2 || s.height % 2) { console.error('Width and height must be even numbers.'); process.exit(1); }
const a = await address(target).catch(e => { console.error(e.message); process.exit(1); });
let encoder, page, failed = false;
// Light adds up, display values do not: mixed as they are, a bright thing on a dark ground would leave too weak a trail.
const v = 'val/maxval', light = `if(lte(${v},.04045),${v}/12.92,pow((${v}+.055)/1.055,2.4))*maxval`, display = `if(lte(${v},.0031308),${v}*12.92,1.055*pow(${v},1/2.4)-.055)*maxval`, table = f => `lutrgb=r='${f}':g='${f}':b='${f}'`;
const mix = blur > 1 ? [`format=gbrp16le,${table(light)},tmix=frames=${blur},select='eq(mod(n,${blur}),${blur - 1})',${table(display)},setpts=N/(${fps}*TB),fps=${fps}`] : [];
function encode() {
  const file = still === undefined ? ['-an', '-c:v', 'libx264', '-preset', 'slow', '-crf', String(o.crf ?? 20), '-vf', [...mix, 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p'].join(), '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart'] : ['-vf', [...mix, 'format=rgb24'].join(), '-frames:v', '1', '-update', '1'];
  encoder = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps * blur), '-c:v', o.draw ? 'png' : 'mjpeg', '-i', '-', ...file, out], {stdio: ['pipe', 'inherit', 'inherit']});
  encoder.on('error', () => { console.error('ffmpeg did not start. Install it first.'); process.exit(1); });
}
const write = async frame => { if (!encoder.stdin.write(frame)) await once(encoder.stdin, 'drain'); };
const finish = async () => { encoder.stdin.end(); const [code] = await once(encoder, 'close'); if (code) throw new Error('ffmpeg failed.'); };
/** Width and height in a JPEG. */
const measure = b => { for (let i = 2; i < b.length;) { const m = b[i + 1]; if (m >= 0xc0 && m <= 0xc3) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)].join('x'); i += 2 + b.readUInt16BE(i + 2); } return ''; };
const open = async () => { const p = await openPage(a.url, {...s, limit: Number(o.limit ?? Math.max(120, seconds * 4 + warm + 60, o.draw ? total * blur + 60 : 0))}); try { await sleep(500); await perform(p, o.before); if (o.draw) await p.waitFor(`typeof ${o.draw} === 'function'`, 20); } catch (e) { p.close(); throw e; } return p; };
const draw = async (p, t) => { await p.evaluate(`Promise.resolve(${o.draw}(${t})).then(() => new Promise(requestAnimationFrame))`); return p.screenshot(); };
const pixels = png => spawnSync('ffmpeg', ['-v', 'error', '-f', 'image2pipe', '-c:v', 'png', '-i', '-', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], {input: png, maxBuffer: 2 ** 31 - 1}).stdout;
/** The share of pixels that differ by more than the rounding of a graphics card. */
function differ(one, other) { if (one.equals(other)) return 0; const x = pixels(one), y = pixels(other); let n = 0; for (let i = 0; i < x.length; i += 3) if (Math.abs(x[i] - y[i]) > 8 || Math.abs(x[i + 1] - y[i + 1]) > 8 || Math.abs(x[i + 2] - y[i + 2]) > 8) n++; return n * 3 / x.length; }
try {
  if (o.draw && !/^[\w.$]+$/.test(o.draw)) throw new Error('--draw takes the name of a function.');
  page = await open();
  if (o.draw) {
    encode(); const began = Date.now(), kept = new Map(Array.from({length: Math.min(check, total)}, (_, k) => [Math.ceil(total * (k + 1) / Math.min(check, total)) - 1, null]));
    // The shutter opens on the frame and closes after it, so a hard cut on a frame stays clean.
    for (let i = 0; i < total; i++) {
      for (let j = 0; j < blur; j++) { const png = await draw(page, (still ?? i / fps) + shutter * j / blur / fps); if (!j && kept.has(i)) kept.set(i, png); await write(png); }
      if (i === 9) console.log(`about ${Math.round((Date.now() - began) / 10 * total / 1000)} s for ${total} frames`);
    }
    await finish(); console.log(still === undefined ? `${out}  ${total} frames, ${seconds} s at ${fps} fps, every frame drawn` + (blur > 1 ? ` ${blur} times` : '') : `${out}  the moment ${still} s`);
    const wrong = [];
    for (const [i, png] of kept) { const p = await open(); try { const share = differ(png, await draw(p, i / fps)); if (share > 1e-4) wrong.push(`${(i / fps).toFixed(3)} s (${(share * 100).toFixed(share < .01 ? 2 : 0)}% of the picture)`); } finally { p.close(); } }
    if (wrong.length) console.log(`→ Drawn alone, these moments look different than in the film: ${wrong.join(', ')}. Something is carried from frame to frame: a canvas setting, a random number, a clock, a file still loading. Compare with --still.`);
    else if (kept.size) console.log(`Drawn alone, ${[...kept.keys()].map(i => (i / fps).toFixed(3) + ' s').join(' and ')} looks the same as in the film.`);
  } else {
    await sleep(warm * 1000); const frames = []; let shape, wrong = false;
    page.on('Page.screencastFrame', p => { page.send('Page.screencastFrameAck', {sessionId: p.sessionId}).catch(() => {}); const data = Buffer.from(p.data, 'base64'), now = measure(data); shape ??= now; wrong ||= now !== shape; frames.push({at: p.metadata.timestamp, data}); });
    await page.send('Page.startScreencast', {format: 'jpeg', quality: 95, maxWidth: s.width, maxHeight: s.height, everyNthFrame: 1});
    const began = Date.now(), acting = (async () => { await perform(page, o.do); if (o.script) await (await import(pathToFileURL(resolve(o.script)))).default(page, {sleep}); })(); let trouble; acting.catch(e => { trouble = e; });
    while (Date.now() - began < seconds * 1000 + 150 && !trouble) await sleep(50); if (trouble) throw trouble;
    await page.send('Page.stopScreencast'); if (!frames.length) throw new Error('The page drew nothing while it was filmed.');
    // Chrome may change its inner size some 20 seconds after it starts. Such a film would be stretched.
    if (wrong || shape !== `${s.width}x${s.height}`) throw new Error(`The picture changed its size (${shape}). Try again with --warm 22.`);
    encode(); let k = 0; for (let i = 0; i < total; i++) { const t = frames[0].at + i / fps; while (k + 1 < frames.length && frames[k + 1].at <= t + .004) k++; await write(frames[k].data); }
    await finish(); const gaps = frames.slice(1).map((f, i) => f.at - frames[i].at), long = Math.max(0, ...gaps);
    console.log(`${out}  ${seconds} s at ${fps} fps, ${frames.length} pictures from the page (${(frames.length / seconds).toFixed(0)} a second), longest pause ${(long * 1000).toFixed(0)} ms`);
    if (frames.length < total * .6) console.log('→ The page drew fewer pictures than the film needs. If it should move, film a smaller size, or use --draw.');
  }
  for (const p of page.problems) console.log('→ ' + p);
} catch (e) { console.error(e.message); failed = true; encoder?.kill('SIGKILL'); } finally { page?.close(); a.close(); }
process.exit(failed ? 1 : 0);
