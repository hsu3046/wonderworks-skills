#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Sound for films made in code: hits that sit on frames, whooshes, soft beds, level for delivery. numpy only.

    import film_sound as s

    def sound():
        m = s.Mix(SECONDS)
        m.add(s.pad(["A2", "E3", "B3"], 5), at=0, db=-20, room=-6, bed=True)
        m.add(s.whoosh(0.5, 300, 4000, peak=0.8), at=1.5 - 0.4)         # its peak lands on 1.5 s
        m.add(s.thud(), at=1.5, db=-4)                                  # a hit on the cut
        m.duck(1.5)                                                     # the bed steps back for it
        m.add(s.mallet("E5"), at=2.0, db=-10, pan=0.3, room=-8)
        return m.out(lufs=-16)

Times are seconds of the film, so take them from the same variables as the picture.

    python film_sound.py --demo demo.wav     every instrument once, with its level
"""

import argparse
import functools
import math
import wave

try:
    import numpy as np
except ImportError:
    np = None   # --help still answers

SR = 48000
TAU = 2 * math.pi


def hz(note):
    """'A4', 'C#5', 'Bb2' or a number to hertz."""
    if not isinstance(note, str):
        return float(note)
    step = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[note[0]] + note.count("#") - note.count("b")
    return 440 * 2 ** ((step - 9) / 12 + int(note[-1]) - 4)


def _t(seconds):
    return np.arange(round(seconds * SR)) / SR


def _noise(seconds, seed):
    return np.random.default_rng(seed).standard_normal(round(seconds * SR))


def shape(x, attack=0.002, release=0.02):
    """Round the two ends. A sound that starts or stops on a step clicks."""
    a, b = max(1, round(attack * SR)), max(1, round(release * SR))
    x = x.copy()
    x[:a] *= np.sin(np.linspace(0, np.pi / 2, a))[: len(x)] ** 2
    x[-b:] *= np.cos(np.linspace(0, np.pi / 2, b))[-len(x):] ** 2
    return x


def band(x, low, high):
    """Keep low..high hertz, with soft edges."""
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-9
    return np.fft.irfft(np.fft.rfft(x) / np.sqrt((1 + (low / f) ** 4) * (1 + (f / high) ** 4)), len(x))


def mallet(note, seconds=0.9, hard=1.0):
    """A struck wooden or metal bar: friendly, for steps and small arrivals."""
    f, t = hz(note), _t(seconds)
    y = np.sin(TAU * f * t) * np.exp(-t * (5 + f / 260)) + 0.3 * hard * np.sin(TAU * f * 3.93 * t) * np.exp(-t * 26)
    return shape(y + 0.2 * hard * band(_noise(seconds, 3), 900, 3200) * np.exp(-t * 170), 0.001, 0.05)


def bell(note, seconds=2.4, shine=1.0):
    """A bell that rings on, for a logo or a last word."""
    f, t = hz(note), _t(seconds)
    parts = ((1, 1, 2.0), (2, 0.5 * shine, 3.2), (3.01, 0.3 * shine, 5), (4.17, 0.16 * shine, 7), (6.8, 0.07 * shine, 12))
    return shape(sum(g * np.sin(TAU * f * r * t) * np.exp(-t * d) for r, g, d in parts), 0.001, 0.2)


def bass(note, seconds=0.5, open_=900):
    """A plucked low note. open_: how bright it starts, in hertz."""
    f, t = hz(note), _t(seconds)
    lid = open_ * (0.3 + np.exp(-t * 9))
    return shape(sum(np.sin(TAU * f * n * t) / n / np.sqrt(1 + (f * n / lid) ** 4) for n in range(1, 24)), 0.003, 0.04)


def pad(notes, seconds, attack=0.8, release=1.2, bright=0.3, seed=5):
    """Slow detuned voices, stereo."""
    t, rng = _t(seconds), np.random.default_rng(seed)
    out = np.zeros((len(t), 2))
    for note in notes:
        for voice in range(6):
            f = hz(note) * 2 ** (rng.normal(0, 5) / 1200)
            phase = TAU * f * t + 0.8 * np.sin(TAU * rng.uniform(0.1, 0.35) * t + rng.uniform(0, 6)) + rng.uniform(0, 6)
            out[:, voice % 2] += sum(np.sin(n * phase) / n ** (2.4 - bright * 1.4) for n in range(1, 8) if f * n < 8000)
    env = shape(np.ones(len(t)), attack, release)
    return out * env[:, None] / (3 * len(notes))


def kick(seconds=0.36, low=46, high=170):
    """A drum for a pulse."""
    t = _t(seconds)
    y = np.sin(TAU * np.cumsum(low + (high - low) * np.exp(-t * 34)) / SR) * np.exp(-t * 9)
    return shape(y + 0.3 * band(_noise(seconds, 5), 2000, 9000) * np.exp(-t * 400), 0.0005, 0.03)


def thud(seconds=0.9, low=48, high=120, dirt=0.5, seed=6):
    """A weight that lands. Its body has overtones, because a phone speaker plays nothing under about 200 Hz."""
    t = _t(seconds)
    y = np.sin(TAU * np.cumsum(low + (high - low) * np.exp(-t * 18)) / SR) * np.exp(-t * 6)
    y += dirt * band(_noise(seconds, seed), 60, 500) * np.exp(-t * 14) + 0.5 * dirt * band(_noise(seconds, seed + 1), 700, 5000) * np.exp(-t * 60)
    return shape(np.tanh(1.8 * y), 0.0008, 0.15)


def tick(freq=2400, seconds=0.04, seed=10):
    """A tiny click, for counting and letters."""
    t = _t(seconds)
    return shape((np.sin(TAU * freq * t) + 0.4 * band(_noise(seconds, seed), 3000, 14000)) * np.exp(-t * 180), 0.0004, 0.008)


def whoosh(seconds=0.6, low=300, high=4000, peak=0.6, width=0.7, seed=12):
    """Air that rises from low to high until peak (a share of the length) and falls back."""
    n, p = round(seconds * SR), np.linspace(0, 1, round(seconds * SR))
    up = np.where(p < peak, p / peak, (1 - p) / (1 - peak))
    middle = np.log2(low) + (np.log2(high) - np.log2(low)) * up
    x, out = _noise(seconds, seed), np.zeros(n)
    for center in np.arange(np.log2(low) - 1, np.log2(high) + 1.2, 0.4):   # narrow bands take turns
        out += band(x, 2 ** (center - 0.2), 2 ** (center + 0.2)) * np.exp(-0.5 * ((center - middle) / width) ** 2) / 2 ** (center / 2 - 5)
    return shape(out * up ** 1.6, 0.01, 0.02) * 0.8


@functools.cache
def _room(seconds, dark):
    n = round(seconds * 1.3 * SR)
    t = np.arange(n) / SR
    out = np.stack([band(_noise(n / SR, 20 + side), 180, dark) * np.exp(-6.9 * t / seconds) for side in (0, 1)], 1)
    out[: round(0.012 * SR)] = 0
    return out / np.sqrt((out ** 2).sum(0))


def _through(x, impulse):
    n = 2 ** int(np.ceil(np.log2(len(x) + len(impulse))))
    return np.fft.irfft(np.fft.rfft(x, n, axis=0) * np.fft.rfft(impulse, n, axis=0), n, axis=0)[: len(x)]


def loudness(x):
    """Integrated loudness in LUFS (ITU-R BS.1770: K weighting, 400 ms blocks, two gates)."""
    x = x if x.ndim == 2 else np.stack([x, x], 1)
    n = len(x) + SR // 10
    z = np.exp(-1j * TAU * np.arange(n // 2 + 1) / n)
    shelf = (1.53512485958697 - 2.69169618940638 * z + 1.19839281085285 * z ** 2) / (1 - 1.69065929318241 * z + 0.73248077421585 * z ** 2)
    high = (1 - 2 * z + z ** 2) / (1 - 1.99004745483398 * z + 0.99007225036621 * z ** 2)
    y = np.fft.irfft(np.fft.rfft(x, n, axis=0) * (shelf * high)[:, None], n, axis=0)[: len(x)]
    total = np.vstack([np.zeros((1, 2)), np.cumsum(y ** 2, 0)])
    starts = np.arange(0, max(1, len(x) - round(0.4 * SR) + 1), SR // 10)
    size = min(len(x), round(0.4 * SR))
    power = ((total[starts + size] - total[starts]) / size).sum(1) + 1e-12
    level = -0.691 + 10 * np.log10(power)
    keep = level > -70
    if not keep.any():
        return -99.0
    keep &= level > -0.691 + 10 * np.log10(power[keep].mean()) - 10
    return float(-0.691 + 10 * np.log10(power[keep].mean()))


def peak(x):
    """Highest point between the samples too (four times oversampled), in dB."""
    n = len(x)
    wide = np.fft.irfft(np.fft.rfft(x, axis=0), n * 4, axis=0) * 4
    return float(20 * np.log10(np.abs(wide).max() + 1e-9))


def limit(x, ceiling=-1.5):
    """Turn loud moments down for a few milliseconds instead of cutting their tops off."""
    top, size = 10 ** (ceiling / 20), SR // 1000
    pads = np.pad(np.abs(x).max(1), (0, -len(x) % size)).reshape(-1, size).max(1)
    around = np.max([np.roll(np.pad(pads, 6), k)[6:-6] for k in range(-5, 6)], 0)
    gain = np.convolve(np.pad(np.minimum(1, top / np.maximum(around, 1e-9)), 4, mode="edge"), np.hanning(11)[1:-1] / np.hanning(11).sum(), "valid")
    return x * np.interp(np.arange(len(x)), np.arange(len(gain)) * size + size / 2, gain)[:, None]


class Mix:
    """Places sounds on the time line of the film and levels the whole."""

    def __init__(self, seconds, room=1.4, dark=5000, tail=4.0):
        """room: seconds of reverberation. dark: its highest frequency."""
        self.size, self.space = round(seconds * SR), (room, dark)
        self.dry = np.zeros((self.size + round(tail * SR), 2))
        self.wet = np.zeros_like(self.dry)
        self.bed, self.bed_wet, self.ducks = np.zeros_like(self.dry), np.zeros_like(self.dry), []

    def add(self, x, at, db=0.0, pan=0.0, room=None, bed=False):
        """Place a sound at a second of the film. pan -1..1, room: level of the reverberation in dB.
        bed: music and ambience, which step back at every duck()."""
        dry, wet = (self.bed, self.bed_wet) if bed else (self.dry, self.wet)
        if x.ndim == 1:
            angle = (pan + 1) * np.pi / 4
            x = x[:, None] * np.array([np.cos(angle), np.sin(angle)]) * 2 ** 0.5
        start = round(at * SR)
        x = x[max(0, -start):] * 10 ** (db / 20)
        start = max(0, start)
        x = x[: max(0, len(self.dry) - start)]
        dry[start:start + len(x)] += x
        if room is not None:
            wet[start:start + len(x)] += x * 10 ** (room / 20)

    def duck(self, at, db=-8.0, hold=0.1, back=0.2, lead=0.03):
        """Make room for an important sound: all beds are down by db at this second, stay so for hold seconds,
        and are back after another back seconds. A lower bed is heard as a stronger hit."""
        self.ducks.append((at, db, hold, back, lead))

    def _step_back(self, loop):
        """The level of the beds over time. In a loop a duck near one end reaches over to the other."""
        t, down = np.arange(len(self.bed)) / SR, np.zeros(len(self.bed))
        for at, db, hold, back, lead in self.ducks:
            for turn in (-1, 0, 1) if loop else (0,):
                a = at + turn * self.size / SR
                part = np.interp(t, [a - lead, a, a + hold, a + hold + back], [0, 1, 1, 0])
                down = np.minimum(down, db * (0.5 - 0.5 * np.cos(np.pi * part)))
        return 10 ** (down / 20)[:, None]

    def out(self, lufs=-16.0, ceiling=-1.5, loop=False, end=0.05):
        """The finished mix. loop: what rings past the end is heard again at the start, so there is no seam."""
        level = self._step_back(loop)
        dry, wet = self.dry + self.bed * level, self.wet + self.bed_wet * level
        x = dry + (_through(wet, _room(*self.space)) if wet.any() else 0)
        y = x[: self.size].copy()
        if loop:
            for i in range(self.size, len(x), self.size):
                rest = x[i:i + self.size]
                y[: len(rest)] += rest
        else:
            y[-round(end * SR):] *= np.cos(np.linspace(0, np.pi / 2, round(end * SR)))[:, None] ** 2
        for _ in range(3):   # limiting costs level, so aim again
            y = limit(y * 10 ** ((lufs - loudness(y)) / 20), ceiling)
        return y.astype("f4")


def save(path, x):
    """Write a WAV file."""
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).round().astype("<i2").tobytes())


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--demo", required=True, metavar="FILE.wav")
    a = a.parse_args()
    if np is None:
        raise SystemExit("film_sound.py needs numpy: python -m pip install numpy")
    box = [("mallet", mallet("E5")), ("bell", bell("B4")), ("bass", bass("A1")), ("pad", pad(["A2", "E3", "C4"], 3)),
           ("kick", kick()), ("thud", thud()), ("tick", tick()), ("whoosh", whoosh())]
    m, at = Mix(sum(len(x) / SR + 0.3 for _, x in box)), 0.0
    for name, x in box:
        m.add(x, at, db=-6, room=-14)
        print(f"{at:5.2f} s  {name:7} peak {20 * np.log10(np.abs(x).max()):5.1f} dB")
        at += len(x) / SR + 0.3
    y = m.out()
    save(a.demo, y)
    print(f"{a.demo}: {len(y) / SR:.2f} s, {loudness(y):.1f} LUFS, true peak {peak(y):.1f} dB")
