#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { extname, join, resolve, sep } from 'node:path';
import { tmpdir } from 'node:os';

const help = `Plays a web game with real key, mouse and touch events in headless Chrome, takes pictures, and reports errors and frame times.
Needs Node 22 and an installed Chrome, Chromium or Edge. No packages.

  node play_test.mjs --serve dist --steps steps.json --out shots
  node play_test.mjs --url http://localhost:5173/?seed=7 --steps steps.json --out shots

  --serve <folder>   serve a built site on a free port       --page index.html?seed=7   page inside it
  --url <address>    a page that is already served
  --steps <file>     what to do, see below. Without it: open the page, wait 2 s, take one picture
  --out <folder>     where pictures go (default: play-test). Pictures of the same name are replaced
  --size 1280x720    size of the window                      --scale 1       device pixels per pixel
  --phone            390x844, touch, phone user agent        --calm          prefers-reduced-motion
  --time 60          seconds before everything is stopped    --show          visible window
  --chrome <file>    the browser, when it is not found (or set CHROME)
  --flag <flag>      one more Chrome flag, repeat as needed, for example --flag=--use-angle=metal

steps.json is a list. Each step has one of these:

  { "wait": 0.5 }                                        seconds
  { "until": "window.game?.ready", "within": 20 }        wait until the expression is true
  { "click": "START" }   { "click": "#start" }           by visible text or by selector. Fails if a person could not
                                                         click it: outside the window, covered, or too small
  { "click": [640, 360], "button": "right", "hold": 0.3 }
  { "tap": "ArrowLeft", "hold": 0.05, "times": 3, "gap": 0.1 }
  { "down": "KeyW" }   { "up": "KeyW" }                  physical key codes: KeyA, Digit1, Space, ShiftLeft, ArrowUp, Escape
  { "mouse": [[400, 300], [600, 300]], "over": 0.4 }     moves; with "drag": true the left button is held
  { "fingers": [[[80, 700], [80, 640]], [[300, 500], [340, 500]]], "over": 0.3, "hold": 1 }   one path for each finger
  { "shot": "wave-1" }                                   picture out/wave-1.png
  { "expect": "game.wave === 2", "say": "second wave" }  a check: counted, and shown as passed or failed
  { "read": "game.yaw", "as": "angle" }                  prints a value
  { "run": "game.loop.advance(3)" }                      runs something in the page
  { "measure": 3, "as": "wave 1" }                       frame times for that many seconds

Without a window Chrome cannot capture the mouse (pointer lock). A stand-in answers the page instead, Escape included,
and the report says so. Try the real thing once by hand.

Ends with 1 when a check failed, a step failed, or the page reported an error, otherwise with 0.
Frame times are real only with a graphics card: the report says which renderer drew. Compare two builds on the
same machine, in turn, and never while something else is busy.`;

const stop = (message) => {
  console.error(message);
  process.exit(2);
};
const args = process.argv.slice(2);
if (!args.length || args.includes('--help') || args.includes('-h')) {
  console.log(help);
  process.exit(args.length ? 0 : 2);
}
const o = { page: 'index.html', out: 'play-test', size: '1280x720', scale: '1', time: '60', flag: [] };
for (let i = 0; i < args.length; i++) {
  const [, name, given] = args[i].match(/^--([a-z]+)(?:=(.*))?$/s) ?? stop(`"${args[i]}" is not an option. Run with --help for the list.`);
  if (['phone', 'calm', 'show'].includes(name)) o[name] = true;
  else if (['serve', 'page', 'url', 'steps', 'out', 'size', 'scale', 'time', 'chrome', 'flag'].includes(name)) {
    const value = given ?? args[++i] ?? stop(`--${name} needs a value.`);
    if (name === 'flag') o.flag.push(value);
    else o[name] = value;
  } else stop(`Unknown option --${name}. Run with --help for the list.`);
}
if (!o.url === !o.serve) stop('Give either --url with an address or --serve with a folder.');
if (o.serve && !existsSync(join(o.serve, o.page.split(/[?#]/)[0]))) stop(`There is no ${o.page.split(/[?#]/)[0]} in ${o.serve}. Build the site first, or name the page with --page.`);
let [width, height] = o.phone ? [390, 844] : o.size.split('x').map(Number);
if (!(width > 0 && height > 0)) stop(`--size ${o.size} is not a size. Use for example 1280x720.`);
const scale = +o.scale || 1,
  limit = +o.time || 60;
let steps = [{ wait: 2 }, { shot: 'page' }];
if (o.steps) {
  try {
    steps = JSON.parse(readFileSync(o.steps, 'utf8'));
  } catch (error) {
    stop(`${o.steps} could not be read as JSON: ${error.message}`);
  }
  if (!Array.isArray(steps)) stop(`${o.steps} has to be a list of steps: [ { "wait": 1 }, … ]`);
}

function findChrome() {
  const { LOCALAPPDATA: local = '', PROGRAMFILES: programs = 'C:\\Program Files' } = process.env;
  const usual = {
    darwin: ['Google Chrome', 'Chromium', 'Microsoft Edge'].map((n) => `/Applications/${n}.app/Contents/MacOS/${n}`),
    win32: [`${programs}\\Google\\Chrome\\Application\\chrome.exe`, `${local}\\Google\\Chrome\\Application\\chrome.exe`, `${programs} (x86)\\Microsoft\\Edge\\Application\\msedge.exe`],
  }[process.platform] ?? ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge'].map((n) => `/usr/bin/${n}`).concat('/snap/bin/chromium');
  const named = o.chrome ?? process.env.CHROME;
  if (named && !existsSync(named)) stop(`There is no browser at ${named}.`);
  return named ?? usual.find(existsSync) ?? stop('No Chrome found. Install Chrome or Chromium, or name the program with --chrome.');
}

const sleep = (seconds) => new Promise((done) => setTimeout(done, seconds * 1000));
const cleanups = [];
let ended = false;
/** Stops only what this script started. Headless Chrome can hang when asked to close, so it is ended by its own process id. */
function finish(code) {
  if (ended) return;
  ended = true;
  for (const clean of cleanups.reverse()) {
    try {
      clean();
    } catch {}
  }
  process.exit(code);
}
process.on('SIGINT', () => finish(2));
process.on('SIGTERM', () => finish(2));

let address = o.url;
if (o.serve) {
  const root = resolve(o.serve),
    types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.glb': 'model/gltf-binary', '.wasm': 'application/wasm', '.mp3': 'audio/mpeg', '.woff2': 'font/woff2' };
  const server = createServer((request, response) => {
    let path = join(root, decodeURIComponent(new URL(request.url, 'http://x').pathname));
    if (path !== root && !path.startsWith(root + sep)) return void response.writeHead(403).end();
    if (existsSync(path) && statSync(path).isDirectory()) path = join(path, 'index.html');
    if (!existsSync(path)) return void response.writeHead(404).end();
    response.writeHead(200, { 'content-type': types[extname(path)] ?? 'application/octet-stream', 'cache-control': 'no-store' }).end(readFileSync(path));
  });
  await new Promise((done) => server.listen(0, '127.0.0.1', done));
  cleanups.push(() => server.close());
  address = `http://127.0.0.1:${server.address().port}/${o.page}`;
}

const chrome = findChrome(),
  profile = mkdtempSync(join(tmpdir(), 'play-test-'));
const child = spawn(
  chrome,
  [
    ...(o.show ? [] : ['--headless=new']), '--remote-debugging-port=0', `--user-data-dir=${profile}`, `--window-size=${width},${height}`,
    '--no-first-run', '--no-default-browser-check', '--mute-audio', '--hide-scrollbars', '--enable-gpu', '--ignore-gpu-blocklist',
    '--disable-gpu-watchdog', '--disable-renderer-backgrounding', '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows',
    '--autoplay-policy=no-user-gesture-required', ...o.flag, 'about:blank',
  ],
  { stdio: ['ignore', 'ignore', 'pipe'], detached: process.platform !== 'win32' },
);
cleanups.push(() => rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }));
cleanups.push(() => (process.platform === 'win32' ? child.kill() : process.kill(-child.pid, 'SIGKILL')));
let late = false;
setTimeout(() => {
  late = true;
  console.error(`\nStopped after ${limit} s, during step ${current + 1}: ${JSON.stringify(steps[current] ?? 'opening the page')}. Use --time for more.`);
  summary();
  finish(1);
}, limit * 1000);

const endpoint = await new Promise((done) => {
  let text = '';
  child.stderr.on('data', (data) => {
    text += data;
    const found = text.match(/DevTools listening on (ws:\S+)/);
    if (found) done(found[1]);
  });
  child.on('error', (error) => {
    console.error(`Chrome could not be started: ${error.message}`);
    finish(2);
  });
  child.on('exit', (code) => {
    if (ended) return;
    console.error(`Chrome ended by itself (${code}).\n${text.split('\n').slice(-5).join('\n')}`);
    finish(2);
  });
});

// The browser's own protocol over Node's WebSocket.
const socket = new WebSocket(endpoint);
await new Promise((done, fail) => ((socket.onopen = done), (socket.onerror = () => fail(new Error('No connection to Chrome.')))));
let id = 0;
const waiting = new Map(),
  listeners = {};
socket.onmessage = ({ data }) => {
  const message = JSON.parse(data);
  if (message.id) {
    const { done, fail, method } = waiting.get(message.id) ?? {};
    waiting.delete(message.id);
    if (message.error) fail?.(new Error(`${method}: ${message.error.message}`));
    else done?.(message.result);
  } else listeners[message.method]?.(message.params);
};
let sessionId;
const send = (method, params = {}) =>
  new Promise((done, fail) => {
    waiting.set(++id, { done, fail, method });
    socket.send(JSON.stringify({ id, method, params, sessionId }));
  });

const problems = [];
const report = (text) => {
  const line = text.replace(/\s+/g, ' ').slice(0, 300);
  if (!problems.includes(line)) problems.push(line);
};
listeners['Runtime.exceptionThrown'] = ({ exceptionDetails: e }) => report(`error: ${e.exception?.description ?? e.text}`);
listeners['Runtime.consoleAPICalled'] = ({ type, args: list }) => {
  if (type === 'error' || type === 'assert') report(`console: ${list.map((a) => a.value ?? a.description ?? '').join(' ')}`);
};
listeners['Log.entryAdded'] = ({ entry }) => {
  if (entry.level === 'error' && entry.source !== 'network') report(`browser: ${entry.text}`);
};
listeners['Network.responseReceived'] = ({ response }) => {
  if (response.status >= 400 && !response.url.endsWith('/favicon.ico')) report(`${response.status}: ${response.url}`);
};
listeners['Network.loadingFailed'] = ({ errorText, canceled }) => {
  if (!canceled) report(`not loaded: ${errorText}`);
};

const { targetInfos } = await send('Target.getTargets'),
  target = targetInfos.find((t) => t.type === 'page');
({ sessionId } = await send('Target.attachToTarget', { targetId: target.targetId, flatten: true }));
await Promise.all(['Page', 'Runtime', 'Log', 'Network'].map((name) => send(`${name}.enable`)));
await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: o.phone && !args.includes('--scale') ? 2 : scale, mobile: !!o.phone });
if (o.phone) {
  await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  await send('Emulation.setUserAgentOverride', { userAgent: 'Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36' });
}
if (o.calm) await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
// Counts pictures, and asks a small canvas of its own which renderer is at work.
await send('Page.addScriptToEvaluateOnNewDocument', {
  source: `(() => { const t = []; let last = 0;
    const tick = (now) => { if (last) t.push(now - last); last = now; if (t.length > 20000) t.splice(0, 10000); requestAnimationFrame(tick) };
    requestAnimationFrame(tick); Object.defineProperty(window, '__frames', { value: t }) })()`,
});
// Without a window there is no mouse to capture and Chrome refuses. This lets the page's own code run as if it had it.
if (!o.show)
  await send('Page.addScriptToEvaluateOnNewDocument', {
    source: `(() => { let held = null;
      const tell = () => setTimeout(() => document.dispatchEvent(new Event('pointerlockchange')));
      Object.defineProperty(Document.prototype, 'pointerLockElement', { configurable: true, get: () => held });
      Element.prototype.requestPointerLock = function () { held = this; window.__stoodIn = true; tell(); return Promise.resolve() };
      Document.prototype.exitPointerLock = () => { if (held) { held = null; tell() } };
      addEventListener('keydown', (e) => { if (held && e.code === 'Escape') { e.stopImmediatePropagation(); document.exitPointerLock() } }, true) })()`,
  });

async function evaluate(expression) {
  const { result, exceptionDetails: e } = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true, userGesture: true });
  if (e) throw new Error(`${expression.slice(0, 80)} → ${(e.exception?.description ?? e.text).split('\n')[0]}`);
  return result.value;
}

// ——— Input ———
const NAMED = { Space: [' ', 32], Enter: ['Enter', 13], Escape: ['Escape', 27], Tab: ['Tab', 9], Backspace: ['Backspace', 8], ArrowLeft: ['ArrowLeft', 37], ArrowUp: ['ArrowUp', 38], ArrowRight: ['ArrowRight', 39], ArrowDown: ['ArrowDown', 40], ShiftLeft: ['Shift', 16], ShiftRight: ['Shift', 16], ControlLeft: ['Control', 17], AltLeft: ['Alt', 18] };
function keyOf(code) {
  const letter = code.match(/^Key([A-Z])$/)?.[1],
    digit = code.match(/^Digit(\d)$/)?.[1],
    [key, number] = NAMED[code] ?? (letter ? [letter.toLowerCase(), letter.charCodeAt(0)] : digit ? [digit, digit.charCodeAt(0)] : []);
  if (!key) throw new Error(`"${code}" is not a key code. Use names such as KeyW, Digit1, Space, ArrowLeft, ShiftLeft, Escape.`);
  return { code, key, windowsVirtualKeyCode: number };
}
const held = new Set();
async function key(code, down) {
  const k = keyOf(code);
  if (down) held.add(code);
  else held.delete(code);
  const modifiers = [...held].some((c) => c.startsWith('Shift')) ? 8 : 0;
  await send('Input.dispatchKeyEvent', { type: down ? 'keyDown' : 'keyUp', ...k, modifiers, ...(down && k.key.length === 1 ? { text: k.key } : {}) });
}
let pointer = [width / 2, height / 2];
const mouse = (type, [x, y], more = {}) => send('Input.dispatchMouseEvent', { type, x, y, ...more });
async function press([x, y], button = 'left', hold = 0.06) {
  if (o.phone) {
    await send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] });
    await sleep(hold);
    return send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  }
  const buttons = { left: 1, right: 2, middle: 4 }[button];
  await mouse('mouseMoved', [x, y]);
  await mouse('mousePressed', [x, y], { button, buttons, clickCount: 1 });
  await sleep(hold);
  await mouse('mouseReleased', [x, y], { button, buttons: 0, clickCount: 1 });
  pointer = [x, y];
}
/** Where a person would click: the element has to be in the window, on top, and large enough. */
async function locate(what) {
  const found = await evaluate(`(() => {
    const what = ${JSON.stringify(what)}; let at = null;
    if (/^[#.\\[]|^[a-z]+[#.\\[]/.test(what)) try { at = document.querySelector(what) } catch {}
    const seen = (e) => { const s = getComputedStyle(e), b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && s.visibility !== 'hidden' && +s.opacity > 0.05 };
    const all = [...document.querySelectorAll('button,a,[role=button],input,label,summary')], text = (e) => (e.innerText || e.value || e.ariaLabel || '').trim().toLowerCase(), want = what.toLowerCase();
    at ??= all.find((e) => seen(e) && text(e) === want) ?? all.find((e) => seen(e) && text(e).includes(want));
    if (!at) return { why: 'is not on the page. Buttons there: ' + (all.filter(seen).map(text).filter(Boolean).slice(0, 12).join(', ') || 'none') };
    if (!seen(at)) return { why: 'is there but cannot be seen' };
    const b = at.getBoundingClientRect(), x = b.x + b.width / 2, y = b.y + b.height / 2;
    if (x < 0 || y < 0 || x > innerWidth || y > innerHeight) return { why: 'is outside the window, at ' + [x, y].map(Math.round) };
    const top = document.elementFromPoint(x, y);
    if (top !== at && !at.contains(top) && !top?.contains(at)) return { why: 'is covered by <' + top?.tagName.toLowerCase() + (top?.id ? ' id=' + top.id : '') + '>' };
    if (Math.min(b.width, b.height) < 20) return { why: 'is only ' + Math.round(b.width) + ' by ' + Math.round(b.height) + ' pixels' };
    return { x, y };
  })()`);
  if (found.why) throw new Error(`"${what}" ${found.why}.`);
  return [found.x, found.y];
}
const along = (path, t) => {
  const at = t * (path.length - 1),
    i = Math.min(path.length - 2, Math.floor(at));
  return path.length < 2 ? path[0] : [0, 1].map((k) => path[i][k] + (path[i + 1][k] - path[i][k]) * (at - i));
};

const checks = { passed: 0, failed: 0 },
  pictures = [];
mkdirSync(o.out, { recursive: true });
async function shot(name) {
  const { data } = await send('Page.captureScreenshot', { format: 'png' }),
    file = join(o.out, `${name}.png`),
    bytes = Buffer.from(data, 'base64');
  writeFileSync(file, bytes);
  pictures.push(file);
  // One flat colour compresses to almost nothing.
  const flat = bytes.length < (width * height) / 90;
  console.log(`  picture  ${file}${flat ? '   LOOKS EMPTY: nearly one colour' : ''}`);
}
const quantile = (sorted, share) => sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * share))];
async function measure(seconds, name) {
  await evaluate('void (window.__frames.length = 0)');
  await sleep(seconds);
  const frames = (await evaluate('[...window.__frames]')).sort((a, b) => a - b);
  if (frames.length < 5) return console.log(`  frames   ${name}: only ${frames.length} pictures in ${seconds} s. The page is hidden or stuck.`);
  const f = (v) => v.toFixed(1);
  console.log(`  frames   ${name}: middle ${f(quantile(frames, 0.5))} ms, 95% under ${f(quantile(frames, 0.95))}, worst ${f(frames.at(-1))}, ${frames.filter((v) => v > 50).length} over 50 ms (${frames.length} pictures)`);
}

const kinds = {
  wait: ({ wait }) => sleep(wait),
  async until({ until, within = 15 }) {
    const began = Date.now();
    while (!(await evaluate(`!!(${until})`).catch(() => false))) {
      if (Date.now() - began > within * 1000) throw new Error(`"${until}" did not become true within ${within} s.`);
      await sleep(0.05);
    }
    console.log(`  until    ${until} (${((Date.now() - began) / 1000).toFixed(1)} s)`);
  },
  async click({ click, button, hold }) {
    await press(Array.isArray(click) ? click : await locate(click), button, hold);
  },
  async tap({ tap, hold = 0.05, times = 1, gap = 0.1 }) {
    for (let i = 0; i < times; i++) {
      if (i) await sleep(gap);
      await key(tap, true);
      await sleep(hold);
      await key(tap, false);
    }
  },
  down: ({ down }) => key(down, true),
  up: ({ up }) => key(up, false),
  async mouse({ mouse: path, over = 0.3, drag }) {
    if (path.length < 2) path = [pointer, ...path];
    if (drag) {
      await mouse('mouseMoved', path[0]);
      await mouse('mousePressed', path[0], { button: 'left', buttons: 1, clickCount: 1 });
    }
    const n = Math.max(1, Math.round(over * 60));
    for (let i = 1; i <= n; i++) {
      await mouse('mouseMoved', (pointer = along(path, i / n)), drag ? { button: 'left', buttons: 1 } : {});
      await sleep(over / n);
    }
    if (drag) await mouse('mouseReleased', pointer, { button: 'left', buttons: 0, clickCount: 1 });
  },
  async fingers({ fingers, over = 0.3, hold = 0 }) {
    const at = (t) => fingers.map((path, i) => ({ id: i + 1, x: along(path, t)[0], y: along(path, t)[1] })),
      n = Math.max(1, Math.round(over * 60));
    await send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: at(0) });
    for (let i = 1; i <= n; i++) {
      await sleep(over / n);
      await send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: at(i / n) });
    }
    await sleep(hold);
    await send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  },
  shot: ({ shot: name }) => shot(name),
  async expect({ expect, say = expect }) {
    let good = false,
      why = '';
    try {
      good = !!(await evaluate(expect));
    } catch (error) {
      why = ` (${error.message})`;
    }
    checks[good ? 'passed' : 'failed']++;
    console.log(`  ${good ? 'passed  ' : 'FAILED  '} ${say}${why}`);
  },
  async read({ read, as = read }) {
    console.log(`  value    ${as} = ${JSON.stringify(await evaluate(read))}`);
  },
  run: ({ run }) => evaluate(run),
  measure: ({ measure: seconds, as = 'frames' }) => measure(seconds, as),
};

let current = -1,
  failedStep = false,
  stoodIn = false,
  renderer = 'unknown';
function summary() {
  console.log(`\nRenderer: ${renderer}${/swiftshader|llvmpipe|software/i.test(renderer) ? '   SOFTWARE: ignore the frame times' : ''}`);
  console.log(`Checks: ${checks.passed} passed, ${checks.failed} failed. Pictures: ${pictures.length}. Errors in the page: ${problems.length}`);
  if (stoodIn) console.log('The mouse was captured by a stand-in. Try real pointer lock once by hand.');
  for (const line of problems.slice(0, 12)) console.log(`  - ${line}`);
}
try {
  const loaded = new Promise((done) => (listeners['Page.loadEventFired'] = done)),
    { errorText } = await send('Page.navigate', { url: address });
  if (errorText) throw new Error(`${address} could not be opened: ${errorText}. Is the server running?`);
  await loaded;
  console.log(`Opened ${address} at ${width}x${height}`);
  renderer = await evaluate(`(() => { const g = document.createElement('canvas').getContext('webgl2'); if (!g) return 'no WebGL2'; const e = g.getExtension('WEBGL_debug_renderer_info'), name = g.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : g.RENDERER); g.getExtension('WEBGL_lose_context')?.loseContext(); return name })()`);
  for (current = 0; current < steps.length; current++) {
    const step = steps[current],
      kind = Object.keys(kinds).find((name) => name in step);
    if (!kind) throw new Error(`Step ${current + 1} has nothing to do: ${JSON.stringify(step)}`);
    await kinds[kind](step);
  }
} catch (error) {
  failedStep = true;
  if (!late) {
    console.error(`\n${current < 0 ? 'Nothing was played' : `Step ${current + 1} failed`}: ${error.message}`);
    await shot('failed').catch(() => {});
  }
}
if (!late) {
  stoodIn = await evaluate('!!window.__stoodIn').catch(() => false);
  summary();
  finish(failedStep || checks.failed || problems.length ? 1 : 0);
}
