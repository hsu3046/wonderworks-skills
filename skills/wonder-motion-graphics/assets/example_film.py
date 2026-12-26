# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Example film, 7.5 seconds: 9,999 + 1.

Idea:   one small push goes a long way. A little 1 drops on 9,999 and is carried from column to column.
Beats:  0 the 1 looks in, pulls up | 2 3 4 5 a hit each, one column turns over | 7 the 1 lands as a full digit |
        8 9 the line | 10 the next 1 looks in, 14 it pulls up to jump; the line stays 2.5 s
Run:    python ../scripts/film.py example_film.py --out example.mp4
        FILM_FONT=/path/to/a-heavy-condensed.ttf picks the typeface; made with Barlow Condensed Black (SIL OFL).
"""

import math
import os

import film as k
import film_sound as s

W, H, FPS, SECONDS = 1920, 1080, 60, 7.5
SAMPLES, SHUTTER = 12, 0.5
beat = k.Tempo(120, FPS)

INK, PAPER, RED = "#17130E", "#F5ECDC", "#E9472D"
PANELS = [RED, "#F4B62F", "#58A884", "#9CCBDD", "#F0A6A0"]      # the new number, left to right
FACE = k.Font(os.environ.get("FILM_FONT"), family=("Barlow Condensed", "DIN Condensed", "Impact", "Arial Narrow", "DejaVu Sans Condensed"), weight=900)

BAND, FLOOR, TALL = 480, 985, 600                              # width of a column, where the digits stand, their height
SIZE = TALL / -k.ink("1", 1, FACE)[1]
SMALL = 0.30                                                   # the 1 while it travels
HITS = [beat(2), beat(3), beat(4), beat(5)]                    # columns 3, 2, 1, 0 (from the right)
LAND, LINE = beat(7), (beat(8), beat(9))
CUTS = []


def digit(c, ch, x, color, squash=1.0):
    """One digit standing on the floor, centered on x by its ink. Squashing keeps the volume."""
    left, _, right, _ = k.ink(ch, SIZE, FACE)
    with c.at(x, 0, scale=(1 / math.sqrt(squash), squash)):
        c.text(ch, -(left + right) / 2, 0, SIZE, FACE, color)


def hop(t, column):
    """The landing runs through the other columns, one after the other."""
    q = t - LAND - 0.045 * (column + 1)
    return 34 * math.sin(math.pi * q / 0.22) * (1 - 0.18 * column) if 0 < q < 0.22 else 0.0


def carried(t):
    """The traveling 1: x, height above the floor, size, turn."""
    top = TALL
    if t < HITS[0]:                                            # looks in from above, pulls back, drops
        y = k.keys(t, (0, 285), (0.3, 235), (0.55, 235), (0.75, 270), (HITS[0], 0, "in"))
        return 3.5 * BAND, top + y, SMALL, 7 * math.sin(t * 11) * (1 - k.ramp(t, 0.5, 0.75))
    for i, (a, b) in enumerate(zip(HITS, HITS[1:])):           # equal throws of one beat: a parabola
        if t < b:
            p = (t - a) / (b - a)
            return (3.5 - i - p) * BAND, top + 4 * 170 * p * (1 - p), SMALL, -360 * p
    p = k.clamp((t - HITS[3]) / (LAND - HITS[3]))              # the long throw into a column that is not there yet
    return (0.5 - p) * BAND, top * (1 - p) + 4 * 300 * p * (1 - p), k.mix(SMALL, 1, k.ramp(p, 0.25, 1)), -720 * k.ramp(p, 0, 0.92, "out")


def draw(c, t):
    c.clear(PAPER)
    wide = k.ramp(t, HITS[3] + 0.1, LAND - 0.1)                # the camera makes room for a fifth column
    zoom = 1 - 0.2 * wide
    shake = 9 * math.exp(-(t - LAND) * 16) * math.sin((t - LAND) * 90) if t > LAND else 0
    with c.at(BAND * zoom * wide, FLOOR + shake, scale=zoom):
        for column in range(-1, 4):
            hit = LAND if column < 0 else HITS[3 - column]
            drop = k.spring(t, hit, 2.6, 0.62)                 # the column is a reel; the hit knocks it one step on
            x, up, down = column * BAND, -FLOOR / zoom, (H - FLOOR) / zoom
            tall, spare = down - up, 40 * k.ramp(t, hit + 0.15, hit + 0.2)
            with c.clip(k.box(x, up - 40, BAND + 1, tall + 80)):
                c.rect(x, up - 2 * tall + drop * tall, BAND + 1, 2 * tall + spare, PANELS[column + 1])
                squash = 1 - 0.16 * k.ramp(t, hit, hit + 0.05) * (1 - k.ramp(t, hit + 0.05, hit + 0.2))
                with c.at(0, drop * tall):
                    if column >= 0:
                        digit(c, "9", x + BAND / 2, INK, squash)
                    with c.at(0, -tall - hop(t, column)):
                        if column >= 0:
                            digit(c, "0", x + BAND / 2, INK)
        jump = sum(26 * math.sin(math.pi * k.clamp((t - at) / 0.2)) for at in (HITS[2], HITS[3], LAND + 0.06))
        c.text(",", BAND, -jump, SIZE * 0.5, FACE, INK, align=0.5)
        x, y, size, turn = carried(t)
        settle = 1 - 0.2 * math.exp(-(t - LAND) * 9) * math.cos((t - LAND) * 24) if t > LAND else 1
        up, tall = -FLOOR / zoom, H / zoom
        edge = up + tall * k.spring(t, LAND, 2.6, 0.62)        # red outside the red column, paper inside it
        for color, area in ((RED, k.box(-2 * BAND, edge, 7 * BAND, 2 * tall)), (PAPER, k.box(-2 * BAND, up - tall, 7 * BAND, edge - up + tall))):
            with c.clip(area), c.at(x, -y - TALL / 2 * size, turn=turn, scale=size), c.at(0, TALL / 2):   # turns about its middle
                digit(c, "1", 0, color, settle)
    if t > beat(10):                                           # the opening again: the next 1 looks in, pulls up to jump
        y = k.keys(t, (beat(10), 0), (beat(10) + 0.4, 330, "back"), (beat(14), 330), (SECONDS, 250, "in"))
        with c.at(W - BAND * 0.4, y - 72, turn=11 * math.sin((t - beat(10)) * k.TAU) * (1 - k.ramp(t, beat(13), beat(14)))):
            with c.at(0, 72, scale=0.24):
                digit(c, "1", 0, RED, 1 + 0.12 * k.ramp(t, beat(14), SECONDS))
    for words, at, y in (("All it took", LINE[0], 190), ("was one more.", LINE[1], 334)):
        if t > at:
            glyphs, _ = k.layout(words, 156, FACE, 0.004)
            with c.clip(k.box(0, y - 126, W, 164)):            # letters rise from behind an edge, left to right
                for i, g in enumerate(glyphs):
                    with c.at(64 + g.x, y + 168 * (1 - k.ramp(t, at + 0.022 * i, at + 0.022 * i + 0.32, "snap"))):
                        c.path(g.path, INK)


def sound():
    m = s.Mix(SECONDS, room=1.6)
    m.add(s.pad(["E2", "B2", "G#3"], 3.7, 0.5, 0.6), 0, -23, room=-8)
    m.add(s.pad(["A2", "E3", "C#4", "G#4"], 4.6, 0.05, 1.6), LAND, -19, room=-6)
    m.add(s.whoosh(0.42, 500, 2600, 0.95), HITS[0] - 0.40, -17, 0.5)
    for i, (at, note) in enumerate(zip(HITS, ("E4", "G#4", "B4", "D#5"))):
        side = 0.6 - 0.4 * i
        m.add(s.mallet(note, 0.8), at, -9, side, room=-12)
        m.add(s.kick(0.3), at, -13, side / 2)
        m.add(s.tick(1500 + 300 * i), at + 0.24, -24, side)    # the reel locks
    m.add(s.whoosh(1.05, 250, 3800, 0.92), HITS[3] + 0.08, -12, -0.3, room=-14)
    m.add(s.thud(1.1), LAND, -3, -0.4, room=-12)
    for i, note in enumerate(("A3", "E4", "A4", "C#5")):
        m.add(s.mallet(note, 1.4), LAND + 0.045 * i, -13, -0.5 + 0.35 * i, room=-8)
    for at in LINE:
        for i in range(5):
            m.add(s.tick(2300 + 170 * i, 0.03), at + 0.05 * i, -31, -0.6 + 0.12 * i)
    m.add(s.whoosh(0.3, 700, 2400, 0.8), beat(10) - 0.05, -22, 0.6)
    for i in range(4):                                         # it swings, a soft tick at each side
        m.add(s.mallet("E6" if i % 2 else "C#6", 0.4, 0.5), beat(10.5 + i), -25, 0.6, room=-8)
    m.add(s.whoosh(0.5, 400, 3000, 0.96), beat(14), -20, 0.6)
    return m.out(-16)
