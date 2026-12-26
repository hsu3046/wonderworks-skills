#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Make a blind listening test, so that ears choose and not names. Node 22+ and ffmpeg, no packages.
import {spawnSync} from 'node:child_process';
import {existsSync, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {randomBytes} from 'node:crypto';
import {join, resolve} from 'node:path';

const help = `Make a page that plays versions of each sound under hidden names and in random order.

  node listening_test.mjs test.json out/

test.json: {
  "title": "Rain or recording?", "language": "en",
  "sounds": [
    {"name": "Landing", "note": "Board on concrete", "versions": [
      {"label": "Now", "file": "now/land.wav"},
      {"label": "Freesound 196705", "file": "cc0/land.ogg", "from": 0.79, "length": 1.2}
    ]}
  ]}
Paths are relative to where you run the command. "language" may be "en" or "ko".

All versions of a sound get the same loudness, because the louder one always seems better. Open
out/index.html in a browser. The names appear after a choice, and a button copies the results.`;
const [plan, out] = process.argv.slice(2);
if (!plan || !out || process.argv.includes('--help')) { console.log(help); process.exit(process.argv.includes('--help') ? 0 : 1); }
const stop = text => { console.error(text); process.exit(1); };
if (!existsSync(plan)) stop(`There is no file ${plan}.`);
const test = JSON.parse(readFileSync(plan, 'utf8')); if (!test.sounds?.length) stop('The plan has no "sounds".');
const R = 48000;
function ffmpeg(args, input) { const o = spawnSync('ffmpeg', ['-v', 'error', ...args], {maxBuffer: 2 ** 31 - 1, input}); if (o.error) stop('ffmpeg did not start. Install it first.'); if (o.status) stop(String(o.stderr).trim()); return o.stdout; }
/** Loudness of the loudest 0.4 seconds, after ITU-R BS.1770. */
function moment(x) {
  const n = x.length / 2, e = new Float64Array(n);
  for (let c = 0; c < 2; c++) {
    let y = Float64Array.from({length: n}, (_, i) => x[2 * i + c]);
    for (const [b0, b1, b2, a1, a2] of [[1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, .73248077421585], [1, -2, 1, -1.99004745483398, .99007225036621]]) { let x1 = 0, x2 = 0, y1 = 0, y2 = 0; y = y.map(v => { const o = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = v; y2 = y1; y1 = o; return o; }); }
    for (let i = 0; i < n; i++) e[i] += y[i] ** 2;
  }
  const w = .4 * R; let s = 0, most = 0; for (let i = 0; i < n + w; i++) { s += (e[i] ?? 0) - (e[i - w] ?? 0); most = Math.max(most, s); }
  return -.691 + 10 * Math.log10(most / w + 1e-12);
}
mkdirSync(join(out, 'clips'), {recursive: true});
const shuffle = list => { for (let i = list.length - 1; i > 0; i--) { const k = Math.floor(Math.random() * (i + 1)); [list[i], list[k]] = [list[k], list[i]]; } return list; };
const sounds = test.sounds.map(sound => {
  const clips = sound.versions.map(v => {
    if (!existsSync(v.file)) stop(`There is no file ${v.file}.`);
    const o = ffmpeg([...(v.from ? ['-ss', String(v.from)] : []), ...(v.length ? ['-t', String(v.length)] : []), '-i', resolve(v.file), '-map', '0:a:0', '-ac', '2', '-ar', String(R), '-f', 'f32le', '-']);
    const x = new Float32Array(o.buffer.slice(o.byteOffset, o.byteOffset + (o.length & ~7))), n = x.length / 2; let peak = 0; for (const s of x) peak = Math.max(peak, Math.abs(s));
    if (!peak) stop(`${v.file} is silent there.`);
    for (let i = 0; i < n; i++) { const k = Math.min(1, i / 96, (n - i) / (.03 * R)); x[2 * i] *= k; x[2 * i + 1] *= k; }
    return {label: v.label, x, peak: 20 * Math.log10(peak), loud: moment(x)};
  });
  // As loud as possible, but the same for all, and none may clip.
  const target = Math.min(-14, ...clips.map(c => c.loud - c.peak - 1.5));
  for (const c of clips) { const g = 10 ** ((target - c.loud) / 20); c.x = c.x.map(v => v * g); c.id = randomBytes(5).toString('hex'); ffmpeg(['-y', '-f', 'f32le', '-ar', String(R), '-ac', '2', '-i', '-', '-map_metadata', '-1', '-c:a', 'libmp3lame', '-b:a', '192k', join(out, 'clips', c.id + '.mp3')], Buffer.from(c.x.buffer)); }
  console.log(`${sound.name}: ${clips.map(c => `${c.label} ${c.loud.toFixed(1)}`).join(', ')} → ${target.toFixed(1)} LUFS`);
  return {name: sound.name, note: sound.note ?? '', clips: shuffle(clips).map(c => ({id: c.id, label: Buffer.from(c.label).toString('base64')}))};
});
const words = test.language === 'ko'
  ? {play: '재생', pick: '이 소리가 가장 좋음', same: '모두 비슷함', bad: '모두 별로', memo: '메모', copy: '결과 복사', done: '복사했습니다', intro: '이름을 가리고 순서를 섞었습니다. 크기는 모두 같습니다. 각각 들어 보고 하나를 고르세요. 고르면 이름이 보입니다.', left: '개 남음'}
  : {play: 'Play', pick: 'This one is best', same: 'All about the same', bad: 'None of them works', memo: 'Note', copy: 'Copy the results', done: 'Copied', intro: 'The names are hidden and the order is random. All versions are equally loud. Listen to each and choose one. The names appear after that.', left: 'left'};
const safe = value => JSON.stringify(value).replace(/</g, '\\u003c');
writeFileSync(join(out, 'index.html'), `<!doctype html><html lang="${test.language === 'ko' ? 'ko' : 'en'}"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title></title>
<style>:root{color-scheme:light dark;font:16px/1.5 system-ui,sans-serif}body{max-width:46rem;margin:0 auto;padding:2rem 1.25rem 6rem;word-break:keep-all}h1{font-size:1.6rem;margin:0 0 .5rem}section{border-top:1px solid #8885;padding:1.25rem 0}h2{font-size:1.1rem;margin:0}p{margin:.25rem 0 1rem;opacity:.75}.clip{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;margin:.5rem 0}.clip b{width:1.5rem}button{font:inherit;min-height:2.75rem;padding:.4rem 1rem;border:1px solid #8888;border-radius:.5rem;background:transparent;color:inherit;cursor:pointer}button:focus-visible{outline:3px solid #3b82f6}button[aria-pressed=true]{background:#15803d;color:#fff;border-color:#15803d}.name{font-weight:600}input{font:inherit;width:100%;box-sizing:border-box;min-height:2.75rem;padding:.4rem .75rem;border:1px solid #8888;border-radius:.5rem;background:transparent;color:inherit}footer{position:fixed;inset:auto 0 0;padding:.75rem 1.25rem;background:Canvas;border-top:1px solid #8885;display:flex;gap:1rem;align-items:center;justify-content:center}</style>
<h1></h1><p id="intro"></p><main></main><footer><span id="left"></span><button id="copy"></button></footer>
<script type="module">
const T=${safe(words)},S=${safe(sounds)},title=${safe(test.title ?? 'Listening test')},$=(t,p,o={})=>p.appendChild(Object.assign(document.createElement(t),o)),read=s=>new TextDecoder().decode(Uint8Array.from(atob(s),c=>c.charCodeAt(0)));
document.title=title;document.querySelector('h1').textContent=title;document.querySelector('#intro').textContent=T.intro;const copy=document.querySelector('#copy'),left=document.querySelector('#left');copy.textContent=T.copy;
let now;const answers=S.map(()=>({choice:null,note:''})),count=()=>{left.textContent=answers.filter(a=>!a.choice).length+' '+T.left;};
S.forEach((s,n)=>{const box=$('section',document.querySelector('main'));$('h2',box,{textContent:n+1+'. '+s.name});$('p',box,{textContent:s.note});const marks=[];
 const choose=(button,choice)=>{answers[n].choice=choice;for(const m of marks)m.setAttribute('aria-pressed',m===button);box.querySelectorAll('.name').forEach((e,i)=>{e.textContent=read(s.clips[i].label);});count();};
 s.clips.forEach((c,i)=>{const row=$('div',box,{className:'clip'}),audio=new Audio('clips/'+c.id+'.mp3'),letter=String.fromCharCode(65+i);audio.preload='auto';$('b',row,{textContent:letter});
  const play=$('button',row,{textContent:T.play});play.setAttribute('aria-label',T.play+' '+s.name+' '+letter);play.onclick=()=>{now?.pause();now=audio;audio.currentTime=0;audio.play();};
  const pick=$('button',row,{textContent:T.pick});pick.setAttribute('aria-pressed','false');marks.push(pick);pick.onclick=()=>choose(pick,read(c.label));$('span',row,{className:'name'});});
 const rest=$('div',box,{className:'clip'});for(const [text,value] of [[T.same,'='],[T.bad,'-']]){const b=$('button',rest,{textContent:text});b.setAttribute('aria-pressed','false');marks.push(b);b.onclick=()=>choose(b,text);}
 const note=$('input',box,{placeholder:T.memo});note.setAttribute('aria-label',T.memo+' '+s.name);note.oninput=()=>{answers[n].note=note.value;};});
count();copy.onclick=async()=>{const text=S.map((s,i)=>i+1+'. '+s.name+': '+(answers[i].choice??'—')+(answers[i].note?' ('+answers[i].note+')':'')).join('\\n');try{await navigator.clipboard.writeText(text);copy.textContent=T.done;}catch{prompt(T.copy,text);}setTimeout(()=>{copy.textContent=T.copy;},1500);};
</script></html>`);
console.log(`Open ${join(out, 'index.html')}`);
