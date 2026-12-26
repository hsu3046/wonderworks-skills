#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Bake the light of a place into one lightmap that all its objects share, with sky, bounced sun and lamps apart.

blender --background --python bake_lightmap.py -- --in place.blend --out place.glb --size 2048 --samples 64

Writes the GLB with a second UV set (TEXCOORD_1), a lossless WebP next to it and a JSON that says how to read it.
assets/baked-light.js draws them. Tested with Blender 5.2.2 LTS.
"""
import argparse, fnmatch, json, math, os, sys, tempfile, time

try:
    import bpy
    import numpy as np
except ImportError:
    sys.exit('Run this inside Blender: blender --background --python bake_lightmap.py -- --in place.blend --out place.glb')

UV = 'Lightmap'


def options():
    p = argparse.ArgumentParser(prog='blender --background --python bake_lightmap.py --', formatter_class=argparse.ArgumentDefaultsHelpFormatter,
                                description='Unwrap, pack, bake, denoise and encode one lightmap for many objects.',
                                epilog='example: ... -- --in place.blend --out place.glb --size 2048 --density "ground*=2,roof*=0.4" --blockers "crown*"')
    p.add_argument('--in', dest='source', required=True, help='.blend, .glb or .gltf')
    p.add_argument('--out', required=True, help='.glb to write; the pictures and the JSON get the same name')
    p.add_argument('--size', type=int, default=1024, help='width and height of the lightmap in pixels')
    p.add_argument('--samples', type=int, default=64)
    p.add_argument('--bounces', type=int, default=4)
    p.add_argument('--mode', choices=('packed', 'colour'), default='packed',
                   help='packed: one picture, red = sky, green = sun after its first bounce, blue = lamps, no colour bleeding. colour: one RGB picture for each')
    p.add_argument('--density', default='', help='"pattern=factor" pairs, comma separated: more or fewer texels per metre for some objects')
    p.add_argument('--gap', type=int, default=4, help='pixels between two islands')
    p.add_argument('--pack', choices=('fast', 'tight'), default='fast', help='tight fits curved islands into each other, and can take a hundred times longer')
    p.add_argument('--blockers', default='', help='name patterns: objects that shade but are neither baked nor exported')
    p.add_argument('--skip', default='', help='name patterns of objects that take no part at all')
    p.add_argument('--device', choices=('gpu', 'cpu'), default='gpu')
    p.add_argument('--no-denoise', action='store_true')
    p.add_argument('--exr', action='store_true', help='also write the light as 32-bit EXR')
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
    graph = bpy.context.evaluated_depsgraph_get()
    shape = bpy.data.meshes.new_from_object(o.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
    shape.transform(o.matrix_world)
    if o.matrix_world.determinant() < 0: shape.flip_normals()
    return shape


def select(things):
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in things: o.select_set(True)
    bpy.context.view_layer.objects.active = things[0]


def clear(material):
    """Glass: a bake follows no caustics, so a pane would keep the day out of a room."""
    tree = material.node_tree if material else None
    return bool(tree) and any(n.type == 'BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].default_value > .5 for n in tree.nodes)


def corners(things):
    out = np.empty((sum(len(o.data.loops) for o in things), 2), np.float32)
    at = 0
    for o in things:
        part = np.empty(len(o.data.loops) * 2, np.float32)
        o.data.uv_layers[UV].data.foreach_get('uv', part)
        out[at:at + len(o.data.loops)] = part.reshape(-1, 2)
        at += len(o.data.loops)
    return out


def unwrap(things, density, gap, tight):
    for o in things:
        layers = o.data.uv_layers
        if not layers: layers.new(name='UVMap')  # the lightmap must be the second set
        if UV in layers: layers.remove(layers[UV])
        layers.new(name=UV)
        layers.active = layers[UV]
    select(things)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in things:
        factor = next((float(pair.split('=')[1]) for pair in density.split(',') if '=' in pair and fnmatch.fnmatch(o.name, pair.split('=')[0].strip())), 1)
        if factor == 1: continue
        flat = np.empty(len(o.data.loops) * 2, np.float32)
        o.data.uv_layers[UV].data.foreach_get('uv', flat)
        o.data.uv_layers[UV].data.foreach_set('uv', flat * factor)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=gap, shape_method='CONCAVE' if tight else 'AABB')
    bpy.ops.object.mode_set(mode='OBJECT')
    used, area = 0, 0
    for o in things:
        o.data.calc_loop_triangles()
        triangles = np.empty(len(o.data.loop_triangles) * 3, np.int32)
        o.data.loop_triangles.foreach_get('loops', triangles)
        a, b, c = (corners([o])[triangles.reshape(-1, 3)[:, i]] for i in range(3))
        used += np.abs((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]).sum() / 2
        area += sum(f.area for f in o.data.polygons)
        o.data.uv_layers[0].active_render = True
        o.data.uv_layers.active_index = 0
    return used, area


def prepare(materials, target, packed):
    """Every material gets the target picture; a packed bake makes them grey, so the three lights cannot mix."""
    for m in materials:
        if not m.node_tree: m.use_nodes = True
        nodes, links = m.node_tree.nodes, m.node_tree.links
        picture = nodes.new('ShaderNodeTexImage')
        picture.image = target
        nodes.active = picture
        end = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
        body = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not end or not body: continue
        if clear(m):
            pane = nodes.new('ShaderNodeBsdfTransparent')
            pane.inputs[0].default_value = (.9, .9, .9, 1)
            links.new(pane.outputs[0], end.inputs[0])
            continue
        body.inputs['Metallic'].default_value = 0
        strength = body.inputs['Emission Strength'].default_value
        if not packed: continue
        colour = body.inputs['Base Color']
        grey = .4
        if not colour.links: grey = float(np.dot(colour.default_value[:3], (.2126, .7152, .0722)))
        elif colour.links[0].from_node.type == 'TEX_IMAGE' and colour.links[0].from_node.image:
            tiny = colour.links[0].from_node.image.copy()
            tiny.scale(8, 8)
            grey = float((np.array(tiny.pixels[:]).reshape(-1, 4)[:, :3].mean(0) ** 2.2) @ (.2126, .7152, .0722))
            bpy.data.images.remove(tiny)
        plain = nodes.new('ShaderNodeBsdfDiffuse')
        plain.inputs['Color'].default_value = (*[min(max(grey, .04), .85)] * 3, 1)
        out = plain.outputs[0]
        if strength > 0:
            lit = float(np.dot(body.inputs['Emission Color'].default_value[:3], (.2126, .7152, .0722)))
            glow, both = nodes.new('ShaderNodeEmission'), nodes.new('ShaderNodeAddShader')
            glow.inputs[0].default_value = (0, 0, 1, 1)
            glow.inputs[1].default_value = strength * (lit or 1)
            links.new(out, both.inputs[0])
            links.new(glow.outputs[0], both.inputs[1])
            out = both.outputs[0]
        links.new(out, end.inputs[0])


def bake(target, size, passes):
    """Texels that no surface covers keep -1, which tells the fill where the holes are."""
    target.pixels.foreach_set(np.full(size * size * 4, -1, np.float32))
    bpy.ops.object.bake(type='DIFFUSE', pass_filter=passes, target='IMAGE_TEXTURES', use_clear=False, margin=0)
    values = np.empty(size * size * 4, np.float32)
    target.pixels.foreach_get(values)
    return values.reshape(size, size, 4)[..., :3].copy()


def spread(picture, known, steps):
    """Neighbours grow into empty texels, or filtering would pull black over every edge."""
    picture, known = np.where(known[..., None], picture, 0), known.copy()
    for _ in range(steps):
        if known.all(): break
        total, count = np.zeros_like(picture), np.zeros(known.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            near = np.roll(known, (dy, dx), (0, 1))
            total += np.roll(picture, (dy, dx), (0, 1)) * near[..., None]
            count += near
        new = ~known & (count > 0)
        picture[new] = total[new] / count[new][:, None]
        known |= new
    return picture


def write(path, picture, kind):
    h, w, _ = picture.shape
    image = bpy.data.images.new('out', w, h, float_buffer=kind == 'OPEN_EXR', is_data=True)
    image.pixels.foreach_set(np.dstack([picture, np.ones((h, w))]).astype(np.float32).ravel())
    image.file_format = kind
    image.save(filepath=path, quality=100)  # WebP at 100 is lossless
    bpy.data.images.remove(image)


def denoise(picture):
    """Runs the picture through the compositor's denoiser in a scene of its own."""
    h, w, _ = picture.shape
    folder = tempfile.mkdtemp()
    write(os.path.join(folder, 'in.exr'), picture, 'OPEN_EXR')
    scene, before = bpy.data.scenes.new('denoise'), bpy.context.window.scene if bpy.context.window else None
    tree = bpy.data.node_groups.new('denoise', 'CompositorNodeTree')
    scene.compositing_node_group = tree
    tree.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    source, clean, end = (tree.nodes.new(kind) for kind in ('CompositorNodeImage', 'CompositorNodeDenoise', 'NodeGroupOutput'))
    source.image = bpy.data.images.load(os.path.join(folder, 'in.exr'))
    source.image.colorspace_settings.name = 'Non-Color'
    if 'HDR' in clean.inputs: clean.inputs['HDR'].default_value = True
    tree.links.new(source.outputs[0], clean.inputs[0])
    tree.links.new(clean.outputs[0], end.inputs[0])
    scene.camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    scene.collection.objects.link(scene.camera)
    r = scene.render
    r.engine, scene.cycles.samples = 'CYCLES', 1
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.use_compositing = w, h, 100, True
    scene.view_settings.view_transform = 'Raw'
    r.image_settings.file_format, r.image_settings.color_depth = 'OPEN_EXR', '32'
    r.filepath = os.path.join(folder, 'out.exr')
    bpy.ops.render.render(write_still=True, scene=scene.name)
    result = bpy.data.images.load(r.filepath)
    result.colorspace_settings.name = 'Non-Color'
    values = np.empty(w * h * 4, np.float32)
    result.pixels.foreach_get(values)
    if before: bpy.context.window.scene = before
    return np.maximum(values.reshape(h, w, 4)[..., :3], 0)


def main():
    o = options()
    if os.path.abspath(o.source) == os.path.abspath(o.out): sys.exit('--out must not be the input file.')
    if not o.out.lower().endswith('.glb'): sys.exit('--out must end in .glb')
    began, base = time.time(), os.path.abspath(o.out)[:-4]
    load(o.source)
    os.makedirs(os.path.dirname(base), exist_ok=True)
    machine, scene, packed = device(o.device), bpy.context.scene, o.mode == 'packed'

    parts, panes = [], []
    for thing in [t for t in scene.objects if t.type == 'MESH' and not t.hide_render]:
        if matches(thing.name, o.skip): thing.hide_render = True
        elif matches(thing.name, o.blockers) or not len(thing.data.polygons): continue
        elif thing.material_slots and all(clear(s.material) for s in thing.material_slots): panes.append(thing)
        else: parts.append(thing)
    if not parts: sys.exit('Nothing to bake: the file has no visible meshes left after --skip and --blockers.')
    for thing, shape in [(t, solidify(t)) for t in parts]:
        thing.modifiers.clear()
        thing.parent = None
        thing.data = shape
        thing.matrix_world.identity()
        if not shape.materials: shape.materials.append(bpy.data.materials.new('plain'))
    started = time.time()
    used, area = unwrap(parts, o.density, o.gap / o.size, o.pack == 'tight')
    scale = o.size * math.sqrt(used / area)
    print(f'UNWRAP {len(parts)} objects, {area:.0f} m2, atlas {used * 100:.0f}% full, about {scale:.0f} texels per metre, {time.time() - started:.1f} s')
    if scale < 12: print('  Fewer than 12 texels per metre: shadows of thin parts melt. Take a larger --size, less --density for far objects, or a second map.')

    select(parts + panes)
    bpy.ops.export_scene.gltf(filepath=base + '.glb', export_format='GLB', use_selection=True, export_yup=True)

    # One joined copy: baking object by object prepares the whole scene again for each of them.
    select(parts)
    bpy.ops.object.duplicate()
    copies = list(bpy.context.selected_objects)
    for thing in copies: thing.data.uv_layers.active = thing.data.uv_layers[UV]
    bpy.context.view_layer.objects.active = copies[0]
    if len(copies) > 1: bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.data.uv_layers.active = joined.data.uv_layers[UV]
    joined.data.uv_layers[UV].active_render = True
    for thing in parts: thing.hide_render = True
    target = bpy.data.images.new('bake', o.size, o.size, alpha=True, float_buffer=True, is_data=True)
    prepare([m for m in bpy.data.materials if m.users], target, packed)

    c = scene.cycles
    c.samples, c.use_adaptive_sampling, c.use_denoising = o.samples, False, False
    c.max_bounces = c.diffuse_bounces = o.bounces
    c.sample_clamp_indirect = 6
    sky, own = bpy.data.worlds.new('sky'), scene.world
    if not sky.node_tree: sky.use_nodes = True
    back = next(n for n in sky.node_tree.nodes if n.type == 'BACKGROUND')
    back.inputs[0].default_value = (1, 0, 0, 1) if packed else (1, 1, 1, 1)
    suns = [t for t in scene.objects if t.type == 'LIGHT' and t.data.type == 'SUN' and not t.hide_render]
    bulbs = [t for t in scene.objects if t.type == 'LIGHT' and t.data.type != 'SUN' and not t.hide_render]
    glows = [(n.inputs[name], n.inputs[name].default_value) for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes
             for name in ('Emission Strength', 'Strength') if n.type in ('BSDF_PRINCIPLED', 'EMISSION') and name in n.inputs and n.inputs[name].default_value > 0]
    strongest = max((t.data.energy for t in suns), default=1) or 1
    for t in suns:  # a white sun of strength 1: the page multiplies by the colour and strength of its own
        t.data.energy /= strongest
        t.data.color = (0, 1, 0) if packed else (1, 1, 1)
    if packed:
        for t in bulbs:
            t.data.energy *= float(np.dot(t.data.color[:], (.2126, .7152, .0722)))
            t.data.color = (0, 0, 1)
    select([joined])

    def light(day, sun, lamps, passes):
        back.inputs[1].default_value = float(day)
        scene.world = sky if packed or not own or not day else own
        for t in suns: t.hide_render = not sun
        for t in bulbs: t.hide_render = not lamps
        for socket, value in glows: socket.default_value = value if lamps else 0
        started = time.time()
        result = bake(target, o.size, passes)
        print(f'BAKED {" + ".join(n for n, on in (("sky", day), ("bounced sun", sun), ("lamps", lamps)) if on)}: {time.time() - started:.1f} s on {machine}', flush=True)
        return result

    both, bounce = {'DIRECT', 'INDIRECT'}, {'INDIRECT'}
    lamps = bool(bulbs or glows)
    if packed:
        first = light(True, False, lamps, both)
        second = light(False, True, False, bounce) if suns else np.zeros_like(first)
        maps = {'light': np.dstack([first[..., 0], second[..., 1], first[..., 2]])}
        covered = first[..., 0] >= 0
    else:
        maps = {'sky': light(True, False, False, both)}
        covered = maps['sky'][..., 0] >= 0
        if suns: maps['sun'] = light(False, True, False, bounce)
        if lamps: maps['lamps'] = light(False, False, True, both)

    seen = sum(np.maximum(m, 0).max(2) for m in maps.values())
    good = covered & (seen > .002)
    print(f'TEXELS {covered.mean() * 100:.0f}% covered, {(covered & ~good).sum() / covered.sum() * 100:.1f}% black: those inside other parts take light from the {o.gap} texels next to them')
    for thing in parts:
        faces, at = thing.data.polygons, (corners([thing]) * o.size).astype(int).clip(0, o.size - 1)
        first, count, weight = (np.array([getattr(f, key) for f in faces]) for key in ('loop_start', 'loop_total', 'area'))
        middle = np.add.reduceat(at, first) // count[:, None]
        black = ((covered & ~good)[middle[:, 1], middle[:, 0]] * weight).sum() / weight.sum()
        if black > .6: print(f'  look at {thing.name}: {black * 100:.0f}% of its surface is black. Sunk into another part, faces turned inside out, or a closed room without a lamp?')
    rng, info = np.random.default_rng(3), {'encoding': 'light = (byte / 255)^2 * max', 'uv': 'TEXCOORD_1', 'flipY': False, 'size': o.size, 'texelsPerMetre': round(scale, 1), 'maps': {}}
    names = {'light': ['sky', 'bounced sun', 'lamps']}
    for name, picture in maps.items():
        clean = spread(np.maximum(picture, 0), good, o.gap + 2)
        if not o.no_denoise:
            started = time.time()
            clean = denoise(clean)
            print(f'DENOISED {name}: {time.time() - started:.1f} s')
        clean = spread(clean, good, o.gap + 2)
        # A lamp's own rim is far brighter than anything it lights; clipping 1 texel in 2,000 keeps steps for the rest.
        top = [max(float(np.quantile(clean[..., i][good], .9995)), 1e-3) for i in range(3)]
        coded = np.sqrt(np.clip(clean / top, 0, 1)) * 255
        coded = np.floor(coded + rng.random(coded.shape)).clip(0, 255) / 255
        file = f'{os.path.basename(base)}-{name}.webp'
        write(os.path.join(os.path.dirname(base), file), coded, 'WEBP')
        if o.exr: write(f'{base}-{name}.exr', clean, 'OPEN_EXR')
        info['maps'][name] = {'file': file, 'max': [round(v, 4) for v in top], 'channels': names.get(name, ['red', 'green', 'blue'])}
        print(f'MAP {file}: {os.path.getsize(os.path.join(os.path.dirname(base), file)) / 1e3:.0f} KB, mean {[round(float(v), 3) for v in clean[good].mean(0)]}, max {info["maps"][name]["max"]}')
    with open(base + '.json', 'w') as f: json.dump(info, f, indent=1)
    print(f'WROTE {base}.glb ({os.path.getsize(base + ".glb") / 1e6:.2f} MB) and {base}.json, {time.time() - began:.0f} s in all')


main()
