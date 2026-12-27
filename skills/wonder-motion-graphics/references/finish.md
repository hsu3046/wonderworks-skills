# Finish: sound, review, delivery

## Sound in short

- **Same clock.** Take times from the film's variables. If a move changes after a new simulation, compute the sound afterwards.
- **Hits** start on the frame of the contact. As a rule of thumb up to 50 ms late still feels together, while early feels wrong. A whoosh *peaks* at the contact, so it starts before it (`peak=0.9`).
- **Few sounds with jobs:** a bed (−20 dB or lower), hits, one signature for the turn. Climbing notes for steps, a chord for the arrival, silence before the loudest hit.
- **Make room for the main hit:** add pad and music with `bed=True`, then `m.duck(second)` takes them 8 dB down for a moment. For one or two hits, not for all.
- **Phones play little below 200 Hz.** Give every low hit a body above that.
- **Level:** −16 to −14 LUFS for online video, true peak at −1 dB or lower; broadcast has its own rules (EBU R 128: −23 LUFS). Mix to the target instead of pressing it up at the end: a limiter that takes 5 dB flattens the hits.
- Most feeds start muted. The film must work without sound, and be better with it.

You can measure loudness and timing. You cannot hear. Say so, and name three moments a person should listen to.

## Read the review

| Line | What to do |
| --- | --- |
| Sudden changes outside `--cuts` | Compare each second with your plan. Fast flips may be intended; list those in `--cuts` and run again, so that the rest stands out |
| One odd frame | Always a fault. `--strip SECOND` shows it |
| Still frames inside movement | A doubled picture, or 3D pictures made at a lower rate than the film |
| Still for over half a second | Fine for a title card, dead in most holds |
| Empty first frame | Feeds use it as the cover. Start inside the event |
| Flashes | Over 3 in a second is a stop. Counted after WCAG 2.2: changes of a tenth of the brightness range over a quarter of any third-by-third window. Rows of light and dark objects racing past count too: one of our shots went from 5.5 to 1.5 when the camera slowed. A strobe is never worth it |
| Hit without a sound start | Wrong time, or covered by a louder sound. `--sound-sheet s.png` shows it: starts belong on their line or a hair to the right |
| Seam | More than about twice the usual step between frames is visible in a loop |

The flash count is a screening aid. Broadcasters ask for a certified test (Harding FPA).

Then look yourself: the sheet from a distance, `--strip` at each hit, the first and last frame at full size, the film once without sound and once on a phone. Enlarge every contact between two things.

## Keep text in the safe area

For wide video leave 5 % on each side. For full-screen vertical video the app covers a lot: guides for Reels ads give 14 % at the top, 35 % at the bottom and 6 % at the sides (several secondary sources, December 2026; check the platform's own page, since these change).

## Files

| Use | File |
| --- | --- |
| Master, archive, further editing | `film.py --out x.mov`: ProRes 422 HQ, PCM. Large: 114 MB for 7.5 s of flat color at 1080p60, 289 MB for 5 s with light grain |
| Web, most feeds | H.264, yuv420p, bt709 tags, AAC, index at the front: `-web.mp4` |
| Apple devices, smaller size | `--hevc`, tagged hvc1; keep H.264 beside it |
| Background of a page, card | `--preview`: silent, about 300,000 pixels, 30 fps |
| Still | `--poster SECOND`: the finished composition, not the first frame |
| Mail, old chat tools | `--gif`, only if nothing else works: ours was 5 times the size of the MP4 preview with less than half its pixels |

Common sizes: 1920×1080 wide, 1080×1920 stories and shorts, 1080×1350 or 1080×1080 feed.

**Do not crop words.** `--crop` serves films whose subject stays in one place. Otherwise read `W` and `H` in the film and lay it out twice: same beats, other positions.

- **Colors look pale or dark in one player:** tags are missing or the range is wrong. Both scripts write bt709 and video range.
- **Sheets look slightly dark:** ffmpeg's quick conversion shows white as 253. Judge colors with `flags=accurate_rnd+full_chroma_int`, as the scripts do.
- **Grain and fine dots cost data:** two seconds of 960×540 with grain took 6 MB where 7.5 s of clean 1080p took 1 MB at the same quality. Halftone needed 16 Mbit/s instead of 10 in our work before it stopped smearing. Raise `--max-mbit`, or use less grain.
- **A failed run must not destroy the last good film:** write to a temporary name and rename. All scripts here do.

## Many films at once

Think and write in parallel, render in a line.

- One 3D render at a time, at low priority (`nice -n 15`), and two to four drawing processes for 2D (`--jobs`). More only makes each slower and the computer unusable.
- Before a heavy run check that at least a quarter of the memory is free. Say how many pictures you will make and how long that takes.
- Everything resumable: numbered pictures, `--resume`, one folder for each film. After a change make only the pictures it touches.
- Stop only processes that you started, by their number.
- Keep one table: film, idea, state, master, review result, what is open. Review all films side by side once: openings, endings and tricks that repeat become visible only there.
- One film first, to the end. It finds the faults of the method before they exist twenty times.
