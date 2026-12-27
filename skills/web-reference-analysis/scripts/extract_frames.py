#!/usr/bin/env python3
"""Sample a local recording without overwriting input or an existing output folder.

SPDX-License-Identifier: GPL-3.0-only
Copyright (C) 2026 AIB Inc. (https://www.aib.vote)
"""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys


def run(command):
    result = subprocess.run(command, text=True, capture_output=True, timeout=120)
    if result.returncode:
        raise RuntimeError(result.stderr.strip()[-2000:] or 'Media command failed.')
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--start', type=float, default=0)
    parser.add_argument('--end', type=float)
    parser.add_argument('--interval', type=float, default=1)
    parser.add_argument('--width', type=int, default=960)
    parser.add_argument('--max-frames', type=int, default=48)
    args = parser.parse_args()
    source = args.input.expanduser().resolve()
    destination = args.output.expanduser().resolve()
    if not source.is_file():
        raise ValueError('Input must be an existing local video file.')
    if destination.exists():
        raise ValueError('Output already exists. Choose a new folder; no files were overwritten.')
    if not all(math.isfinite(x) for x in [args.start, args.interval]) or args.start < 0 or args.interval <= 0:
        raise ValueError('Start must be finite and nonnegative; interval must be finite and positive.')
    if not 16 <= args.width <= 4096 or not 1 <= args.max_frames <= 240:
        raise ValueError('Width must be 16..4096 and max-frames must be 1..240.')
    binaries = {name: shutil.which(name) for name in ['ffmpeg', 'ffprobe']}
    if not all(binaries.values()):
        raise RuntimeError('ffmpeg and ffprobe must be available on PATH. No packages were installed.')
    probe = json.loads(run([binaries['ffprobe'], '-v', 'error', '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height,avg_frame_rate:format=duration', '-of', 'json', str(source)]))
    if not probe.get('streams'):
        raise ValueError('The input has no video stream.')
    duration = float(probe.get('format', {}).get('duration', 'nan'))
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError('A finite positive video duration is required.')
    end = duration if args.end is None else args.end
    if not math.isfinite(end) or not args.start < end <= duration:
        raise ValueError('Times must satisfy 0 <= start < end <= video duration.')
    # End is exclusive so the script never seeks beyond the last decoded frame.
    count = max(1, math.ceil((end - args.start) / args.interval - 1e-9))
    if count > args.max_frames:
        raise ValueError(f'{count} frames requested; limit is {args.max_frames}. Narrow the interval range or increase the sampling interval.')
    destination.mkdir(parents=True, exist_ok=False)
    frames = []
    for index in range(count):
        timestamp = args.start + index * args.interval
        name = f'frame-{index:04d}-at-{timestamp:010.3f}.jpg'
        target = destination / name
        run([binaries['ffmpeg'], '-hide_banner', '-loglevel', 'error', '-nostdin', '-n',
             '-ss', f'{timestamp:.6f}', '-i', str(source), '-map', '0:v:0', '-frames:v', '1',
             '-vf', f'scale=min({args.width}\\,iw):-2', '-q:v', '3', str(target)])
        if not target.is_file() or target.stat().st_size == 0:
            raise RuntimeError(f'No frame decoded near {timestamp:.3f}s. Partial output remains in {destination}.')
        frames.append({'file': name, 'requested_seconds': round(timestamp, 6)})
    manifest = {'source': str(source), 'duration_seconds': duration, 'video': probe['streams'][0],
                'end_exclusive': end, 'timing': 'Requested seek times; nearest decodable frame, not exact browser event timestamps.',
                'frames': frames}
    (destination / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'output': str(destination), 'frames': len(frames)}, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired, json.JSONDecodeError) as error:
        print(f'Frame extraction failed: {error}', file=sys.stderr)
        sys.exit(1)
