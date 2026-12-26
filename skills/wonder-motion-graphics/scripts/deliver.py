#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Turn a master into the files people receive: web film, crops, poster, silent preview.

    python deliver.py master.mov --out delivery
    python deliver.py master.mov --out delivery --crop 9:16@0.3 --crop 1:1 --poster 4.2 --preview --gif --hevc
    python deliver.py master.mov --out delivery --lufs -14 --force

Always writes NAME-web.mp4: H.264 High, yuv420p, bt709 tags, AAC 48 kHz, index at the front.
--crop RATIO[@CENTER] adds a version cut to 9:16, 4:5, 1:1 or any W:H. CENTER is 0 (left or top) to 1 (right or bottom).
    A crop only suits a film whose subject stays inside it. If words are cut, lay the film out again instead.
--preview writes a small silent loop for a page (about 300,000 pixels, 30 fps); --gif the same as a GIF, only for places
    that accept nothing else: it is many times larger and has 256 colors.
The master is never changed. Files that exist are kept unless --force is given.

Needs Python 3.10+, ffmpeg and ffprobe (libx264; libx265 for --hevc). Tested with ffmpeg 8.0.
"""

import argparse
import json
import math
import os
import re
import subprocess as sp
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_film import starts_fast  # noqa: E402

TAGS = ["-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
KNOWN = {"9:16": (1080, 1920), "1:1": (1080, 1080), "4:5": (1080, 1350), "16:9": (1920, 1080)}


def run(*cmd):
    try:
        done = sp.run(cmd, capture_output=True, text=True)
    except FileNotFoundError:
        raise SystemExit(f"{cmd[0]} was not found. Install ffmpeg and make sure it is on the PATH.")
    if done.returncode:
        raise SystemExit(f"{cmd[0]} stopped: {done.stderr.strip()[-600:]}")
    return done


def loudness(path, before=""):
    text = run("ffmpeg", "-hide_banner", "-nostats", "-i", path, "-map", "0:a:0", "-af", before + "ebur128=peak=true", "-f", "null", "-").stderr
    text = text[text.rfind("Integrated loudness"):]
    return tuple(float(re.search(rf"{n}:\s+(-?[\d.]+|-inf)", text).group(1)) for n in ("I", "Peak"))


def to_bt709(info):
    """Describe how the master stores color, so nothing is guessed on the way to bt709 video range."""
    rgb = info["pix_fmt"].startswith(("rgb", "bgr", "gbr", "pal"))
    if rgb:
        return "in_range=pc:"
    matrix = info.get("color_space", "unknown")
    if matrix in ("unknown", "reserved"):
        print("note: the master does not say its color matrix; bt709 is assumed")
        matrix = "bt709"
    if info.get("color_transfer") in ("smpte2084", "arib-std-b67"):
        raise SystemExit("The master is HDR. Make an SDR master first: this script does not map tones.")
    return f"in_color_matrix={matrix}:in_range={'pc' if info.get('color_range') == 'pc' else 'tv'}:"


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("master", type=Path)
    a.add_argument("--out", type=Path, required=True, help="folder for the results")
    a.add_argument("--name", help="start of the file names (default: name of the master)")
    a.add_argument("--crop", action="append", default=[], metavar="W:H[@CENTER]")
    a.add_argument("--poster", type=float, metavar="SECONDS", help="still picture, .jpg")
    a.add_argument("--preview", action="store_true")
    a.add_argument("--gif", action="store_true")
    a.add_argument("--hevc", action="store_true", help="also H.265, tagged hvc1 so Apple players open it")
    a.add_argument("--crf", type=int, default=20, help="quality of the H.264 files, lower is better (default: %(default)s)")
    a.add_argument("--max-mbit", type=float, default=12, help="highest bitrate of the web files (default: %(default)s)")
    a.add_argument("--lufs", type=float, help="set the loudness, such as -14; true peak stays under -1 dB")
    a.add_argument("--force", action="store_true", help="replace results that exist")
    a = a.parse_args()
    if not a.master.is_file():
        raise SystemExit(f"No master {a.master}")
    data = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(a.master)).stdout)
    video = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    if not video:
        raise SystemExit(f"{a.master} has no picture")
    sound = any(s["codec_type"] == "audio" for s in data["streams"])
    w, h = video["width"], video["height"]
    top, bottom = map(int, video["avg_frame_rate"].split("/"))
    fps, seconds = top / bottom, float(data["format"]["duration"])
    name, src, color = a.name or a.master.stem, str(a.master), to_bt709(video)
    a.out.mkdir(parents=True, exist_ok=True)

    def look(size=None, rate=None, crop=None):
        """Filters: crop, frame rate, size, then bt709 video range and its tags."""
        steps = [crop] if crop else []
        if rate and fps > rate + 0.01:
            steps.append(f"fps={rate}")
        scale = f"{size[0]}:{size[1]}:" if size else f"{w // 2 * 2}:{h // 2 * 2}:"
        steps += [f"scale={scale}{color}out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int", "format=yuv420p", "setsar=1",
                  "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"]
        return ",".join(steps)

    tone = []
    if sound:
        level, peak = loudness(src)
        if a.lufs is not None:
            gain, now = 0.0, level
            for _ in range(5):   # limiting costs level, so measure the result and aim again
                gain += a.lufs - now
                # The limiter works at 192 kHz, where peaks between the samples can be seen.
                chain = f"volume={gain:.2f}dB,aresample=192000,alimiter=limit={10 ** (-1.5 / 20):.4f}:attack=2:release=40:level=false,aresample=48000"
                now, top_now = loudness(src, chain + ",")
                if abs(now - a.lufs) < 0.3:
                    break
            tone = ["-af", chain]
            print(f"sound: {level:.1f} LUFS, peak {peak:.1f} dB, becomes {now:.1f} LUFS, peak {top_now:.1f} dB")
            if peak + gain > 4:
                print(f"note: the limiter takes {peak + gain + 1.5:.0f} dB off the loudest moments, so they lose their punch; choose a lower --lufs or mix again")
        else:
            print(f"sound: {level:.1f} LUFS, peak {peak:.1f} dB, unchanged (--lufs sets it)")
    aac = ["-map", "0:a:0?", *tone, "-c:a", "aac", "-b:a", "192k", "-ar", "48000"] if sound else ["-an"]
    gop = ["-g", str(round(fps * 2))]
    limit = ["-maxrate", f"{a.max_mbit}M", "-bufsize", f"{a.max_mbit * 2}M"]
    x264 = ["-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-crf", str(a.crf), *limit, *gop, *TAGS]
    jobs = [("web.mp4", ["-map", "0:v:0", "-vf", look(), *x264, *aac])]
    if a.hevc:
        jobs.append(("hevc.mp4", ["-map", "0:v:0", "-vf", look(), "-c:v", "libx265", "-preset", "medium", "-crf", str(a.crf + 3), "-tag:v", "hvc1",
                                  "-x265-params", "log-level=error:range=limited:colorprim=bt709:transfer=bt709:colormatrix=bt709", *limit, *gop, *TAGS, *aac]))
    for spec in a.crop:
        found = re.fullmatch(r"(\d+):(\d+)(?:@([\d.]+))?", spec)
        if not found or not 0 <= float(found[3] or 0.5) <= 1:
            raise SystemExit(f"--crop {spec}: write it like 9:16 or 9:16@0.3")
        rw, rh, center = int(found[1]), int(found[2]), float(found[3] or 0.5)
        cw, ch = (round(h * rw / rh), h) if w / h > rw / rh else (w, round(w * rh / rw))
        x, y = [round(min(max(center * full - part / 2, 0), full - part)) if part < full else 0 for full, part in ((w, cw), (h, ch))]
        size = KNOWN.get(f"{rw}:{rh}") or tuple(round(v * math.sqrt(1080 * 1080 / (rw * rh)) / 2) * 2 for v in (rw, rh))
        if size[1] > ch * 1.05:
            print(f"note: {rw}:{rh} takes {cw}x{ch} of the master and is enlarged {size[1] / ch:.2f} times. A master of that shape is sharper.")
        jobs.append((f"{rw}x{rh}.mp4", ["-map", "0:v:0", "-vf", look(size, crop=f"crop={cw}:{ch}:{x}:{y}"), *x264, *aac]))
    k = min(1, math.sqrt(300000 / (w * h)))
    small = tuple(round(v * k / 2) * 2 for v in (w, h))
    if a.preview:
        jobs.append(("preview.mp4", ["-map", "0:v:0", "-an", "-vf", look(small, 30), "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-maxrate", "1400k",
                                     "-bufsize", "2800k", "-g", "60", *TAGS]))
    if a.poster is not None:
        if not 0 <= a.poster < seconds:
            raise SystemExit(f"--poster {a.poster}: the film lasts {seconds:.2f} s")
        # JPEG means bt601 full range by definition.
        jobs.append(("poster.jpg", ["-map", "0:v:0", "-vf", f"trim=start={max(0, a.poster - 0.5 / fps):.4f},scale={w}:{h}:{color}out_color_matrix=bt601:out_range=pc:"
                                    "flags=accurate_rnd+full_chroma_int,format=yuvj444p,setparams=range=pc:colorspace=smpte170m", "-frames:v", "1", "-update", "1", "-q:v", "3"]))
    if a.gif:
        tiny = tuple(round(v * min(1, 480 / max(w, h)) / 2) * 2 for v in (w, h))
        # GIF delays are whole hundredths of a second: 6 of them make 16.67 fps, while 15 fps cannot be stored.
        jobs.append(("preview.gif", ["-map", "0:v:0", "-filter_complex", f"[0:v]fps={min(50 / 3, fps):.4f},scale={tiny[0]}:{tiny[1]}:{color}out_range=pc:flags=lanczos+accurate_rnd+full_chroma_int,"
                                     "format=rgb24,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=3"]))

    print(f"{'file':34}{'size':>11}{'fps':>6}{'MB':>8}{'Mbit/s':>8}  format")
    with tempfile.TemporaryDirectory(dir=a.out) as tmp:
        for ending, options in jobs:
            target, part = a.out / f"{name}-{ending}", Path(tmp) / ending
            if target.resolve() == a.master.resolve():
                raise SystemExit(f"{target} is the master itself. Choose another --out or --name.")
            if target.exists() and not a.force:
                print(f"{target.name:34}kept: it exists already (--force replaces it)")
                continue
            if "-filter_complex" in options:
                options = options[2:]
            faststart = ["-movflags", "+faststart"] if ending.endswith(".mp4") else []
            run("ffmpeg", "-v", "error", "-y", "-i", src, *options, *faststart, str(part))
            os.replace(part, target)   # a stopped run never leaves half a file under the final name
            made = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-of", "json", str(target)).stdout)["streams"]
            v, size = next(s for s in made if s["codec_type"] == "video"), target.stat().st_size
            n, d = map(int, v["avg_frame_rate"].split("/"))
            film = not ending.endswith(".jpg")
            print(f"{target.name:34}{v['width']:>6}x{v['height']:<4}{(f'{n / d:.3g}' if film and d else '-'):>6}{size / 1e6:>8.2f}"
                  f"{(f'{size * 8e-6 / seconds:.1f}' if film else '-'):>8}  {v['codec_name']} {v['pix_fmt']}"
                  + (" faststart" if faststart and starts_fast(target) else "") + (" with sound" if any(s["codec_type"] == "audio" for s in made) else ""))


if __name__ == "__main__":
    main()
