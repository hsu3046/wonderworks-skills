---
name: wonder-music-sfx
description: Cut, loop, level, find, generate and mix sound effects, BGM and ambience, even for one small file. For games, 3D scenes and films. Has scripts for clean starts, equal loudness, loops without a seam and blind listening tests, CC0 sources, prompts for generators, licence rules and a Web Audio mixer that follows the scene. Use when sound feels fake, clicks or may not be published. Not for player interfaces. (배경음악, 효과음, 반복 음악, 소리 자르기, 음량 맞추기)
license: GPL-3.0-only
compatibility: Scripts need Node 22+ and ffmpeg. Generation is optional and needs an account with a sound service.
---

# Music and sound effects

Sound is where a scene that looks good still feels false. In our blind test an effect synthesised in code was never picked when a recording or a generated one stood beside it (ten sounds, one listener). But sound made in code follows the scene better than any file. Use each for what it does well.

## Choose the source for each sound

| Sound | First choice |
|---|---|
| You hear the material: gun, glass, metal, wood, water, footstep, voice | A CC0 recording **and** generated versions, compared blind |
| It changes all the time: wind, whoosh, engine, tension | Code: filtered noise and oscillators |
| Interface sounds, bells tuned to the music | Code |
| Long bed: rain, waterfall, crowd, room | Recording or generated, made endless |
| Music | One generated or composed piece, cut into parts that loop |

**Compare instead of guessing.** Of ten sounds that our listener chose blind, eight were generated and two were CC0 recordings, and nobody could have said beforehand which. If both are equally good, take the recording: its rights are simpler. Without a yes for credits, compare recordings only and say so.

**To generate an effect in Codex, use the Sound plugin first**: `$audiogen:generate-audio`. It is part of paid ChatGPT plans, within their usage limits. Other agents do not have it, and it may be missing: then use the service the user pays for. How to ask: [sound-effects.md](references/sound-effects.md).

**Before anything else ask where the files will be published.** In a public repository or web page anybody can download the file by itself, and many licences forbid exactly that. The table in [sources-and-rights.md](references/sources-and-rights.md) decides what you may use. Generation costs money: quote it and get a yes first.

## Order of work

1. **List the sounds**: name, moment, once or lasting, number of versions, length. Three or four versions for a frequent hit, one or two for a bed. Leave out what code will do.
2. **Collect** for each sound two CC0 recordings and one generated batch. Keep the raw files outside the repository, with address, author, licence and date for each. Prompts: [sound-effects.md](references/sound-effects.md), [music.md](references/music.md).
3. **Measure** and drop what is unusable:
   ```sh
   node scripts/measure_audio.mjs takes/*.wav --variants
   ```
4. **Cut.** A hit starts within a millisecond, versions of one event are equally loud, a bed has no join, music repeats on a bar line:
   ```sh
   node scripts/cut_audio.mjs once in.wav land-1.m4a --from 1.2 --length 0.8 --loud -27
   node scripts/cut_audio.mjs bed  in.wav rain.m4a --from 1 --length 10
   node scripts/loop_points.mjs song.mp3 --bpm 92
   node scripts/cut_audio.mjs music song.mp3 theme.m4a --start 2.62 --end 65.23
   ```
5. **Let ears choose.** Measurements only sort out faults. Put the present sound among the candidates; if it wins, change nothing:
   ```sh
   node scripts/listening_test.mjs test.json out/
   ```
   You cannot hear. Give the page to the user and wait for their choice. A fresh agent cannot hear either: it can check times, licences and pictures. If nobody listened, say so in your report instead of calling a sound good.
6. **Mix it into the scene** with [assets/sound.ts](assets/sound.ts), a mixer without packages. Read [mixing.md](references/mixing.md). For a film, look where sounds start against its moments:
   ```sh
   node scripts/measure_audio.mjs mix.wav --picture mix.png --marks 0.5,1.25
   ```
7. **Write down the origin** of every file, with a notice from the rights page.

The scripts are tools: read their `--help`, not their code. They also cover loops without an introduction, stereo, WAV, and beds made from less than a second. Prefer them to new code: the joins, fades and levels come from finished works.

## Rules that decide the result

- **Dry recordings, one shared room.** Ask for “close microphone, dry” and add the echo of the place in the mixer. A recording with its own echo never fits.
- **Never the same twice.** Vary speed by 3% and level by 10% on each play, and do not repeat a version back to back.
- **Equal peaks are not equal loudness.** Four landings with the same peak differed by 6 LU. Compare the loudest 0.4 seconds; `--variants` names a level that all can reach.
- **Sound starts silent.** Browsers block audio before a click, and people dislike surprises. Offer a visible button and download recordings only after it is pressed.
- **The important sound gets room.** Let the music step back for a moment (`duck`) instead of raising the effect.
- **A missing file must not stop the scene.** Keep a sound made in code as a stand-in.
- **AAC (`.m4a`) for anything that repeats.** MP3 gets about 40 ms of silence in some browsers.
- **The scene sets the level**, frame by frame, from speed, distance and contact. Trigger hits on a change of state, never on “is on the ground”.
- **Pause means silence**: when the scene pauses, when the tab is hidden, and when the sound is switched off.

## Report

Tell the user which sounds are recordings, generated or code; what each costs in size and credits; the licence of each; what was checked by measurement and what a person has heard. Name what you could not test, usually real phones and Safari.

## Neighbours

Playback bars, mute buttons across pages, playlists and crossfades between films belong to `web-media-experience`. Accounts, prices and batches of generation services belong to `wonder-tripo-higgsfield`. A narrated or scored film belongs to `wonder-motion-graphics`. Use them if they are installed.
