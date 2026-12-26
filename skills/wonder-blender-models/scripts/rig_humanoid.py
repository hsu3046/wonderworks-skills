#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Gives a standing figure a skeleton, clean weights and test poses.

1. Propose joints from an A-pose or T-pose mesh and look at the overlay:
     rig_humanoid.py -- near.glb --guess joints.json
2. Correct the numbers in joints.json (metres, Blender axes: x = the figure's left, -y = front, z = up). If only the
   left side is given, the right side is mirrored. "extra" holds more bones: {"name", "parent", "head", "tail"}; add
   "weights": false for a bone that no vertex should follow (a hand grip, an eye).
3. Bind, check the poses, export:
     rig_humanoid.py -- near.glb --joints joints.json --out rigged.glb

Bones: hips spine chest neck head, and with L or R at the end shoulder upperArm lowerArm hand thigh shin foot toe.
Names have no dots, because Three.js removes them. Weights: Blender's heat method on the joined surface (or on a closed
voxel copy when the model is made of pieces), then filled, smoothed, cleaned by rules and limited to four."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

LIMB = {'shoulder': ('chest', 'upperArm'), 'upperArm': ('shoulder', 'lowerArm'), 'lowerArm': ('upperArm', 'hand'), 'hand': ('lowerArm', 'handEnd'),
        'thigh': ('hips', 'shin'), 'shin': ('thigh', 'foot'), 'foot': ('shin', 'toe'), 'toe': ('foot', 'toeEnd')}
BONES = {'hips': (None, 'spine'), 'spine': ('hips', 'chest'), 'chest': ('spine', 'neck'), 'neck': ('chest', 'head'), 'head': ('neck', 'headEnd')}
for _s in 'LR':
    BONES |= {k + _s: (p + _s if p in LIMB else p, e + _s) for k, (p, e) in LIMB.items()}
HALF = {'elbow': 'lowerArm', 'knee': 'shin', 'shoulder': 'upperArm', 'hip': 'thigh', 'wrist': 'hand', 'ankle': 'foot'}
# Test poses. Three numbers: turns in degrees about the axes of the standing figure (x forward/back, y sideways, z twist).
# lift(level, swing): the upper arm points so many degrees above level, then swings forward. flex(d): the joint bends to the front.
lift, flex = (lambda level, swing=0: ('lift', level, swing)), (lambda d: ('flex', d))
POSES = {
    'arms up': {'shoulderL': (0, -20, 0), 'shoulderR': (0, 20, 0), 'upperArmL': lift(55), 'upperArmR': lift(55)},
    'stride': {'thighL': (-50, 0, 0), 'shinL': (45, 0, 0), 'thighR': (28, 0, 0), 'shinR': (25, 0, 0), 'footR': (20, 0, 0), 'upperArmL': lift(-70, -35), 'upperArmR': lift(-70, 40),
               'lowerArmL': flex(50), 'lowerArmR': flex(60), 'chest': (0, 0, 12), 'hips': (0, 0, -8)},
    'sit': {'thighL': (-88, 0, 0), 'thighR': (-88, 0, 0), 'shinL': (88, 0, 0), 'shinR': (88, 0, 0), 'upperArmL': lift(-75, 30), 'upperArmR': lift(-75, 30), 'lowerArmL': flex(60), 'lowerArmR': flex(60)},
    'crouch': {'hips': (25, 0, 0), 'spine': (15, 0, 0), 'thighL': (-120, 0, 0), 'thighR': (-120, 0, 0), 'shinL': (125, 0, 0), 'shinR': (125, 0, 0), 'footL': (-28, 0, 0), 'footR': (-28, 0, 0),
               'upperArmL': lift(-70, 60), 'upperArmR': lift(-70, 60), 'lowerArmL': flex(115), 'lowerArmR': flex(115), 'head': (-30, 0, 0)},
    'look round': {'spine': (0, 0, 15), 'chest': (0, 0, 20), 'neck': (0, 0, 25), 'head': (0, 0, 35), 'upperArmL': lift(-80), 'upperArmR': lift(-80)},
}


def arguments():
    p = parser(__doc__, 'rig_humanoid.py', 'near.glb --joints joints.json --out rigged.glb --far far.glb --rigid head=box:-.2,-.2,1.5,.2,.2,1.9 --half elbow,knee')
    p.add_argument('model')
    p.add_argument('--guess', metavar='JSON', help='write proposed joints here, and an overlay picture beside it, and stop')
    p.add_argument('--joints', metavar='JSON', help='joints to use')
    p.add_argument('--out', help='rigged model (glb)')
    p.add_argument('--far', help='a lighter version of the same model in the same place: it gets the same skeleton and lands in the same file as "far"')
    p.add_argument('--rigid', action='append', default=[], metavar='BONE=REGION', help=f'this part follows one bone only: helmets, shoes, a skull. REGION: {REGION_HELP}')
    p.add_argument('--half', default='', help='extra bones that code turns by half the angle of the joint, so that it keeps its volume: ' + ','.join(HALF))
    p.add_argument('--smooth', type=int, default=8, help='rounds of weight smoothing (default 8; loose clothes 10-20, tight skin 4)')
    p.add_argument('--proxy', choices=('auto', 'mesh', 'voxel'), default='auto', help='surface for the heat method')
    p.add_argument('--poses', metavar='PNG', help='test sheet (default: beside the output)')
    p.add_argument('--front', choices=FRONTS, default='-y', help=FRONT_HELP)
    p.add_argument('--height', type=float, default=0, help='scale to this height in metres first')
    p.add_argument('--size', type=int, default=380, help='side of one picture in the sheets')
    return parse(p)


# ------------------------------------------------------------------------------------------------ joints from the shape

def guess(v, t):
    H, notes = np.ptp(v[:, 2]), []
    n, low = 640, np.array((-max(np.abs(v[:, 0]).max(), H / 2) * 1.01, -.005 * H))
    k = n / max(-2 * low[0], H * 1.01)
    mask = np.zeros((n, n), bool)
    for _, x, y, _ in raster((v[t][:, :, [0, 2]] - low) * k, n):
        mask[y, x] = True
    X, Z = (np.arange(n) + .5) / k + low[0], (np.arange(n) + .5) / k + low[1]
    row = lambda z: int(np.clip((z - low[1]) * k, 0, n - 1))
    # Points spread evenly over the surface, for centres and widths of slices.
    p, a = v[t], area3(v[t])
    r = np.random.default_rng(1)
    i, q = r.choice(len(t), 200_000, p=a / a.sum()), r.random((200_000, 2))
    q[q.sum(1) > 1] = 1 - q[q.sum(1) > 1]
    s = p[i, 0] + (p[i, 1] - p[i, 0]) * q[:, :1] + (p[i, 2] - p[i, 0]) * q[:, 1:]

    def runs(j):
        d = np.diff(np.r_[0, mask[j].astype(int), 0])
        return [(X[b], X[e - 1]) for b, e in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]) if e - b > 2]

    def middle(j):
        return next((q for q in runs(j) if q[0] <= 0 <= q[1]), None)

    def centre(points):
        return (points.min(0) + points.max(0)) / 2 if len(points) > 5 else None
    J = {}
    # Legs: the gap between them ends at the crotch.
    j = row(.04 * H)
    while j < row(.7 * H) and not mask[j, np.abs(X) < .008 * H].all():
        j += 1
    crotch = Z[j]
    if not .08 * H < crotch < .69 * H:
        notes.append('no gap between the legs: hips set by proportion')
        crotch = .46 * H
    for m, side in ((1, 'L'), (-1, 'R')):
        leg = s[(s[:, 2] < crotch) & (s[:, 0] * m > 0)] * (m, 1, 1)
        cut = lambda z, h=.012: centre(leg[np.abs(leg[:, 2] - z) < h * H])
        depth = lambda z: np.ptp(leg[np.abs(leg[:, 2] - z) < .008 * H][:, 1])
        zs = np.arange(.012, .16, .006) * H
        d = np.array([depth(z) for z in zs])
        up = np.nonzero(d < (d[:4].max() + d[-4:].min()) / 2)[0]
        ankle = np.clip(zs[up[0]] + .012 * H if len(up) else .05 * H, .035 * H, .065 * H)
        a, top = cut(ankle + .015 * H), cut(crotch - .03 * H)
        hip = np.array((top[0], top[1], crotch + .05 * H))
        foot = np.array((a[0], a[1], ankle))
        sole = leg[leg[:, 2] < ankle * .7]
        tip = sole[:, 1].min()
        tx = centre(sole[sole[:, 1] < tip + .02 * H])[0]
        knee = cut((hip[2] + foot[2]) / 2)
        J |= {'thigh' + side: hip, 'shin' + side: np.array((knee[0], knee[1] - .004 * H, knee[2])), 'foot' + side: foot,
              'toe' + side: np.array((foot[0] + (tx - foot[0]) * .65, foot[1] + (tip - foot[1]) * .62, .018 * H)), 'toeEnd' + side: np.array((tx, tip, .016 * H))}
    # Arms: runs of the silhouette beside the body.
    for m, side in ((1, 'L'), (-1, 'R')):
        gap = {}
        for j in range(row(.25 * H), row(.9 * H)):
            c = middle(j)
            if c:
                edge = c[1] if m > 0 else -c[0]
                o = [min(abs(q[0]), abs(q[1])) for q in runs(j) if min(q[0] * m, q[1] * m) > edge]
                if o:
                    gap[j] = (edge, min(o))
        blocks = np.split(np.array(sorted(gap)), np.nonzero(np.diff(sorted(gap)) > 3)[0] + 1) if gap else []
        block = max(blocks, key=len, default=np.array([], int))
        limit = np.full(n, np.inf)
        if len(block) > .06 * H * k:
            ax, az = sum(gap[block[-1]]) / 2, Z[block[-1]]
            limit[block] = [sum(gap[j]) / 2 for j in block]
            limit[block[-1] + 1:row(min(az + .16 * H, H))] = ax
        else:                                                    # arms straight out: the body suddenly gets wide
            w = np.array([(c[1] if m > 0 else -c[0]) if (c := middle(j)) else 0 for j in range(n)])
            js = [j for j in range(row(crotch + .1 * H), row(.9 * H)) if w[j + 2] > w[j - 3] * 1.5 and w[j + 2] > .22 * H]
            if not js:
                notes.append(f'arm {side}: no gap between arm and body, set by proportion. Correct it by hand')
                ax, az = .1 * H, .72 * H
            else:
                ax, az = w[js[0] - 6], Z[js[0]]
            limit[row(az - .02 * H):row(min(az + .14 * H, H))] = ax * 1.05
        level = not len(block) > .06 * H * k
        col = np.nonzero(mask[row(az):, np.argmin(np.abs(X - (ax + (.08 * H if level else 0)) * m))])[0]
        stop = np.nonzero(np.diff(col) > 1)[0]
        thick = (col[stop[0]] if len(stop) else col[-1]) / k if len(col) else .08 * H
        S = np.array((ax - .12 * thick, az + thick * .5))
        if level:
            limit[row(az + thick * 1.1):] = np.inf
        arm = s * (m, 1, 1)
        arm = arm[arm[:, 0] > limit[((arm[:, 2] - low[1]) * k).astype(int).clip(0, n - 1)]]
        if len(arm) < 200:
            die(f'found no arm on side {side}. The model must stand in an A-pose or T-pose and look along --front.')
        far = np.linalg.norm(arm[:, [0, 2]] - S, axis=1)
        T = arm[np.argmax(far)]
        L = far.max()
        d = (T[[0, 2]] - S) / L
        along = (arm[:, [0, 2]] - S) @ d
        across = (arm[:, [0, 2]] - S) @ (-d[1], d[0])

        def cut(f, h=.02):
            q = np.abs(along / L - f) < h
            return q if q.sum() > 5 else np.abs(along / L - f) < h * 4
        fs = np.arange(.6, .82, .01)
        size = [np.ptp(across[cut(f, .008)]) * np.ptp(arm[cut(f, .008)][:, 1]) for f in fs]
        wrist = fs[int(np.argmin(size))]
        at = lambda f: centre(arm[cut(f)])
        w, e = at(wrist), at(wrist * .52)
        sy = at(.12)[1] if cut(.12).sum() > 20 else e[1]
        J |= {'upperArm' + side: np.array((S[0], sy, S[1])), 'lowerArm' + side: e + (0, .004 * H, 0), 'hand' + side: w, 'handEnd' + side: T}
        notes.append(f'arm {side}: {np.degrees(np.arctan2(-d[1], d[0])):.0f} degrees below level')
    # Trunk and head.
    sz = (J['upperArmL'][2] + J['upperArmR'][2]) / 2
    js = [j for j in range(row(sz + .06 * (H - sz)), row(sz + .62 * (H - sz))) if middle(j)]
    slim = js[int(np.argmin([np.ptp(middle(j)) for j in js]))]
    nz = Z[slim]
    mid = lambda z: centre(s[(np.abs(s[:, 2] - z) < .012 * H) & (np.abs(s[:, 0]) < .07 * H)])[1]
    hz = (J['thighL'][2] + J['thighR'][2]) / 2 + .02 * H
    base = sz + (nz - sz) * .35
    for name, z in (('hips', hz), ('spine', hz + (base - hz) * .27), ('chest', hz + (base - hz) * .58), ('neck', base), ('head', nz + (H - nz) * .1)):
        J[name] = np.array((0, mid(z), z))
    J['headEnd'] = np.array((0, J['head'][1], H))
    for m, side in ((1, 'L'), (-1, 'R')):
        u = J['upperArm' + side]
        J['shoulder' + side] = np.array((u[0] * .22, u[1], u[2] + .01 * H))
    for name in J:
        if name.endswith('R'):
            J[name] = J[name] * (-1, 1, 1)
    off = max(np.linalg.norm(J[b + 'L'] * (-1, 1, 1) - J[b + 'R']) for b in LIMB)
    notes.append(f'left and right differ by at most {off / H:.1%} of the height')
    return J, notes


def read_joints(path):
    try:
        data = json.load(open(os.path.expanduser(path), encoding='utf8'))
        J = {k: np.array(v, float) for k, v in data['joints'].items()}
    except (OSError, ValueError, KeyError) as e:
        die(f'cannot read joints from {path}: {e}. Make the file with --guess first.')
    for k in [k for k in J if k.endswith('L')]:
        J.setdefault(k[:-1] + 'R', J[k] * (-1, 1, 1))
    lack = [b for b in list(BONES) + [e for _, e in BONES.values()] if b not in J]
    if lack:
        die(f'{path} lacks the joints {", ".join(sorted(set(lack)))}')
    return J, data.get('extra', [])


# ------------------------------------------------------------------------------------------------ pictures

def studio(scene):
    scene.render.engine = 'BLENDER_WORKBENCH'
    s = scene.display.shading
    s.light, s.color_type, s.show_cavity, s.show_shadows = 'STUDIO', 'TEXTURE', True, False
    scene.view_settings.view_transform = 'Standard'
    scene.render.film_transparent = True
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = 'PNG', 'RGBA'


def shoot(scene, view, centre, half, size, clay=False):
    scene.display.shading.color_type = 'SINGLE' if clay else 'TEXTURE'
    cam, _ = camera(scene, '-y', *view, centre, half)
    scene.render.resolution_x = scene.render.resolution_y = size
    path = os.path.join(bpy.app.tempdir, 'rig-cell.png')
    scene.render.filepath = path
    with quiet():
        bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path, check_existing=False)
    im.colorspace_settings.name = 'Non-Color'
    p = pixels(im)
    bpy.data.images.remove(im)
    return p[..., :3] * p[..., 3:] + (1 - p[..., 3:]) * .86, np.array(cam.matrix_world.to_3x3())


def overlay(scene, J, extra, path, size):
    H = J['headEnd'][2]
    half, centre, cells = max(H, 2 * np.abs(J['handEndL'][0])) * .54, np.array((0, 0, H / 2)), []
    for view in ((0, 0), (90, 0)):
        a, r = shoot(scene, view, centre, half, size, clay=True)
        for b, c in [(J[k], J[e]) for k, (_, e) in BONES.items()] + [(np.array(x['head']), np.array(x['tail'])) for x in extra]:
            for f in np.linspace(0, 1, size):
                q = (((b + (c - b) * f - centre) @ r)[:2] / half + 1) * size / 2
                w = 3 if f == 0 else 1
                x, y = q.astype(int)
                a[max(y - w, 0):y + w + 1, max(x - w, 0):x + w + 1] = (.05, .25, 1) if f == 0 else (1, .25, .05)
        cells.append(a)
    save_picture(np.concatenate(cells, 1), path)


# ------------------------------------------------------------------------------------------------ skeleton and weights

def skeleton(J, extra, half):
    arm = bpy.data.objects.new('rig', bpy.data.armatures.new('rig'))
    bpy.context.scene.collection.objects.link(arm)
    pick(arm)
    bpy.ops.object.mode_set(mode='EDIT')
    e = arm.data.edit_bones

    def add(name, parent, head, tail, deform=True):
        b = e.new(name)
        b.head, b.tail, b.use_deform = Vector(head), Vector(tail), deform
        if b.length < 1e-4:
            die(f'bone {name} has no length: its two joints are in the same place.')
        b.align_roll(Vector((0, -1, 0)) if abs(b.vector.normalized().y) < .8 else Vector((0, 0, 1)))
        if parent:
            if parent not in e:
                die(f'bone {name}: there is no parent called "{parent}".')
            b.parent = e[parent]
    for name, (parent, end) in BONES.items():
        add(name, parent, J[name], J[end])
    for x in extra:
        add(x['name'], x.get('parent', 'hips'), x['head'], x['tail'], x.get('weights', True))
    pairs = []
    for h in filter(None, half.split(',')):
        if h not in HALF:
            die(f'--half knows {", ".join(HALF)}, not "{h}".')
        for s in 'LR':
            name = HALF[h] + s
            parent = BONES[name][0]
            add(name + 'Half', parent, J[name], J[name] + (J[BONES[name][1]] - J[name]) * .3, False)
            pairs.append((parent, name, name + 'Half'))
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm, pairs


def heat(v, t, arm, names, kind):
    """Bone heat on a joined copy of the surface: weights for each joined point."""
    H = np.ptp(v[:, 2])
    me = bpy.data.meshes.new('proxy')
    me.from_pydata(v.tolist(), [], t.tolist())
    o = bpy.data.objects.new('proxy', me)
    bpy.context.scene.collection.objects.link(o)
    if kind == 'voxel':
        me.remesh_voxel_size = H / 190
        pick(o)
        with quiet():
            bpy.ops.object.voxel_remesh()
        me = o.data
    pick(o, arm)
    bpy.context.view_layer.objects.active = arm
    with quiet():
        bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    w = np.zeros((len(me.vertices), len(names)), np.float32)
    column = {g.index: names.index(g.name) for g in o.vertex_groups if g.name in names}
    for x in me.vertices:
        for g in x.groups:
            if g.group in column:
                w[x.index, column[g.group]] = g.weight
    lost = [n for i, n in enumerate(names) if w[:, i].max() < .05]
    bare = (w.sum(1) < .01).mean()
    if kind == 'voxel':
        w = carry(coords(o), triangles(me)[0], w, v)
    bpy.data.objects.remove(o)
    return w, lost, bare


def carry(v, t, w, points):
    """Weights of the nearest place on another surface."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(v.tolist(), t.tolist())
    hit = [tree.find_nearest(p) for p in points.tolist()]
    f, p = np.array([h[2] for h in hit]), np.array([h[0] for h in hit], np.float32)
    a, b, c = (v[t[f, k]] for k in range(3))
    x, y, z = b - a, c - a, p - a
    dot = lambda q, r: (q * r).sum(1)
    d = (dot(x, x) * dot(y, y) - dot(x, y) ** 2).clip(1e-18)
    q = (dot(y, y) * dot(z, x) - dot(x, y) * dot(z, y)) / d
    r = (dot(x, x) * dot(z, y) - dot(x, y) * dot(z, x)) / d
    return ((1 - q - r)[:, None] * w[t[f, 0]] + q[:, None] * w[t[f, 1]] + r[:, None] * w[t[f, 2]]).clip(0, 1)


def around(w, e, n, pull=None):
    """Average of the neighbours; pull: how much each edge counts."""
    s, c = np.zeros_like(w), np.zeros(n)
    pull = np.ones(len(e)) if pull is None else pull
    for a, b in ((e[:, 0], e[:, 1]), (e[:, 1], e[:, 0])):
        for k in range(w.shape[1]):
            s[:, k] += np.bincount(a, w[b, k] * pull, n)
        c += np.bincount(a, pull, n)
    return s / np.where(c > 0, c, 1)[:, None]


def clean(w, v, e, names, parents, a, o_regions):
    """Fill, rules, smoothing, rigid parts, four per point."""
    n, H = len(v), np.ptp(v[:, 2])
    norm = lambda q: q / q.sum(1).clip(1e-9)[:, None]
    for _ in range(200):
        bare = w.sum(1) < .01
        if not bare.any():
            break
        new = around(w, e, n)
        w[bare] = new[bare]
        if not (new[bare].sum(1) > 0).any():
            break
    bare = w.sum(1) < .01
    if bare.any():                                               # loose pieces: the nearest bone-carrying point
        good = np.nonzero(~bare)[0][::7]
        for i in np.nonzero(bare)[0]:
            w[i] = w[good[np.argmin(((v[good] - v[i]) ** 2).sum(1))]]
    w = norm(w)
    # Steps between bones in the tree.
    B = len(names)
    dist = np.full((B, B), 99)
    np.fill_diagonal(dist, 0)
    for i, p in enumerate(parents):
        if p in names:
            dist[i, names.index(p)] = dist[names.index(p), i] = 1
    for k in range(B):
        dist = np.minimum(dist, dist[:, k:k + 1] + dist[k:k + 1])
    side = np.array([0 if x not in BONES or x[-1] not in 'LR' or x in ('hips',) else 1 if x[-1] == 'L' else -1 for x in names])
    legs = np.array([x[:-1] in ('thigh', 'shin', 'foot', 'toe') for x in names])

    def rules(w):
        # A hand never pulls the hip it hangs beside: a bone counts only as far as bones near it in the skeleton count too.
        w = w * (2 * (w @ (dist <= 2).astype(np.float32))).clip(0, 1) ** 2
        for i in np.nonzero(side)[0]:                            # and nothing on the other side of the body
            edge = (.007 if legs[i] else .02) * H
            w[:, i] *= ((v[:, 0] * side[i] + 2 * edge) / edge).clip(0, 1)
        return norm(w)
    before = w
    w = rules(w)
    say(f'  rules moved {np.abs(w - before).sum() / 2 / n:.2%} of the weight away from bones on the other side or far off in the skeleton')
    for _ in range(a.smooth):
        w = rules(w * .5 + around(w, e, n) * .5)
    # Points that almost touch must move together, or thin triangles between them fold and show as dents.
    close = 1 / np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1).clip(H * 1e-6) ** 2
    for _ in range(6):
        w = w * .5 + around(w, e, n, close) * .5
    for name, r in o_regions:
        if name not in names:
            die(f'--rigid: there is no bone "{name}".')
        one = np.zeros(B, np.float32)
        one[names.index(name)] = 1
        w = w * (1 - r[:, None]) + one * r[:, None]
        say(f'  {name} alone moves {(r > .99).sum():,} points')
    return four(w)


def four(w):
    """Four bones for each point. Cutting off the fifth and later ones would make dents where the choice changes from
    one point to the next, so the fifth weight is taken away from all of them: that fades to nothing before it changes."""
    if w.shape[1] < 5:
        return w / w.sum(1).clip(1e-9)[:, None]
    fifth = np.sort(w, 1)[:, -5]
    keep = (w - np.maximum(fifth, .01 * w.sum(1))[:, None]).clip(0)
    keep /= keep.sum(1).clip(1e-9)[:, None]
    moved = np.abs(keep - w / w.sum(1).clip(1e-9)[:, None]).sum(1) / 2
    say(f'  limited to four bones: {moved.mean():.2%} of the weight moved on average, {moved.max():.1%} at worst')
    return keep


def split_half(w, names, pairs):
    """Gives the middle of a bend to a bone that turns half as far."""
    names = list(names)
    for p, c, h in pairs:
        i, j = names.index(p), names.index(c)
        both = w[:, i] + w[:, j]
        t = w[:, j] / both.clip(1e-9)
        m = both * (1 - np.abs(2 * t - 1))
        w[:, i], w[:, j] = both * (1 - 2 * t).clip(0), both * (2 * t - 1).clip(0)
        w = np.concatenate([w, m[:, None]], 1)
        names.append(h)
    return w, names


def give(o, w, names, arm):
    import bmesh
    o.vertex_groups.clear()
    for n in names:
        o.vertex_groups.new(name=n)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    layer = bm.verts.layers.deform.verify()
    bm.verts.ensure_lookup_table()
    for i, j in zip(*np.nonzero(w > 0)):
        bm.verts[i][layer][int(j)] = float(w[i, j])
    bm.to_mesh(o.data)
    bm.free()
    o.parent = arm
    m = o.modifiers.new('rig', 'ARMATURE')
    m.object = arm


def pose(arm, turns, pairs):
    from mathutils import Euler, Quaternion

    def turn(n, d):
        b = arm.data.bones[n]
        along = (b.tail_local - b.head_local).normalized()
        if d[0] == 'lift':
            now, m = np.degrees(np.arctan2(along.z, abs(along.x))), 1 if along.x > 0 else -1
            return Quaternion((1, 0, 0), -np.radians(d[2])) @ Quaternion((0, 1, 0), -m * np.radians(d[1] - now))
        if d[0] == 'flex':
            return Quaternion(along.cross(Vector((0, -1, 0))), np.radians(d[1]))
        return Euler([np.radians(x) for x in d]).to_quaternion()
    want = {n: turn(n, d) for n, d in turns.items()}
    want |= {h: Quaternion().slerp(want[c], .5) for _, c, h in pairs if c in want}
    for b in arm.pose.bones:
        b.rotation_mode = 'QUATERNION'
        rest = b.bone.matrix_local.to_quaternion()
        b.rotation_quaternion = rest.inverted() @ want.get(b.name, Quaternion()) @ rest
    bpy.context.view_layer.update()


def shape(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = e.to_mesh()
    v = get(m.vertices, 'co', 3)
    e.to_mesh_clear()
    return v


def main():
    a = arguments()
    if not a.guess and not (a.joints and a.out):
        die('either --guess joints.json, or --joints joints.json --out rigged.glb')
    o = join(load(a.model), 'near')
    old = [x for x in bpy.context.scene.objects if x.type == 'ARMATURE']
    for x in old:
        bpy.data.objects.remove(x)
    scale = upright(o, a.front, a.height, normals=True)
    scene = bpy.context.scene
    studio(scene)
    v = coords(o)
    t = triangles(o.data)[0]
    H = np.ptp(v[:, 2])
    say(f'{len(t):,} triangles, {H:.3f} m high')
    if a.guess:
        J, notes = guess(v, t)
        path = output(a.guess, a.model)
        json.dump({'joints': {k: [round(float(x), 4) for x in J[k]] for k in J}, 'extra': []}, open(path, 'w', encoding='utf8'), indent=1)
        overlay(scene, J, [], os.path.splitext(path)[0] + '.png', 700)
        for n in notes:
            say('  ' + n)
        for n in ('hips', 'neck', 'head', 'upperArmL', 'lowerArmL', 'handL', 'thighL', 'shinL', 'footL'):
            say(f'  {n:10} {[round(float(x), 3) for x in J[n]]}')
        say(f'wrote {path} and {os.path.splitext(path)[0]}.png. Look at the picture: each blue dot must sit in the middle of the limb, in front and side view.')
        return
    a.out = output(a.out, a.model, a.far)
    J, extra = read_joints(a.joints)
    if abs(J['headEnd'][2] - H) > .2 * H:
        die(f'the joints belong to a figure {J["headEnd"][2]:.2f} m high, the model is {H:.2f} m. Use the same --height for both steps.')
    arm, pairs = skeleton(J, extra, a.half)
    names = [b.name for b in arm.data.bones if b.use_deform]
    parents = [b.parent.name if b.parent else None for b in arm.data.bones if b.use_deform]
    inv, first = weld(v, H * 1e-5)
    jv, jt = v[first], inv[t]
    jt = jt[(jt[:, 0] != jt[:, 1]) & (jt[:, 1] != jt[:, 2]) & (jt[:, 2] != jt[:, 0])]
    e, share, _ = edges_of(jt)
    lab = labels(len(jv), e[:, 0], e[:, 1])
    kind = a.proxy if a.proxy != 'auto' else 'voxel' if lab.max() > 0 or (share != 2).mean() > .01 else 'mesh'
    w, lost, bare = heat(jv, jt, arm, names, kind)
    if a.proxy == 'auto' and kind == 'mesh' and (lost or bare > .02):
        say(f'  heat on the mesh left {", ".join(lost) or "no bone"} without weight and {bare:.0%} of the points bare; using a voxel copy')
        kind = 'voxel'
        w, lost, bare = heat(jv, jt, arm, names, kind)
    say(f'heat weights on {"a closed voxel copy" if kind == "voxel" else "the surface itself"}: {lab.max() + 1} piece(s), {bare:.1%} of the points without weight' + (f'; NO weight for {", ".join(lost)}: move those joints inside the body' if lost else ''))
    regions = []
    for r in a.rigid:
        b, _, text = r.partition('=')
        regions.append((b, region(text, jv, o)))
    w = clean(w, jv, e, names, parents, a, regions)
    for b in arm.data.bones:                         # now the half bones may move points too
        if b.name.endswith('Half'):
            b.use_deform = True
    full, every = split_half(w.copy(), names, pairs)
    if pairs:
        full = four(full)
    give(o, full[inv], every, arm)
    models = [o]
    if a.far:
        f = join(append(os.path.abspath(os.path.expanduser(a.far))), 'far')
        f.matrix_world = f.matrix_world.copy()
        k = upright(f, a.front, a.height, normals=True)
        fv = coords(f)
        gap = np.abs(np.r_[fv.min(0) - v.min(0), fv.max(0) - v.max(0)]).max()
        if gap > .03 * H:
            die(f'--far differs in size or place by {gap:.3f} m; make both from the same source.')
        fi, ff = weld(fv, H * 1e-5)
        fw, fn = split_half(four(carry(jv, jt, w, fv[ff])), names, pairs)
        give(f, fw[fi], fn, arm)
        models.append(f)
        say(f'far: {len(triangles(f.data)[0]):,} triangles with weights from the near model')
    # Test poses: pictures and how much the skin is pulled.
    sheet, rest = [[], []], shape(o)
    te = edges_of(t)[0]
    length = np.linalg.norm(rest[te[:, 0]] - rest[te[:, 1]], axis=1)
    use = length > np.median(length) * .2
    centre, half = np.array((0, 0, H * .5)), max(H, np.ptp(v[:, 0])) * .62
    for x in models[1:]:
        x.hide_render = True
    strong = full[inv].argmax(1)
    for name, turns in {'rest': {}, **POSES}.items():
        pose(arm, turns, pairs)
        q = shape(o)
        c = centre + (0, 0, (q[:, 2].min() + q[:, 2].max()) / 2 - H / 2)
        for line, view, clay in ((0, (35, 8), False), (1, (145, 8), True)):
            line, cell = sheet[line], shoot(scene, view, c, half, a.size, clay)[0]
            line.append(cell)
        if turns:
            r = np.linalg.norm(q[te[:, 0]] - q[te[:, 1]], axis=1)[use] / length[use]
            i = int(np.argmax(r))
            at = te[use][i][0]
            say(f'  {name:10} edges longer than 2x: {(r > 2).mean():.2%}, shorter than 1/3: {(r < 1 / 3).mean():.2%}; worst {r[i]:.1f}x on {every[strong[at]]} at {[round(float(x), 2) for x in rest[at]]}')
    pose(arm, {}, pairs)
    a.poses = output(a.poses or os.path.splitext(a.out)[0] + '-poses.png')
    save_picture(np.concatenate([np.concatenate(x, 1) for x in sheet[::-1]], 0), a.poses)
    for x in models[1:]:
        x.hide_render = False
    size = export(a.out, arm, *models, export_skins=True, export_animations=False)
    say(f'wrote {a.out}: {len(arm.data.bones)} bones, {size / 1e6:.2f} MB; look at {a.poses} (rest, {", ".join(POSES)})')


main()
