#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Photograph a page at several sizes and list what is wrong with it. Node 22+ and Chrome, no packages.
import {mkdirSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {inflateSync} from 'node:zlib';
import {ACTIONS, address, openPage, options, perform, size, sleep} from './lib/browser.mjs';

const help = `Photograph a page and check it.

  node shot.mjs http://localhost:5173 out/ [--sizes 1280x720,390x844] [--do "actions"] [--name shot]
                [--scale 1] [--reduced-motion]

The first argument may also be a folder or an HTML file. Sizes narrower than 600 are opened as a
touch phone. It reports errors, missing files, an empty picture, content wider than the screen,
buttons without a name, targets that are too small to touch, and text that is too small to read.
Then look at the pictures yourself: these checks do not see beauty.

${ACTIONS}`;
const o = options(['reduced-motion']); if (o.help || o.plain.length !== 2) { console.log(help); process.exit(o.help ? 0 : 1); }

/** How much the picture varies. A canvas that never drew is one flat colour. */
function spread(png) {
  const w = png.readUInt32BE(16), h = png.readUInt32BE(20), n = {2: 3, 6: 4}[png[25]], parts = [];
  for (let i = 8; i < png.length;) { const length = png.readUInt32BE(i); if (png.toString('latin1', i + 4, i + 8) === 'IDAT') parts.push(png.subarray(i + 8, i + 8 + length)); i += length + 12; }
  const raw = inflateSync(Buffer.concat(parts)), line = w * n; let last = new Uint8Array(line), sum = 0, squares = 0, count = 0;
  for (let y = 0; y < h; y++) {
    const type = raw[y * (line + 1)], now = new Uint8Array(raw.subarray(y * (line + 1) + 1, (y + 1) * (line + 1)));
    for (let i = 0; i < line; i++) { const a = i >= n ? now[i - n] : 0, b = last[i], c = i >= n ? last[i - n] : 0; let p = 0; if (type === 1) p = a; else if (type === 2) p = b; else if (type === 3) p = (a + b) >> 1; else if (type === 4) { const q = a + b - c, da = Math.abs(q - a), db = Math.abs(q - b), dc = Math.abs(q - c); p = da <= db && da <= dc ? a : db <= dc ? b : c; } now[i] += p; }
    for (let x = y % 4; x < w; x += 4) { const v = now[x * n] * .3 + now[x * n + 1] * .59 + now[x * n + 2] * .11; sum += v; squares += v * v; count++; } last = now;
  }
  return Math.sqrt(Math.max(0, squares / count - (sum / count) ** 2));
}
// A phone zooms out when something is too wide, so compare with the real width and not with innerWidth.
const inspect = screen => {
  const seen = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.opacity !== '0' && r.bottom > 0 && r.top < innerHeight; };
  const say = e => `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${e.classList[0] ? '.' + e.classList[0] : ''}`, out = [], phone = navigator.maxTouchPoints > 0;
  const wide = document.documentElement.scrollWidth - screen; if (wide > 1) out.push(`The page is ${wide} px wider than the screen.`);
  const controls = [...document.querySelectorAll('button, a[href], input:not([type=hidden]), select, textarea, [role=button], [role=slider], [role=switch]')].filter(seen);
  for (const e of controls) {
    const name = (e.getAttribute('aria-label') || (e.getAttribute('aria-labelledby') ?? '').split(' ').map(i => document.getElementById(i)?.textContent).join('') || e.textContent || e.title || [...e.labels ?? []].map(l => l.textContent).join('') || e.querySelector('img[alt]')?.alt || '').trim();
    if (!name) out.push(`${say(e)} has no name for screen readers.`);
    const r = e.getBoundingClientRect(), text = e.tagName === 'A' && getComputedStyle(e).display === 'inline';
    if (phone && !text && Math.min(r.width, r.height) < 40) out.push(`${say(e)}${name ? ` “${name.slice(0, 24)}”` : ''} is ${Math.round(r.width)}×${Math.round(r.height)} px. For a finger give it 44.`);
    if (r.right > screen + 1 || r.left < -1) out.push(`${say(e)} “${name.slice(0, 24)}” is partly off the screen.`);
    if (phone && e.matches('input, textarea, select') && parseFloat(getComputedStyle(e).fontSize) < 16) out.push(`${say(e)} has text below 16 px, so iOS zooms in when it is touched.`);
  }
  const small = new Set(); const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); while (walk.nextNode()) { const e = walk.currentNode.parentElement; if (walk.currentNode.data.trim().length > 1 && e && !e.closest('script,style,svg') && seen(e) && parseFloat(getComputedStyle(e).fontSize) < 11) small.add(say(e)); }
  if (small.size) out.push(`Text below 11 px: ${[...small].slice(0, 5).join(', ')}.`);
  if (!document.title) out.push('The page has no title.'); if (!document.documentElement.lang) out.push('The page does not name its language (html lang).');
  const range = getSelection(); if (range && !range.isCollapsed) out.push('Something is selected.');
  return [...new Set(out)];
};
const [target, folder] = o.plain; mkdirSync(folder, {recursive: true}); let bad = false; const a = await address(target).catch(e => { console.error(e.message); process.exit(1); });
try {
  for (const text of (o.sizes ?? '1280x720,390x844').split(',')) {
    const s = size(text), page = await openPage(a.url, {...s, scale: Number(o.scale ?? 1), touch: s.width < 600, reducedMotion: !!o['reduced-motion'], limit: 110});
    await sleep(800); await perform(page, o.do); await sleep(200);
    const picture = await page.screenshot(), file = join(folder, `${o.name ?? 'shot'}-${text}.png`), found = [...page.problems, ...await page.evaluate(inspect, s.width)];
    if (spread(picture) < 1.5) found.unshift('The picture is one flat colour. The scene may not have drawn, or the page is still loading.');
    writeFileSync(file, picture); page.close(); bad ||= found.length > 0;
    console.log(`${file}${found.length ? '' : '  nothing found'}`); for (const f of found) console.log('  → ' + f);
  }
} catch (e) { console.error(e.message); bad = true; } finally { a.close(); }
process.exit(bad ? 1 : 0);
