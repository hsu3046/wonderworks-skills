#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Measure a flat surface in a photograph from one rectangle of known size in it: a door, a window, a block of tiles.

python3 scale_from_photo.py --known 0.9x2.1 --corners "412,980 611,966 606,402 409,371" --measure "wall=120,1010,1490,930"

Give the corners in the order bottom left, bottom right, top right, top left, in pixels. Everything measured must lie
in the plane of that rectangle: the same wall, or the same floor. Python 3, no packages.
"""
import argparse, math, sys


def solve(a, b):
    n = len(b)
    m = [row[:] + [v] for row, v in zip(a, b)]
    for i in range(n):
        k = max(range(i, n), key=lambda r: abs(m[r][i]))
        if abs(m[k][i]) < 1e-12: sys.exit('The four corners do not make a rectangle in perspective: three of them lie on one line.')
        m[i], m[k] = m[k], m[i]
        for r in range(n):
            if r != i:
                f = m[r][i] / m[i][i]
                m[r] = [x - f * y for x, y in zip(m[r], m[i])]
    return [m[i][n] / m[i][i] for i in range(n)]


def plane(corners, width, height):
    """The map from pixels to metres on the surface."""
    a, b = [], []
    for (x, y), (u, v) in zip(corners, ((0, 0), (width, 0), (width, height), (0, height))):
        a += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        b += [u, v]
    h = solve(a, b) + [1]
    def at(x, y):
        w = h[6] * x + h[7] * y + h[8]
        if w <= 0: sys.exit(f'The point {x:.0f},{y:.0f} lies beyond the horizon of that surface.')
        return (h[0] * x + h[1] * y + h[2]) / w, (h[3] * x + h[4] * y + h[5]) / w
    return at


def main():
    p = argparse.ArgumentParser(description='Measure other things on the same wall or floor as a rectangle of known size.',
                                epilog='example: scale_from_photo.py --known 0.9x2.1 --corners "412,980 611,966 606,402 409,371" --measure "wall=120,1010,1490,930; sill=700,800,900,790"')
    p.add_argument('--known', required=True, help='width x height of the rectangle in metres, such as 0.9x2.1')
    p.add_argument('--corners', required=True, help='four "x,y": bottom left, bottom right, top right, top left')
    p.add_argument('--measure', required=True, help='"name=x1,y1,x2,y2; ..."')
    p.add_argument('--error', type=float, default=1.5, help='how many pixels a click may be off; gives the range (default 1.5)')
    o = p.parse_args()
    try:
        width, height = (float(v) for v in o.known.lower().split('x'))
        corners = [tuple(float(v) for v in c.split(',')) for c in o.corners.split()]
        jobs = [(name.strip(), [float(v) for v in values.split(',')]) for name, values in (j.split('=') for j in o.measure.split(';') if j.strip())]
        assert len(corners) == 4 and all(len(c) == 2 for c in corners) and all(len(v) == 4 for _, v in jobs)
    except (ValueError, AssertionError): sys.exit('Could not read the numbers. See --help for the form of --known, --corners and --measure.')
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(corners, corners[1:] + corners[:1])) / 2
    if area > 0: sys.exit('The corners run clockwise. Give bottom left, bottom right, top right, top left, with y counted downwards.')

    def length(points, line):
        at = plane(points, width, height)
        (a, b), (c, d) = at(*line[:2]), at(*line[2:])
        return math.hypot(c - a, d - b), c - a, d - b
    for name, line in jobs:
        value, across, up = length(corners, line)
        spread = 0
        for i in range(12):  # each clicked number once a little off; independent errors add as squares
            moved, end = [list(c) for c in corners], line[:]
            if i < 8: moved[i // 2][i % 2] += o.error
            else: end[i - 8] += o.error
            spread += (length(moved, end)[0] - value) ** 2
        off = math.sqrt(spread)
        note = '' if off < value * .05 else '  weak: far from the rectangle or seen at a flat angle. Find a second known size nearer to it.'
        print(f'{name}: {value:.3f} m, give or take {off:.3f} m ({off / value * 100:.1f}%), {across:+.3f} along and {up:+.3f} up{note}')


main()
