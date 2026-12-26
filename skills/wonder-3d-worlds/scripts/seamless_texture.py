#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Make a photograph of a surface tile, and derive a height, a normal and a roughness picture from it.

blender --background --python seamless_texture.py -- --in wall.jpg --out wall --size 1024

The seam runs where the two sides already look alike (a minimum-error cut), so stones and planks stay whole.
Writes wall-colour.png, -height.png, -normal.png, -rough.png and wall-3x3.png to look at. Tested with Blender 5.2.2 LTS,
which is only used because it brings numpy and reads pictures.
"""
import argparse, os, sys

try:
    import bpy
    import numpy as np
except ImportError:
    sys.exit('Run this inside Blender: blender --background --python seamless_texture.py -- --in wall.jpg --out wall')


def options():
    p = argparse.ArgumentParser(prog='blender --background --python seamless_texture.py --', formatter_class=argparse.ArgumentDefaultsHelpFormatter,
                                description='Tile a picture and derive surface maps from it.',
                                epilog='example: ... -- --in cobbles.jpg --out cobbles --size 1024 --crop 0.1,0.1,0.9,0.9 --flatten 0.9 --depth 1.5')
    p.add_argument('--in', dest='source', required=True, help='a photograph taken straight on; correct the perspective first')
    p.add_argument('--out', required=True, help='path and name without an ending')
    p.add_argument('--size', type=int, default=1024, help='width and height of the tile in pixels')
    p.add_argument('--crop', default='0,0,1,1', help='part to use, as left,top,right,bottom from 0 to 1')
    p.add_argument('--overlap', type=float, default=.25, help='share of the tile in which the seam may wander; more than the size of the largest stone')
    p.add_argument('--feather', type=int, default=6, help='pixels over which the two sides of the seam melt')
    p.add_argument('--flatten', type=float, default=.85, help='0 to 1: how much slow change of brightness to remove, because it shows as a grid when repeated')
    p.add_argument('--depth', type=float, default=1, help='strength of the relief')
    p.add_argument('--rough', type=float, default=.8, help='mean roughness; the picture only gives the variation around it')
    p.add_argument('--bright-is-low', action='store_true', help='for surfaces with pale joints between darker stones')
    return p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])


def read(path, crop, size):
    if not os.path.isfile(path): sys.exit(f'No such file: {path}')
    image = bpy.data.images.load(os.path.abspath(path))
    w, h = image.size
    left, top, right, bottom = (float(v) for v in crop.split(','))
    picture = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(picture)
    picture = picture.reshape(h, w, 4)[::-1, :, :3]
    picture = picture[int(top * h):int(bottom * h), int(left * w):int(right * w)]
    side = min(picture.shape[:2])
    y, x = (picture.shape[0] - side) // 2, (picture.shape[1] - side) // 2
    picture = picture[y:y + side, x:x + side]
    if side < size: print(f'  The source has {side} pixels for {size}: the tile will look soft. Take a closer photograph or a smaller --size.')
    scaled = bpy.data.images.new('scaled', side, side, is_data=True)
    scaled.pixels.foreach_set(np.dstack([picture, np.ones((side, side), np.float32)]).ravel())
    while scaled.size[0] > size * 2: scaled.scale(scaled.size[0] // 2, scaled.size[0] // 2)  # halves first, or fine grain turns to noise
    scaled.scale(size, size)
    out = np.empty(size * size * 4, np.float32)
    scaled.pixels.foreach_get(out)
    return out.reshape(size, size, 4)[..., :3].copy()


def smooth(picture, radius):
    """Gaussian blur of a picture that repeats."""
    h, w = picture.shape[:2]
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
    keep = np.exp(-2 * (np.pi * radius) ** 2 * (fx * fx + fy * fy))
    if picture.ndim == 2: return np.fft.irfft2(np.fft.rfft2(picture) * keep, (h, w)).astype(np.float32)
    return np.dstack([smooth(picture[..., i], radius) for i in range(picture.shape[2])])


def mirrored(picture, radius):
    """The same blur for a picture that does not repeat yet."""
    double = np.concatenate([picture, picture[::-1]], 0)
    double = np.concatenate([double, double[:, ::-1]], 1)
    return smooth(double, radius)[:picture.shape[0], :picture.shape[1]]


def path(cost, closed):
    """Cheapest way from the first row to the last, one column to the side at most. Closed: it ends where it began."""
    rows, columns = cost.shape
    def walk(start):
        total = cost.copy()
        if start is not None: total[0, np.arange(columns) != start] = 1e9
        for y in range(1, rows):
            before = np.pad(total[y - 1], 1, constant_values=1e9)
            total[y] += np.minimum(np.minimum(before[:-2], before[1:-1]), before[2:])
        x = int(total[-1].argmin()) if start is None else start
        end, way = total[-1, x], [x]
        for y in range(rows - 2, -1, -1):
            near = range(max(x - 1, 0), min(x + 2, columns))
            x = min(near, key=lambda k: total[y, k])
            way.append(x)
        return end, np.array(way[::-1])
    if not closed: return walk(None)[1]
    free = walk(None)[1]
    starts = sorted({int(v) for v in np.clip(np.linspace(free.min() - 8, free.max() + 8, 24), 2, columns - 3)})
    return min((walk(s) for s in starts), key=lambda r: r[0])[1]


def close(picture, band, feather, closed):
    """Lets the right side run into the left side: the tile is `band` narrower than the picture."""
    tile = picture.shape[1] - band
    ends, begins = picture[:, tile:], picture[:, :band]
    slope = lambda p: np.abs(np.diff(p.mean(2), axis=1, append=p.mean(2)[:, -1:]))
    cost = ((ends - begins) ** 2).sum(2) + 2 * (slope(ends) - slope(begins)) ** 2 + 1e-5
    edge = feather + 2
    cost[:, :edge] = cost[:, -edge:] = 1e3
    way = path(cost.astype(np.float64), closed)
    x = np.arange(band)[None]
    t = np.clip((x - way[:, None]) / max(feather, 1) * .5 + .5, 0, 1)
    t = (t * t * (3 - 2 * t))[..., None]
    out = picture[:, :tile].copy()
    out[:, :band] = ends * (1 - t) + begins * t
    return out, float(np.sqrt(cost[np.arange(len(way)), way].mean()))


def seam(picture):
    """How much steeper the step over the edge is than the two steps on either side of it. Near 1 is perfect."""
    out = []
    for axis in (0, 1):
        step = np.abs(picture - np.roll(picture, 1, axis)).mean((1 - axis, 2))
        out.append(step[0] / step[[1, 2, -1, -2]].mean())
    return out


def save(name, picture):
    if picture.ndim == 2: picture = np.repeat(picture[..., None], 3, 2)
    h, w = picture.shape[:2]
    image = bpy.data.images.new('out', w, h, is_data=True)
    image.pixels.foreach_set(np.dstack([picture, np.ones((h, w))])[::-1].astype(np.float32).clip(0, 1).ravel())
    image.file_format = 'PNG'
    image.save(filepath=name)


def main():
    o = options()
    base = os.path.abspath(o.out)
    if os.path.abspath(o.source) == base + '-colour.png': sys.exit('--out would overwrite the input.')
    os.makedirs(os.path.dirname(base), exist_ok=True)
    band = int(o.size * min(max(o.overlap, .05), .5))
    picture = read(o.source, o.crop, o.size + band)
    raw = picture.mean(2)
    before = float(mirrored(raw, o.size / 12).std() / raw.mean())
    bare = seam(picture)
    slow = np.maximum(mirrored(picture, o.size / 10), .02)
    picture = np.clip(picture * (slow.mean((0, 1)) / slow) ** o.flatten, 0, 1)
    tile, first = close(picture, band, o.feather, False)
    turned, second = close(tile.transpose(1, 0, 2), band, o.feather, True)
    tile = turned.transpose(1, 0, 2)

    grey = tile @ np.array((.2126, .7152, .0722), np.float32)
    shape = sum(k * (smooth(grey, a) - smooth(grey, b)) / max(grey.std(), 1e-3) for k, a, b in ((.2, .6, 2), (.5, 2, 8), (.9, 8, o.size / 14)))
    height = np.clip(.5 + shape * (-.17 if o.bright_is_low else .17), 0, 1)
    steep = o.depth * o.size / 48  # a full step of height is about one 48th of the tile
    dx, dy = ((np.roll(height, -1, a) - np.roll(height, 1, a)) * .5 * steep for a in (1, 0))
    normal = np.dstack([-dx, dy, np.ones_like(dx)])
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    rough = np.clip(o.rough + (.5 - height) * .25 - (smooth(grey, 1) - grey.mean()) * .3, .05, 1)

    for name, map_ in (('colour', tile), ('height', height), ('normal', normal * .5 + .5), ('rough', rough)): save(f'{base}-{name}.png', map_)
    step = max(1, -(-o.size * 3 // 1536))
    small = tile[:o.size // step * step, :o.size // step * step].reshape(o.size // step, step, o.size // step, step, 3).mean((1, 3))
    save(f'{base}-3x3.png', np.tile(small, (3, 3, 1)))

    down, across = seam(tile)
    after = float(smooth(grey, o.size / 12).std() / grey.mean())
    cells = tile[:o.size // 12 * 12, :o.size // 12 * 12].reshape(12, o.size // 12, 12, o.size // 12, 3).mean((1, 3))
    odd = np.linalg.norm((cells - cells.mean((0, 1))) / np.maximum(cells.std((0, 1)), 1e-3), axis=2)
    y, x = np.unravel_index(odd.argmax(), odd.shape)
    print(f'TILE {o.size} x {o.size}, step over the edge {down:.1f} down and {across:.1f} across, where 1 is the same as next to it (untreated {bare[0]:.1f} and {bare[1]:.1f}), error along the cut {first:.3f} and {second:.3f}')
    print(f'SLOW CHANGE of brightness {before * 100:.1f}% before, {after * 100:.1f}% now' + (': still enough to show a grid on a large wall. Raise --flatten.' if after > .05 else ''))
    print(f'LANDMARK the oddest patch is at {x / 12:.2f}, {y / 12:.2f} from the top left ({odd.max():.1f} deviations)' + (': it will be seen again in every tile. Crop it away or paint it out.' if odd.max() > 5 else ''))
    print(f'MEAN colour {[round(float(v), 3) for v in tile.mean((0, 1))]} (sRGB): divide the wanted colour by it, in linear light, to get the tint')
    print(f'WROTE {base}-colour, -height, -normal, -rough and -3x3.png. Height is a guess from brightness: stains become dents and painted lines become ridges. Look before you trust it.')


main()
