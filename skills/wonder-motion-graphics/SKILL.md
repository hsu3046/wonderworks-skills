---
name: wonder-motion-graphics
description: "Make a 5 to 30 second motion graphics film in code: logo sting, title, kinetic type, product clip. In 2D, 3D or both, from idea and beat sheet to style frames, animation, sound, review and MP4 delivery. Also for data films, social clips and seamless loops. Not for editing filmed footage, interactive web pages, AI-generated video, or full music production. (모션 그래픽, 영상 제작, 타이포 애니메이션, 로고 영상, 홍보 영상)"
license: GPL-3.0-only
compatibility: Python 3.10+, numpy and ffmpeg; skia-python for 2D drawing, uharfbuzz for kerning; Blender 5.2+ for 3D shots
---

# Wonder Motion Graphics

A film in code is a function of time: the same second always gives the same picture. That makes it exact and cheap to change. The idea, the timing and the last look make it good.

## Work in this order

1. **Agree on the job.** What should a viewer think at the end? Where does it play (shape, sound on or off)? Which words, logo, colors and length are fixed? If nobody answers, write down assumptions.
2. **Find one idea** and say it as one sentence about something that *happens*: "a little 1 drops on 9,999 and is carried from column to column". A list of features is not an idea.
3. **Write a beat sheet** on a tempo whose beat is a whole number of frames (at 60 fps: 90, 100, 120, 150 BPM; at 24 fps: 80, 90, 96, 120). For each beat: what moves, what is heard, which words. Something happens in the first second; the point lands about two thirds in; the end holds.
4. **Choose the medium** with the table below.
5. **Make three style frames first**: opening, turning point, end. They must look finished as stills.
6. **Draft** at half size without motion blur. Fix timing here.
7. **Add sound** from the same time variables as the picture, then render the master.
8. **Review** with the script and your eyes. Then give a fresh agent only the brief and the film, not your explanation. Repair the worst fault; the new version stays only if it wins unlabelled. Two rounds at most.
9. **Deliver** the files each place needs. Say what you did not check.

## Choose the medium

| The film lives on | Use | Why |
| --- | --- | --- |
| Letters, flat shapes, numbers, diagrams | `film.py`, draw on a canvas | 0.1 s a finished 1080p frame, 0.4 s with many blurs |
| Shapes a formula can describe, liquid, patterns, endless space | `blender_gl_film.py`, shader shot | Real light, blur and depth from about 40 lines |
| Meshes, 3D letters, imported models | `blender_gl_film.py`, scene shot in EEVEE | Ordinary Blender scenes |
| Glass, light through materials | the same with `--engine CYCLES` | Honest light, slower; test few samples first |
| Web layouts, captions, cuts the user will edit by hand | the `hyperframes` skill, if installed | HTML timeline, also drawn frame by frame |
| Human faces, hands, real places | filmed or generated footage | Code does these badly; simple creatures can act |

## Commands

Paths start in this skill's folder. Copy `assets/example_film.py` to your project and replace what it draws. Run masters in the background.

```
python scripts/film.py --tools                                     # all functions for picture and sound
python scripts/film.py my_film.py --even 12 --sheet look.png        # look at moments
python scripts/film.py my_film.py --animatic draft.mp4              # timing, with sound
python scripts/film.py my_film.py --out master.mov
python scripts/review_film.py master.mov --cuts 2,4.5 --hits 1,1.5 --sheet sheet.png
python scripts/deliver.py master.mov --out delivery --poster 6 --preview --lufs -14
blender --background --factory-startup --python scripts/blender_gl_film.py -- --shot assets/example_shot.py --out frames
```

`film_sound.py --demo demo.wav` plays every instrument. Read `--help` and `--tools`, not the code. Ask before installing packages.

## Rules that decide the quality

- **One thing moves the eye at a time.** Others follow 2 to 6 frames later or stay still.
- **Arrive fast, settle soft, then hold.** The hold is where a film is read. Keep a line until you can read it aloud twice; give the final line at least 2 seconds.
- **Let something stay alive in a hold**: a sway, a breath, light.
- **A transition carries meaning**: the object of one scene becomes the material of the next.
- **Three to five colors with jobs.** Keep one for the hero and use it nowhere else.
- **Off-center by default.** Cut letters by the frame, leave one large empty area, let sizes differ by five times.
- **Tools, hands and falling things obey physics.**
- **Never more than three flashes in a second**, including rows of light and dark things racing past.
- **Words are checked like code**: spelling, claims, sources, and what the last line means when quoted alone.

## Look at it

Open the contact sheet. Does it tell the story? Do two pictures look the same? Is anything cut off, hidden, or the color of its ground? Then look at `--strip` around every hit and change: one-frame faults hide between the pictures. Scripts measure defects, not quality, and you cannot hear: ask a person to listen before the film goes out.

## References

- `references/direction.md`: when you look for the idea, write the beat sheet, or the frames look generic.
- `references/movement.md`: before you animate, and when motion feels stiff, floaty or confusing.
- `references/camera-and-acting.md`: before the camera moves, for lens and depth of field, or when a character should seem alive.
- `references/letters.md`: whenever words are on screen, above all with a script other than Latin.
- `references/look-3d.md`: before any 3D shot; engines, light, blur, noise and render time.
- `references/finish.md`: for sound level, reading the review, file formats, and many films at once.

## Neighbors

For music, voices or designed effects use the `wonder-music-sfx` skill if it is installed; otherwise keep to a soft bed and hits on frames. For a character or product model use `wonder-blender-models` if it is installed; otherwise build from simple solids with rounded edges. A film that people control is a web piece: use `wonder-3d-web-studio` if it is installed.

## Report

Give the paths of the film and its contact sheet, length, size, loudness, what the review found and what you changed, what nobody has checked (listening, other screens, font licenses), and the one parameter that changes the film most.
