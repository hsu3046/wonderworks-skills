#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Tell whether a downloaded file is a complete GLB and what is in it. Node 22+, no packages.
import {readFileSync} from 'node:fs';
import {basename} from 'node:path';

const help = `Check GLB files right after a download.

  node check_glb.mjs model.glb [more.glb ...] [--json]

Reports size, triangles, vertices, textures, bones, clips and extensions, and says what to do
when a file is an error page, is cut short, or needs decoding before Blender can open it.
Exit code 1 when a file cannot be used as it is.`;

const args = process.argv.slice(2), files = args.filter(a => !a.startsWith('--'));
if (!files.length || args.includes('--help')) { console.log(help); process.exit(args.includes('--help') ? 0 : 1); }

/** Width and height from the first bytes of a PNG, JPEG or WebP picture. */
function pictureSize(b) {
  if (b.length > 24 && b.readUInt32BE(0) === 0x89504e47) return ['png', b.readUInt32BE(16), b.readUInt32BE(20)];
  if (b.length > 30 && b.toString('latin1', 0, 4) === 'RIFF' && b.toString('latin1', 8, 12) === 'WEBP') {
    const kind = b.toString('latin1', 12, 16);
    if (kind === 'VP8X') return ['webp', b.readUIntLE(24, 3) + 1, b.readUIntLE(27, 3) + 1];
    if (kind === 'VP8 ') return ['webp', b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff];
    if (kind === 'VP8L') { const v = b.readUInt32LE(21); return ['webp', (v & 0x3fff) + 1, ((v >> 14) & 0x3fff) + 1]; }
  }
  if (b[0] === 0xff && b[1] === 0xd8) for (let i = 2; i + 9 < b.length;) {
    if (b[i] !== 0xff) { i++; continue; }
    const m = b[i + 1];
    if (m === 0xff) { i++; continue; }
    if (m >= 0xc0 && m <= 0xcf && m !== 0xc4 && m !== 0xc8 && m !== 0xcc) return ['jpeg', b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
    if (m === 0x01 || (m >= 0xd0 && m <= 0xd9)) { i += 2; continue; }
    i += 2 + b.readUInt16BE(i + 2);
  }
  return ['unknown', 0, 0];
}

function inspect(file) {
  const data = readFileSync(file), out = {file: basename(file), bytes: data.length, usable: false, notes: []};
  if (data.length < 20 || data.toString('latin1', 0, 4) !== 'glTF') {
    const head = data.toString('utf8', 0, 4000);
    if (/<html|<!doctype/i.test(head)) {
      const title = /<title>([^<]*)/i.exec(head)?.[1]?.trim();
      out.notes.push(`This is a web page, not a model${title ? ` (“${title}”)` : ''}. The server refused the download. Ask the service for a fresh link and open it in a normal browser; do not disguise the client.`);
    } else if (/^\s*[{<]/.test(head)) out.notes.push(`This is a text answer, not a model: ${head.replace(/\s+/g, ' ').slice(0, 160)}`);
    else out.notes.push('The file does not start with “glTF”. It may be another format (FBX, ZIP) or damaged.');
    return out;
  }
  const version = data.readUInt32LE(4), declared = data.readUInt32LE(8);
  if (version !== 2) { out.notes.push(`GLB version ${version} is not supported.`); return out; }
  if (declared > data.length) { out.notes.push(`Cut short: ${data.length} of ${declared} bytes. Download it again.`); return out; }
  const jsonLength = data.readUInt32LE(12), g = JSON.parse(data.toString('utf8', 20, 20 + jsonLength));
  const bin = data.subarray(20 + jsonLength + 8), acc = g.accessors ?? [];
  out.generator = g.asset?.generator;
  let triangles = 0, vertices = 0, joined = new Set(), weights = false, colours = false, noUV = 0;
  for (const mesh of g.meshes ?? []) for (const p of mesh.primitives) {
    const position = acc[p.attributes.POSITION], count = p.indices === undefined ? position.count : acc[p.indices].count, mode = p.mode ?? 4;
    if (mode === 4) triangles += count / 3; else if (mode > 4) triangles += Math.max(0, count - 2);
    // Several primitives may share one set of vertices.
    if (!joined.has(p.attributes.POSITION)) { joined.add(p.attributes.POSITION); vertices += position.count; }
    weights ||= p.attributes.WEIGHTS_0 !== undefined; colours ||= p.attributes.COLOR_0 !== undefined;
    if (p.attributes.TEXCOORD_0 === undefined) noUV++;
  }
  Object.assign(out, {triangles: Math.round(triangles), vertices, meshes: g.meshes?.length ?? 0, materials: g.materials?.length ?? 0,
    bones: new Set((g.skins ?? []).flatMap(s => s.joints)).size, clips: (g.animations ?? []).map(a => a.name ?? '?'),
    weights, vertexColours: colours, extensions: g.extensionsUsed ?? []});
  out.textures = (g.images ?? []).map(image => {
    if (image.bufferView === undefined) return {name: image.name ?? image.uri?.slice(0, 40), where: 'outside the file'};
    const view = g.bufferViews[image.bufferView], [kind, w, h] = pictureSize(bin.subarray(view.byteOffset ?? 0, (view.byteOffset ?? 0) + view.byteLength));
    return {name: image.name ?? '', kind, size: `${w}×${h}`, bytes: view.byteLength};
  });
  out.usable = true;
  const required = g.extensionsRequired ?? [];
  if (required.includes('EXT_meshopt_compression')) out.notes.push(`Compressed with meshopt. Before Blender, decode a copy: npx @gltf-transform/cli copy ${basename(file)} ${basename(file, '.glb')}-plain.glb`);
  if (required.includes('KHR_draco_mesh_compression')) out.notes.push('Compressed with Draco. Blender opens it; in Three.js set a DRACOLoader.');
  if (!required.includes('EXT_meshopt_compression') && required.includes('KHR_mesh_quantization')) out.notes.push('Quantised attributes. If an importer refuses it: npx @gltf-transform/cli dequantize in.glb out.glb');
  if (triangles > 100000) out.notes.push('A source mesh, too heavy for a page. Reduce it and bake its detail into textures.');
  if (noUV) out.notes.push(`${noUV} part(s) have no texture coordinates.`);
  if (!out.textures.length && !colours) out.notes.push('No textures and no vertex colours: shape only.');
  if (out.textures.some(t => t.where)) out.notes.push('Some textures are separate files. Keep them beside the model.');
  return out;
}

let bad = false; const all = [];
for (const file of files) {
  let r; try { r = inspect(file); } catch (e) { r = {file: basename(file), usable: false, notes: [e.message]}; }
  all.push(r); bad ||= !r.usable;
  if (args.includes('--json')) continue;
  console.log(`${r.usable ? 'OK ' : 'BAD'} ${r.file}  ${((r.bytes ?? 0) / 1e6).toFixed(2)} MB`);
  if (r.usable) {
    console.log(`    ${r.triangles.toLocaleString('en')} triangles, ${r.vertices.toLocaleString('en')} vertices, ${r.meshes} mesh(es), ${r.materials} material(s), ${r.bones} bones, ${r.clips.length} clip(s)`);
    for (const t of r.textures) console.log(`    texture ${t.name || '(no name)'}: ${t.where ?? `${t.kind} ${t.size}, ${(t.bytes / 1e6).toFixed(2)} MB`}`);
    if (r.extensions.length) console.log(`    extensions: ${r.extensions.join(', ')}`);
  }
  for (const n of r.notes) console.log(`    → ${n}`);
}
if (args.includes('--json')) console.log(JSON.stringify(all, null, 1));
process.exitCode = bad ? 1 : 0;
