#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Paints a model from pictures of its front, left, back and right side.

For every texel it looks where the point lands in each picture, whether something hides it there and how squarely it
faces the view. Good views are mixed; places that no picture shows take the colour of the surface around them (or keep
the old texture). Outlines are avoided on both sides, because there the background and small errors bleed in.

The model needs a texture layout: make it with reduce_and_bake.py. The pictures need flat, even light, a plain background,
no perspective, and the same pose as the model. "left" shows the figure's own left side."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

SIDES = {'front': (0, 1.), 'left': (90, .8), 'back': (180, 1.), 'right': (270, .8)}


def arguments():
    p = parser(__doc__, 'project_views.py', 'work/near.glb --out painted.glb --view front=sheet.png@0/4 --view left=sheet.png@1/4 --view back=sheet.png@2/4 --view right=sheet.png@3/4')
    p.add_argument('model')
    p.add_argument('--out', required=True, help='result (glb); the picture is written beside it as <out>-color.png')
    p.add_argument('--view', action='append', required=True, metavar='SIDE=PICTURE', help='front, left, back or right; "file.png@1/4" takes the second of four equal columns')
    p.add_argument('--front', choices=FRONTS, default='-y', help=FRONT_HELP)
    p.add_argument('--texture', type=int, default=2048)
    p.add_argument('--keep-old', action='store_true', help='places that no picture shows keep the present texture')
    p.add_argument('--only', metavar='REGION', help='paint only this part, such as the head, and keep the present texture elsewhere. ' + REGION_HELP)
    p.add_argument('--one-scale', action='store_true', help='use the scale of the height for the width too (default: width and height are fitted to the outline one by one)')
    p.add_argument('--no-match', action='store_true', help='do not match the brightness of the side pictures to front and back')
    p.add_argument('--square', type=float, default=.2, help='least facing towards a view, 0..1 (default 0.2, that is 78 degrees off)')
    return parse(p)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def soft_sample(im, x, y):
    h, w = im.shape[:2]
    x, y = np.clip(x - .5, 0, w - 1.001), np.clip(y - .5, 0, h - 1.001)
    i, j = x.astype(int), y.astype(int)
    f, g = (x - i)[:, None], (y - j)[:, None]
    return (im[j, i] * (1 - f) + im[j, i + 1] * f) * (1 - g) + (im[j + 1, i] * (1 - f) + im[j + 1, i + 1] * f) * g


def shrink(m, n, least=False):
    """Minimum (or maximum) in a square of 2n+1 pixels, by shifting."""
    f = np.minimum if not least else np.maximum
    for ax in (0, 1):
        q = m.copy()
        for k in range(1, n + 1):
            for s in (k, -k):
                r = np.roll(m, s, ax)
                q = f(q, r)
        m = q
    return m


class View:
    def __init__(s, name, spec, v, n_size, tri, one_scale):
        turn, s.trust = SIDES[name]
        a = np.radians(turn)
        s.name, s.toward, s.across = name, np.array((np.sin(a), -np.cos(a), 0)), np.array((np.cos(a), np.sin(a), 0))
        im = picture(spec)
        mask = foreground(im)
        x0, x1, y0, y1 = box_of(mask)
        # Stay away from the outline, then carry the inner colours outwards: no background can get in.
        inner = shrink(mask, max(2, round((y1 - y0) * .004)))
        s.im = flood(im[..., :3], inner)
        # Points of the model that land clearly beside the drawn figure (an arm in another pose) are not in this picture.
        s.mask = (shrink(mask, max(2, round((y1 - y0) * .006)), True).astype(np.float32) + shrink(mask, max(4, round((y1 - y0) * .014)), True)) / 2
        u, z = v @ s.across, v[:, 2]
        s.sz = (y1 - y0) / (z.max() - z.min())
        s.sx = s.sz if one_scale else (x1 - x0) / (u.max() - u.min())
        s.cx, s.mu, s.y0, s.z0 = (x0 + x1) / 2, (u.max() + u.min()) / 2, y0, z.min()
        say(f'{name}: figure {x1 - x0} x {y1 - y0} px, width scale / height scale = {s.sx / s.sz:.3f}' + ('' if abs(s.sx / s.sz - 1) < .06 else '  NOTE proportions of picture and model differ; compare them with turnaround.py --compare'))
        # Depth picture of the model itself, to know what hides what.
        s.n, s.low = n_size, np.array((u.min(), z.min()))
        s.scale = (n_size - 4) / max(np.ptp(u), np.ptp(z))
        p, d = s.place(v), v @ s.toward
        s.depth = np.full(n_size * n_size, -1e9, np.float32)
        for i, x, y, w in raster(p[tri], n_size):
            np.maximum.at(s.depth, y * n_size + x, (d[tri[i]] * w).sum(1).astype(np.float32))
        s.depth = s.depth.reshape(n_size, n_size)
        s.size = max(np.ptp(v, axis=0))
        near = shrink(s.depth, 3, True) - shrink(s.depth, 3)
        s.jump = near > s.size * .03                 # an edge where one part passes in front of another

    def place(s, p):
        return (np.stack([p @ s.across, p[:, 2]], 1) - s.low) * s.scale + 2

    def look(s, p, n, least):
        facing = n @ s.toward
        q = s.place(p).astype(int).clip(0, s.n - 1)
        seen = p @ s.toward > s.depth[q[:, 1], q[:, 0]] - s.size * .006
        w = seen * step(least, least + .35, facing) * np.clip(facing, 0, 1) ** 3 * s.trust * np.where(s.jump[q[:, 1], q[:, 0]], .05, 1)
        x, y = (p @ s.across - s.mu) * s.sx + s.cx, (p[:, 2] - s.z0) * s.sz + s.y0
        h, m = s.mask.shape
        w = w * s.mask[y.astype(int).clip(0, h - 1), x.astype(int).clip(0, m - 1)]
        c = soft_sample(s.im, x, y)
        return w.astype(np.float32), c.astype(np.float32)


def main():
    a = arguments()
    pictures = {}
    for v in a.view:
        k, _, f = v.partition('=')
        if k not in SIDES or not f:
            die('write --view front=picture.png with front, left, back or right')
        pictures[k] = f
    a.out = output(a.out, a.model)
    o = join(load(a.model), os.path.splitext(os.path.basename(a.out))[0])
    if not o.data.uv_layers.active:
        die('the model has no texture layout. Run reduce_and_bake.py first.')
    upright(o, a.front, normals=True)
    me, size = o.data, a.texture
    v = coords(o)
    t, l = triangles(me)
    u = uvs(me, l)
    # Normals of joined points: equal points of different charts must agree, or seams would show.
    inv, first = weld(v, np.ptp(v, axis=0).max() * 1e-5)
    face = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    no = np.zeros((len(first), 3))
    for k in range(3):
        np.add.at(no, inv[t[:, k]], face)
    no = (no / np.linalg.norm(no, axis=1).clip(1e-20)[:, None])
    views = [View(k, f, v, 1024, t, a.one_scale) for k, f in pictures.items()]
    # Brightness of the side pictures, measured where they overlap front and back.
    pv = v[first]
    seen = [w.look(pv, no, a.square) for w in views]
    main_views = [i for i, w in enumerate(views) if w.name in ('front', 'back')]
    for i, w in enumerate(views):
        if w.name in ('front', 'back') or not main_views:
            continue
        b = np.maximum.reduce([seen[j][0] for j in main_views])
        c = sum(seen[j][1] * (seen[j][0] == b)[:, None] for j in main_views)
        both = (b > .01) & (seen[i][0] > .01)
        if both.sum() < 50:
            say(f'{w.name}: too little overlap with front and back to match the brightness')
            continue
        gain = np.median((c[both] + .02) / (seen[i][1][both] + .02), 0).clip(.75, 1.33)
        off = np.abs(c[both] - seen[i][1][both]).mean()
        say(f'{w.name}: differs from front/back by {off * 255:.0f} of 255 where they meet; brightness x {[round(float(x), 2) for x in gain]}' + (' (not used)' if a.no_match else ''))
        if not a.no_match:
            w.im = (w.im * gain).clip(0, 1)
    seen = [w.look(pv, no, a.square) for w in views]
    # Colour for hidden places: walk over the surface from the painted points.
    total = sum(w for w, _ in seen)
    colour = sum(w[:, None] * c for w, c in seen) / np.maximum(total, 1e-6)[:, None]
    known = total > .03
    if not known.any():
        die('no picture sees any part of the model. Check --front and the sides.')
    say(f'{(~known).mean():.1%} of the surface points are in no picture')
    e = edges_of(inv[t][(inv[t][:, 0] != inv[t][:, 1]) & (inv[t][:, 1] != inv[t][:, 2]) & (inv[t][:, 2] != inv[t][:, 0])])[0]

    def around(x, w):
        s, n = np.zeros_like(x), np.zeros(len(x))
        for p, q in ((e[:, 0], e[:, 1]), (e[:, 1], e[:, 0])):
            np.add.at(s, p, x[q] * w[q, None])
            np.add.at(n, p, w[q])
        return s / np.maximum(n, 1e-9)[:, None], n > 0
    fill, have = colour * known[:, None], known.copy()
    for _ in range(400):
        if have.all():
            break
        s, ok = around(fill, have.astype(np.float32))
        new = ok & ~have
        if not new.any():
            break                                    # a loose piece that nobody sees
        fill[new] = s[new]
        have |= new
    if not have.all():
        fill[~have] = np.median(colour[known], 0)
    for _ in range(20):
        s, ok = around(fill, np.ones(len(fill), np.float32))
        soft = ~known & ok
        fill[soft] = s[soft]
    # Texels.
    old, part = None, region(a.only, v, o) if a.only else np.ones(len(v), np.float32)
    if a.keep_old or a.only:
        im = next((n.image for m in me.materials if m for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name == 'sRGB'), None)
        if not im:
            die('--keep-old and --only need a model that has a colour picture.')
        old = pixels(im)[..., :3]
    out, chart, blind = np.zeros((size, size, 3), np.float32), np.zeros((size, size), bool), 0
    for i, x, y, w in raster(u * size, size):
        c3 = t[i]
        p, n = (v[c3] * w[..., None]).sum(1), (no[inv[c3]] * w[..., None]).sum(1)
        n /= np.linalg.norm(n, axis=1).clip(1e-9)[:, None]
        r = [q.look(p, n, a.square) for q in views]
        s = sum(k for k, _ in r)
        c = sum(k[:, None] * m for k, m in r) / np.maximum(s, 1e-6)[:, None]
        back = old[(y + .5).astype(int) * old.shape[0] // size, (x + .5).astype(int) * old.shape[1] // size] if old is not None else (fill[inv[c3]] * w[..., None]).sum(1)
        k = (step(.02, .12, s) * (part[c3] * w).sum(1))[:, None]
        out[y, x] = c * k + back * (1 - k)
        chart[y, x] = True
        blind += (s < .02).sum()
    say(f'{chart.sum():,} texels painted, {blind / chart.sum():.1%} of them in no picture ({"old texture" if old is not None else "colour from around"})')
    path = os.path.splitext(a.out)[0] + '-color.png'
    im = save_picture(flood(out, chart), path)
    swapped = 0
    for m in me.materials:
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m else None
        if b and b.inputs['Base Color'].links and b.inputs['Base Color'].links[0].from_node.type == 'TEX_IMAGE':
            b.inputs['Base Color'].links[0].from_node.image = im
            swapped += 1
    if not swapped:
        me.materials.clear()
        me.materials.append(surface('painted', {'color': im}))
    say(f'wrote {a.out} ({export(a.out, o) / 1e6:.2f} MB) and {path}' + ('; normals and roughness of the old material are kept' if swapped else ''))


main()
