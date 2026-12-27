#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Look at a finished film the way a viewer gets it, and measure what eyes miss.

    python review_film.py film.mp4 --sheet sheet.png                    report and contact sheet
    python review_film.py film.mp4 --cuts 2,4.5 --hits 1,1.5,2          planned hard changes, moments that must sound
    python review_film.py film.mp4 --strip 4.5 --sheet cut.png          twelve neighboring frames around 4.5 s
    python review_film.py film.mp4 --loop                               also judge the seam between last and first frame
    python review_film.py film.mp4 --hits 1,1.5 --sound-sheet snd.png   see where sounds start: time to the right, low
                                                                        at the bottom, lines at hits (blue) and cuts (white)

Every line starts with ok, look (compare it with your plan) or PROBLEM. Nothing is changed in the film.
The flash count follows WCAG 2.2 "three flashes" as a screening aid. It is not a certified test: for broadcast or a
film with strong flicker use a certified analyzer (Harding FPA) or the Trace Center's PEAT.

Needs Python 3.10+, numpy, ffmpeg and ffprobe. Tested with ffmpeg 8.0.
"""

import argparse
import json
import re
import subprocess as sp
import sys
from pathlib import Path

try:
    import numpy as np
except ImportError:
    np = None   # --help still answers

# Pictures ----------------------------------------------------------------------------------------------

_ROWS = {"0": (7, 5, 5, 5, 7), "1": (2, 6, 2, 2, 7), "2": (7, 1, 7, 4, 7), "3": (7, 1, 3, 1, 7), "4": (5, 5, 7, 1, 1), "5": (7, 4, 7, 1, 7),
         "6": (7, 4, 7, 5, 7), "7": (7, 1, 1, 2, 2), "8": (7, 5, 7, 5, 7), "9": (7, 5, 7, 1, 7), ".": (0, 0, 0, 0, 2), "-": (0, 0, 7, 0, 0)}


def shrink(x, w, h):
    """Resize by area average."""
    x = x.astype("f4")
    for axis, size in ((0, h), (1, w)):
        n = x.shape[axis]
        total = np.concatenate([np.zeros_like(x.take([0], axis)), np.cumsum(x, axis, dtype="f8")], axis)
        edge = np.linspace(0, n, size + 1)
        i = np.minimum(edge.astype(int), n - 1)
        part = (edge - i).reshape([-1 if a == axis else 1 for a in range(x.ndim)])
        x = np.diff(total.take(i, axis) * (1 - part) + total.take(i + 1, axis) * part, axis=axis) * (size / n)
    return (np.clip(x, 0, 255) + 0.5).astype("u1")


def _label(picture, words, size):
    """Write a number in the corner with a tiny built-in font."""
    dots = np.zeros((7, 4 * len(words) + 1), bool)
    for i, ch in enumerate(words):
        for r, bits in enumerate(_ROWS.get(ch, (0,) * 5)):
            dots[r + 1, 4 * i + 1:4 * i + 4] = [bits >> 2 & 1, bits >> 1 & 1, bits & 1]
    big = np.kron(dots, np.ones((size, size), bool))[: picture.shape[0], : picture.shape[1]]
    picture[: big.shape[0], : big.shape[1]] = np.where(big[:, :, None], 255, 16)


def write_picture(path, x):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sp.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{x.shape[1]}x{x.shape[0]}", "-i", "-",
            "-frames:v", "1", "-update", "1", str(path)], input=x.tobytes(), check=True)


def contact_sheet(pictures, labels, path, columns=4, width=480, gap=6):
    """Pictures (height, width, 3) of one size on one sheet, each with its time in seconds."""
    h, w = pictures[0].shape[:2]
    if width and width != w:
        pictures = [shrink(p, width, round(h * width / w)) for p in pictures]
        h, w = pictures[0].shape[:2]
    rows = -(-len(pictures) // columns)
    sheet = np.full((rows * (h + gap) - gap, min(columns, len(pictures)) * (w + gap) - gap, 3), 90, "u1")
    for i, (p, words) in enumerate(zip(pictures, labels)):
        p = p.copy()
        _label(p, words, max(2, w // 160))
        y, x = i // columns * (h + gap), i % columns * (w + gap)
        sheet[y:y + h, x:x + w] = p
    write_picture(path, sheet)


# Reading -----------------------------------------------------------------------------------------------


def tool(*cmd, **how):
    try:
        run = sp.run(cmd, capture_output=True, **how)
    except FileNotFoundError:
        raise SystemExit(f"{cmd[0]} was not found. Install ffmpeg and make sure it is on the PATH.")
    if run.returncode:
        raise SystemExit(f"{cmd[0]}: {run.stderr.decode().strip()[-400:]}")
    return run


def probe(path):
    return json.loads(tool("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)).stdout)


def starts_fast(path):
    """True if the index (moov) comes before the media, so a web player can begin at once."""
    with open(path, "rb") as f:
        while head := f.read(8):
            size, kind = int.from_bytes(head[:4], "big"), head[4:8]
            if kind in (b"moov", b"mdat"):
                return kind == b"moov"
            if size == 1:
                size = int.from_bytes(f.read(8), "big") - 8
            if size < 8:
                return None
            f.seek(size - 8, 1)
    return None


_EXACT = "area+accurate_rnd+full_chroma_int"   # without these ffmpeg's quick conversion shows white as 253


def small_frames(path, w, h, long=160):
    sw, sh = (long, max(2, round(long * h / w))) if w >= h else (max(2, round(long * w / h)), long)
    raw = tool("ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0", "-vf", f"scale={sw}:{sh}:flags={_EXACT}", "-fps_mode", "passthrough",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-").stdout
    return np.frombuffer(raw, "u1").reshape(-1, sh, sw, 3)


def full_frames(path, numbers, w, h, width):
    size = (width or w) // 2 * 2, round((width or w) * h / w / 2) * 2
    pick = "+".join(f"eq(n\\,{n})" for n in sorted(set(numbers)))
    raw = tool("ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0", "-vf", f"select={pick},scale={size[0]}:{size[1]}:flags={_EXACT}",
               "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-").stdout
    return list(np.frombuffer(raw, "u1").reshape(-1, size[1], size[0], 3))


# Flashes -----------------------------------------------------------------------------------------------


def _turns(signal, least, dark, fps):
    """For each third-by-third window: the frames where a quarter of it turned the other way at about the same time.

    WCAG counts an opposing pair of changes over 25 % of any 10 degree field. With an unknown screen that field is
    341 x 256 of 1024 x 768 pixels, a third of the width and of the height."""
    n, h, w = signal.shape
    wh, ww = max(1, h // 3), max(1, w // 3)
    low, high, way = signal[0].copy(), signal[0].copy(), np.zeros((h, w), "i1")
    up_at, down_at = np.full((h, w), -10 ** 6), np.full((h, w), -10 ** 6)
    side = np.zeros((h - wh + 1, w - ww + 1), "i1")
    near = max(2, round(fps / 20))
    events = np.zeros((n, *side.shape), bool)

    def share(mask):
        c = np.pad(mask, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
        return (c[wh:, ww:] - c[:-wh, ww:] - c[wh:, :-ww] + c[:-wh, :-ww]) / (wh * ww)

    for i in range(1, n):
        x = signal[i]
        low, high = np.minimum(low, x), np.maximum(high, x)
        up = (x - low >= least) & (low < dark) & (way != 1)
        down = (high - x >= least) & (x < dark) & (way != -1) & ~up
        way[up], way[down] = 1, -1
        up_at[up], down_at[down] = i, i
        turned = up | down
        low[turned], high[turned] = x[turned], x[turned]
        rose, fell = share(i - up_at < near) >= 0.25, share(i - down_at < near) >= 0.25
        a, b = rose & (side != 1), fell & (side != -1) & ~rose
        side[a], side[b] = 1, -1
        events[i] = a | b
    return events


def flashes(small, fps):
    """Most flashes in any second, and when: (general, seconds, red, seconds)."""
    n, h, w = small.shape[:3]
    k = max(1, max(h, w) // 48)
    h, w = h // k * k, w // k * k
    x = (small[:, :h, :w].astype("f4") / 255)
    x = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).reshape(n, h // k, k, w // k, k, 3).mean((2, 4))
    light = x @ np.array([0.2126, 0.7152, 0.0722], "f4")
    red = np.where(x[..., 0] >= 0.8 * x.sum(3), np.maximum(0, x[..., 0] - x[..., 1] - x[..., 2]), 0)
    out = []
    for signal, least, dark in ((light, 0.1, 0.8), (red, 20 / 320, 9.0)):
        total = np.pad(_turns(signal, least, dark, fps), ((1, 0), (0, 0), (0, 0))).cumsum(0)
        span = min(n, round(fps))
        inside = (total[span:] - total[:-span]).max((1, 2))
        i = int(inside.argmax())
        out += [inside[i] / 2, i / fps]
    return out


# Sound -------------------------------------------------------------------------------------------------


def sound_report(path, say, hits, loop):
    raw = tool("ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-f", "f32le", "-ar", "48000", "-ac", "2", "-").stdout
    x = np.frombuffer(raw, "<f4").reshape(-1, 2)
    text = tool("ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-").stderr.decode()
    text = text[text.rfind("Integrated loudness"):]
    find = lambda name: float(re.search(rf"{name}:\s+(-?[\d.]+|-inf)", text).group(1))  # noqa: E731
    level, top = find("I"), find("Peak")
    say("PROBLEM" if level < -50 else "look" if top > -1 or not -24 <= level <= -9 else "ok",
        f"loudness {level:.1f} LUFS, true peak {top:.1f} dB (online video: about -16 to -14 LUFS, peak -1 dB or lower)")
    size = 480
    e = np.sqrt((x[: len(x) // size * size] ** 2).reshape(-1, size * 2).mean(1) + 1e-12)
    quiet, start = 20 * np.log10(e) < -55, None
    for i, q in enumerate(np.append(quiet, False)):
        if q and start is None:
            start = i
        elif not q and start is not None:
            if i - start >= 50:
                say("look", f"silence from {start / 100:.2f} to {i / 100:.2f} s")
            start = None
    if loop:
        seam = float(np.abs(x[0] - x[-1]).max())
        say("look" if seam > 0.02 else "ok", f"step in the sound at the seam: {seam:.3f}")
    # Onsets: how fast the energy of six bands rises, every 2 ms.
    if hits:
        mono, step = x.mean(1), 96
        n = len(mono) // step - 4
        block = np.lib.stride_tricks.sliding_window_view(mono, 480)[::step][:n] * np.hanning(480)
        power = np.abs(np.fft.rfft(block, 1024)) ** 2
        bands = np.stack([power[:, a:b].sum(1) for a, b in ((1, 4), (4, 10), (10, 24), (24, 60), (60, 150), (150, 400))], 1)
        db = 10 * np.log10(bands + 1e-7)
        rise = np.maximum(db[5:] - db[:-5], 0).mean(1)
        for t in hits:
            a, b = max(0, round((t - 0.15) * 500)), round((t + 0.15) * 500)
            part = rise[a:b]
            if not len(part) or part.max() < 3:
                say("look", f"hit at {t:.3f} s: no clear start of a sound within 0.15 s")
                continue
            # The window is 10 ms long and the rise looks 10 ms ahead, so a start shows up about 15 ms early.
            loud = np.r_[False, part >= 0.6 * part.max()]
            starts = (a + np.flatnonzero(loud[1:] & ~loud[:-1])) / 500 + 0.015 - t
            off = starts[np.abs(starts).argmin()]
            say("ok" if -0.03 <= off <= 0.05 else "look", f"hit at {t:.3f} s: the sound starts {off * 1000:+.0f} ms from it (rise {part.max():.0f} dB)")


def sound_sheet(path, target, length, hits, cuts, row=8.0, width=1600, height=300):
    """Time against pitch in rows of eight seconds. A sound belongs on its line or a hair to the right of it."""
    rows = max(1, int(np.ceil(length / row - 0.01)))
    span = length if rows == 1 else row
    look = f"apad,atrim=0:{rows * span:.4f},asetpts=N/SR/TB"
    sheet = np.full((rows * (height + 30), width, 3), 48, "u1")
    for r in range(rows):
        raw = tool("ffmpeg", "-v", "error", "-i", str(path), "-lavfi", f"[0:a:0]{look},atrim={r * span:.4f}:{(r + 1) * span:.4f},asetpts=N/SR/TB,"
                   f"showspectrumpic=s={width}x{height}:legend=0:scale=log:fscale=log:start=40:stop=16000:drange=70:color=intensity",
                   "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-").stdout
        top = r * (height + 30) + 20
        sheet[top:top + height] = np.frombuffer(raw, "u1").reshape(height, width, 3)
        for times, color in ((cuts, (255, 255, 255)), (hits, (0, 220, 255))):
            for t in times:
                k = round((t - r * span) / span * width)
                if 0 <= k < width and t < (r + 1) * span:
                    sheet[top:top + height, k] = sheet[top:top + height, k] // 2 + np.array(color, "u1") // 2
                    sheet[top - 20:top, k] = color
                    _label(sheet[top - 18:top - 2, k + 2:], f"{t:.2f}", 2)
        for t in range(int(np.ceil(r * span)), int((r + 1) * span) + 1):   # seconds
            k = min(width - 2, round((t - r * span) / span * width))
            sheet[top + height:top + height + (10 if t % 5 == 0 else 5), k:k + 2] = 255
    write_picture(target, sheet)
    print(f"sound   {rows} rows of {span:g} s on {target}, {span / width * 1000:.1f} ms for each pixel. Look for starts to the left of a line.")


# Report ------------------------------------------------------------------------------------------------


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("film", type=Path)
    a.add_argument("--sheet", type=Path, help="write a contact sheet (.png or .jpg)")
    a.add_argument("--count", type=int, default=16, help="pictures on the sheet, first and last frame included")
    a.add_argument("--at", help="seconds to show instead of an even spread")
    a.add_argument("--strip", type=float, help="show twelve neighboring frames around this second")
    a.add_argument("--columns", type=int, default=4)
    a.add_argument("--width", type=int, default=480)
    a.add_argument("--cuts", default="", help="seconds with a planned hard change")
    a.add_argument("--hits", default="", help="seconds that must be heard")
    a.add_argument("--sound-sheet", type=Path, help="draw the sound with lines at --hits and --cuts (.png)")
    a.add_argument("--loop", action="store_true", help="the film plays in a loop")
    a.add_argument("--json", type=Path, help="also write the findings as JSON")
    a = a.parse_args()
    if np is None:
        raise SystemExit("review_film.py needs numpy: python -m pip install numpy")
    if not a.film.is_file():
        raise SystemExit(f"No film {a.film}")
    seconds = lambda words: [float(v) for v in words.split(",") if v]  # noqa: E731
    findings = []

    def say(kind, words):
        findings.append({"result": kind, "text": words})
        print(f"{kind:8}{words}")

    info = probe(a.film)
    video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    if not video:
        raise SystemExit(f"{a.film} has no picture")
    audio = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    w, h = video["width"], video["height"]
    top, bottom = map(int, video["avg_frame_rate"].split("/"))
    fps = top / bottom if bottom else 25.0
    small = small_frames(a.film, w, h)
    n = len(small)
    length = float(info["format"]["duration"])
    print(f"{a.film.name}: {w}x{h}, {fps:g} fps, {n} frames, {n / fps:.3f} s, {int(info['format']['size']) / 1e6:.2f} MB, "
          f"{int(info['format'].get('bit_rate', 0)) / 1e6:.1f} Mbit/s, {video['codec_name']} {video.get('profile', '')}")

    # File
    playable = video["codec_name"] not in ("h264", "hevc") or video.get("pix_fmt") in ("yuv420p", "yuv420p10le")
    say("ok" if playable else "PROBLEM", f"pixel format {video.get('pix_fmt')}" + ("" if playable else ": many players and phones need yuv420p"))
    if w % 2 or h % 2 or video.get("sample_aspect_ratio", "1:1") not in ("1:1", "0:1"):
        say("PROBLEM", f"odd size or stretched pixels ({w}x{h}, {video.get('sample_aspect_ratio')})")
    tags = [video.get(k) for k in ("color_primaries", "color_transfer", "color_space", "color_range")]
    if video["codec_name"] == "prores":   # always video range, so the file does not say it
        tags.pop()
    say("ok" if all(tags) else "look", "color tags " + "/".join(t or "missing" for t in tags) + ("" if all(tags) else ": players will guess"))
    if a.film.suffix.lower() in (".mp4", ".mov", ".m4v"):
        fast = starts_fast(a.film)
        say("ok" if fast else "look", "index at the front (faststart)" if fast else "index at the end: a web player must load everything first (-movflags +faststart)")
    if audio:
        gap = abs(float(audio.get("duration", length)) - n / fps)
        say("ok" if gap < 1.5 / fps + 0.025 else "look", f"sound {audio['codec_name']}, {audio['sample_rate']} Hz, {audio['channels']} channels, {float(audio.get('duration', 0)):.3f} s")
    else:
        say("look", "no sound track")

    # Pictures
    x = small.astype("f4")
    light = x.mean((1, 2, 3))
    black = np.flatnonzero((light < 2) & (x.max((1, 2, 3)) < 40))
    say("look" if len(black) else "ok", f"black frames: {len(black)}" + (f", first at {black[0] / fps:.2f} s" if len(black) else ""))
    for name, i in (("first", 0), ("last", n - 1)):
        if x[i].std((0, 1)).max() < 2:
            say("look", f"the {name} frame is an empty field" + (": feeds and previews show it as the cover" if i == 0 else ""))
    step = np.abs(np.diff(x, axis=0)).mean((1, 2, 3)) if n > 1 else np.zeros(1)
    same = step < 2e-3
    runs, start = [], None
    for i, q in enumerate(np.append(same, False)):
        if q and start is None:
            start = i
        elif not q and start is not None:
            runs.append((start, i))
            start = None
    frozen = [(p, q) for p, q in runs if q - p >= fps * 0.5]
    say("look" if frozen else "ok", f"identical neighbors: {int(same.sum())} of {n - 1}" + "".join(f"; still from {p / fps:.2f} to {q / fps:.2f} s" for p, q in frozen))
    stall = [k for k in range(2, n - 3) if step[k] < 0.15 * min(step[k - 1], step[k + 1]) and min(step[k - 1], step[k + 1]) > 0.12]
    say("look" if stall else "ok", f"frames that stand still inside movement: {len(stall)}" + (" at " + ", ".join(f"{(k + 1) / fps:.3f}" for k in stall[:8]) + " s" if stall else "")
        + (": the pictures were probably made at a lower frame rate" if len(stall) > n / 6 else ""))
    planned, jumps = seconds(a.cuts), []
    for k in range(len(step)):
        around = np.median(np.r_[step[max(0, k - 6):k], step[k + 1:k + 7], [0]])
        if step[k] > 6 and step[k] > 5 * (around + 0.5):
            jumps.append(k + 1)
    odd = [k for k in jumps if k + 1 < n and np.abs(x[k + 1] - x[k - 1]).mean() < 0.35 * min(step[k - 1], step[k])]
    for k in odd:
        say("PROBLEM", f"one odd frame at {k / fps:.3f} s (frame {k}): its neighbors match each other")
    surprise = [k for k in jumps if k not in odd and k - 1 not in odd and all(abs(k / fps - c) > 2.5 / fps for c in planned)]
    say("look" if surprise else "ok", f"sudden changes outside --cuts: {len(surprise)}" + (" at " + ", ".join(f"{k / fps:.3f}" for k in surprise[:12]) + " s" if surprise else ""))
    for c in planned:
        if all(abs(k / fps - c) > 2.5 / fps for k in jumps):
            say("look", f"nothing changes hard at the planned cut {c:.3f} s")
    general, when, red, red_when = flashes(small, fps)
    for name, count, t in (("flashes", general, when), ("red flashes", red, red_when)):
        say("PROBLEM" if count > 3 else "look" if count > 2 else "ok", f"{name}: at most {count:g} in one second" + (f", from {t:.2f} s" if count else "") + " (WCAG limit 3; screening, not certified)")
    if a.loop and n > 2:
        seam = np.abs(x[-1] - x[0]).mean()
        usual = float(np.median(np.r_[step[:6], step[-6:]]))
        say("look" if seam > max(0.3, 2.5 * usual) else "ok", f"seam: last to first frame {seam:.2f}, neighboring frames there {usual:.2f} (levels of 255)")

    if audio:
        sound_report(a.film, say, seconds(a.hits), a.loop)
        if a.sound_sheet:
            sound_sheet(a.film, a.sound_sheet, n / fps, seconds(a.hits), planned)

    if a.sheet:
        if a.strip is not None:
            middle = round(a.strip * fps)
            numbers = [k for k in range(middle - 6, middle + 6) if 0 <= k < n]
        elif a.at:
            numbers = sorted({min(n - 1, max(0, round(t * fps))) for t in seconds(a.at)})
        else:
            numbers = sorted(set(np.linspace(0, n - 1, min(n, a.count)).round().astype(int).tolist()))
        contact_sheet(full_frames(a.film, numbers, w, h, a.width), [f"{k / fps:.3f}" if a.strip is not None else f"{k / fps:.2f}" for k in numbers], a.sheet, a.columns, 0)
        print(f"sheet   {len(numbers)} pictures on {a.sheet}. Open it and look: no number here says whether the film is good.")
    if a.json:
        a.json.write_text(json.dumps({"film": a.film.name, "width": w, "height": h, "fps": fps, "frames": n, "findings": findings}, indent=1))
    bad = sum(f["result"] == "PROBLEM" for f in findings)
    print(f"{bad} problems, {sum(f['result'] == 'look' for f in findings)} to look at")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
