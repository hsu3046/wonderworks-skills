#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Helpers shared by the Blender scripts in this folder. Not run on its own. Tested with Blender 5.2.2 LTS."""
import argparse, contextlib, os, re, sys, warnings

warnings.filterwarnings('ignore', category=DeprecationWarning)     # use_nodes: needed by older versions, harmless in new ones
try:
    import bpy
    import numpy as np
    from mathutils import Vector
except ImportError:            # plain Python: only --help works
    bpy = None

FRONTS = {'-y': (0, -1, 0), '+y': (0, 1, 0), '-x': (-1, 0, 0), '+x': (1, 0, 0)}
FRONT_HELP = ('direction the model faces inside Blender: -y (default; what glTF calls +Z, the Three.js habit), +y, -x or +x. '
              'Write it as --front=-y. Generators often use +x or -x: look at one turnaround first')


def say(*a):
    print(*a, flush=True)


def die(text):
    say('ERROR:', text)
    sys.exit(1)


@contextlib.contextmanager
def quiet():
    """Hides the progress lines that Blender prints itself. Errors still arrive as exceptions."""
    sys.stdout.flush()
    keep, hole = os.dup(1), os.open(os.devnull, os.O_WRONLY)
    os.dup2(hole, 1)
    try:
        yield
    finally:
        sys.stdout.flush()
        os.dup2(keep, 1)
        os.close(keep)
        os.close(hole)


def parser(doc, script, example):
    return argparse.ArgumentParser(prog=f'blender --background --python {script} --', description=doc, formatter_class=argparse.RawDescriptionHelpFormatter,
                                   epilog=f'example:\n  blender --background --python {script} -- {example}\n\nTested with Blender 5.2.2 LTS.')


def parse(p):
    """Arguments after "--" when Blender runs the script, all of them in plain Python (help only)."""
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ([] if bpy else sys.argv[1:])
    r = p.parse_args(a)
    if bpy is None:
        die(f'this script runs inside Blender: {p.prog} <arguments>')
    return r


def output(path, *inputs):
    """Absolute output path; makes the folder and refuses to write over an input."""
    path = os.path.abspath(os.path.expanduser(path))
    for i in inputs:
        if i and os.path.exists(path) and os.path.samefile(path, os.path.expanduser(i)):
            die(f'{path} is an input. Give another output name.')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def load(path):
    """Opens a model in an empty scene and returns its mesh objects."""
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(path):
        die(f'no such file: {path}')
    kind = os.path.splitext(path)[1].lower()
    if kind == '.blend':
        with quiet():
            bpy.ops.wm.open_mainfile(filepath=path)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        if kind != '.blend':
            append(path)
    except RuntimeError as e:
        die(f'Blender could not read {path}: {e}')
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH' and len(o.data.polygons)]
    # The glTF importer adds a small sphere that only draws the bones.
    shapes = {b.custom_shape for o in bpy.context.scene.objects if o.type == 'ARMATURE' for b in o.pose.bones if b.custom_shape}
    meshes = [o for o in meshes if o not in shapes]
    if not meshes:
        die(f'{path} holds no mesh with faces.')
    return meshes


def append(path):
    """Imports a file into the current scene and returns the new objects."""
    kind, old = os.path.splitext(path)[1].lower(), set(bpy.data.objects)
    run = {'.glb': lambda: bpy.ops.import_scene.gltf(filepath=path), '.gltf': lambda: bpy.ops.import_scene.gltf(filepath=path),
           '.fbx': lambda: bpy.ops.import_scene.fbx(filepath=path), '.obj': lambda: bpy.ops.wm.obj_import(filepath=path),
           '.ply': lambda: bpy.ops.wm.ply_import(filepath=path), '.stl': lambda: bpy.ops.wm.stl_import(filepath=path)}.get(kind)
    if not run:
        die(f'cannot open {kind or "a file without an ending"}; use glb, gltf, blend, fbx, obj, ply or stl.')
    with quiet():
        run()
    return [o for o in bpy.data.objects if o not in old]


def pick(*objects):
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objects:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def get(collection, name, width, kind=np.float32 if bpy else None):
    a = np.empty(len(collection) * width, kind)
    collection.foreach_get(name, a)
    return a.reshape(-1, width) if width > 1 else a


def coords(o, world=False):
    v = get(o.data.vertices, 'co', 3)
    if world:
        m = np.array(o.matrix_world, dtype=np.float32)
        v = v @ m[:3, :3].T + m[:3, 3]
    return v


def triangles(me):
    """(vertex index, loop index), both n x 3."""
    me.calc_loop_triangles()
    return get(me.loop_triangles, 'vertices', 3, np.int32), get(me.loop_triangles, 'loops', 3, np.int32)


def uvs(me, loops):
    """n x 3 x 2 of the active layer, or None."""
    return get(me.uv_layers.active.data, 'uv', 2)[loops] if me.uv_layers.active else None


def cross2(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def area3(p):
    return np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2


def area2(p):
    return cross2(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) / 2


def weld(v, tol):
    """Joins points of the same grid cell: index of the joined point for each point, and one source index for each joined point."""
    _, first, inv = np.unique(np.round(v / tol).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    return inv.ravel().astype(np.int64), first


def labels(n, a, b):
    """Connected groups among n items with links a-b: a number 0.. for each item."""
    lab = np.arange(n)
    while True:
        m = np.minimum(lab[a], lab[b])
        new = lab.copy()
        np.minimum.at(new, a, m)
        np.minimum.at(new, b, m)
        new = new[new]
        if (new == lab).all():
            return np.unique(lab, return_inverse=True)[1].ravel()
        lab = new


def edges_of(t):
    """Sorted unique edges of triangles, how many faces share each, and the edge index of the 3 sides of every face."""
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1).astype(np.int64)
    key = e[:, 0] * (int(t.max()) + 1) + e[:, 1]
    _, first, inv, count = np.unique(key, return_index=True, return_inverse=True, return_counts=True)
    return e[first], count, inv.reshape(3, -1).T


def raster(p, size, limit=6_000_000):
    """Pixels whose centre lies in each 2D triangle. p: n x 3 x 2 in pixels (y up). Yields triangle index, x, y, weights of the 3 corners."""
    lo = np.ceil(p.min(1) - .5).astype(np.int64).clip(0, size)
    hi = np.floor(p.max(1) - .5).astype(np.int64).clip(-1, size - 1)
    wide = (hi - lo + 1).max(1)
    d = cross2(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    ok = ((hi - lo) >= 0).all(1) & (np.abs(d) > 1e-12)
    k = 1
    while k < size * 2:
        ids = np.nonzero(ok & (wide <= k) & (wide > k // 2))[0]
        gy, gx = (g.ravel() for g in np.mgrid[:k, :k])
        step = max(1, limit // (k * k))
        for s in range(0, len(ids), step):
            i = ids[s:s + step]
            x, y = lo[i, 0, None] + gx, lo[i, 1, None] + gy
            q = np.stack([x + .5, y + .5], -1)
            a, b, c = (p[i, j][:, None] for j in range(3))
            w0, w1 = cross2(b - q, c - q) / d[i, None], cross2(c - q, a - q) / d[i, None]
            w2 = 1 - w0 - w1
            r, col = np.nonzero((w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6) & (x <= hi[i, 0, None]) & (y <= hi[i, 1, None]))
            yield i[r], x[r, col], y[r, col], np.stack([w0[r, col], w1[r, col], w2[r, col]], 1)
        k *= 2


def pixels(image):
    """height x width x 4, bottom row first."""
    w, h = image.size
    a = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(a)
    return a.reshape(h, w, 4)


def save_picture(a, path, data=False):
    """Saves values 0..1 as they are (already encoded for the screen, or plain data)."""
    h, w = a.shape[:2]
    if a.shape[2] == 3:
        a = np.concatenate([a, np.ones((h, w, 1), a.dtype)], 2)
    im = bpy.data.images.new(os.path.splitext(os.path.basename(path))[0], w, h, alpha=True)
    im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
    im.pixels.foreach_set(np.ascontiguousarray(a, np.float32).ravel())
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()
    return im


REGION_HELP = ('box:x0,y0,z0,x1,y1,z1 | sphere:x,y,z,r | group:VERTEX_GROUP, in metres of the finished model (Blender axes, Z up); '
               'mirror-box and mirror-sphere also act on the other side of x = 0')


def region(text, v, o=None, soft=.15):
    """0..1 for each point: 1 inside, fading to 0 over `soft` of the size of the shape."""
    kind, _, rest = text.partition(':')
    if kind == 'group':
        g = o.vertex_groups.get(rest) if o else None
        if not g:
            die(f'no vertex group "{rest}" on the mesh.')
        out = np.zeros(len(v), np.float32)
        for x in o.data.vertices:
            for q in x.groups:
                if q.group == g.index:
                    out[x.index] = q.weight
        return out
    try:
        n = [float(x) for x in rest.split(',')]
    except ValueError:
        n = []
    shape = kind.replace('mirror-', '')
    if (shape, len(n)) not in (('box', 6), ('sphere', 4)):
        die(f'cannot read the region "{text}". Use {REGION_HELP}.')
    q = v.copy()
    if kind.startswith('mirror-'):
        q[:, 0] = np.abs(q[:, 0])
    if shape == 'sphere':
        d, s = np.linalg.norm(q - n[:3], axis=1) - n[3], n[3] * soft
    else:
        a, b = np.minimum(n[:3], n[3:]), np.maximum(n[:3], n[3:])
        d, s = np.maximum(a - q, q - b).max(1), (b - a).min() * soft
    return np.clip(1 - d / max(s, 1e-6), 0, 1).astype(np.float32)


def upright(o, front, height=0, normals=False):
    """Turns the mesh data so that it faces -Y, stands on z = 0, is centred on x = y = 0 and, if asked, has this height.
    normals=True keeps the shading stored in the file; without it Blender works the normals out again."""
    v = coords(o, True)
    f = np.array(FRONTS[front], np.float32)
    side = np.cross((0, 0, 1), f)                   # what becomes +X: the model's own left
    turn = np.stack([side, -f, (0, 0, 1)])
    v = v @ turn.T.astype(np.float32)
    keep = None
    if normals and o.data.has_custom_normals:
        keep = get(o.data.corner_normals, 'vector', 3) @ np.linalg.inv(turn @ np.array(o.matrix_world)[:3, :3])
        keep /= np.linalg.norm(keep, axis=1).clip(1e-9)[:, None]
    lo, hi = v.min(0), v.max(0)
    s = height / (hi[2] - lo[2]) if height else 1
    v = (v - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]) * s
    o.parent = None
    o.matrix_world.identity()
    if o.data.has_custom_normals:
        pick(o)
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    o.data.vertices.foreach_set('co', v.astype(np.float32).ravel())
    o.data.update()
    if keep is not None:
        o.data.normals_split_custom_set(keep.tolist())
    return s


def join(meshes, name):
    """One object from several, without modifiers and shape keys; every material is kept."""
    for o in meshes:
        o.modifiers.clear()
        if o.data.users > 1:
            o.data = o.data.copy()
        if o.data.shape_keys:
            o.shape_key_clear()
        m = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = m
        layer = o.data.uv_layers.active
        if layer:
            layer.name = 'UVMap'
    pick(*meshes)
    if len(meshes) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    return o


def picture(spec):
    """Loads "file.png" or one of n equal columns, "file.png@k/n" (k from 0). Returns height x width x 4 as stored, bottom row first."""
    path, k, n = spec, 0, 1
    part = re.fullmatch(r'(.+)@(\d+)/(\d+)', spec)
    if part:
        path, k, n = part[1], int(part[2]), int(part[3])
        if k >= n:
            die(f'"{spec}": columns are counted from 0, so the last of {n} is @{n - 1}/{n}.')
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(path):
        die(f'no such picture: {path}')
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = 'Non-Color'       # keep the stored values
    a = pixels(im)
    w = a.shape[1] // n
    return a[:, k * w:(k + 1) * w].copy()


def foreground(a, limit=.05):
    """Mask of the figure: by alpha if there is any. Otherwise the background is read row by row at the left and right edge,
    so that a graded studio wall does no harm. A soft shadow on the floor counts as background, and so does a closed gap,
    such as the one between arm and hip."""
    if a[..., 3].min() < .5:
        return a[..., 3] > .5
    f = max(1, max(a.shape[:2]) // 700)
    s = a[::f, ::f, :3]
    h, w = s.shape[:2]
    band, k = max(3, w // 40), max(2, h // 150)
    side = np.stack([np.median(s[:, :band], 1), np.median(s[:, -band:], 1)], 1)
    usual = np.median(np.r_[side[:, 0], side[:, 1], s[-band:].reshape(-1, 3)], 0)
    for j in (0, 1):                                 # rows where something else reaches the edge: a neighbour's hand
        tone = side[:, j].mean(1, keepdims=True).clip(.02)
        bad = (np.abs(side[:, j] - usual).max(1) > .3) | (np.abs(side[:, j] / tone - usual / usual.mean()).max(1) > .1)
        good = np.convolve(bad, np.ones(h // 60 * 2 + 1), 'same') < .5      # and a few rows around it, blurred with it
        if good.any():
            side[:, j] = np.stack([np.interp(np.arange(h), np.nonzero(good)[0], side[good, j, c]) for c in range(3)], 1)
    side = np.mean([np.pad(side, ((k, k), (0, 0), (0, 0)), 'edge')[i:i + h] for i in range(2 * k + 1)], 0)
    x = np.linspace(0, 1, w)[None, :, None]
    back = side[:, :1] * (1 - x) + side[:, 1:] * x
    plain = np.abs(s - back).max(2) < limit
    i, link = np.arange(h * w).reshape(h, w), lambda m: (m[:, 1:] & m[:, :-1], m[1:] & m[:-1])

    def groups(m):
        r, d = link(m)
        return labels(h * w, np.r_[i[:, 1:][r], i[1:][d]], np.r_[i[:, :-1][r], i[:-1][d]]).reshape(h, w)

    def outside(plain):
        lab, edge = groups(plain), np.zeros((h, w), bool)
        edge[[0, -1]] = edge[:, [0, -1]] = True
        size = np.bincount(lab[plain], minlength=lab.max() + 1)
        return plain & (np.isin(lab, np.unique(lab[edge & plain])) | (size[lab] > h * w * .001))

    def big(m):
        lab = groups(m)
        size = np.bincount(lab[m], minlength=lab.max() + 1)
        at_edge = np.isin(lab, np.unique(np.r_[lab[:, 0][m[:, 0]], lab[:, -1][m[:, -1]]]))
        return m & (size[lab] > size.max() * .03) & (~at_edge | (size[lab] == size.max())) if m.any() else m
    m = big(~outside(plain))
    if m.any():                                      # same tint as the background, only darker, at the height of the feet
        y = np.nonzero(m.any(1))[0]
        dark, tint = s.mean(2) / back.mean(2).clip(.02), np.abs(s / s.mean(2, keepdims=True).clip(.02) - back / back.mean(2, keepdims=True).clip(.02)).max(2)
        low = np.arange(h)[:, None] < y[0] + (y[-1] - y[0]) * .15        # row 0 is the bottom
        m = big(~outside(plain | low & (tint < .08) & (dark > .45) & (dark < 1.08)))
    return np.repeat(np.repeat(m, f, 0), f, 1)[:a.shape[0], :a.shape[1]] if f > 1 else m


def box_of(mask):
    """x0, x1, y0, y1 of a mask, ignoring lone pixels."""
    ys, xs = np.nonzero(mask.sum(1) > 1)[0], np.nonzero(mask.sum(0) > 1)[0]
    if not len(ys) or not len(xs):
        die('found no figure in a picture. Use a plain background or a transparent one.')
    if (xs[0] == 0 or xs[-1] == mask.shape[1] - 1):
        say('  NOTE the figure touches the edge of its picture: it is cut off, or a shadow on the floor was taken for a part of it.')
        say('       Cut the views apart by hand, or give them a transparent background.')
    return xs[0], xs[-1] + 1, ys[0], ys[-1] + 1


def engine(scene, name='eevee', samples=8):
    if name == 'cycles':
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = 'CPU', samples * 2, False
        return
    for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            scene.render.engine = e
            break
        except TypeError:
            continue
    scene.eevee.taa_render_samples = samples


def camera(scene, front, azimuth, elevation, centre, half):
    """Straight (orthographic) camera. azimuth 0 = front, 90 = the model's left side, 180 = back."""
    cam = scene.camera
    if not cam or cam.name != 'look':
        cam = bpy.data.objects.new('look', bpy.data.cameras.new('look'))
        scene.collection.objects.link(cam)
        scene.camera = cam
        cam.data.type = 'ORTHO'
    f = Vector(FRONTS[front])
    left = Vector((0, 0, 1)).cross(f)
    a, e = np.radians(azimuth), np.radians(elevation)
    d = (f * float(np.cos(a)) + left * float(np.sin(a))) * float(np.cos(e)) + Vector((0, 0, float(np.sin(e))))
    cam.location = Vector(centre) + d * half * 20
    cam.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    cam.data.ortho_scale, cam.data.clip_start, cam.data.clip_end = half * 2, half * .1, half * 40
    return cam, d


VIEWS = {'front': (0, 0), 'left': (90, 0), 'back': (180, 0), 'right': (270, 0), 'front-left': (40, 12), 'front-right': (320, 12), 'back-left': (140, 12), 'back-right': (220, 12), 'top': (0, 90), 'bottom': (0, -90)}


def flood(a, known):
    """Fills everything outside `known`: a few rings from the neighbours, the rest with ever coarser averages. Quick at any size."""
    a, known = a.copy(), known.copy()
    if not known.any():
        return a
    for _ in range(6):                               # rings keep the colour next to a chart exact
        hole = ~known
        w, v = np.pad(known.astype(np.float32), 1), np.pad(a * known[..., None], ((1, 1), (1, 1), (0, 0)))
        n = w[:-2, 1:-1] + w[2:, 1:-1] + w[1:-1, :-2] + w[1:-1, 2:] + w[:-2, :-2] + w[2:, 2:] + w[:-2, 2:] + w[2:, :-2]
        t = v[:-2, 1:-1] + v[2:, 1:-1] + v[1:-1, :-2] + v[1:-1, 2:] + v[:-2, :-2] + v[2:, 2:] + v[:-2, 2:] + v[2:, :-2]
        f = hole & (n > 0)
        a[f] = t[f] / n[f][:, None]
        known |= f
    small, weight, stack = a * known[..., None], known.astype(np.float32)[..., None], []
    while min(small.shape[:2]) > 1:
        stack.append((small, weight))
        h, w = small.shape[0] // 2, small.shape[1] // 2
        small, weight = (q[:h * 2, :w * 2].reshape(h, 2, w, 2, -1).mean((1, 3)) for q in (small, weight))
    fill = small / np.maximum(weight, 1e-8)
    for s, w in stack[::-1]:
        up = np.repeat(np.repeat(fill, 2, 0), 2, 1)
        up = np.pad(up, ((0, s.shape[0] - up.shape[0]), (0, s.shape[1] - up.shape[1]), (0, 0)), 'edge') if up.shape[:2] != s.shape[:2] else up
        fill = np.where(w > 1e-6, s / np.maximum(w, 1e-8), up)
    return np.where(known[..., None], a, fill)


def chart_of_faces(me):
    """Chart number of every triangle of a triangulated mesh, by shared vertex and texture position."""
    t, l = triangles(me)
    u = uvs(me, l)
    key = np.concatenate([t.reshape(-1, 1), np.round(u.reshape(-1, 2) * 32768)], 1).astype(np.int64)
    c = np.unique(key, axis=0, return_inverse=True)[1].ravel().reshape(-1, 3)
    return labels(c.max() + 1, np.r_[c[:, 0], c[:, 1]], np.r_[c[:, 1], c[:, 2]])[c[:, 0]]


def surface(name, images, roughness=.8):
    """glTF material from pictures: color, normal, orm (R shade, G roughness, B metal)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, k = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = roughness, 0

    def tex(im):
        t = n.new('ShaderNodeTexImage')
        t.image, t.extension = im, 'EXTEND'
        return t.outputs['Color']
    if 'color' in images:
        k.new(tex(images['color']), b.inputs['Base Color'])
    if 'normal' in images:
        x = n.new('ShaderNodeNormalMap')
        k.new(tex(images['normal']), x.inputs['Color'])
        k.new(x.outputs[0], b.inputs['Normal'])
    if 'orm' in images:
        s = n.new('ShaderNodeSeparateColor')
        k.new(tex(images['orm']), s.inputs[0])
        k.new(s.outputs['Green'], b.inputs['Roughness'])
        k.new(s.outputs['Blue'], b.inputs['Metallic'])
        group = bpy.data.node_groups.get('glTF Material Output')
        if not group:                                # the exporter finds the shade picture by this name
            group = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
            group.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
        g = n.new('ShaderNodeGroup')
        g.node_tree = group
        k.new(s.outputs['Red'], g.inputs['Occlusion'])
    return m


def export(path, *objects, **more):
    pick(*objects)
    with quiet():
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=False, **more)
    return os.path.getsize(path)
