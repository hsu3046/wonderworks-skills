#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Measure how much work a 3D page does, and compare two versions fairly. Node 22+ and Chrome, no packages.
import {ACTIONS, address, openPage, options, perform, size, sleep} from './lib/browser.mjs';

const help = `Measure a 3D page.

  node measure.mjs http://localhost:5173 [--size 1280x720] [--do "actions"] [--seconds 5]
                   [--pause "actions"] [--against http://localhost:5174] [--json]

  --pause    Actions that pause the scene. Afterwards it should draw nothing.
  --against  A second version, for example the page before a change. Both stay open and take
             turns of 1.5 seconds without a frame limit, so that heat and other programs
             affect both alike.

Counts are exact and can be compared between computers. Frame rates belong to this computer only:
headless Chrome, no phone. Work inside a worker is not counted.

${ACTIONS}`;
const o = options(['json']); if (o.help || o.plain.length !== 1) { console.log(help); process.exit(o.help ? 0 : 1); }
const s = size(o.size ?? '1280x720'), seconds = Number(o.seconds ?? 5);

const probe = `(() => {
  const c = window.__probe = {draws: 0, triangles: 0, uploads: 0, bytes: 0, programs: 0, frames: [], first: 0, long: [], hold: false};
  const held = [], raf = window.requestAnimationFrame.bind(window), cancel = window.cancelAnimationFrame.bind(window); let last = -1, id = -1;
  const run = f => raf(t => { if (t !== last) { last = t; if (c.frames.length < 20000) c.frames.push([performance.now(), c.draws]); } f(t); });
  window.requestAnimationFrame = f => { if (!c.hold) return run(f); held.push([--id, f]); return id; };
  window.cancelAnimationFrame = n => { const i = held.findIndex(h => h[0] === n); if (i >= 0) held.splice(i, 1); else cancel(n); };
  c.go = on => { c.hold = !on; if (on) for (const [, f] of held.splice(0)) run(f); };
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) c.long.push([Math.round(e.startTime), Math.round(e.duration)]); }).observe({type: 'longtask', buffered: true}); } catch {}
  const wrap = (P, name, before) => { const real = P?.[name]; if (real) P[name] = function (...a) { before(a); return real.apply(this, a); }; };
  const drawn = (n, mode, times = 1) => { c.draws++; if (!c.first) c.first = performance.now(); c.triangles += (mode === 4 ? n / 3 : mode > 4 ? Math.max(0, n - 2) : 0) * times; };
  for (const P of [window.WebGL2RenderingContext?.prototype, window.WebGLRenderingContext?.prototype]) {
    wrap(P, 'drawArrays', a => drawn(a[2], a[0])); wrap(P, 'drawElements', a => drawn(a[1], a[0])); wrap(P, 'drawRangeElements', a => drawn(a[3], a[0]));
    wrap(P, 'drawArraysInstanced', a => drawn(a[2], a[0], a[3])); wrap(P, 'drawElementsInstanced', a => drawn(a[1], a[0], a[4]));
    for (const n of ['texImage2D', 'texSubImage2D', 'texImage3D', 'texSubImage3D', 'compressedTexImage2D', 'compressedTexSubImage2D']) wrap(P, n, a => { const d = a.at(-1); if (d !== null && typeof d !== 'number') { c.uploads++; c.bytes += d.byteLength ?? (d.width ?? 0) * (d.height ?? 0) * 4; } });
    for (const n of ['bufferData', 'bufferSubData']) wrap(P, n, a => { c.bytes += a.find(v => v?.byteLength)?.byteLength ?? 0; });
    wrap(P, 'linkProgram', () => { c.programs++; });
  }
  const G = window.GPURenderPassEncoder?.prototype, B = window.GPURenderBundleEncoder?.prototype;
  for (const P of [G, B]) { wrap(P, 'draw', a => drawn(a[0], 4, a[1])); wrap(P, 'drawIndexed', a => drawn(a[0], 4, a[1])); }
  wrap(window.GPUDevice?.prototype, 'createRenderPipeline', () => { c.programs++; }); wrap(window.GPUDevice?.prototype, 'createRenderPipelineAsync', () => { c.programs++; });
  wrap(window.GPUQueue?.prototype, 'writeBuffer', a => { c.bytes += a[4] ?? a[2]?.byteLength ?? 0; }); wrap(window.GPUQueue?.prototype, 'writeTexture', a => { c.uploads++; c.bytes += a[1]?.byteLength ?? 0; });
})();`;
const take = () => { const c = window.__probe; return {now: performance.now(), draws: c.draws, triangles: c.triangles, uploads: c.uploads, bytes: c.bytes, frames: c.frames.map(f => f[0])}; };
const middle = list => { const v = [...list].sort((a, b) => a - b); return v[v.length >> 1] ?? 0; }, at = (list, p) => { const v = [...list].sort((a, b) => a - b); return v[Math.min(v.length - 1, Math.floor(v.length * p))] ?? 0; };
async function start(url, uncapped) {
  const page = await openPage(url, {...s, limit: 170, before: probe, args: uncapped ? ['--disable-gpu-vsync', '--disable-frame-rate-limit'] : []});
  await page.waitFor('window.__probe.first > 0 || performance.now() > 20000', 40); await perform(page, o.do); await sleep(1500); return page;
}
async function sample(page, ms) {
  const a = await page.evaluate(take); await sleep(ms); const b = await page.evaluate(take), f = b.frames.filter(t => t > a.now), gaps = f.slice(1).map((t, i) => t - f[i]), n = Math.max(1, f.length), time = (b.now - a.now) / 1000;
  return {time, frames: f.length, gaps, fps: f.length / time, draws: (b.draws - a.draws) / n, triangles: (b.triangles - a.triangles) / n, uploads: (b.uploads - a.uploads) / time, bytes: (b.bytes - a.bytes) / n, all: b.draws - a.draws};
}
const pages = [], places = [];
const open = async (target, uncapped) => { const a = await address(target); places.push(a); const p = await start(a.url, uncapped); pages.push(p); return p; };
let failed = false;
try {
  if (o.against) {
    const [a, b] = await Promise.all([open(o.plain[0], true), open(o.against, true)]), got = [[], []], rounds = Math.max(8, Math.round(seconds * 2));
    for (const p of [a, b]) await p.evaluate('window.__probe.go(false)');
    for (let i = 0; i < rounds; i++) for (const k of i % 2 ? [1, 0] : [0, 1]) { const p = [a, b][k]; await p.evaluate('window.__probe.go(true)'); await sleep(200); got[k].push(await sample(p, 1300)); await p.evaluate('window.__probe.go(false)'); }
    const line = k => { const g = got[k]; return {fps: middle(g.map(r => r.fps)), draws: middle(g.map(r => r.draws)), triangles: middle(g.map(r => r.triangles))}; }, x = line(0), y = line(1), wins = got[0].filter((r, i) => r.fps > got[1][i].fps).length;
    const report = {first: x, second: y, ratio: x.fps / y.fps, rounds, firstFaster: wins};
    if (o.json) console.log(JSON.stringify(report, null, 1)); else {
      for (const [name, r] of [['first ', x], ['second', y]]) console.log(`${name}  ${r.fps.toFixed(0)} frames a second without a limit, ${r.draws.toFixed(0)} draw calls and ${Math.round(r.triangles).toLocaleString('en')} triangles a frame`);
      const even = wins > rounds * .2 && wins < rounds * .8;
      const more = Math.round(Math.abs(report.ratio - 1) * 100);
      console.log(even ? `The first was faster in ${wins} of ${rounds} turns: no clear difference.` : `The first draws ${more}% ${report.ratio >= 1 ? 'more' : 'fewer'} frames and was faster in ${wins} of ${rounds} turns.`);
    }
  } else {
    const p = await open(o.plain[0], false), r = await sample(p, seconds * 1000), c = await p.evaluate('({first: __probe.first, long: __probe.long, programs: __probe.programs, dpr: devicePixelRatio, canvas: [...document.querySelectorAll("canvas")].map(c => c.width + "×" + c.height).slice(0, 4)})');
    const early = c.long.map(l => l[1]), report = {size: `${s.width}x${s.height}`, firstDraw: c.first / 1000, longestBlock: Math.max(0, ...early) / 1000, transferred: p.bytes, programs: c.programs, canvas: c.canvas, fps: r.fps, frameMedian: middle(r.gaps), frame95: at(r.gaps, .95), draws: r.draws, triangles: r.triangles, uploadsPerSecond: r.uploads, bytesPerFrame: r.bytes, problems: p.problems};
    if (o.pause) { await perform(p, o.pause); await sleep(1200); report.drawsWhilePaused = (await sample(p, 1500)).all; }
    if (o.json) console.log(JSON.stringify(report, null, 1)); else {
      console.log(`loading   first draw after ${report.firstDraw.toFixed(2)} s, longest block ${report.longestBlock.toFixed(2)} s, ${(report.transferred / 1e6).toFixed(1)} MB, ${report.programs} shader programs`);
      console.log(`running   ${r.fps.toFixed(0)} frames a second, middle ${report.frameMedian.toFixed(1)} ms, slowest 5% above ${report.frame95.toFixed(1)} ms, canvas ${c.canvas.join(', ') || 'none'}`);
      console.log(`per frame ${r.draws.toFixed(0)} draw calls, ${Math.round(r.triangles).toLocaleString('en')} triangles, ${(r.bytes / 1024).toFixed(0)} KB sent to the graphics card`);
      if (!c.first) console.log('→ No WebGL or WebGPU drawing was seen. A 2D canvas or a worker is not counted.');
      if (report.longestBlock > 1) console.log('→ The page stands still while it loads. Compile shaders asynchronously behind a loading screen, and split long work.');
      if (r.draws > 300) console.log('→ Many draw calls. Merge still objects by material and draw equal ones as instances.');
      if (r.uploads > 1) console.log(`→ ${r.uploads.toFixed(1)} textures a second are sent again. Update them only when they change.`);
      if (o.pause) console.log(report.drawsWhilePaused ? `→ Paused, it still made ${report.drawsWhilePaused} draw calls in 1.5 s. Stop drawing while nothing moves.` : 'paused    draws nothing');
      for (const x of p.problems) console.log('→ ' + x);
    }
  }
} catch (e) { console.error(e.message); failed = true; } finally { for (const p of pages) p.close(); for (const p of places) p.close(); }
process.exit(failed ? 1 : 0);
