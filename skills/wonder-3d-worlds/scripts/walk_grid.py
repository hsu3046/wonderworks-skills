#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Find where a visitor can stand, and prove that every stop of the route can be reached from the first one.

blender --background --python walk_grid.py -- --in place.glb --out walk.json --route "0,-6; 0,-3; -3,1"

Points are Blender metres (x to the right, y away). The JSON uses three.js axes: x, and z = -y.
Tested with Blender 5.2.2 LTS.
"""
import argparse, base64, fnmatch, json, math, os, sys

try:
    import bpy
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
except ImportError:
    sys.exit('Run this inside Blender: blender --background --python walk_grid.py -- --in place.glb --out walk.json --route "0,0; 4,2"')


def main():
    p = argparse.ArgumentParser(prog='blender --background --python walk_grid.py --', formatter_class=argparse.ArgumentDefaultsHelpFormatter,
                                description='Ray-cast the floor, keep what a body fits on, flood from the first point.',
                                epilog='example: ... -- --in place.glb --out walk.json --route "0,-6; 0,-3; -3,1" --ignore "water*,leaf*" --step 0.2')
    p.add_argument('--in', dest='source', required=True, help='.blend, .glb or .gltf')
    p.add_argument('--out', required=True, help='.json to write; a picture for you gets the same name')
    p.add_argument('--route', required=True, help='"x,y; x,y; ...": the first is where the visitor appears')
    p.add_argument('--cell', type=float, default=.2, help='metres')
    p.add_argument('--headroom', type=float, default=1.95)
    p.add_argument('--radius', type=float, default=.22, help='half the width of the body')
    p.add_argument('--step', type=float, default=.2, help='highest step between two cells')
    p.add_argument('--slope', type=float, default=40, help='steepest floor in degrees')
    p.add_argument('--ignore', default='', help='name patterns of objects that neither carry nor stop a visitor')
    p.add_argument('--no-floor', default='', help='name patterns of objects that stop a visitor but may not be stood on, such as water or tables')
    o = p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if not os.path.isfile(o.source): sys.exit(f'No such file: {o.source}')
    if not o.out.endswith('.json') or os.path.abspath(o.out) == os.path.abspath(o.source): sys.exit('--out must be a .json file')
    try: route = [tuple(float(v) for v in s.split(',')) for s in o.route.split(';') if s.strip()]
    except ValueError: sys.exit('--route must look like "0,-6; 0,-3; -3,1"')
    if o.source.lower().endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=os.path.abspath(o.source))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(o.source))
    named = lambda name, patterns: any(fnmatch.fnmatch(name, q.strip()) for q in patterns.split(',') if q.strip())
    graph, points, faces, floor = bpy.context.evaluated_depsgraph_get(), [], [], []
    for thing in bpy.context.scene.objects:
        if thing.type != 'MESH' or thing.hide_render or named(thing.name, o.ignore): continue
        shape, first = thing.evaluated_get(graph).data, len(points)
        points += [thing.matrix_world @ v.co for v in shape.vertices]
        faces += [[first + i for i in f.vertices] for f in shape.polygons]
        floor += [not named(thing.name, o.no_floor)] * len(shape.polygons)
    if not faces: sys.exit('No meshes left to stand on.')
    tree, top = BVHTree.FromPolygons(points, faces), max(q.z for q in points) + 1
    x0, y0 = (min(q[i] for q in points) - o.cell for i in (0, 1))
    w, h = (int(math.ceil((max(q[i] for q in points) + o.cell - low) / o.cell)) for i, low in ((0, x0), (1, y0)))
    if w * h > 4e6: sys.exit(f'{w} x {h} cells is too much. Take a larger --cell.')
    steep, layers = math.cos(math.radians(o.slope)), {}
    for j in range(h):
        for i in range(w):
            x, y, z, above, found = x0 + (i + .5) * o.cell, y0 + (j + .5) * o.cell, top, top + 9, []
            for _ in range(32):
                hit, normal, face, _ = tree.ray_cast(Vector((x, y, z)), Vector((0, 0, -1)))
                if hit is None: break
                if normal.z > steep and floor[face] and above - hit.z >= o.headroom:
                    body = (o.step + o.radius + .02, .9, o.headroom - o.radius)
                    if not any(tree.find_nearest(Vector((x, y, hit.z + k)), o.radius)[0] for k in body): found.append(hit.z)
                above, z = hit.z, hit.z - 1e-3
            if found: layers[i, j] = found

    cell_of = lambda x, y: (int((x - x0) / o.cell), int((y - y0) / o.cell))
    def nearest(x, y):
        a, b = cell_of(x, y)
        near = [(math.hypot(a - i, b - j), (i, j)) for i in range(a - 2, a + 3) for j in range(b - 2, b + 3) if (i, j) in layers]
        return min(near)[1] if near else None
    start = nearest(*route[0])
    if not start: sys.exit(f'Nobody can stand at the first point {route[0]}: no floor, too little headroom, or something closer than {o.radius} m.')
    reach, queue = {start: min(layers[start])}, [start]
    while queue:
        i, j = queue.pop()
        for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if q in reach: continue
            fits = [z for z in layers.get(q, ()) if abs(z - reach[i, j]) <= o.step]
            if fits: reach[q], _ = min(fits, key=lambda z: abs(z - reach[i, j])), queue.append(q)
    grid = np.full((h, w), -32768, np.int16)
    for (i, j), z in reach.items(): grid[h - 1 - j, i] = round(z * 1000)
    print(f'GRID {w} x {h} cells of {o.cell} m, room to stand on {len(layers) * o.cell ** 2:.1f} m2, reachable {len(reach) * o.cell ** 2:.1f} m2')
    wrong = 0
    for n, (x, y) in enumerate(route):
        q = nearest(x, y)
        state = f'floor at {reach[q]:.2f} m' if q in reach else 'CANNOT BE REACHED' if q else 'NO ROOM TO STAND'
        wrong += q not in reach
        print(f'STOP {n + 1} at {x}, {y}: {state}')
    with open(o.out, 'w') as f:
        json.dump({'how': 'row 0 is the smallest z; height = Int16 little-endian / 1000 metres, -32768 = no way', 'x': round(x0, 4), 'z': round(-(y0 + h * o.cell), 4), 'cell': o.cell,
                   'width': w, 'height': h, 'spawn': [route[0][0], round(reach[start], 3), -route[0][1]], 'heights': base64.b64encode(grid.astype('<i2').tobytes()).decode()}, f)
    seen = np.zeros((h, w, 4), np.float32)
    seen[..., 3] = 1
    for (i, j) in layers: seen[j, i, :3] = (.55, .25, .1)
    for (i, j), z in reach.items(): seen[j, i, :3] = (.2, .55 + .4 * min(max(z / 2, 0), 1), .35)
    for x, y in route:
        i, j = cell_of(x, y)
        if 0 <= i < w and 0 <= j < h: seen[j, i, :3] = 1
    k = max(1, 700 // max(w, h))
    seen = seen.repeat(k, 0).repeat(k, 1)
    image = bpy.data.images.new('walk', w * k, h * k, is_data=True)
    image.pixels.foreach_set(seen.ravel())
    image.file_format = 'PNG'
    image.save(filepath=os.path.abspath(o.out)[:-5] + '.png')
    print(f'WROTE {o.out} ({os.path.getsize(o.out) / 1e3:.0f} KB) and its picture: green can be reached, brown is floor without a way, white marks the route')
    if wrong: sys.exit(f'{wrong} of {len(route)} stops are not reachable.')


main()
