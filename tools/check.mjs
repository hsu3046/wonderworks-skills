#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Check every skill against AUTHORING.md. Node 22+, no packages.
import {spawnSync} from 'node:child_process';
import {existsSync, readdirSync, readFileSync, statSync} from 'node:fs';
import {homedir, userInfo} from 'node:os';
import {dirname, extname, join, relative, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const self = fileURLToPath(import.meta.url), root = resolve(dirname(self), '..'), argv = process.argv.slice(2);
if (argv.includes('--help')) {
  console.log(`Check all skills: names, lengths, links, licence lines, private data, and that scripts answer --help.

  node tools/check.mjs [--forbid words.txt]

--forbid  A private list, one word per line, that must not appear anywhere: client names, places.
          Keep that list outside this folder.`);
  process.exit(0);
}
const forbid = argv[0] === '--forbid' ? readFileSync(argv[1], 'utf8').split('\n').map(w => w.trim()).filter(Boolean) : [];
const problems = [], say = (file, text) => problems.push(`${relative(root, file)}: ${text}`);
const SKIP = ['.git', 'node_modules', '__pycache__', '.DS_Store'];
const walk = d => readdirSync(d, {withFileTypes: true}).flatMap(e => SKIP.includes(e.name) ? [] : e.isDirectory() ? walk(join(d, e.name)) : [join(d, e.name)]);
const read = file => readFileSync(file, 'utf8');
const words = text => text.split(/\s+/).filter(w => /[\p{L}\p{N}]/u.test(w)).length;
const TEXT = /\.(md|mjs|js|ts|tsx|py|yaml|json|html|css|sh|glsl|txt)$/;
const skills = readdirSync(join(root, 'skills')).filter(d => statSync(join(root, 'skills', d)).isDirectory()).sort();

const table = [];
for (const name of skills) {
  const dir = join(root, 'skills', name), main = join(dir, 'SKILL.md'), files = walk(dir);
  if (!existsSync(main)) { say(dir, 'has no SKILL.md'); continue; }
  const parts = /^---\n([\s\S]*?)\n---\n([\s\S]*)$/.exec(read(main));
  if (!parts) { say(main, 'has no frontmatter'); continue; }
  const head = Object.fromEntries(parts[1].split('\n').map(l => { const i = l.indexOf(':'); return [l.slice(0, i), l.slice(i + 1).trim()]; }));
  const about = head.description ?? '', body = parts[2], size = words(body);
  if (head.name !== name || !/^[a-z0-9]+(-[a-z0-9]+)*$/.test(name) || name.length > 64) say(main, 'name must equal the folder and use small letters, digits and single hyphens');
  if (!about || about.length > 450) say(main, `description has ${about.length} characters, the limit is 450`);
  if (/: | #/.test(about) && !/^["']/.test(about)) say(main, 'description contains ": " or " #", which breaks YAML. Reword or quote it');
  if (!/[가-힣]/.test(about)) say(main, 'description has no Korean search words');
  if (head.license !== 'GPL-3.0-only') say(main, 'license must be GPL-3.0-only');
  if ((head.compatibility ?? '').length > 500) say(main, 'compatibility is longer than 500 characters');
  if (/: | #/.test(head.compatibility ?? '')) say(main, 'compatibility contains ": " or " #", which breaks YAML');
  for (const k of Object.keys(head)) if (!['name', 'description', 'license', 'compatibility'].includes(k)) say(main, `unexpected field "${k}"`);
  if (size > 900) say(main, `${size} words, the limit is 900`);

  const refs = files.filter(f => f.startsWith(join(dir, 'references'))); let most = 0;
  for (const r of refs) {
    const n = words(read(r)); most = Math.max(most, n);
    if (n > 1000) say(r, `${n} words, the limit is 1000`);
    if (!body.includes(relative(dir, r))) say(main, `does not say when to open ${relative(dir, r)}`);
  }
  const prose = files.filter(f => f.endsWith('.md')).map(read).join('\n');
  const tools = files.filter(f => /\/(scripts|assets)\//.test(f) && !f.includes('/lib/'));
  for (const f of tools) if (!prose.includes(f.split('/').at(-1))) say(f, 'is not mentioned in any text');

  const yaml = join(dir, 'agents/openai.yaml');
  if (!existsSync(yaml)) say(dir, 'has no agents/openai.yaml');
  else {
    const y = read(yaml);
    for (const k of ['display_name', 'short_description', 'default_prompt']) if (!new RegExp(`^  ${k}: ".+"$`, 'm').test(y)) say(yaml, `needs ${k} in quotes`);
    if (!y.includes('$' + name)) say(yaml, `default_prompt must name $${name}`);
  }
  table.push([name, about.length, size, refs.length, most, tools.filter(f => f.includes('/scripts/')).length]);
}

const SECRET = [
  [/\/Users\/(?!you\b|<)[\w.-]+|\/home\/(?!you\b|<)[\w.-]+|\/private\/tmp|C:\\Users\\\w+/, 'a personal path'],
  [/[\w.+-]+@(?!users\.noreply|example\.)[\w-]+\.(com|net|org|io|kr|ai)\b/, 'an e-mail address'],
  [/X-Amz-|Signature=|[?&]token=|sk-[A-Za-z0-9]{16}|gh[pousr]_[A-Za-z0-9]{20}|AKIA[0-9A-Z]{16}/, 'a signed address or a key'],
  [/\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b/, 'the identifier of an account or a job'],
];
for (const file of walk(root)) {
  const bytes = statSync(file).size;
  if (bytes > 1e6) say(file, `is ${(bytes / 1e6).toFixed(1)} MB. Skills should stay small`);
  if (/LICENSE$|\.gitignore$/.test(file)) continue;
  if (!TEXT.test(file)) { say(file, 'is not a text file. Is it needed, and may it be passed on?'); continue; }
  const text = read(file);
  if ([...text].some(c => { const n = c.codePointAt(0); return n < 9 || (n > 13 && n < 32); })) say(file, 'contains control characters');
  if (file !== self) for (const [p, what] of SECRET) { const hit = p.exec(text); if (hit) say(file, `contains ${what}: ${hit[0].slice(0, 40)}`); }
  if (text.includes(userInfo().username) || text.includes(homedir())) say(file, 'contains your user name');
  for (const w of forbid) if (text.toLowerCase().includes(w.toLowerCase())) say(file, `contains the forbidden word "${w}"`);
  if (/\.(mjs|js|ts|tsx|py|sh)$/.test(file) && !text.slice(0, 300).includes('SPDX-License-Identifier: GPL-3.0-only')) say(file, 'has no licence line');
  if (file.endsWith('.md')) for (const [, link] of text.replace(/```[\s\S]*?```/g, '').matchAll(/\]\(([^)\s]+)\)/g)) {
    if (/^(https?:|#|mailto:|<)/.test(link)) continue;
    if (!existsSync(resolve(dirname(file), decodeURI(link.split('#')[0])))) say(file, `links to ${link}, which does not exist`);
  }
}
for (const file of walk(join(root, 'skills')).filter(f => f.includes('/scripts/') && !f.includes('/lib/') && /\.(mjs|py)$/.test(f))) {
  const text = read(file), python = extname(file) === '.py';
  // Scripts for Blender need Blender to run. Here only their text is looked at.
  if (python && /^\s*(import bpy|from bpy)/m.test(text)) { if (!/--help|argparse|Usage/i.test(text)) say(file, 'does not explain its use'); continue; }
  if (!/--help|argparse/.test(text)) { if (/__main__|process\.argv/.test(text)) say(file, 'does not answer --help'); continue; }
  const r = spawnSync(python ? 'python3' : process.execPath, [...(python ? ['-B'] : []), file, '--help'], {encoding: 'utf8', timeout: 20000});
  if (r.status !== 0 || !r.stdout.trim()) say(file, `--help failed: ${(r.stderr ?? '').trim().split('\n').at(-1)}`);
}

const width = [11, 6, 11, 8, 8];
console.log('skill'.padEnd(28), ...['description', 'words', 'references', 'longest', 'scripts'].map((t, i) => t.padStart(width[i])));
for (const [name, ...v] of table) console.log(name.padEnd(28), ...v.map((x, i) => String(x).padStart(width[i])));
console.log(problems.length ? `\n${problems.length} problem(s):\n  ${problems.join('\n  ')}` : '\nNo problems found.');
process.exitCode = problems.length ? 1 : 0;
