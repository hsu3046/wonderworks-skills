#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Make the skills available to agents on this computer. Node 22+, no packages.
import {cpSync, existsSync, lstatSync, mkdirSync, readdirSync, readFileSync, readlinkSync, symlinkSync, unlinkSync} from 'node:fs';
import {homedir} from 'node:os';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const source = resolve(dirname(fileURLToPath(import.meta.url)), '../skills'), argv = process.argv.slice(2);
const HOMES = {claude: join(homedir(), '.claude/skills'), codex: join(process.env.CODEX_HOME ?? join(homedir(), '.codex'), 'skills'), agents: join(homedir(), '.agents/skills')};
const help = `Link the skills into the folders where agents look for them.

  node tools/link.mjs claude codex          link all skills for Claude Code and Codex
  node tools/link.mjs agents                the shared folder ~/.agents/skills, read by newer agents
  node tools/link.mjs ./my-project/.agents/skills     one project only
  node tools/link.mjs codex --only wonder-blender-models,wonder-3d-worlds
  node tools/link.mjs claude --only web-scroll-motion     the names are the folders in skills/
  node tools/link.mjs claude --copy         copy instead of link, for Windows or another computer
  node tools/link.mjs claude --unlink       take the links away again

A link always shows the newest version of this folder. Skills of the same name that are not ours
are left alone. Use either "codex" or "agents" for Codex, not both, or it sees everything twice.
Agents read the list when a session starts, so open a new one afterwards.`;
const flag = n => argv.includes('--' + n), only = argv[argv.indexOf('--only') + 1], picked = flag('only') ? only.split(',') : null;
const places = argv.filter((a, i) => !a.startsWith('--') && argv[i - 1] !== '--only');
if (flag('help') || !places.length) { console.log(help); process.exit(flag('help') ? 0 : 1); }
const names = readdirSync(source).filter(n => existsSync(join(source, n, 'SKILL.md')) && (!picked || picked.includes(n)));
for (const n of picked ?? []) if (!names.includes(n)) { console.error(`There is no skill ${n}.`); process.exit(1); }

let skipped = 0;
for (const place of places) {
  const folder = HOMES[place] ?? resolve(place); if (!flag('unlink')) mkdirSync(folder, {recursive: true});
  console.log(folder);
  for (const name of names) {
    const from = join(source, name), to = join(folder, name), found = lstatSync(to, {throwIfNoEntry: false});
    const ours = found?.isSymbolicLink() && resolve(folder, readlinkSync(to)) === from;
    if (flag('unlink')) { if (ours) { unlinkSync(to); console.log(`  - ${name}`); } continue; }
    if (ours) { console.log(`  = ${name}, already linked`); continue; }
    if (found && !(flag('copy') && found.isDirectory() && existsSync(join(to, 'SKILL.md')) && readFileSync(join(to, 'SKILL.md'), 'utf8').includes(`name: ${name}\n`))) { console.log(`  ! ${name}: something else is there. Left alone`); skipped++; continue; }
    if (flag('copy')) cpSync(from, to, {recursive: true, filter: f => !/__pycache__|\.DS_Store/.test(f)});
    else symlinkSync(from, to, 'dir');
    console.log(`  + ${name}`);
  }
}
process.exitCode = skipped ? 1 : 0;
