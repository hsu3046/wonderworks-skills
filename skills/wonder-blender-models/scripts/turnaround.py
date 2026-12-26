#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Contact sheet of a model: one column for each view, one row for each way of looking.

rows
  color       its own materials in even light
  flat        only the colour picture, no light: shadows painted into the texture show here
  clay        grey, light from one side: shape without the help of the picture. Back faces are RED (flipped faces, holes)
  wire        triangles
  uv          numbered squares: big squares = little texture, slanted squares = stretch, breaks = seams
  normal      direction of the shaded surface: stains and steps are shading faults
  silhouette  black on white: does it read, are arm and leg gaps open
  backlight   light only from behind: slits, thin places, badly closed collars and sleeves
  zebra       stripes reflected from a polished surface: a kink in a stripe is a kink in the bodywork

--compare puts a reference picture beside the model at the same height and draws the difference of the outlines."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

ROWS = ('color', 'flat', 'clay', 'wire', 'uv', 'normal', 'silhouette', 'backlight', 'zebra')


def arguments():
    p = parser(__doc__, 'turnaround.py', 'hero.glb --out look.png --rows color,clay,wire,uv --compare front=sheet.png@0/4')
    p.add_argument('model')
    p.add_argument('--out', required=True, help='contact sheet (png)')
    p.add_argument('--rows', default='color,clay', help=f'comma list of {", ".join(ROWS)} (default color,clay)')
    p.add_argument('--views', default='front,front-left,left,back,right', help='comma list of ' + ', '.join(VIEWS) + ', or azimuth:elevation in degrees such as 30:15. "turn8" = eight steps around')
    p.add_argument('--front', choices=FRONTS, default='-y', help=FRONT_HELP)
    p.add_argument('--size', type=int, default=420, help='side of one cell in pixels (default 420)')
    p.add_argument('--close', help='"top" for the upper quarter (a face), or x,y,z,radius in metres, Blender axes')
    p.add_argument('--frame', type=int, help='frame of an animation in the file')
    p.add_argument('--samples', type=int, default=8)
    p.add_argument('--engine', choices=('eevee', 'cycles'), default='eevee', help='eevee needs a graphics card; cycles also runs on a server without one')
    p.add_argument('--compare', action='append', default=[], metavar='VIEW=PICTURE', help='picture of one figure on a plain background; "file.png@0/4" takes the first of four equal columns. Can be repeated. Written to <out>-compare.png')
    return parse(p)


def material(name, build):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, k = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out = n.new('ShaderNodeOutputMaterial')
    k.new(build(n, k), out.inputs['Surface'])
    return m


def emit(n, k, colour=None, value=(0, 0, 0, 1)):
    e = n.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = value
    if colour:
        k.new(colour, e.inputs['Color'])
    return e.outputs[0]


def matt(n, k, colour=None, value=(.42, .42, .42, 1), rough=.75):
    b = n.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value = value, rough
    if colour:
        k.new(colour, b.inputs['Base Color'])
    return b.outputs[0]


def red_back(n, k, face):
    g, m = n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeMixShader')
    k.new(g.outputs['Backfacing'], m.inputs['Fac'])
    k.new(face, m.inputs[1])
    k.new(emit(n, k, value=(1, .01, .01, 1)), m.inputs[2])
    return m.outputs[0]


def wire(n, k):
    w, m = n.new('ShaderNodeWireframe'), n.new('ShaderNodeMixShader')
    w.use_pixel_size = True
    w.inputs['Size'].default_value = 1
    k.new(w.outputs[0], m.inputs['Fac'])
    k.new(matt(n, k, value=(.7, .7, .7, 1)), m.inputs[1])
    k.new(emit(n, k, value=(.01, .02, .06, 1)), m.inputs[2])
    return m.outputs[0]


def checker(n, k):
    im = bpy.data.images.new('grid', 1024, 1024)
    im.generated_type = 'COLOR_GRID'
    t = n.new('ShaderNodeTexImage')
    t.image = im
    return matt(n, k, t.outputs['Color'], rough=1)


def direction(n, k):
    g, a = n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeVectorMath')
    a.operation = 'MULTIPLY_ADD'
    a.inputs[1].default_value = a.inputs[2].default_value = (.5, .5, .5)
    k.new(g.outputs['Normal'], a.inputs[0])
    return emit(n, k, a.outputs[0])


def zebra(n, k):
    c, s, m, r = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeMath'), n.new('ShaderNodeValToRGB')
    k.new(c.outputs['Reflection'], s.inputs[0])
    m.operation = 'PINGPONG'
    m.inputs[1].default_value = .09
    k.new(s.outputs['Z'], m.inputs[0])
    k.new(m.outputs[0], r.inputs[0])
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .04, .05
    return emit(n, k, r.outputs[0])


def glow(meshes, on):
    """Every material shows its plain base colour instead of being lit."""
    for m in {m for o in meshes for m in o.data.materials if m and m.node_tree}:
        n, k = m.node_tree.nodes, m.node_tree.links
        out, b = next((x for x in n if x.type == 'OUTPUT_MATERIAL' and x.is_active_output), None), next((x for x in n if x.type == 'BSDF_PRINCIPLED'), None)
        if not out or not b:
            continue
        e = n.get('glow') or n.new('ShaderNodeEmission')
        e.name = 'glow'
        s = b.inputs['Base Color']
        e.inputs['Color'].default_value = s.default_value
        if s.links:
            k.new(s.links[0].from_socket, e.inputs['Color'])
        k.new((e if on else b).outputs[0], out.inputs['Surface'])


def sun(scene, name):
    l = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN'))
    l.data.angle = .1
    scene.collection.objects.link(l)
    return l


def reach(p, front, azimuth, elevation):
    """Half the side of the square that holds all points in this view."""
    f = np.array(FRONTS[front], float)
    a, e = np.radians(azimuth), np.radians(elevation)
    left = np.cross((0, 0, 1), f)
    d = (f * np.cos(a) + left * np.sin(a)) * np.cos(e) + np.array((0, 0, np.sin(e)))
    right = -f * np.sin(a) + left * np.cos(a)
    return max(np.abs(p @ right).max(), np.abs(p @ np.cross(d, right)).max())


def main():
    a = arguments()
    rows = a.rows.split(',')
    if set(rows) - set(ROWS):
        die(f'unknown row {sorted(set(rows) - set(ROWS))}; use {", ".join(ROWS)}')
    views = []
    for v in ([f'{i * 45}:0' for i in range(8)] if a.views == 'turn8' else a.views.split(',')):
        try:
            views.append((v, VIEWS[v] if v in VIEWS else tuple(float(x) for x in v.split(':'))))
            views[-1][1][1]
        except (ValueError, IndexError):
            die(f'unknown view "{v}"')
    compare = [c.partition('=')[::2] for c in a.compare]
    for v, f in compare:
        if v not in VIEWS or not f:
            die('write --compare front=picture.png with one of ' + ', '.join(VIEWS))
    a.out = output(a.out, a.model, *(f.rsplit('@', 1)[0] for _, f in compare))
    meshes = load(a.model)
    scene = bpy.context.scene
    if a.frame is not None:
        scene.frame_set(a.frame)
    for o in bpy.data.objects:                       # only the model, no lights or helpers of the file
        if o.type != 'ARMATURE':
            o.hide_render = o not in meshes
    deps, pts = bpy.context.evaluated_depsgraph_get(), []
    for o in meshes:
        e = o.evaluated_get(deps)
        m = np.array(e.matrix_world)
        pts.append(get(e.data.vertices, 'co', 3) @ m[:3, :3].T + m[:3, 3])
    pts = np.concatenate(pts)
    lo, hi = pts.min(0), pts.max(0)
    centre = (lo + hi) / 2
    half = max(reach(pts - centre, a.front, *v) for _, v in views) * 1.05
    if a.close == 'top':
        r = (hi[2] - lo[2]) * .13
        top = pts[pts[:, 2] > hi[2] - r * 2]
        centre, half = np.r_[(top.min(0) + top.max(0))[:2] / 2, hi[2] - r], r * 1.1
    elif a.close:
        try:
            x, y, z, half = (float(q) for q in a.close.split(','))
            centre = np.array((x, y, z))
        except ValueError:
            die('--close needs "top" or x,y,z,radius')
    engine(scene, a.engine, a.samples)
    scene.render.film_transparent = True
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = 'PNG', 'RGBA'
    scene.view_settings.view_transform, scene.view_settings.look = 'Standard', 'None'
    world = scene.world or bpy.data.worlds.new('w')
    scene.world = world
    world.use_nodes = True
    back = next((n for n in world.node_tree.nodes if n.type == 'BACKGROUND'), None) or world.node_tree.nodes.new('ShaderNodeBackground')
    key, fill = sun(scene, 'key'), sun(scene, 'fill')
    looks = dict(clay=lambda: material('clay', lambda n, k: red_back(n, k, matt(n, k))), wire=lambda: material('wire', wire), uv=lambda: material('uv', checker),
                 normal=lambda: material('normal', direction), silhouette=lambda: material('black', lambda n, k: emit(n, k)), zebra=lambda: material('zebra', zebra))
    looks = {r: looks[r]() for r in set(rows) | ({'silhouette'} if compare else set()) if r in looks}
    light = dict(color=(.75, 1.6, .5), clay=(.18, 3.2, .35), wire=(.6, 1.8, .3), uv=(.7, 1.5, .4), backlight=(.03, 9, 9))
    tmp = tempfile.mkdtemp()

    def shoot(row, view, size, centre, half):
        scene.view_layers[0].material_override = looks.get(row)
        w, k, f = light.get(row, (0, 0, 0))
        back.inputs['Strength'].default_value, back.inputs['Color'].default_value = w, (1, 1, 1, 1)
        glow(meshes, row == 'flat')
        cam, d = camera(scene, a.front, *view, centre, half)
        key.data.energy, fill.data.energy = k, f
        q = cam.rotation_euler.to_quaternion()
        # Lights travel with the camera, so every view is lit the same way.
        a1, a2 = {'clay': ((-1, .7, .45), (1, .2, .6)), 'backlight': ((-.7, .35, -.7), (.7, .35, -.7))}.get(row, ((-.75, .75, .75), (1, .2, .6)))
        key.rotation_euler, fill.rotation_euler = ((q @ Vector(d)).to_track_quat('Z', 'Y').to_euler() for d in (a1, a2))
        scene.render.resolution_x = scene.render.resolution_y = size
        scene.render.resolution_percentage = 100
        scene.render.filepath = os.path.join(tmp, 'cell.png')
        with quiet():
            bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(scene.render.filepath, check_existing=False)
        im.colorspace_settings.name = 'Non-Color'
        p = pixels(im)
        bpy.data.images.remove(im)
        return p

    ground = dict(silhouette=1., backlight=.16, zebra=.5)
    sheet = []
    for row in rows:
        line = []
        for _, v in views:
            p = shoot(row, v, a.size, centre, half)
            line.append(p[..., :3] * p[..., 3:] + (1 - p[..., 3:]) * ground.get(row, .86))
        sheet.append(np.concatenate(line, 1))
    save_picture(np.concatenate(sheet[::-1], 0), a.out)
    say(f'sheet {a.out}: {len(views) * a.size} x {len(rows) * a.size}')
    say('columns:', ', '.join(n for n, _ in views))
    say('rows:', ', '.join(rows))
    say(f'model {hi[0] - lo[0]:.3f} x {hi[1] - lo[1]:.3f} x {hi[2] - lo[2]:.3f} m; one cell shows {half * 2:.3f} m')
    if compare:
        lines, S = [], 640
        for v, f in compare:
            ref = picture(f)
            mask = foreground(ref)
            x0, x1, y0, y1 = box_of(mask)
            mid = (lo + hi) / 2
            whole = reach(pts - mid, a.front, *VIEWS[v]) * 1.06
            own, black = shoot('color', VIEWS[v], S, mid, whole), shoot('silhouette', VIEWS[v], S, mid, whole)[..., 3] > .5
            bx0, bx1, by0, by1 = box_of(black)
            s = (by1 - by0) / (y1 - y0)              # same height, feet on the same line, centred by the outline
            yy = ((np.arange(S) - by0 + .5) / s + y0).astype(int)
            xx = ((np.arange(S) - (bx0 + bx1) / 2 + .5) / s + (x0 + x1) / 2).astype(int)
            inside = ((yy >= 0) & (yy < ref.shape[0]))[:, None] & ((xx >= 0) & (xx < ref.shape[1]))[None]
            yy, xx = yy.clip(0, ref.shape[0] - 1), xx.clip(0, ref.shape[1] - 1)
            pic, m = ref[yy][:, xx, :3] * inside[..., None] + ~inside[..., None] * .86, mask[yy][:, xx] & inside
            diff = np.full((S, S, 3), .95, np.float32)
            diff[m & black], diff[black & ~m], diff[m & ~black] = .72, (.9, .15, .1), (.1, .35, .95)
            lines.append(np.concatenate([pic, own[..., :3] * own[..., 3:] + (1 - own[..., 3:]) * .86, diff], 1))
            iou = (m & black).sum() / (m | black).sum()
            say(f'compare {v}: outlines agree {iou:.1%}; width/height picture {(x1 - x0) / (y1 - y0):.3f}, model {(bx1 - bx0) / (by1 - by0):.3f}')
            wide = lambda q, h: (lambda c: (c[-1] - c[0] + 1) if len(c) else 0)(np.nonzero(q[int(by0 + (by1 - by0) * h)])[0]) / (by1 - by0)
            say('  width at height ' + ', '.join(f'{h:.0%}: {wide(m, h):.3f}/{wide(black, h):.3f}' for h in (.1, .25, .4, .55, .7, .85, .95)) + '  (picture/model)')
        path = os.path.splitext(a.out)[0] + '-compare.png'
        save_picture(np.concatenate(lines[::-1], 0), path)
        say(f'comparison {path}: picture | model | outline (red = only the model, blue = only the picture)')


main()
