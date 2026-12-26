#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""A small kit for films made in code: time, easing, 2D drawing, motion blur, encoding.

A film is one Python file. The kit loads it, draws every frame and pipes the pictures to ffmpeg.

    import film as k

    W, H, FPS, SECONDS = 1920, 1080, 60, 6      # required
    SAMPLES, SHUTTER = 8, 0.5                   # sub-frames for motion blur, share of a frame exposed
    CUTS = [2.0]                                # seconds with a hard change: blur never crosses them
    LOOP = False                                # True: blur wraps from the last frame to the first (unless 0 is in CUTS)
    GRAIN = 0.0                                 # 0.02 is a light film grain
    FACE = k.Font("fonts/Some-Bold.ttf")        # or k.Font(family="Futura", weight=700), axes: wght=650

    def draw(c, t):                             # c: Canvas in W x H units, t: seconds
        c.clear("#F4EFE6")
        c.text("Hello", 120, 640, 300, FACE, "#16130F", alpha=k.ramp(t, 0.2, 0.5))

    def sound():                                # optional: float array (samples, 2) at 48 kHz
        ...                                     # see film_sound.py

Instead of draw(c, t) a film may define frame(t) and return an array (H, W, 3), uint8 or 0..1 floats.
Then any library, or none, can make the picture, and skia-python is not needed.

    python film.py --tools                                          every function for pictures and sound, in one list
    python film.py my_film.py --stills 0,1.5,3 --sheet look.png     chosen moments
    python film.py my_film.py --even 12 --sheet look.png            moments spread over the film
    python film.py my_film.py --animatic draft.mp4                  half size, no blur, with sound
    python film.py my_film.py --out master.mov                      ProRes 422 HQ and PCM (or .mp4: H.264 and AAC)
    python film.py my_film.py --out part.mp4 --range 2-3.5          only these seconds

Needs Python 3.10+, numpy and ffmpeg (libx264; prores_ks for .mov). draw() needs skia-python. Kerning, Arabic, Indic and
Thai shaping need uharfbuzz:  python -m pip install numpy skia-python uharfbuzz
Tested with Python 3.14, numpy 2.5, skia-python 144, uharfbuzz 0.57, ffmpeg 8.0 on macOS.
"""

import argparse
import functools
import importlib.util
import inspect
import math
import os
import subprocess as sp
import sys
import tempfile
import time as clock
from collections import deque, namedtuple
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from contextlib import contextmanager
from multiprocessing import get_context
from pathlib import Path

try:
    import numpy as np
except ImportError:
    np = None   # --help still answers
try:
    import skia
except ImportError:
    skia = None
try:
    import uharfbuzz as hb
except ImportError:
    hb = None

SR = 48000
TAU = 2 * math.pi

# Time ------------------------------------------------------------------------------------------------


def clamp(x, low=0.0, high=1.0):
    """Keep a number between low and high."""
    return min(high, max(low, x))


def mix(a, b, p):
    """Between two numbers or two equal tuples."""
    return tuple(x + (y - x) * p for x, y in zip(a, b)) if isinstance(a, (tuple, list)) else a + (b - a) * p


EASES = {
    "line": lambda p: p,
    "in": lambda p: p ** 3,                                   # leaves: slow start, fast end
    "out": lambda p: 1 - (1 - p) ** 3,                        # arrives: fast start, soft end
    "inout": lambda p: p * p * p * (p * (p * 6 - 15) + 10),   # travels between two rests
    "snap": lambda p: 1 - (1 - p) ** 6,                       # almost there in a third of the time
    "back": lambda p: 1 + 2.7 * (p - 1) ** 3 + 1.7 * (p - 1) ** 2,  # passes the mark by 10 %, returns
    "windup": lambda p: 2.7 * p ** 3 - 1.7 * p * p,           # pulls back first, then goes
    "hold": lambda p: float(p >= 1),
}


def ramp(t, start, end, ease="inout"):
    """0 before start, 1 after end, eased between: line, in, out, inout, snap, back, windup, hold."""
    return EASES[ease](clamp((t - start) / (end - start))) if end > start else float(t >= start)


def spring(t, start, hz=2.5, damping=0.35):
    """0 to 1 with a physical overshoot. damping 1 does not swing, 0.35 passes the mark by about 30 %."""
    t -= start
    if t <= 0:
        return 0.0
    w, z = TAU * hz, min(damping, 0.999)
    d = w * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w * t) * (math.cos(d * t) + z * w / d * math.sin(d * t))


def keys(t, *points):
    """Keyframes (seconds, value[, ease into this key]). Values are numbers or tuples."""
    if t <= points[0][0]:
        return points[0][1]
    for (t0, a, *_), (t1, b, *ease) in zip(points, points[1:]):
        if t < t1:
            return mix(a, b, ramp(t, t0, t1, ease[0] if ease else "inout"))
    return points[-1][1]


def window(t, start, end, rise=0.2, fall=0.15):
    """Visible between start and end: eases in after start and is completely gone at end."""
    return ramp(t, start, start + rise, "out") * (1 - ramp(t, end - fall, end, "in"))


def sway(t, period, seed=0, layers=3):
    """Smooth random movement in -1..1 that repeats exactly after period seconds."""
    rng = np.random.default_rng(seed)
    turn, total = TAU * t / period, 0.0
    for n in range(1, layers + 1):
        total += math.sin(turn * n + rng.uniform(0, TAU)) / n
    return total / sum(1 / n for n in range(1, layers + 1))


class Tempo:
    """Beats that fall exactly on frames. tempo(5) is the time of beat 5, counted from 0."""

    def __init__(self, bpm, fps, start=0.0):
        self.step = fps * 60 / bpm
        if abs(self.step - round(self.step)) > 1e-6:
            near = [b for b in range(40, 241) if abs(fps * 60 / b % 1) < 1e-9]
            raise SystemExit(f"{bpm} BPM is {self.step:.2f} frames a beat at {fps} fps, so hits would drift. "
                             f"Whole frames: {', '.join(map(str, sorted(sorted(near, key=lambda b: abs(b - bpm))[:6])))} BPM")
        self.fps, self.start = fps, start

    def __call__(self, beat):
        return self.start + round(beat * self.step) / self.fps


# Color -----------------------------------------------------------------------------------------------


def rgb(color):
    """'#RRGGBB' or three floats 0..1 to three floats."""
    if isinstance(color, str):
        v = int(color.lstrip("#"), 16)
        return (v >> 16) / 255, (v >> 8 & 255) / 255, (v & 255) / 255
    return tuple(color[:3])


def blend(a, b, p):
    """Mix two colors in linear light. In display values the middle of a mix turns dark and muddy."""
    return tuple(mix(x ** 2.2, y ** 2.2, clamp(p)) ** (1 / 2.2) for x, y in zip(rgb(a), rgb(b)))


# Drawing ---------------------------------------------------------------------------------------------


def _need_skia():
    if skia is None:
        raise SystemExit("This film draws with a Canvas, which needs skia-python: python -m pip install skia-python\n"
                         "Without it, define frame(t) and return an array (H, W, 3) from another library.")


def _int(color, alpha=1.0):
    r, g, b = rgb(color)
    return skia.Color(*(round(clamp(v) * 255) for v in (r, g, b, alpha)))


def linear(a, b, *stops):
    """Gradient between points a and b. stops: (0..1, color[, alpha])."""
    return skia.GradientShader.MakeLinear([skia.Point(*a), skia.Point(*b)], [_int(*s[1:]) for s in stops], [s[0] for s in stops])


def radial(center, radius, *stops):
    """Gradient from the center outwards. Gradients take the place of a color."""
    return skia.GradientShader.MakeRadial(skia.Point(*center), radius, [_int(*s[1:]) for s in stops], [s[0] for s in stops])


def poly(points, close=True):
    """Path with straight sides through the points."""
    p = skia.Path()
    p.moveTo(*points[0])
    for q in points[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p


def curve(points, close=False):
    """Smooth line through the points (Catmull-Rom)."""
    n, p = len(points), skia.Path()
    at = (lambda i: points[i % n]) if close else (lambda i: points[min(max(i, 0), n - 1)])
    p.moveTo(*points[0])
    for i in range(n if close else n - 1):
        a, b, c, d = at(i - 1), at(i), at(i + 1), at(i + 2)
        p.cubicTo(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, *c)
    if close:
        p.close()
    return p


def box(x, y, w, h, r=0):
    """Path of a rectangle, with corners of radius r."""
    p = skia.Path()
    p.addRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r)
    return p


def disc(x, y, r):
    """Path of a circle."""
    p = skia.Path()
    p.addCircle(x, y, r)
    return p


def trim(path, start, end):
    """The part of a line between two shares of its length, for lines that draw themselves."""
    whole, meter = 0.0, skia.PathMeasure(path, False, 1.0)
    while True:
        whole += meter.getLength()
        if not meter.nextContour():
            break
    out, meter, done = skia.Path(), skia.PathMeasure(path, False, 1.0), 0.0
    while True:
        size = meter.getLength()
        a, b = clamp(start * whole - done, 0, size), clamp(end * whole - done, 0, size)
        if b > a:
            meter.getSegment(a, b, out, True)
        done += size
        if not meter.nextContour():
            return out


def bend(path, move, step=4.0):
    """Change the outline itself: move(x, y) gives the new place of each point. For letters that swell, melt or are pressed.

    Points stand about step units apart, so use a smaller step for small letters. y grows downwards and the baseline is 0:
        swell = lambda x, y: (x * (1 + 0.3 * p * math.sin(math.pi * min(1, -y / tall))), y)
    """
    out, meter = skia.Path(), skia.PathMeasure(path, False, 1.0)
    out.setFillType(path.getFillType())
    while True:
        size, closed = meter.getLength(), meter.isClosed()
        if size > 0:
            n = max(3, math.ceil(size / step))
            places = [meter.getPosTan(size * i / n)[0] for i in range(n if closed else n + 1)]
            out.addPath(poly([move(q.x(), q.y()) for q in places], closed))
        if not meter.nextContour():
            return out


Glyph = namedtuple("Glyph", "path x width index")   # outline at the origin, pen position, advance, place in the string


class Font:
    """A typeface from a file, or the first installed one of the families. Axes of a variable font go in as wght=650."""

    def __init__(self, path=None, family=None, weight=400, italic=False, **axes):
        _need_skia()
        if path:
            if not Path(path).is_file():
                raise SystemExit(f"Font file not found: {path}")
            self.face, self.name = skia.Typeface.MakeFromFile(str(path)), Path(path).name
        else:
            style = skia.FontStyle(weight, skia.FontStyle.kNormal_Width, skia.FontStyle.kItalic_Slant if italic else skia.FontStyle.kUpright_Slant)
            family = (family,) if isinstance(family, str) else tuple(family or ())
            found = [(name, face) for name in family if (face := skia.FontMgr().matchFamilyStyle(name, style))]
            if not found:
                raise SystemExit(f"No installed font family is called {' or '.join(family) or '(none given)'}. Pass a font file: it also works on other computers.")
            self.name, self.face = found[0]
        try:
            known = {a.tag.to_bytes(4, "big").decode(): a for a in self.face.getVariationDesignParameters()}
        except RuntimeError:   # not a variable font
            known = {}
        if set(axes) - set(known):
            raise SystemExit(f"{self.name} has the axes {', '.join(known) or 'none'}, not {', '.join(set(axes) - set(known))}")
        self.axes = axes
        if axes:
            place = skia.FontArguments.VariationPosition
            args = skia.FontArguments()
            args.setVariationDesignPosition(place(place.Coordinates([place.Coordinate(known[n].tag, v) for n, v in axes.items()])))
            self.face = self.face.makeClone(args)
        self.em = self.face.getUnitsPerEm()
        self.pen = skia.Font(self.face, self.em)
        self.pen.setHinting(skia.FontHinting.kNone)
        self.pen.setSubpixel(True)
        self.pen.setLinearMetrics(True)
        self.shaper = None
        if hb:
            self._tables = {}   # HarfBuzz only borrows the bytes: without a reference here it reads freed memory

            def table(_, tag, __):
                return self._tables.setdefault(tag, bytes(self.face.copyTableData(int.from_bytes(tag.encode(), "big")) or b""))

            source = hb.Face.create_for_tables(table, None)
            source.upem = self.em
            self.shaper = hb.Font(source)
            if axes:
                self.shaper.set_variations(axes)
        self._runs = {}

    def run(self, words, tracking=0.0):
        """Glyphs in font units. tracking is a share of the size: -0.02 tightens a large title."""
        if (words, tracking) in self._runs:
            return self._runs[words, tracking]
        if self.shaper:
            buffer = hb.Buffer()
            buffer.add_str(words)
            buffer.guess_segment_properties()
            hb.shape(self.shaper, buffer, {"kern": True, "liga": tracking == 0})
            items = [(i.codepoint, i.cluster, p.x_advance, p.x_offset, p.y_offset) for i, p in zip(buffer.glyph_infos, buffer.glyph_positions)]
        else:
            _once("uharfbuzz is missing: letters are not kerned, and Arabic, Indic and Thai text will be wrong")
            ids = self.pen.textToGlyphs(words)
            items = [(g, i, w, 0, 0) for i, (g, w) in enumerate(zip(ids, self.pen.getWidths(ids)))]
        lost = sorted({words[i] for g, i, *_ in items if g == 0})
        if lost:
            raise SystemExit(f"{self.name} has no letter for {' '.join(lost)}. Choose a font that covers this script.")
        out, x = [], 0.0
        for g, i, wide, dx, dy in items:
            path = skia.Path(self.pen.getPath(g) or skia.Path())   # getPaths() drops spaces, so ask one at a time
            path.offset(dx, -dy)
            out.append((skia.Simplify(path) if self.axes else path, x, wide + tracking * self.em, i))
            x += wide + tracking * self.em
        self._runs[words, tracking] = out, x - tracking * self.em
        return self._runs[words, tracking]


@functools.cache
def _once(message):
    print("note:", message, file=sys.stderr)


def layout(words, size, font, tracking=0.0):
    """Glyphs of a line at this size, each with its own outline, for letters that move alone. Returns (glyphs, width)."""
    items, width = font.run(words, tracking)
    s, out = size / font.em, []
    for path, x, wide, i in items:
        p = skia.Path()
        path.transform(skia.Matrix.Scale(s, s), p)
        out.append(Glyph(p, x * s, wide * s, i))
    return out, width * s


def ink(words, size, font, tracking=0.0):
    """Left, top, right, bottom of the visible letters, measured from the start of the baseline."""
    boxes = [(g.x, g.path.computeTightBounds()) for g in layout(words, size, font, tracking)[0] if not g.path.isEmpty()]
    return (min(x + b.left() for x, b in boxes), min(b.top() for _, b in boxes),
            max(x + b.right() for x, b in boxes), max(b.bottom() for _, b in boxes))


@functools.lru_cache(8)
def _picture(path):
    image = skia.Image.open(str(path))
    if image is None:
        raise SystemExit(f"Cannot read the picture {path}")
    return image


class Canvas:
    """Drawing surface in the units of the film. c.sk is the Skia canvas for everything not covered here."""

    def __init__(self, w, h, scale=1.0):
        _need_skia()
        self.w, self.h = w, h
        self.data = np.zeros((round(h * scale / 2) * 2, round(w * scale / 2) * 2, 4), "u1")
        info = skia.ImageInfo.Make(self.data.shape[1], self.data.shape[0], skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
        self.surface = skia.Surface.MakeRasterDirect(info, self.data)
        self.sk = self.surface.getCanvas()
        self.sk.scale(self.data.shape[1] / w, self.data.shape[0] / h)

    def _paint(self, color, alpha=1.0, stroke=None, cap="round", blur=0, mode=None):
        p = skia.Paint(AntiAlias=True)
        if isinstance(color, skia.Shader):
            p.setShader(color)
        else:
            p.setColor(_int(color))
        p.setAlphaf(clamp(alpha))
        if stroke is not None:
            p.setStyle(skia.Paint.kStroke_Style)
            p.setStrokeWidth(stroke)
            p.setStrokeCap({"round": skia.Paint.kRound_Cap, "butt": skia.Paint.kButt_Cap}[cap])
            p.setStrokeJoin({"round": skia.Paint.kRound_Join, "butt": skia.Paint.kMiter_Join}[cap])
        if blur:
            p.setImageFilter(skia.ImageFilters.Blur(blur, blur))
        if mode:
            p.setBlendMode(getattr(skia.BlendMode, "k" + mode.capitalize()))   # multiply, screen, plus, overlay
        return p

    def clear(self, color):
        """Fill the picture. First line of most draw() functions."""
        self.sk.clear(_int(color))

    def path(self, path, color, alpha=1.0, **how):
        """Fill or stroke a path. how: stroke=width, cap='round'|'butt', blur=radius, mode='multiply'|'screen'|'plus'|'overlay'."""
        if alpha > 0:
            self.sk.drawPath(path, self._paint(color, alpha, **how))

    def rect(self, x, y, w, h, color, alpha=1.0, r=0, **how):
        """Rectangle from its top left corner. how: as in path."""
        self.path(box(x, y, w, h, r), color, alpha, **how)

    def circle(self, x, y, r, color, alpha=1.0, **how):
        """Circle around x, y."""
        if r > 0:
            self.path(disc(x, y, r), color, alpha, **how)

    def line(self, points, color, width, alpha=1.0, **how):
        """Straight pieces through the points."""
        self.path(poly(points, False), color, alpha, stroke=width, **how)

    def text(self, words, x, y, size, font, color, alpha=1.0, align=0.0, tracking=0.0, **how):
        """One line. x, y: where the baseline starts (align=0), its middle (0.5) or its end (1). Returns the width."""
        glyphs, width = layout(words, size, font, tracking)
        if alpha > 0:
            paint = self._paint(color, alpha, **how)
            with self.at(x - width * align, y):
                for g in glyphs:
                    with self.at(g.x, 0):
                        self.sk.drawPath(g.path, paint)
        return width

    def image(self, source, x=0, y=0, w=None, h=None, alpha=1.0):
        """A picture file or an array (height, width, 3 or 4), stretched to w x h."""
        if isinstance(source, np.ndarray):
            a = source if source.dtype == np.uint8 else (np.clip(source, 0, 1) * 255 + 0.5).astype("u1")
            a = a if a.shape[2] == 4 else np.dstack([a, np.full(a.shape[:2], 255, "u1")])
            picture = skia.Image.fromarray(np.ascontiguousarray(a), skia.kRGBA_8888_ColorType)
        else:
            picture = _picture(source)
        paint = skia.Paint(AntiAlias=True)
        paint.setAlphaf(clamp(alpha))
        self.sk.drawImageRect(picture, skia.Rect.MakeXYWH(x, y, w or self.w, h or self.h), skia.SamplingOptions(skia.CubicResampler.Mitchell()), paint)

    @contextmanager
    def at(self, x=0.0, y=0.0, turn=0.0, scale=1.0, skew=0.0):
        """with c.at(x, y, turn=10): draw with (x, y) as the origin. turn in degrees; scale a number or (sx, sy)."""
        self.sk.save()
        self.sk.translate(x, y)
        if turn:
            self.sk.rotate(turn)
        if skew:
            self.sk.skew(skew, 0)
        sx, sy = scale if isinstance(scale, tuple) else (scale, scale)
        self.sk.scale(sx, sy)
        try:
            yield self
        finally:
            self.sk.restore()

    @contextmanager
    def clip(self, path):
        """with c.clip(path): nothing is drawn outside the path."""
        self.sk.save()
        self.sk.clipPath(path, True)
        try:
            yield self
        finally:
            self.sk.restore()

    @contextmanager
    def layer(self, alpha=1.0, blur=0, mode=None):
        """with c.layer(alpha=0.5): draw things together, then fade, blur or blend them as one picture."""
        self.sk.saveLayer(None, self._paint((0, 0, 0), alpha, blur=blur, mode=mode))
        try:
            yield self
        finally:
            self.sk.restore()


def still(pattern, t, fps, first=0):
    """Path of the numbered picture shown at t, such as still('shot/%04d.png', t - 2, 30). Holds the last one."""
    n = first + max(0, int(t * fps + 1e-6))
    while n > first and not Path(pattern % n).exists():
        n -= 1
    if not Path(pattern % n).exists():
        raise SystemExit(f"No picture {pattern % n}")
    return pattern % n


# Rendering -------------------------------------------------------------------------------------------

if np:   # 8-bit display values to linear light, and back
    _LINEAR = np.round((np.arange(256) / 255) ** 2.2 * 65535).astype("u4")
    _DISPLAY = ((np.arange(65536) / 65535) ** (1 / 2.2) * 255).astype("f4")


class Film:
    def __init__(self, path, scale=1.0, samples=None):
        sys.modules["film"] = sys.modules[__name__]   # "import film" inside the film finds this same module
        spec = importlib.util.spec_from_file_location("the_film", path)
        self.m = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(Path(path).resolve().parent))
        spec.loader.exec_module(self.m)
        missing = [n for n in ("W", "H", "FPS", "SECONDS") if not hasattr(self.m, n)]
        if missing or hasattr(self.m, "draw") == hasattr(self.m, "frame"):
            raise SystemExit(f"{path} must set W, H, FPS and SECONDS and define draw(c, t) or frame(t), not both"
                             + (f". Missing: {', '.join(missing)}" if missing else ""))
        get = lambda name, other: getattr(self.m, name, other)  # noqa: E731
        self.w, self.h, self.fps, self.seconds = self.m.W, self.m.H, self.m.FPS, self.m.SECONDS
        self.samples, self.shutter = samples or get("SAMPLES", 8), get("SHUTTER", 0.5)
        self.cuts, self.loop, self.grain = sorted(get("CUTS", [])), get("LOOP", False), get("GRAIN", 0.0)
        self.count = round(self.seconds * self.fps)
        self.canvas = Canvas(self.w, self.h, scale) if hasattr(self.m, "draw") else None

    def once(self, t):
        """The picture at one instant, 8 bits."""
        if self.canvas:
            self.canvas.sk.save()
            self.m.draw(self.canvas, t)
            self.canvas.sk.restoreToCount(1)
            return self.canvas.data[:, :, :3].copy()
        x = np.asarray(self.m.frame(t))
        if x.ndim != 3 or x.shape[2] < 3:
            raise SystemExit(f"frame({t:.3f}) returned the shape {x.shape}; (height, width, 3) is needed")
        return x[:, :, :3] if x.dtype == np.uint8 else (np.clip(np.nan_to_num(x[:, :, :3]), 0, 1) * 255 + 0.5).astype("u1")

    def frame(self, f):
        """The finished frame: exposed over the shutter in linear light, grained, dithered to 8 bits."""
        t, n = f / self.fps, self.samples
        wrap = self.loop and not {0, self.seconds} & set(self.cuts)
        low, high = (-1e9, 1e9) if wrap else (0.0, self.seconds - 1e-6)
        for c in self.cuts:
            low, high = (max(low, c), high) if c <= t + 1e-6 else (low, min(high, c - 1e-6))
        times = [t + self.shutter / self.fps * ((j + 0.5) / n - 0.5) for j in range(n)] if n > 1 and self.shutter > 0 else [t]
        times = [clamp(x, low, high) % self.seconds for x in times]
        first = self.once(times[0])
        last = self.once(times[-1]) if len(times) > 1 else first
        if np.array_equal(first, last):   # nothing moves: two drawings are enough
            if not self.grain:
                return first
            x = first.astype("f4")
        else:
            total = _LINEAR[first] + _LINEAR[last]
            for x in times[1:-1]:
                total += _LINEAR[self.once(x)]
            x = _DISPLAY[total // n]
        rng = np.random.default_rng(f)
        if self.grain:
            level = x.mean(2, keepdims=True) / 255
            noise = rng.standard_normal((*x.shape[:2], 1), dtype="f4")
            noise = (noise + np.roll(noise, 1, 0) + np.roll(noise, 1, 1) + np.roll(noise, (1, 1), (0, 1))) / 2
            x = x + noise * self.grain * 255 * (0.35 + 2.6 * level * (1 - level))
        return np.clip(x + rng.random((*x.shape[:2], 1), dtype="f4"), 0, 255).astype("u1")


_film = None


def _start(path, scale, samples):
    global _film
    try:
        _film = Film(path, scale, samples)
    except BaseException as error:   # keep the reason: a process that dies here only reports that it died
        _film = RuntimeError(f"{type(error).__name__}: {error}")


def _one(f):
    if isinstance(_film, Exception):
        raise _film
    return _film.frame(f)


def frames(path, numbers, scale, samples, jobs):
    """Finished frames in order. Few are kept waiting, so a slow encoder does not fill the memory."""
    if jobs == 1 or len(numbers) < 3:
        film = Film(path, scale, samples)
        yield from map(film.frame, numbers)
        return
    with ProcessPoolExecutor(jobs, get_context("spawn"), _start, (path, scale, samples)) as pool:
        waiting = deque()
        try:
            for f in numbers:
                waiting.append(pool.submit(_one, f))
                if len(waiting) >= jobs * 3:
                    yield waiting.popleft().result()
            while waiting:
                yield waiting.popleft().result()
        except BrokenProcessPool:
            raise SystemExit("A drawing process crashed. Run again with --jobs 1 to see the reason: python -X faulthandler film.py ...")


COLOR = ("scale=out_color_matrix=bt709:out_range=tv,setsar=1,format={},"
         "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")


def encode(target, pictures, w, h, fps, sound=None, quality=14):
    """Pipe pictures into ffmpeg. The target only changes once the new film is complete."""
    target = Path(target)
    if target.suffix not in (".mp4", ".mov"):
        raise SystemExit("The film must end in .mov (ProRes master) or .mp4 (H.264)")
    prores = target.suffix == ".mov"
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-"]
        if sound is not None:
            (Path(tmp) / "sound.raw").write_bytes(np.asarray(sound, "<f4").tobytes())
            cmd += ["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", f"{tmp}/sound.raw", "-map", "0:v", "-map", "1:a"]
            cmd += ["-c:a", "pcm_s24le"] if prores else ["-c:a", "aac", "-b:a", "320k"]
        cmd += ["-vf", COLOR.format("yuv422p10le" if prores else "yuv420p")]
        cmd += ["-c:v", "prores_ks", "-profile:v", "3", "-vendor", "apl0"] if prores else ["-c:v", "libx264", "-preset", "medium", "-crf", str(quality), "-g", str(round(fps * 2))]
        part = Path(tmp) / target.name
        cmd += ["-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(part)]
        try:
            run = sp.Popen(cmd, stdin=sp.PIPE, stderr=sp.PIPE)
        except FileNotFoundError:
            raise SystemExit("ffmpeg was not found. Install it and make sure it is on the PATH.")
        try:
            for x in pictures:
                run.stdin.write(x.tobytes())
            run.stdin.close()
        except BrokenPipeError:
            pass
        message = run.stderr.read().decode()
        if run.wait():
            raise SystemExit("ffmpeg stopped: " + message.strip()[-600:])
        os.replace(part, target)


def soundtrack(film, start=0.0, end=None):
    """The film's sound, exactly as long as the picture."""
    if not hasattr(film.m, "sound"):
        return None
    x = np.asarray(film.m.sound(), "f4")
    x = np.stack([x, x], 1) if x.ndim == 1 else x
    want = round(film.seconds * SR)
    if abs(len(x) - want) > SR / film.fps:
        print(f"note: the sound is {len(x) / SR:.3f} s, the picture {film.seconds:.3f} s; it was cut or padded")
    x = np.vstack([x, np.zeros((max(0, want - len(x)), 2), "f4")])[:want]
    return x[round(start * SR):round((end or film.seconds) * SR)]


def tools():
    """Print every function that a film can use, from the code itself, so the list is never out of date."""
    import film_sound
    hidden = {"Film", "frames", "encode", "soundtrack", "tools", "main", "limit"}

    def show(name, thing, before="  "):
        words = (inspect.cleandoc(thing.__doc__ or "").splitlines() or [""])[0]
        form = str(inspect.signature(thing)).replace("(self, ", "(").replace("(self)", "()")
        print(f"{before}{name}{form}" + (f"\n{before}    {words}" if words else ""))
        if inspect.isclass(thing):
            for part, inner in vars(thing).items():
                if inspect.isfunction(inner) and not part.startswith("_"):
                    show(f".{part}", inner, before + "    ")

    for title, kit in (("Pictures: import film as k", sys.modules[__name__]), ("Sound: import film_sound as s", film_sound)):
        print(title)
        for name, thing in vars(kit).items():
            ours = inspect.isfunction(thing) or inspect.isclass(thing) and "__init__" in vars(thing)
            if ours and thing.__module__ == kit.__name__ and not name.startswith("_") and name not in hidden:
                show(name, thing)
        print()
    print("k.EASES:", ", ".join(EASES))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("film", nargs="?", help="the Python file of the film")
    a.add_argument("--tools", action="store_true", help="list every function for pictures and sound")
    a.add_argument("--stills", help="seconds to show, such as 0,1.5,3")
    a.add_argument("--even", type=int, help="show this many moments spread over the film")
    a.add_argument("--sheet", help="picture file for --stills and --even (default: sheet.png beside the film)")
    a.add_argument("--columns", type=int, default=4)
    a.add_argument("--width", type=int, default=480, help="width of one picture on the sheet; 0 keeps the full size")
    a.add_argument("--animatic", help="fast draft: half size, no motion blur, with sound")
    a.add_argument("--out", help="the finished film, .mov or .mp4")
    a.add_argument("--range", help="only these seconds, such as 2-3.5")
    a.add_argument("--jobs", type=int, default=max(1, min(4, (os.cpu_count() or 2) // 2)), help="drawing processes (default: %(default)s)")
    a.add_argument("--scale", type=float, default=1.0)
    a.add_argument("--samples", type=int, help="override the sub-frames of the film")
    a = a.parse_args()
    if a.tools:
        return tools()
    if not a.film:
        raise SystemExit("Which film? Give its Python file, or --tools for the list of functions (see --help)")
    if np is None:
        raise SystemExit("film.py needs numpy: python -m pip install numpy")
    if not Path(a.film).is_file():
        raise SystemExit(f"No film file {a.film}")
    if not (a.stills or a.even or a.animatic or a.out):
        raise SystemExit("Nothing to do: add --stills, --even, --animatic or --out (see --help)")
    film = Film(a.film, 0.1)
    if a.stills or a.even:
        from review_film import contact_sheet
        at = [float(v) for v in a.stills.split(",")] if a.stills else [i * (film.count - 1) / max(1, a.even - 1) / film.fps for i in range(a.even)]
        numbers = [min(film.count - 1, max(0, round(t * film.fps))) for t in at]
        sheet = Path(a.sheet or Path(a.film).parent / "sheet.png")
        contact_sheet(list(frames(a.film, numbers, a.scale, a.samples, a.jobs)), [f"{n / film.fps:.2f}" for n in numbers], sheet, a.columns, a.width)
        print(f"{len(numbers)} pictures on {sheet}")
    for target, scale, samples, quality in ((a.animatic, a.scale / 2, 1, 23), (a.out, a.scale, a.samples, 14)):
        if not target:
            continue
        start, end = (float(v) for v in a.range.split("-")) if a.range else (0.0, film.seconds)
        numbers = range(round(start * film.fps), min(film.count, round(end * film.fps)))
        began = clock.time()
        pictures = frames(a.film, numbers, scale, samples, a.jobs)
        first = next(pictures)
        h, w = first.shape[:2]

        def told():
            yield first
            for i, x in enumerate(pictures, 2):
                if i % (film.fps * 2) == 0:
                    print(f"\r{i}/{len(numbers)} frames", end="", file=sys.stderr, flush=True)
                yield x
            print("\r", end="", file=sys.stderr)

        encode(target, told(), w, h, film.fps, soundtrack(film, start, end), quality)
        took = clock.time() - began
        print(f"{target}: {w}x{h}, {film.fps} fps, {len(numbers)} frames, {len(numbers) / film.fps:.2f} s, "
              f"{Path(target).stat().st_size / 1e6:.1f} MB, drawn in {took:.0f} s ({took / len(numbers) * 1000:.0f} ms a frame, {a.jobs} jobs)")


if __name__ == "__main__":
    main()
