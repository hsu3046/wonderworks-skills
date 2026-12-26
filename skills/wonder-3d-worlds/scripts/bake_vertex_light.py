#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Bake the light of a place into its vertices: open sky and lamps apart, so day and lamps can change later.

blender --background --python bake_vertex_light.py -- --in place.blend --out place.glb --samples 64

The GLB gets two attributes: _SKY and _LAMP (three.js reads them as _sky and _lamp). Both hold the light that
reaches the surface, without the colour of the surface: 1 is what an open roof gets from a white sky.
assets/baked-light.js draws them. Tested with Blender 5.2.2 LTS.
"""
import argparse, fnmatch, os, sys, time

try:
    import bpy, bmesh
    import numpy as np
except ImportError:
    sys.exit('Run this inside Blender: blender --background --python bake_vertex_light.py -- --in place.blend --out place.glb')


def options():
    p = argparse.ArgumentParser(prog='blender --background --python bake_vertex_light.py --', formatter_class=argparse.ArgumentDefaultsHelpFormatter,
                                description='Bake sky light and lamp light into vertex attributes.',
                                epilog='example: blender --background --python bake_vertex_light.py -- --in place.blend --out place.glb --samples 160 --max-edge 0.35')
    p.add_argument('--in', dest='source', required=True, help='.blend, .glb or .gltf')
    p.add_argument('--out', required=True, help='.glb to write; never the input')
    p.add_argument('--samples', type=int, default=64, help='rays per vertex corner, three corners per vertex; 64 to look, 160 to keep')
    p.add_argument('--bounces', type=int, default=4)
    p.add_argument('--max-edge', type=float, default=.5, help='metres; longer edges are cut, because light is only stored at vertices. 0 cuts nothing')
    p.add_argument('--blockers', default='', help='name patterns, comma separated: objects that shade but are neither baked nor exported, such as stand-ins for tree crowns')
    p.add_argument('--skip', default='', help='name patterns of objects that take no part at all')
    p.add_argument('--sky', choices=('white', 'scene'), default='white', help='"scene" keeps the world of the file')
    p.add_argument('--device', choices=('gpu', 'cpu'), default='gpu')
    p.add_argument('--buried', type=float, default=.005, help='a vertex darker than this in both bakes counts as buried in another part')
    return p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])


def load(path):
    if not os.path.isfile(path): sys.exit(f'No such file: {path}')
    if path.lower().endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))


def device(wanted):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    if wanted == 'cpu': return 'CPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try: prefs.compute_device_type = kind
        except TypeError: continue
        prefs.get_devices()
        found = [d for d in prefs.devices if d.type == kind]
        if not found: continue
        for d in prefs.devices: d.use = d.type == kind
        scene.cycles.device = 'GPU'
        return found[0].name
    return 'CPU'


def matches(name, patterns): return any(fnmatch.fnmatch(name, p.strip()) for p in patterns.split(',') if p.strip())


def solidify(o):
    """Modifiers and transforms become plain vertices, so that metres are metres."""
    graph = bpy.context.evaluated_depsgraph_get()
    shape = bpy.data.meshes.new_from_object(o.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
    shape.transform(o.matrix_world)
    if o.matrix_world.determinant() < 0: shape.flip_normals()
    return shape


def cut(mesh, longest):
    b = bmesh.new()
    b.from_mesh(mesh)
    for _ in range(12):
        groups = {}
        for e in b.edges:
            n = min(int(np.ceil(e.calc_length() / longest - 1e-6)) - 1, 60)
            if n > 0: groups.setdefault(n, []).append(e)
        if not groups: break
        # The longest first: opposite edges of a plank get the same cuts and make a clean grid.
        n = max(groups)
        bmesh.ops.subdivide_edges(b, edges=groups[n], cuts=n, use_grid_fill=True)
    b.to_mesh(mesh)
    b.free()


def corners(mesh):
    """Every vertex once for each direction that its faces look in: the light on the two sides of an edge differs."""
    loops = len(mesh.loops)
    vertex, normal = np.empty(loops, np.int64), np.empty(loops * 3, np.float32)
    mesh.loops.foreach_get('vertex_index', vertex)
    mesh.corner_normals.foreach_get('vector', normal)
    normal = normal.reshape(-1, 3)
    place = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get('co', place)
    place = place.reshape(-1, 3)
    key = np.column_stack([vertex, np.round(normal * 200).astype(np.int64)])
    _, first, group = np.unique(key, axis=0, return_index=True, return_inverse=True)
    group = group.ravel()
    polygons = len(mesh.polygons)
    start, total, centre = np.empty(polygons, np.int64), np.empty(polygons, np.int64), np.empty(polygons * 3, np.float32)
    mesh.polygons.foreach_get('loop_start', start)
    mesh.polygons.foreach_get('loop_total', total)
    mesh.polygons.foreach_get('center', centre)
    owner = np.repeat(np.arange(polygons), total)
    follow = np.arange(loops) + 1
    follow[start + total - 1] = start
    p, n = place[vertex[first]], normal[first]
    pull, count = np.zeros_like(p), np.zeros(len(p), np.float32)
    np.add.at(pull, group, centre.reshape(-1, 3)[owner] - place[vertex])
    np.add.at(count, group, 1)
    return p, n, pull / count[:, None], group, np.column_stack([group, group[follow]])


def probes(p, n, pull, name='probes'):
    """A triangle under a millimetre wide floats over every corner and is what the bake lights.
    It stands a little inside its face: exactly on the corner it would sit inside the part next to it and come out black."""
    r, count = .0008, len(p)
    pull = pull - n * (pull * n).sum(1, keepdims=True)
    far = np.linalg.norm(pull, axis=1, keepdims=True)
    centre = p + pull * np.minimum(.35, .025 / np.maximum(far, 1e-6)) + n * .0012
    u = np.cross(n, np.where(np.abs(n[:, 2:]) < .9, (0., 0., 1.), (1., 0., 0.)))
    u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-6)
    v = np.cross(n, u)
    points = np.stack([centre + u * r, centre - u * r * .5 + v * r * .866, centre - u * r * .5 - v * r * .866], 1)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(count * 3)
    mesh.vertices.foreach_set('co', points.astype(np.float32).ravel())
    mesh.loops.add(count * 3)
    mesh.loops.foreach_set('vertex_index', np.arange(count * 3, dtype=np.int32))
    mesh.polygons.add(count)
    mesh.polygons.foreach_set('loop_start', np.arange(0, count * 3, 3, dtype=np.int32))
    mesh.update()
    mesh.color_attributes.new('light', 'FLOAT_COLOR', 'POINT')
    mesh.color_attributes.active_color = mesh.color_attributes['light']
    white = bpy.data.materials.new('probe')
    if not white.node_tree: white.use_nodes = True
    nodes = white.node_tree.nodes
    nodes.clear()
    surface, end = nodes.new('ShaderNodeBsdfDiffuse'), nodes.new('ShaderNodeOutputMaterial')
    surface.inputs['Color'].default_value = (1, 1, 1, 1)
    white.node_tree.links.new(surface.outputs[0], end.inputs[0])
    mesh.materials.append(white)
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    # No bounce may see the probes. The camera may: an object that no ray at all can see bakes black in 5.2.2.
    for ray in ('diffuse', 'glossy', 'transmission', 'volume_scatter', 'shadow'): setattr(o, f'visible_{ray}', False)
    return o


def shine(o):
    """Light that reaches every probe, as red, green and blue."""
    bpy.context.view_layer.update()
    for other in bpy.context.view_layer.objects: other.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, target='VERTEX_COLORS')
    data = o.data.color_attributes['light'].data
    values = np.empty(len(data) * 4, np.float32)
    data.foreach_get('color', values)
    return values.reshape(-1, 3, 4)[..., :3].mean(1)


class Lamps:
    """Turns everything that glows on and off. Suns stay off: a sun moves, so the page casts its shadow live."""
    def __init__(self):
        self.lights = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type != 'SUN' and not o.hide_render]
        for o in bpy.data.objects:
            if o.type == 'LIGHT': o.hide_render = True
        self.glows, self.panes = [], 0
        for m in bpy.data.materials:
            if not m.node_tree: continue
            for n in list(m.node_tree.nodes):
                name = 'Emission Strength' if n.type == 'BSDF_PRINCIPLED' else 'Strength' if n.type == 'EMISSION' else None
                if name:
                    for link in list(n.inputs[name].links): m.node_tree.links.remove(link)
                    if n.inputs[name].default_value > 0: self.glows.append((n.inputs[name], n.inputs[name].default_value))
                # Glass stops baked light, because bakes follow no caustics. A clear pane lets the day in.
                if n.type == 'BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].default_value > .5:
                    clear = m.node_tree.nodes.new('ShaderNodeBsdfTransparent')
                    clear.inputs[0].default_value = (.9, .9, .9, 1)
                    for link in list(n.outputs[0].links): m.node_tree.links.new(clear.outputs[0], link.to_socket)
                    self.panes += 1

    def turn(self, on):
        for socket, value in self.glows: socket.default_value = value if on else 0
        for o in self.lights: o.hide_render = not on


def heal(values, dark, edges):
    """A buried vertex takes the light of its neighbours, or it would draw a black smear into the visible part."""
    dark = dark.copy()
    for _ in range(40):
        a, b = np.concatenate([edges[:, 0], edges[:, 1]]), np.concatenate([edges[:, 1], edges[:, 0]])
        use = dark[a] & ~dark[b]
        if not use.any(): break
        total, count = np.zeros_like(values), np.zeros(len(values), np.float32)
        np.add.at(total, a[use], values[b[use]])
        np.add.at(count, a[use], 1)
        found = count > 0
        values[found] = total[found] / count[found][:, None]
        dark &= ~found
    return int(dark.sum())


def main():
    o = options()
    if os.path.abspath(o.source) == os.path.abspath(o.out): sys.exit('--out must not be the input file.')
    if not o.out.lower().endswith('.glb'): sys.exit('--out must end in .glb')
    began = time.time()
    load(o.source)
    machine = device(o.device)
    scene = bpy.context.scene
    baked = []
    for thing in [t for t in scene.objects if t.type == 'MESH' and not t.hide_render]:
        if matches(thing.name, o.skip): thing.hide_render = True
        elif not matches(thing.name, o.blockers) and len(thing.data.polygons): baked.append(thing)
    if not baked: sys.exit('Nothing to bake: the file has no visible meshes left after --skip and --blockers.')
    before = sum(len(t.data.vertices) for t in baked)
    shapes = [solidify(t) for t in baked]
    for thing, shape in zip(baked, shapes):
        thing.modifiers.clear()
        thing.parent = None
        thing.data = shape
        thing.matrix_world.identity()
        if o.max_edge > 0: cut(shape, o.max_edge)

    parts, offset = [], 0
    for thing in baked:
        p, n, pull, group, edges = corners(thing.data)
        parts.append((p, n, pull, group + offset, edges + offset))
        offset += len(p)
    p, n, pull, edges = (np.concatenate([part[i] for part in parts]) for i in (0, 1, 2, 4))
    print(f'PLACE {len(baked)} objects, {before} vertices in the file, {offset} light points after cutting, on {machine}', flush=True)

    c = scene.cycles
    c.samples, c.use_adaptive_sampling, c.use_denoising = o.samples, False, False
    c.max_bounces, c.diffuse_bounces = o.bounces, o.bounces
    c.sample_clamp_indirect = 6
    lamps, own = Lamps(), scene.world
    plain = bpy.data.worlds.new('plain')
    if not plain.node_tree: plain.use_nodes = True
    back = next(node for node in plain.node_tree.nodes if node.type == 'BACKGROUND')
    back.inputs[0].default_value = (1, 1, 1, 1)
    light = {}
    probe = probes(p, n, pull)
    for name in ('sky', 'lamp'):
        started = time.time()
        lamps.turn(name == 'lamp')
        back.inputs[1].default_value = float(name == 'sky')
        scene.world = own if name == 'sky' and o.sky == 'scene' and own else plain
        if name == 'lamp' and not lamps.glows and not lamps.lights: light[name] = np.zeros_like(p)
        else: light[name] = shine(probe)
        print(f'BAKED {name}: {time.time() - started:.1f} s, mean {light[name].mean():.4f}, brightest {light[name].max():.2f}', flush=True)
    lamps.turn(True)
    bpy.data.objects.remove(probe)

    dark = (light['sky'].mean(1) < o.buried) & (light['lamp'].mean(1) < o.buried)
    left = [heal(light[name], dark, edges) for name in light][0]
    print(f'DARK {int(dark.sum())} of {offset} points ({dark.mean() * 100:.1f}%) took their neighbours\' light, {left} have no lit neighbour')
    worst = sorted(((dark[part[3]].mean(), thing.name) for thing, part in zip(baked, parts)), reverse=True)[:5]
    for share, name in worst:
        if share > .3: print(f'  look at {name}: {share * 100:.0f}% of it is dark. Sunk into another part, faces turned inside out, or a closed room without a lamp?')
    if lamps.panes: print(f'GLASS {lamps.panes} glass materials let light through while baking')

    for thing, part in zip(baked, parts):
        for name in light:
            old = thing.data.attributes.get('_' + name.upper())
            if old: thing.data.attributes.remove(old)
            layer = thing.data.attributes.new('_' + name.upper(), 'FLOAT_VECTOR', 'CORNER')
            layer.data.foreach_set('vector', light[name][part[3]].ravel())
        thing.data.update()
    for thing in scene.objects: thing.select_set(thing in baked)
    os.makedirs(os.path.dirname(os.path.abspath(o.out)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(o.out), export_format='GLB', use_selection=True, export_attributes=True, export_yup=True)
    print(f'WROTE {o.out}: {os.path.getsize(o.out) / 1e6:.2f} MB, {time.time() - began:.0f} s in all at {o.samples} samples')


main()
