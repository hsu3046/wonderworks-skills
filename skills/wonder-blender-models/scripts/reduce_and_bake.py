#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Turns a dense mesh into a light one with its own texture layout and bakes what was lost into pictures.

  1  joins the parts, turns the model to face -Y, stands it on the floor, scales it, removes crumbs
  2  reduces it to --near triangles; regions keep more of theirs
  3  unwraps it into few large charts; regions get more texture
  4  bakes colour, normals, shade, roughness and metal from the dense mesh; repairs missed and inverted texels
  5  makes the --far level from the near one, with its own small pictures

Writes near.glb, far.glb, model.blend and the pictures into --out. Pack the GLB files afterwards with pack_glb.mjs."""
import math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
try:
    import bmesh
    from mathutils.bvhtree import BVHTree
except ImportError:
    pass


def arguments():
    p = parser(__doc__, 'reduce_and_bake.py', 'raw.glb --out work --front=+x --height 1.75 --near 30000 --far 4000 --region head sphere:0,0,1.6,.2 1.8 2 --region hands mirror-sphere:.6,0,.9,.12 1.5 1.5')
    p.add_argument('model', help='the dense model')
    p.add_argument('--out', required=True, help='folder for the results')
    p.add_argument('--front', choices=FRONTS, default='-y', help=FRONT_HELP)
    p.add_argument('--height', type=float, default=0, help='height of the finished model in metres (default: keep)')
    p.add_argument('--near', type=int, default=30000, help='triangles of the near level (default 30000)')
    p.add_argument('--far', type=int, default=0, help='triangles of the far level, 0 = none (default)')
    p.add_argument('--region', nargs=4, action='append', default=[], metavar=('NAME', 'SHAPE', 'KEEP', 'TEXTURE'),
                   help=f'KEEP: 2 = twice the triangles an even reduction would leave here. TEXTURE: 2 = twice the texels per metre. SHAPE: {REGION_HELP}')
    p.add_argument('--one-chart', metavar='NAME', help='unwrap this region (a head) as one chart with a single cut down its back, so that no seam crosses the face')
    p.add_argument('--texture', type=int, default=2048)
    p.add_argument('--far-texture', type=int, default=512)
    p.add_argument('--angle', type=float, default=66, help='a chart ends where the surface turns more than this (degrees, default 66)')
    p.add_argument('--crumbs', type=float, default=1e-4, help='remove loose pieces below this share of the area (default 0.0001)')
    p.add_argument('--cage', type=float, default=0, help='rays start this far outside, as a share of the size (default: from the measured distance between the two surfaces)')
    p.add_argument('--reach', type=float, default=0, help='and search this far (default 2.6 x cage). Longer: fewer misses, more hits on the wrong layer')
    p.add_argument('--shade', type=int, default=24, help='samples for the baked shade (AO), 0 = none (default 24)')
    p.add_argument('--threads', type=int, default=0, help='processor threads, 0 = all')
    return parse(p)


def attribute_colour(o):
    c = o.data.color_attributes
    return c[0].name if len(c) else None


def unlit(o, what):
    """Lets every material of the dense mesh glow with one of its values, so that the bake holds no light."""
    missing = 0
    for m in o.data.materials:
        n, k = m.node_tree.nodes, m.node_tree.links
        out = next((x for x in n if x.type == 'OUTPUT_MATERIAL' and x.is_active_output), None) or n.new('ShaderNodeOutputMaterial')
        b = next((x for x in n if x.type == 'BSDF_PRINCIPLED'), None)
        e = n.get('glow') or n.new('ShaderNodeEmission')
        e.name = 'glow'
        for link in list(e.inputs['Color'].links):
            k.remove(link)
        e.inputs['Color'].default_value = (1, 1, 1, 1)
        s = b.inputs[{'color': 'Base Color', 'rough': 'Roughness', 'metal': 'Metallic'}[what]] if b and what != 'hit' else None
        if s and s.links:
            k.new(s.links[0].from_socket, e.inputs['Color'])
        elif s and what == 'color' and attribute_colour(o):
            a = n.new('ShaderNodeVertexColor')
            a.layer_name = attribute_colour(o)
            k.new(a.outputs['Color'], e.inputs['Color'])
        elif s:
            v = s.default_value
            e.inputs['Color'].default_value = tuple(v) if what == 'color' else (v, v, v, 1)
        elif what != 'hit':
            missing += 1
            e.inputs['Color'].default_value = (.5, .5, .5, 1)
        k.new(e.outputs[0], out.inputs['Surface'])
    if missing:
        say(f'NOTE {missing} material(s) without a Principled shader: {what} is plain grey there')


def lit(o):
    for m in o.data.materials:
        n = m.node_tree.nodes
        b, out = next((x for x in n if x.type == 'BSDF_PRINCIPLED'), None), next(x for x in n if x.type == 'OUTPUT_MATERIAL')
        m.node_tree.links.new((b or n.new('ShaderNodeBsdfPrincipled')).outputs[0], out.inputs['Surface'])


def collapse(o, target, zone=None):
    """Edge collapse down to a number of triangles, on the whole mesh or on the vertices of one zone."""
    n = len(o.data.polygons)
    if zone is None:
        if n > target:
            m = o.modifiers.new('reduce', 'DECIMATE')
            m.ratio, m.use_collapse_triangulate = target / n, True
            pick(o)
            bpy.ops.object.modifier_apply(modifier='reduce')
        return
    inside = zone[triangles(o.data)[0]].all(1).sum()
    if inside <= target:
        return
    select_vertices(o.data, zone)
    pick(o)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.decimate(ratio=float(target / inside))
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.object.mode_set(mode='OBJECT')


def zones(o, regions):
    """The region number of every vertex, 0 for the rest. A later region wins."""
    v, z = coords(o), np.zeros(len(o.data.vertices), int)
    for i, (_, shape, _, _) in enumerate(regions):
        z[region(shape, v, o, .01) > .5] = i + 1
    return z


def reduce(o, target, regions):
    """Every region gets KEEP times the triangles that an even reduction would have left it."""
    with quiet():
        if regions and len(o.data.polygons) > target:
            even = o.copy()
            even.data = o.data.copy()
            bpy.context.scene.collection.objects.link(even)
            collapse(even, target)
            z = zones(even, regions)[triangles(even.data)[0]].max(1)
            share = np.bincount(z, minlength=len(regions) + 1) * np.array([1] + [r[2] for r in regions])
            old = even.data
            bpy.data.objects.remove(even)
            bpy.data.meshes.remove(old)
            goal = share / share.sum() * target * 1.12
            for i in np.argsort(-goal):
                collapse(o, int(goal[i]), zones(o, regions) == i)
        collapse(o, target)                          # also melts the dense rings between the regions
        pick(o)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.dissolve_degenerate(threshold=max(o.dimensions) * 1e-6)
        bpy.ops.mesh.quads_convert_to_tris()
        bpy.ops.mesh.delete_loose()
        bpy.ops.object.mode_set(mode='OBJECT')
        o.data.validate()
        bpy.ops.object.shade_smooth()


def cut_open(o, chosen):
    """Edges that open a cap of faces like a hood: its rim, and one line from the rim over the back to the crown."""
    import heapq
    me = o.data
    t, _ = triangles(me)
    v = coords(o)
    e, count, side = edges_of(t)
    inside = np.zeros(len(e), int)
    np.add.at(inside, side[chosen].ravel(), 1)
    rim = np.nonzero((inside == 1) & (count > 1))[0]
    if not len(rim):
        return []
    rv = np.unique(e[rim])
    used = np.unique(t[chosen])
    top = used[v[used, 2].argmax()]
    start = rv[(v[rv, 1] - np.abs(v[rv, 0]) * 2).argmax()]
    middle, size = v[used].mean(0), np.ptp(v[used], axis=0).max()
    near = [[] for _ in range(len(v))]
    for i in np.nonzero(inside == 2)[0]:
        a, b = e[i]
        q = (v[a] + v[b]) / 2 - middle
        c = np.linalg.norm(v[a] - v[b]) * (1 + 12 * abs(q[0]) / size + 6 * max(0, -q[1]) / size)
        near[a].append((b, c, i))
        near[b].append((a, c, i))
    far, back, heap = {start: 0}, {}, [(0, start)]
    while heap:
        d, a = heapq.heappop(heap)
        if a == top:
            break
        if d > far[a]:
            continue
        for b, c, i in near[a]:
            if d + c < far.get(b, 1e9):
                far[b], back[b] = d + c, (a, i)
                heapq.heappush(heap, (d + c, b))
    line, a = [], top
    while a in back:
        a, i = back[a]
        line.append(i)
    return [tuple(int(q) for q in e[i]) for i in [*rim, *line]]


def largest_patch(t, chosen):
    """Faces of the largest connected part of a selection."""
    ids = np.nonzero(chosen)[0]
    lab = labels(t.max() + 1, np.r_[t[ids, 0], t[ids, 1]], np.r_[t[ids, 1], t[ids, 2]])[t[ids, 0]]
    out = np.zeros(len(t), bool)
    out[ids[lab == np.bincount(lab).argmax()]] = True
    return out


def select_vertices(me, chosen, faces=None):
    me.vertices.foreach_set('select', chosen)
    me.edges.foreach_set('select', chosen[get(me.edges, 'vertices', 2, np.int32)].all(1))
    me.polygons.foreach_set('select', chosen[triangles(me)[0]].all(1) if faces is None else faces)
    me.update()


def select_faces(me, chosen):
    v = np.zeros(len(me.vertices), bool)
    v[triangles(me)[0][chosen]] = True
    select_vertices(me, v, chosen)


def smoothed(o, steps):
    """The shape without its small bumps: charts then follow the form and not every wrinkle."""
    v, e = coords(o).astype(np.float64), edges_of(triangles(o.data)[0])[0]
    n = np.bincount(e.ravel(), minlength=len(v)).clip(1)[:, None]
    for _ in range(steps):
        s = np.stack([np.bincount(e[:, 0], weights=v[e[:, 1], k], minlength=len(v)) + np.bincount(e[:, 1], weights=v[e[:, 0], k], minlength=len(v)) for k in range(3)], 1)
        v = v * .4 + s / n * .6
    return v.astype(np.float32)


def absorb(chart, t, area, rest):
    """Gives charts below a thousandth of the surface to the neighbour with the longest common border."""
    e, _, side = edges_of(t)
    chart, limit = chart.copy(), area.sum() * .001
    for _ in range(8):
        lo, hi = np.full(len(e), chart.max() + 1), np.full(len(e), -1)
        np.minimum.at(lo, side.ravel(), np.repeat(chart, 3))
        np.maximum.at(hi, side.ravel(), np.repeat(chart, 3))
        free = np.ones(len(e), bool)
        free[side[~rest].ravel()] = False            # never into the chart that was made by hand
        size, near = np.bincount(chart, weights=area), {}
        for a, b in np.stack([lo, hi], 1)[free & (lo != hi)].tolist():
            for x, y in ((a, b), (b, a)):
                near.setdefault(x, {}).setdefault(y, 0)
                near[x][y] += 1
        to, moved = np.arange(len(size)), 0
        for c in np.argsort(size).tolist():
            if 0 < size[c] < limit and c in near and to[c] == c:
                n = max(near[c], key=near[c].get)
                if to[n] == n:
                    to[c], moved = n, moved + 1
                    size[n] += size[c]
        chart = to[chart]
        if not moved:
            break
    return np.unique(chart, return_inverse=True)[1].ravel()


def write_uv(me, l, u):
    flat = np.empty((len(me.loops), 2), np.float32)
    flat[l.ravel()] = u.reshape(-1, 2)
    me.uv_layers.active.data.foreach_set('uv', flat.ravel())


def flat_out(me, t, chart, faces):
    """Unwraps these faces; the borders between charts are the cuts."""
    e, _, side = edges_of(t)
    lo, hi = np.full(len(e), chart.max() + 1), np.full(len(e), -1)
    np.minimum.at(lo, side.ravel(), np.repeat(chart, 3))
    np.maximum.at(hi, side.ravel(), np.repeat(chart, 3))
    border = {tuple(q) for q in e[lo != hi].tolist()}
    me.edges.foreach_set('use_seam', [tuple(sorted(q.vertices)) in border for q in me.edges])
    select_faces(me, faces)
    with quiet():
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', margin=0, iterations=30)
        bpy.ops.object.mode_set(mode='OBJECT')


def faulty(u, chart, area, cell=160):
    """Charts that are folded, lie over themselves, or are crushed in places: one answer for each chart."""
    n, turn = chart.max() + 1, area2(u)
    s = lambda q: np.bincount(chart, weights=q, minlength=n)
    way = np.sign(s(turn))[chart]
    folded = s(area * (turn * way <= 0)) / s(area)
    dense = np.abs(turn) / area.clip(1e-12)
    order = np.lexsort((dense, chart))                    # middle density of every chart, by area
    run = np.cumsum(area[order]) - np.r_[0, np.cumsum(s(area))][chart[order]]
    first = np.nonzero(run >= s(area)[chart[order]] / 2)[0]
    c, i = np.unique(chart[order][first], return_index=True)
    middle = np.ones(n)
    middle[c] = dense[order][first][i]
    crushed = s(area * ((dense < middle[chart] / 6) | (dense > middle[chart] * 6))) / s(area)
    lo, hi = np.full((n, 2), np.inf), np.full((n, 2), -np.inf)
    np.minimum.at(lo, chart, u.min(1))
    np.maximum.at(hi, chart, u.max(1))
    k = math.ceil(math.sqrt(n))
    size, place = k * cell, np.stack([chart % k, chart // k], 1) * cell + 4.0137
    q = (u - lo[chart][:, None]) / (hi - lo).max(1).clip(1e-12)[chart][:, None, None] * (cell - 8) + place[:, None]
    hits = np.zeros(size * size, int)
    for _, x, y, _ in raster(q, size):
        hits += np.bincount(y * size + x, minlength=size * size)
    hits = hits.reshape(k, cell, k, cell).transpose(0, 2, 1, 3).reshape(k * k, -1)[:n]
    return (folded > .02) | (crushed > .06) | ((hits > 1).sum(1) > .02 * (hits > 0).sum(1).clip(1))


def unwrap(o, regions, size, angle, one):
    me = o.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name='UVMap')
    bpy.context.scene.tool_settings.use_uv_select_sync = False
    pick(o)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_mode(type='FACE')
    bpy.ops.object.mode_set(mode='OBJECT')
    t, l = triangles(me)
    if len(t) != len(me.polygons):
        die('the reduced mesh still has faces with more than three corners.')
    rest = np.ones(len(t), bool)
    if one:
        shape = next((r[1] for r in regions if r[0] == one), None) or die(f'--one-chart {one}: no --region with that name.')
        cap = largest_patch(t, region(shape, coords(o)[t].mean(1), None if not shape.startswith('group') else o) > .5)
        cut = set(cut_open(o, cap))
        for e in me.edges:
            e.use_seam = tuple(sorted(e.vertices)) in cut
        select_faces(me, cap)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', margin=0, iterations=60)
        bpy.ops.object.mode_set(mode='OBJECT')
        u = uvs(me, l)[cap]
        a2, a3 = area2(u), area3(coords(o)[t[cap]])
        folded = a3[a2 * np.sign(a2.sum()) <= 0].sum() / a3.sum()
        hits = np.zeros(512 * 512, int)
        lo, hi = u.min((0, 1)), u.max((0, 1))
        for _, x, y, _ in raster((u - lo) / (hi - lo).max() * 512 + .0137, 512):
            hits += np.bincount(y * 512 + x, minlength=512 * 512)
        twice = (hits > 1).sum() / max(1, (hits > 0).sum())
        say(f'  one chart for {one}: {cap.sum():,} faces, folded {folded:.1%}, overlapping {twice:.1%}')
        if folded > .02 or twice > .02:
            say('  -> not flat enough, unwrapped like the rest. Make the region smaller, or cut ears and hair off first.')
        else:
            rest = ~cap
    true = coords(o)
    me.vertices.foreach_set('co', smoothed(o, 12).ravel())
    select_faces(me, rest)
    with quiet():
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0, area_weight=.6, correct_aspect=False, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    me.vertices.foreach_set('co', true.ravel())
    me.update()
    # Those charts come from a softened copy. Lay each one out again with the true shape and keep the result where it is clean.
    before, part = uvs(me, l), chart_of_faces(me)
    if one and not rest.all():
        part[~rest] = part.max() + 1
    area = area3(true[t])
    chart = absorb(part, t, area, rest)
    whole, after, todo, failed = chart.max() + 1, before.copy(), rest.copy(), 0
    for turn in range(2):
        flat_out(me, t, chart, todo)
        now = uvs(me, l)
        bad = faulty(now, chart, area)[chart] & todo
        after[todo & ~bad] = now[todo & ~bad]
        if not bad.any():
            break
        failed = len(np.unique(chart[bad]))
        # A chart that will not lie flat (a sleeve that closes on itself) goes back to the charts it was made of.
        chart, todo = np.where(bad, chart.max() + 1 + part, chart), bad
        chart = np.unique(chart, return_inverse=True)[1].ravel()
    write_uv(me, l, after)
    say(f'  {part.max() + 1} raw charts, {whole} after giving crumbs to a neighbour; {failed} of them did not lie flat and went back to their raw charts')
    # Same texels per metre everywhere, then more where a region asks for it.
    chart, u, v = chart_of_faces(me), uvs(me, l), coords(o)
    if one and not rest.all():
        chart[~rest] = chart.max() + 1
    n = chart.max() + 1
    a2, a3 = np.abs(area2(u)), area3(v[t])
    more = np.ones(len(t))
    for _, shape, _, k in regions:
        more = np.maximum(more, 1 + (k - 1) * region(shape, v, o)[t].mean(1)) if k >= 1 else np.where(region(shape, v, o)[t].mean(1) > .5, k, more)
    s = lambda q: np.bincount(chart, weights=q, minlength=n)
    scale = np.sqrt(s(a3) / np.maximum(s(a2), 1e-12)) * s(more * a3) / np.maximum(s(a3), 1e-12)
    u = u * scale[chart][:, None, None]
    write_uv(me, l, u / u.max())
    # No packing method is the best for every set of charts: try some and keep the fullest square.
    start, best, tries = uvs(me, l), (0, None), []
    for turn, outline in (('ANY', 'CONCAVE'), ('AXIS_ALIGNED', 'CONVEX')):
        write_uv(me, l, start)
        with quiet():
            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.select_all(action='SELECT')
            bpy.ops.uv.pack_islands(rotate=True, rotate_method=turn, scale=True, margin_method='FRACTION', margin=(3 if size > 1500 else 2) / size, shape_method=outline)
            bpy.ops.object.mode_set(mode='OBJECT')
        u = uvs(me, l)
        full = np.abs(area2(u)).sum()
        tries.append(f'{full:.0%}')
        if full > best[0] and u.min() > -.001 and u.max() < 1.001:
            best = full, u
    if best[1] is None:
        die('packing the charts failed; try a larger --texture.')
    u = best[1]
    write_uv(me, l, u)
    a2 = np.abs(area2(u))
    dense = np.sqrt(a2 / a3.clip(1e-12)) * size
    poor = a3[dense < math.sqrt(a2.sum() / a3.sum()) * size / 3].sum() / a3.sum()
    say(f'  layout: {n} charts, {a2.sum():.0%} of the square filled (tries: {', '.join(tries)}), {math.sqrt(a2.sum() / a3.sum()) * size:.0f} texels per metre on average; {poor:.1%} of the surface has less than a third of that' + ('  NOTE look at the uv row of turnaround.py' if poor > .01 and not any(k < 1 for *_, k in regions) else ''))
    for name, shape, _, _ in regions:
        w = region(shape, v, o)[t].mean(1) > .5
        if w.any():
            say(f'  region {name}: {w.sum():,} triangles, {math.sqrt(a2[w].sum() / a3[w].sum()) * size:.0f} texels per metre')
        else:
            say(f'NOTE region {name} touches nothing. Its numbers are metres of the FINISHED model: check against the size printed above.')


def bake(high, low, size, folder, a, gap):
    scene, me = bpy.context.scene, low.data
    scene.render.engine = 'CYCLES'
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = 'CPU', 1, False
    if a.threads:
        scene.render.threads_mode, scene.render.threads = 'FIXED', a.threads
    b, big = scene.render.bake, max(high.dimensions)
    b.use_selected_to_active, b.use_clear, b.margin = True, True, 0
    b.cage_extrusion = a.cage * big if a.cage else min(max(gap * 1.5, .0015 * big), .04 * big)
    b.max_ray_distance = a.reach * big if a.reach else b.cage_extrusion * 2.6
    say(f'  rays start {b.cage_extrusion * 1000:.1f} mm outside and search {b.max_ray_distance * 1000:.1f} mm')
    m = bpy.data.materials.new('target')
    m.use_nodes = True
    me.materials.clear()
    me.materials.append(m)
    node = m.node_tree.nodes.new('ShaderNodeTexImage')
    m.node_tree.nodes.active = node

    def run(kind, side, colour=False, samples=1):
        im = bpy.data.images.new('bake', side, side, alpha=False, float_buffer=True)
        im.colorspace_settings.name = 'Linear Rec.709' if colour else 'Non-Color'
        node.image, scene.cycles.samples = im, samples
        pick(low, high)
        with quiet():
            bpy.ops.object.bake(type=kind, normal_space='TANGENT') if kind == 'NORMAL' else bpy.ops.object.bake(type=kind)
        p = pixels(im)[..., :3]
        bpy.data.images.remove(im)
        return p
    t, l = triangles(me)
    chart = np.zeros((size, size), bool)
    for _, x, y, _ in raster(uvs(me, l) * size, size):
        chart[y, x] = True
    unlit(high, 'hit')
    hit = run('EMIT', size)[..., 0] > .5
    say(f'  rays that found nothing: {(chart & ~hit).sum() / max(1, chart.sum()):.2%} of the texels (filled from their neighbours)')
    known, out = chart & hit, {}
    unlit(high, 'color')
    c = run('EMIT', size, True).clip(0, 1)
    out['color'] = np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-8) ** (1 / 2.4) - .055)
    pair = []
    for what in ('rough', 'metal'):
        unlit(high, what)
        pair.append(run('EMIT', size)[..., :1].clip(0, 1))
    lit(high)
    n = run('NORMAL', size)
    d = n * 2 - 1
    wrong = known & ((d[..., 2] < .3) | (np.linalg.norm(d, axis=2) < .5))
    n[wrong] = (.5, .5, 1)
    say(f'  normals that pointed into the surface: {wrong.sum() / max(1, known.sum()):.2%} (made flat)')
    out['normal'] = n
    ao = np.ones((size, size, 1), np.float32)
    if a.shade:
        half = max(256, size // 2)
        world = scene.world or bpy.data.worlds.new('w')
        scene.world = world
        world.light_settings.distance = big * .12
        q, k = run('AO', half, samples=a.shade)[..., :1].clip(0, 1), known.reshape(half, size // half, half, size // half).all((1, 3))
        q = flood(q, k)
        p = np.pad(q, ((1, 1), (1, 1), (0, 0)), 'edge')
        q = sum(np.roll(p, s, (0, 1)) for s in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)))[1:-1, 1:-1] / 9
        ao = np.repeat(np.repeat(q, size // half, 0), size // half, 1)
        say(f'  shade: {np.percentile(ao[known], 5):.2f} / {np.percentile(ao[known], 50):.2f} (darkest 5 % / middle)')
    out['orm'] = np.concatenate([ao, *pair], 2)
    pictures = {}
    for name, p in out.items():
        pictures[name] = save_picture(flood(p, known), os.path.join(folder, f'{low.name}-{name}.png'), name != 'color')
    me.materials.clear()
    me.materials.append(surface(low.name, pictures))
    bpy.data.materials.remove(m)


def difference(high, low):
    """Distance from points of the dense surface to the light one."""
    v = coords(high)
    v = v[np.linspace(0, len(v) - 1, min(20000, len(v))).astype(int)]
    lv, (lt, _) = coords(low), triangles(low.data)
    tree = BVHTree.FromPolygons(lv.tolist(), lt.tolist())
    d = np.array([tree.find_nearest(p)[3] for p in v.tolist()])
    say(f'  distance to the dense surface: mean {d.mean() * 1000:.2f} mm, 95 % below {np.percentile(d, 95) * 1000:.2f} mm, worst {d.max() * 1000:.1f} mm')
    return float(np.percentile(d, 99))


def main():
    a, t0 = arguments(), time.time()
    try:
        regions = [(n, s, float(k), float(x)) for n, s, k, x in a.region]
    except ValueError:
        die('--region NAME SHAPE KEEP TEXTURE: KEEP and TEXTURE are numbers, for example --region head sphere:0,0,1.6,.2 1.8 2')
    meshes = load(a.model)
    out = os.path.abspath(os.path.expanduser(a.out))
    os.makedirs(out, exist_ok=True)
    for f in ('near.glb', 'far.glb', 'model.blend'):
        output(os.path.join(out, f), a.model)
    high = join(meshes, 'dense')
    if not any(high.data.materials):
        high.data.materials.clear()
        high.data.materials.append(surface('plain', {}))
    for m in high.data.materials:
        m.use_nodes = True
    scale = upright(high, a.front, a.height)
    v, (t, _) = coords(high), triangles(high.data)
    size = v.max(0) - v.min(0)
    say(f'DENSE {len(t):,} triangles; finished size {size[0]:.3f} x {size[1]:.3f} x {size[2]:.3f} m (scaled by {scale:.4g}), faces -Y, stands on z = 0')
    # Crumbs, and one closed surface instead of one split along the old texture seams.
    joined, first = weld(v, size.max() * 2e-6)
    e = edges_of(joined[t])[0]
    piece = labels(len(first), e[:, 0], e[:, 1])[joined[t[:, 0]]]
    share = np.bincount(piece, weights=area3(v[t]))
    small = share < share.sum() * a.crumbs
    for o in list(bpy.data.objects):
        if o is not high:
            bpy.data.objects.remove(o)
    low = high.copy()
    low.data = high.data.copy()
    bpy.context.scene.collection.objects.link(low)
    if small.any():
        triangles(low.data)
        gone = np.zeros(len(low.data.polygons), bool)
        gone[get(low.data.loop_triangles, 'polygon_index', 1, np.int32)[small[piece]]] = True
        bm = bmesh.new()
        bm.from_mesh(low.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(gone)[0]], context='FACES')
        bm.to_mesh(low.data)
        bm.free()
    say(f'  {len(share)} piece(s), {small.sum()} crumb(s) removed')
    pick(low)
    with quiet():
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.remove_doubles(threshold=float(size.max()) * 2e-6)
        bpy.ops.mesh.quads_convert_to_tris()
        bpy.ops.object.mode_set(mode='OBJECT')
    low.data.materials.clear()
    for c in list(low.data.color_attributes):
        low.data.color_attributes.remove(c)
    low.name = low.data.name = 'near'
    for o, target, side in ((low, a.near, a.texture), (None, a.far, a.far_texture)):
        if not target:
            continue
        if o is None:
            o = low.copy()
            o.data = low.data.copy()
            o.name = o.data.name = 'far'
            bpy.context.scene.collection.objects.link(o)
        reduce(o, target, regions)
        say(f'{o.name.upper()} {len(o.data.polygons):,} triangles, {len(o.data.vertices):,} vertices')
        gap = difference(high, o)
        unwrap(o, regions, side, a.angle, a.one_chart)
        for x in bpy.data.objects:
            x.hide_render = x not in (o, high)
        bake(high, o, side, out, a, gap)
        say(f'  {o.name}.glb {export(os.path.join(out, o.name + ".glb"), o) / 1e6:.2f} MB before packing; {time.time() - t0:.0f} s')
    old = high.data
    bpy.data.objects.remove(high)
    bpy.data.meshes.remove(old)
    for x in bpy.data.objects:
        x.hide_render = False
    with quiet():
        bpy.context.preferences.filepaths.save_version = 0
        for _ in range(3):
            bpy.ops.outliner.orphans_purge(do_recursive=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'model.blend'))
    say(f'wrote {out}: ' + ', '.join(sorted(os.listdir(out))))


main()
