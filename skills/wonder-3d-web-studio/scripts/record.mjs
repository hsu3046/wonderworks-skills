#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Record a page as a video for a preview card or a review. Node 22+, Chrome and ffmpeg, no packages.
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {ACTIONS, address, openPage, options, perform, size, sleep} from './lib/browser.mjs';

const help = `Record a page as an MP4.

  node record.mjs http://localhost:5173 preview.mp4 [--size 1280x800] [--seconds 6] [--fps 30]
                  [--before "actions"] [--do "actions"] [--script file.mjs] [--warm 1] [--crf 20]
      Films the page as it runs. --before happens unseen, for example to press START; --do and
      --script are filmed. A script exports: default async (page, {sleep}) => { ... }

  node record.mjs page.html film.mp4 --draw renderAt --seconds 12 --fps 60
      Draws every frame alone, however slow the scene is. The page offers renderAt(seconds),
      which draws that moment and may return a promise. Use this for finished films.

The video has no sound. Look at the start, the middle and the end before you use it.

${ACTIONS}`;
const o = options(); if (o.help || o.plain.length !== 2) { console.log(help); process.exit(o.help ? 0 : 1); }
const [target, out] = o.plain, s = size(o.size ?? '1280x800'), seconds = Number(o.seconds ?? 6), fps = Number(o.fps ?? 30), warm = Number(o.warm ?? 1), total = Math.round(seconds * fps);
if (s.width % 2 || s.height % 2) { console.error('Width and height must be even numbers.'); process.exit(1); }
const a = await address(target).catch(e => { console.error(e.message); process.exit(1); });
let encoder, page, failed = false;
function encode() {
  encoder = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', o.draw ? 'png' : 'mjpeg', '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'slow', '-crf', String(o.crf ?? 20), '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', out], {stdio: ['pipe', 'inherit', 'inherit']});
  encoder.on('error', () => { console.error('ffmpeg did not start. Install it first.'); process.exit(1); });
}
const write = async frame => { if (!encoder.stdin.write(frame)) await once(encoder.stdin, 'drain'); };
const finish = async () => { encoder.stdin.end(); const [code] = await once(encoder, 'close'); if (code) throw new Error('ffmpeg failed.'); };
/** Width and height in a JPEG. */
const measure = b => { for (let i = 2; i < b.length;) { const m = b[i + 1]; if (m >= 0xc0 && m <= 0xc3) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)].join('x'); i += 2 + b.readUInt16BE(i + 2); } return ''; };
try {
  page = await openPage(a.url, {...s, limit: Number(o.limit ?? Math.max(120, seconds * 4 + warm + 60))});
  await sleep(500); await perform(page, o.before);
  if (o.draw) {
    if (!/^[\w.$]+$/.test(o.draw)) throw new Error('--draw takes the name of a function.');
    await page.waitFor(`typeof ${o.draw} === 'function'`, 20); encode(); const began = Date.now();
    for (let i = 0; i < total; i++) { await page.evaluate(`Promise.resolve(${o.draw}(${i / fps})).then(() => new Promise(requestAnimationFrame))`); await write(await page.screenshot()); if (i === 9) console.log(`about ${Math.round((Date.now() - began) / 10 * total / 1000)} s for ${total} frames`); }
    await finish(); console.log(`${out}  ${total} frames, ${seconds} s at ${fps} fps, every frame drawn`);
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
