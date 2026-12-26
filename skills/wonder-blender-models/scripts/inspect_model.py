#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Measures a model and lists what is worth fixing: size, triangles, pieces, holes, flipped faces, texture layout,
textures, bones and weights. Changes nothing. Every "FIX" line says what to do."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

SIZE = 1024   # texture layout is measured on a grid of this size


def arguments():
    p = parser(__doc__, 'inspect_model.py', 'raw.glb --triangles 40000 --json report.json')
    p.add_argument('model', help='glb, gltf, blend, fbx, obj, ply or stl')
    p.add_argument('--triangles', type=int, default=40000, help='budget; more than this is reported (default 40000)')
    p.add_argument('--memory', type=float, default=64, help='budget for all textures on the graphics card in MB (default 64)')
    p.add_argument('--json', help='also write all numbers to this file')
    return parse(p)


def shape(o):
    v, me = coords(o, True), o.data
    t, _ = triangles(me)
    size = float((v.max(0) - v.min(0)).max()) or 1
    inv, first = weld(v, size * 2e-6)
    w, wt = v[first].astype(np.float64), inv[t]
    keep = (wt[:, 0] != wt[:, 1]) & (wt[:, 1] != wt[:, 2]) & (wt[:, 2] != wt[:, 0])
    flat = int((~keep).sum())
    wt = wt[keep]
    r = dict(name=o.name, triangles=len(t), vertices=len(v), joined_vertices=len(w), collapsed_faces=flat, low=[float(x) for x in v.min(0)], high=[float(x) for x in v.max(0)])
    if not len(wt):
        return r
    area = area3(w[wt])
    r['needle_faces'] = int((area < (size * 1e-6) ** 2).sum())
    e, count, _ = edges_of(wt)
    lab = labels(len(w), e[:, 0], e[:, 1])
    part = np.bincount(lab[wt[:, 0]], weights=area)
    r.update(pieces=int((part > 0).sum()), largest_piece=float(part.max() / part.sum()), crumbs=int(((part > 0) & (part < part.sum() * 1e-4)).sum()),
             open_edges=int((count == 1).sum()), crowded_edges=int((count > 2).sum()))
    # Two faces that share an edge must run along it in opposite directions.
    d = np.concatenate([wt[:, [0, 1]], wt[:, [1, 2]], wt[:, [2, 0]]])
    r['flipped_edges'] = int((np.unique(d[:, 0] * len(w) + d[:, 1], return_counts=True)[1] > 1).sum())
    c = w[wt] - w.mean(0)
    r['volume'] = float((c[:, 0] * np.cross(c[:, 1], c[:, 2])).sum() / 6)
    s = np.sort(wt, 1)
    r['double_faces'] = len(s) - len(np.unique(s, axis=0))
    return r


def layout(o):
    me = o.data
    t, l = triangles(me)
    u = uvs(me, l)
    if u is None:
        return None
    a2, a3 = np.abs(area2(u)), area3(coords(o, True)[t])
    good = (a2 > 1e-12) & (a3 > 1e-12)
    hits = np.zeros(SIZE * SIZE, np.int32)
    # The small odd shift keeps edges of a rounded layout from running exactly through pixel centres.
    for _, x, y, _ in raster(u * SIZE + (.0137, .0271), SIZE):
        hits += np.bincount(y * SIZE + x, minlength=SIZE * SIZE).astype(np.int32)
    # Charts: corners that share both a vertex and a texture position.
    key = np.concatenate([t.reshape(-1, 1), np.round(u.reshape(-1, 2) * 16384)], 1).astype(np.int64)
    corner = np.unique(key, axis=0, return_inverse=True)[1].ravel().reshape(-1, 3)
    lab = labels(corner.max() + 1, np.r_[corner[:, 0], corner[:, 1]], np.r_[corner[:, 1], corner[:, 2]])
    chart = np.bincount(lab[corner[:, 0]], weights=a2)
    r = dict(charts=len(chart), tiny_charts=int((chart * SIZE * SIZE < 16).sum()), covered=float((hits > 0).mean()), overlap=float((hits > 1).sum() / max(1, (hits > 0).sum())),
             outside=float(((u < -1e-4) | (u > 1.0001)).any((1, 2)).mean()), mirrored=float((area2(u) < 0).mean()), no_area=float((~good).mean()))
    if good.any():
        k, w = np.sqrt(a2[good] / a3[good]), a3[good]
        i = np.argsort(k)
        cut = np.cumsum(w[i]) / w.sum()
        q = [float(k[i][np.searchsorted(cut, f).clip(0, len(i) - 1)]) for f in (.05, .5, .95)]
        # Stretch: ratio of the two singular values of the map from the surface to the texture.
        p, uu = coords(o, True)[t][good].astype(np.float64), u[good].astype(np.float64)
        e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
        x = np.linalg.norm(e1, axis=1)
        ex = e1 / x[:, None]
        px = (e2 * ex).sum(1)
        py = np.linalg.norm(e2 - px[:, None] * ex, axis=1).clip(1e-12)
        a, b = (uu[:, 1] - uu[:, 0]) / x[:, None], None
        b = (uu[:, 2] - uu[:, 0] - px[:, None] * a) / py[:, None]
        s, dt = (a * a).sum(1) + (b * b).sum(1), np.abs(cross2(a, b))
        root = np.sqrt((s * s - 4 * dt * dt).clip(0))
        ratio = np.sqrt((s + root) / (s - root).clip(1e-12))
        r.update(density=q, stretched=float(w[ratio > 2].sum() / w.sum()))
    return r


def used_images(o):
    out = {}
    for m in o.data.materials:
        for n in (m.node_tree.nodes if m and m.node_tree else []):
            if n.type == 'TEX_IMAGE' and n.image:
                out[n.image.name] = n.image
    return out


def weights(o):
    rig = next((m.object for m in o.modifiers if m.type == 'ARMATURE' and m.object), None)
    if not rig:
        return None
    bones = {b.name for b in rig.data.bones}
    groups = {g.index: g.name for g in o.vertex_groups if g.name in bones}
    count, total, used = [], [], set()
    for v in o.data.vertices:
        w = [(g.group, g.weight) for g in v.groups if g.group in groups and g.weight > 1e-4]
        count.append(len(w))
        total.append(sum(x for _, x in w))
        used.update(g for g, _ in w)
    c, t = np.array(count), np.array(total)
    return dict(armature=rig.name, bones=len(bones), moving_bones=len(used), idle_bones=sorted(bones - {groups[g] for g in used})[:20], most_weights=int(c.max()), mean_weights=float(c.mean()),
                free_vertices=int((c == 0).sum()), over_four=int((c > 4).sum()), not_one=int((np.abs(t[c > 0] - 1) > .02).sum()))


def main():
    a = arguments()
    meshes = load(a.model)
    if a.json:
        a.json = output(a.json, a.model)
    fix, rows, images = [], [], {}
    for o in meshes:
        r = shape(o)
        r.update(uv=layout(o), rig=weights(o), materials=[m.name for m in o.data.materials if m])
        images.update(used_images(o))
        rows.append(r)
    total = sum(r['triangles'] for r in rows)
    lo, hi = np.min([r['low'] for r in rows], 0), np.max([r['high'] for r in rows], 0)
    size = hi - lo
    say(f'FILE {os.path.basename(a.model)}  {os.path.getsize(a.model) / 1e6:.2f} MB')
    say(f'ALL  {len(rows)} mesh object(s), {total:,} triangles, {sum(r["vertices"] for r in rows):,} vertices')
    say(f'SIZE {size[0]:.3f} wide (X) x {size[1]:.3f} deep (Y) x {size[2]:.3f} high (Z) m; lowest point z = {lo[2]:.3f}; centre x = {(lo[0] + hi[0]) / 2:.3f}, y = {(lo[1] + hi[1]) / 2:.3f}')
    if total > a.triangles:
        fix.append(f'{total:,} triangles against a budget of {a.triangles:,}: reduce_and_bake.py')
    if abs(lo[2]) > size[2] * .02:
        fix.append('the model does not stand on z = 0: move it, so that the program can place it by its feet')
    for r in rows:
        n = r['name']
        if len(rows) <= 30:
            say(f'\nMESH {n}: {r["triangles"]:,} triangles, {r["vertices"]:,} vertices ({r["joined_vertices"]:,} after joining equal points), materials {r["materials"] or "none"}')
        if 'pieces' in r:
            if len(rows) <= 30:
                say(f'  surface: {r["pieces"]} piece(s), largest {r["largest_piece"]:.1%} of the area, {r["crumbs"]} crumb(s); {r["open_edges"]} open, {r["crowded_edges"]} crowded, {r["flipped_edges"]} flipped edge(s); '
                    f'{r["collapsed_faces"] + r["needle_faces"]} face(s) without area, {r["double_faces"]} double')
            if r['volume'] < 0 and r['open_edges'] < r['triangles'] * .02:
                fix.append(f'{n}: inside out (negative volume): recalculate normals outside')
            elif r['flipped_edges'] > max(20, r['triangles'] * .001):
                fix.append(f'{n}: {r["flipped_edges"]} edges where neighbours face opposite ways: recalculate normals, then look at the wire and backlight rows of turnaround.py')
            if r['crumbs']:
                fix.append(f'{n}: {r["crumbs"]} loose crumb(s) below 0.01 % of the area: remove before reducing, they eat triangles and texture (reduce_and_bake.py --crumbs)')
            if r['crowded_edges'] > 0:
                fix.append(f'{n}: {r["crowded_edges"]} edge(s) with three or more faces: bone heat may fail here; rig_humanoid.py falls back to a closed proxy')
        u = r['uv']
        if u is None:
            if r['materials']:
                fix.append(f'{n}: no texture coordinates')
        else:
            if len(rows) <= 30:
                say(f'  layout: {u["charts"]} chart(s), {u["tiny_charts"]} below 16 texels at {SIZE}; {u["covered"]:.0%} of the square used, {u["overlap"]:.1%} of that more than once; {u["outside"]:.1%} of faces outside 0..1')
                if 'density' in u:
                    q = u['density']
                    say(f'  detail: texels per metre at {SIZE} px: {q[0] * SIZE:.0f} / {q[1] * SIZE:.0f} / {q[2] * SIZE:.0f} (5 % / middle / 95 % of the area); {u["stretched"]:.1%} of the area stretched more than 2:1')
            if u['charts'] > max(300, r['triangles'] / 60):
                fix.append(f'{n}: {u["charts"]} charts: texture is wasted on borders and seams show from afar; unwrap again (reduce_and_bake.py)')
            if u['covered'] < .35 and u['outside'] == 0:
                fix.append(f'{n}: only {u["covered"]:.0%} of the texture square is used: pack the charts again')
            if u['overlap'] > .02:
                fix.append(f'{n}: {u["overlap"]:.0%} of the layout overlaps: fine for mirrored or repeating textures, wrong for baking')
            if u.get('stretched', 0) > .1:
                fix.append(f'{n}: {u["stretched"]:.0%} of the area is stretched more than 2:1')
        w = r['rig']
        if w:
            say(f'  rig: {w["bones"]} bones, {w["moving_bones"]} move this mesh; weights per vertex {w["mean_weights"]:.1f} on average, {w["most_weights"]} at most; {w["free_vertices"]} vertices without a bone')
            if w['free_vertices']:
                fix.append(f'{n}: {w["free_vertices"]} vertices follow no bone and will stay behind')
            if w['over_four']:
                fix.append(f'{n}: {w["over_four"]} vertices have more than four weights; glTF viewers keep four')
            if w['not_one']:
                fix.append(f'{n}: weights of {w["not_one"]} vertices do not add up to 1')
    memory, seen = 0, {}
    if images:
        say('')
    for name, im in sorted(images.items()):
        mb = im.size[0] * im.size[1] * 4 * 4 / 3 / 1e6
        memory += mb
        say(f'IMAGE {name}: {im.size[0]} x {im.size[1]}, {im.colorspace_settings.name}, {len(im.packed_file.data) / 1024 if im.packed_file else 0:.0f} KB in the file, {mb:.0f} MB on the graphics card')
        if im.packed_file:
            seen.setdefault(bytes(im.packed_file.data[:4096]) + str(len(im.packed_file.data)).encode(), []).append(name)
    if memory > a.memory:
        fix.append(f'textures take {memory:.0f} MB on the graphics card against a budget of {a.memory:.0f} MB; file size does not show this. Halve the side to quarter it')
    for same in seen.values():
        if len(same) > 1:
            fix.append(f'the same picture is stored {len(same)} times: {", ".join(same)}')
    if size.max() > 50 or size.max() < .02:
        fix.append(f'{size.max():.3g} m across: check the unit')
    say(f'\n{len(fix)} thing(s) worth fixing')
    for f in fix:
        say('FIX', f)
    if a.json:
        json.dump(dict(objects=rows, triangles=total, texture_memory_mb=memory, fix=fix), open(a.json, 'w'), indent=1)
        say('wrote', a.json)


main()
