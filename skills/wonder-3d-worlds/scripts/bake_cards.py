#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Photograph plants or rocks into one atlas of cards: colour with a cut-out, and a second picture with
surface direction, light that gets in, and thinness. A forest is then a few triangles per bough.

blender --background --python bake_cards.py -- --in plants.blend --out cards --size 1024

Writes cards-colour.png, cards-detail.png, cards.json and cards-check.png. assets/foliage.js draws them.
Tested with Blender 5.2.2 LTS.
"""
import argparse, fnmatch, json, math, os, sys, tempfile, time

try:
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector
except ImportError:
    sys.exit('Run this inside Blender: blender --background --python bake_cards.py -- --in plants.blend --out cards')

SIDES = {'front': (0, -1, 0), 'back': (0, 1, 0), 'left': (-1, 0, 0), 'right': (1, 0, 0), 'top': (0, 0, 1)}


def options():
    p = argparse.ArgumentParser(prog='blender --background --python bake_cards.py --', formatter_class=argparse.ArgumentDefaultsHelpFormatter,
                                description='Every mesh object becomes one card, or every group of objects that --cards names.',
                                epilog='example: ... -- --in plants.blend --out cards --cards "bough=twig*|leaves*; tuft=grass*" --view "front; litter*=top" --solid "rock*"')
    p.add_argument('--in', dest='source', required=True, help='.blend, .glb or .gltf')
    p.add_argument('--out', required=True, help='path and name without an ending')
    p.add_argument('--size', type=int, default=1024, help='width and height of the atlas')
    p.add_argument('--cards', default='', help='"card=pattern|pattern; card=pattern": which objects make one card')
    p.add_argument('--view', default='front', help=f'where the camera stands: {", ".join(SIDES)} or x,y,z; "front; pattern=top" changes single cards')
    p.add_argument('--density', default='', help='"pattern=factor; ..." gives small cards more pixels per metre')
    p.add_argument('--solid', default='', help='name patterns, separated by |, of objects that let no light through: trunks, rocks')
    p.add_argument('--bend', type=float, default=.35, help='0 keeps the direction of each leaf, 1 turns the whole card into a dome')
    p.add_argument('--gap', type=int, default=8, help='empty pixels around a card')
    p.add_argument('--samples', type=int, default=24)
    return p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])


def matches(name, patterns): return any(fnmatch.fnmatch(name, p.strip()) for p in patterns.split('|') if p.strip())


def choose(name, text, default):
    """Reads "value; pattern=value; pattern=value"."""
    found = default
    for part in filter(None, (t.strip() for t in text.split(';'))):
        if '=' not in part: found = part
        elif fnmatch.fnmatch(name, part.split('=')[0].strip()): return part.split('=')[1].strip()
    return found


def load(path):
    if not os.path.isfile(path): sys.exit(f'No such file: {path}')
    if path.lower().endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))


class Card:
    def __init__(self, name, things, view):
        self.name, self.things = name, things
        try: back = Vector(SIDES[view] if view in SIDES else [float(v) for v in view.split(',')]).normalized()
        except (ValueError, TypeError): sys.exit(f'--view {view}: use {", ".join(SIDES)} or three numbers such as 0,-1,0.4')
        right = Vector((1, 0, 0)) if abs(back.z) > .99 else Vector((0, 0, 1)).cross(back).normalized()
        self.axes = right, back.cross(right), back
        graph, points = bpy.context.evaluated_depsgraph_get(), []
        for o in things:
            shape = o.evaluated_get(graph).data
            flat = np.empty(len(shape.vertices) * 3, np.float32)
            shape.vertices.foreach_get('co', flat)
            m = np.array(o.matrix_world)
            points.append(flat.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        points = np.concatenate(points)
        flat = points @ np.array([list(a) for a in self.axes]).T
        self.low, self.high = flat.min(0), flat.max(0)
        self.width, self.height = np.maximum(self.high[:2] - self.low[:2], 1e-4)
        root = things[0].matrix_world.translation if len(things) == 1 else Vector((*((points.min(0) + points.max(0)) / 2)[:2], points[:, 2].min()))
        self.left, self.bottom = self.low[0] - root.dot(right), self.low[1] - root.dot(self.axes[1])


def arrange(cards, size, gap):
    """Rows of cards at one scale for all: the largest scale at which they fit."""
    def rows(scale):
        x = y = tall = 0
        for c in sorted(cards, key=lambda c: -c.height * c.density):
            w, h = (max(4, math.ceil(v * c.density * scale)) + gap * 2 for v in (c.width, c.height))
            if w > size: return False
            if x + w > size: x, y, tall = 0, y + tall, 0
            if y + h > size: return False
            c.tile, x, tall = (x, y, w, h), x + w, max(tall, h)
        return True
    low, high = 0, size / max(max(c.width, c.height) * c.density for c in cards)
    for _ in range(40):
        middle = (low + high) / 2
        low, high = (middle, high) if rows(middle) else (low, middle)
    if not low or not rows(low): sys.exit(f'{len(cards)} cards do not fit into {size} pixels. Take a larger --size or fewer cards.')
    return low


class Studio:
    """Turns materials into plain light, so that a picture holds one quantity and nothing of the lamp or the lens."""
    def __init__(self, samples, solid):
        s = self.scene = bpy.context.scene
        for o in s.objects: o.hide_render = True
        s.world = None
        s.render.engine, s.cycles.device = 'CYCLES', 'CPU'
        s.cycles.samples, s.cycles.use_denoising, s.cycles.transparent_max_bounces = samples, False, 64
        s.render.film_transparent, s.render.resolution_percentage = True, 100
        s.view_settings.view_transform = 'Raw'
        i = s.render.image_settings
        i.file_format, i.color_mode, i.color_depth = 'OPEN_EXR', 'RGBA', '32'
        s.render.filepath = os.path.join(tempfile.mkdtemp(), 'tile.exr')
        self.camera = s.camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
        s.collection.objects.link(self.camera)
        self.camera.data.type = 'ORTHO'
        self.switches, self.solid = [], solid

    def rig(self, material, reach):
        if not material.node_tree: material.use_nodes = True
        nodes, links = material.node_tree.nodes, material.node_tree.links
        end = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None) or nodes.new('ShaderNodeOutputMaterial')
        body = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not body: print(f'  {material.name} has no Principled BSDF: drawn in plain grey')
        def source(name, fallback):
            if body and body.inputs[name].links: return body.inputs[name].links[0].from_socket
            plain = nodes.new('ShaderNodeRGB')
            value = body.inputs[name].default_value if body else fallback
            plain.outputs[0].default_value = tuple(value) if hasattr(value, '__len__') else (value, value, value, 1)
            return plain.outputs[0]
        geometry, shift, open_ = (nodes.new(k) for k in ('ShaderNodeNewGeometry', 'ShaderNodeVectorMath', 'ShaderNodeAmbientOcclusion'))
        shift.operation = 'MULTIPLY_ADD'
        shift.inputs[1].default_value = shift.inputs[2].default_value = (.5, .5, .5)
        links.new(geometry.outputs['Normal'], shift.inputs[0])
        open_.inputs['Distance'].default_value, open_.samples = reach, 8
        light, clear, cut, count = (nodes.new(k) for k in ('ShaderNodeEmission', 'ShaderNodeBsdfTransparent', 'ShaderNodeMixShader', 'ShaderNodeAddShader'))
        alpha = source('Alpha', 1)
        links.new(alpha, cut.inputs[0])
        links.new(clear.outputs[0], cut.inputs[1])
        links.new(light.outputs[0], cut.inputs[2])
        layer = nodes.new('ShaderNodeEmission')
        links.new(alpha, layer.inputs[0])
        links.new(layer.outputs[0], count.inputs[0])
        links.new(clear.outputs[0], count.inputs[1])
        self.switches.append((links, light.inputs[0], end.inputs[0], cut.outputs[0], count.outputs[0],
                              {'colour': source('Base Color', (.5, .5, .5, 1)), 'normal': shift.outputs[0], 'open': open_.outputs['AO']}))

    def shoot(self, card, picture):
        for links, light, end, cut, count, sources in self.switches:
            if picture == 'layers': links.new(count, end)
            else:
                links.new(cut, end)
                links.new(sources[picture], light)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(self.scene.render.filepath)
        image.colorspace_settings.name, image.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
        w, h = image.size
        values = np.empty(w * h * 4, np.float32)
        image.pixels.foreach_get(values)
        bpy.data.images.remove(image)
        return values.reshape(h, w, 4)

    def take(self, card, scale, gap):
        """Colour, normal in card axes, openness and thinness of one card, rows from bottom to top."""
        materials = {s.material for o in card.things for s in o.material_slots if s.material}
        for o in card.things:
            o.hide_render = False
            if not o.material_slots or not any(s.material for s in o.material_slots):
                o.data.materials.append(bpy.data.materials.new('plain'))
                materials.add(o.data.materials[-1])
        self.switches = []
        for m in materials: self.rig(m, max(card.width, card.height) * .16)
        w, h = card.tile[2] - gap * 2, card.tile[3] - gap * 2
        self.scene.render.resolution_x, self.scene.render.resolution_y = w, h
        self.camera.data.ortho_scale = max(w, h) / (scale * card.density)
        middle, (right, up, back) = (card.low + card.high) / 2, card.axes
        reach = float(card.high[2] - card.low[2])
        self.camera.data.clip_end = reach + 10
        place = right * float(middle[0]) + up * float(middle[1]) + back * (float(card.high[2]) + 5)
        self.camera.matrix_world = Matrix.Translation(place) @ Matrix((right, up, back)).transposed().to_4x4()
        shots = {k: self.shoot(card, k) for k in ('colour', 'normal', 'open', 'layers')}
        for o in card.things: o.hide_render = True
        alpha = shots['colour'][..., 3].clip(0, 1)
        solid = np.maximum(alpha, 1e-4)[..., None]
        colour = (shots['colour'][..., :3] / solid).clip(0, 1)
        world = shots['normal'][..., :3] / solid * 2 - 1
        normal = np.stack([world @ np.array(a, np.float32) for a in card.axes], -1)
        normal *= np.where(normal[..., 2:] < 0, -1, 1)
        layers = np.maximum(shots['layers'][..., 0] / solid[..., 0], 1)
        thin = np.where(np.full(alpha.shape, all(matches(o.name, self.solid) for o in card.things)), .1, 1 / layers)
        return alpha, colour, normal, (shots['open'][..., 0] / solid[..., 0]).clip(0, 1), thin.clip(.1, 1)


def dome(normal, alpha, amount):
    """Turns leaves towards the outside of their bough: light then rolls over the bough instead of sparkling on every leaf."""
    y, x = np.mgrid[0:alpha.shape[0], 0:alpha.shape[1]].astype(np.float32)
    total = max(alpha.sum(), 1e-3)
    cx, cy = (x * alpha).sum() / total, (y * alpha).sum() / total
    rx, ry = (max(math.sqrt((((v - c) ** 2) * alpha).sum() / total) * 2.1, 1) for v, c in ((x, cx), (y, cy)))
    dx, dy = (x - cx) / rx, (y - cy) / ry
    far = np.maximum(np.hypot(dx, dy) / .94, 1)
    dx, dy = dx / far, dy / far
    out = np.dstack([dx, dy, np.sqrt(np.maximum(1 - dx * dx - dy * dy, 0))])
    mixed = normal * (1 - amount) + out * amount
    return mixed / np.maximum(np.linalg.norm(mixed, axis=2, keepdims=True), 1e-4)


def fill(picture, weight):
    """Empty pixels take the colour of the nearest leaves, at every scale: without this small mips get a dark rim."""
    h, w = weight.shape
    if h < 2 and w < 2: return picture
    ph, pw = h + h % 2, w + w % 2
    p = np.zeros((ph, pw, picture.shape[2]), np.float32)
    k = np.zeros((ph, pw), np.float32)
    p[:h, :w], k[:h, :w] = picture * weight[..., None], weight
    total = p.reshape(ph // 2, 2, pw // 2, 2, -1).sum((1, 3))
    count = k.reshape(ph // 2, 2, pw // 2, 2).sum((1, 3))
    small = fill(total / np.maximum(count, 1e-6)[..., None], np.minimum(count, 1))
    big = small.repeat(2, 0).repeat(2, 1)[:h, :w]
    return picture * weight[..., None] + big * (1 - weight[..., None])


def save(path, picture):
    h, w = picture.shape[:2]
    if picture.shape[2] == 3: picture = np.dstack([picture, np.ones((h, w))])
    image = bpy.data.images.new('out', w, h, alpha=True, is_data=True)
    image.alpha_mode = 'CHANNEL_PACKED'  # colour under alpha 0 has to survive
    image.pixels.foreach_set(picture.astype(np.float32).clip(0, 1).ravel())
    image.file_format = 'PNG'
    image.save(filepath=path)
    bpy.data.images.remove(image)


def srgb(v): return np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-6) ** (1 / 2.4) - .055)


def main():
    o = options()
    began, base = time.time(), os.path.abspath(o.out)
    load(o.source)
    os.makedirs(os.path.dirname(base), exist_ok=True)
    meshes = sorted((t for t in bpy.context.scene.objects if t.type == 'MESH' and not t.hide_render and len(t.data.polygons)), key=lambda t: t.name)
    groups = {t.name: [t] for t in meshes}
    if o.cards:
        pairs = [part.split('=') for part in o.cards.split(';') if '=' in part]
        groups = {name.strip(): [t for t in meshes if matches(t.name, patterns)] for name, patterns in pairs}
    empty = [name for name, things in groups.items() if not things]
    if empty or not groups: sys.exit(f'No mesh for {", ".join(empty) or "any card"}. The file holds: {", ".join(t.name for t in meshes) or "nothing"}')
    cards = [Card(name, things, choose(name, o.view, 'front')) for name, things in groups.items()]
    for c in cards: c.density = float(choose(c.name, o.density, '1'))
    scale = arrange(cards, o.size, o.gap)
    print(f'ATLAS {len(cards)} cards at {scale:.0f} pixels per metre')

    colour, detail = np.zeros((o.size, o.size, 4), np.float32), np.zeros((o.size, o.size, 4), np.float32)
    detail[:] = (.5, .5, 1, 1)
    studio, info = Studio(o.samples, o.solid), {'rect': 'u0, v0, u1, v1 from the top left (texture.flipY = false)', 'colour': f'{os.path.basename(base)}-colour.png',
                                               'detail': f'{os.path.basename(base)}-detail.png', 'size': o.size, 'cards': {}}
    for c in cards:
        alpha, plain, normal, inside, thin = studio.take(c, scale, o.gap)
        normal = dome(normal, alpha, o.bend)
        x, y, w, h = c.tile
        tile = np.zeros((h, w, 9), np.float32)
        full = np.zeros((h, w), np.float32)
        core = (slice(o.gap, h - o.gap), slice(o.gap, w - o.gap))
        tile[core] = np.dstack([plain, normal[..., :2] * .5 + .5, inside, thin, alpha, alpha])
        full[core] = np.where(alpha > .25, alpha, 0)
        spread = fill(tile[..., :7], np.where(full > 0, 1, 0).astype(np.float32))
        rows = slice(o.size - y - h, o.size - y)  # tiles count from the top, pixels from the bottom
        colour[rows, x:x + w] = np.dstack([srgb(spread[..., :3]), tile[..., 7]])
        detail[rows, x:x + w] = spread[..., 3:7]
        cover = float(alpha.mean())
        tone = (plain * alpha[..., None]).sum((0, 1)) / max(alpha.sum(), 1e-3)
        g = o.gap
        info['cards'][c.name] = {'rect': [round(v / o.size, 6) for v in (x + g, y + g, x + w - g, y + h - g)],
                                 'width': round(float(w - 2 * g) / (scale * c.density), 4), 'height': round(float(h - 2 * g) / (scale * c.density), 4),
                                 'left': round(float(c.left), 4), 'bottom': round(float(c.bottom), 4), 'cover': round(cover, 3), 'mean': [round(float(v), 4) for v in tone]}
        print(f'CARD {c.name}: {w - 2 * g} x {h - 2 * g} pixels, {c.width:.2f} x {c.height:.2f} m, {cover * 100:.0f}% covered, open {float((inside * alpha).sum() / max(alpha.sum(), 1e-3)):.2f}, mean colour {[round(float(v), 3) for v in tone]}', flush=True)
        if cover < .2: print('  Mostly empty: the phone pays for every empty pixel. Turn the plant, or cut it into two cards.')
        if min(w, h) - 2 * g < 24: print('  Under 24 pixels on one side: give it more --density.')
    save(base + '-colour.png', colour)
    save(base + '-detail.png', detail)
    lit = detail[..., :2] * 2 - 1
    lit = np.dstack([lit, np.sqrt(np.maximum(1 - (lit ** 2).sum(2), 0))]) @ np.array((-.5, .6, .62), np.float32)
    ground, a = np.full((o.size, o.size, 3), .45, np.float32), colour[..., 3:]
    shaded = np.repeat((lit.clip(0, 1) * .8 + .2)[..., None] * detail[..., 2:3], 3, 2)
    save(base + '-check.png', np.hstack([colour[..., :3] * a + ground * (1 - a), shaded * a + ground * (1 - a)])[::2, ::2])
    with open(base + '.json', 'w') as f: json.dump(info, f, indent=1)
    print(f'WROTE {base}-colour.png ({os.path.getsize(base + "-colour.png") / 1e3:.0f} KB), -detail.png ({os.path.getsize(base + "-detail.png") / 1e3:.0f} KB), .json and -check.png, {time.time() - began:.0f} s in all')


main()
