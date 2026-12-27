# Music that carries a scene

## Ask for a loop, not for a song

A generator writes a song by default: it fades in, builds and ends. A scene needs a piece that begins at once and can return to its beginning. Build the description in this order:

1. Use, in one line: “Looping background music for a …”
2. Start: “It starts at once with the full groove, no intro and no fade in.”
3. Instruments and playing, by what is heard: “dusty drum break, warm upright bass, muted electric piano chords, a few scratches”
4. One change in the middle, and then the way back: “After about forty seconds a second melody joins, then it returns to the mood of the opening so that it can repeat.”
5. Key, metre, tempo, length: “E minor, 4/4, 92 BPM, 90 seconds”
6. What must stay out: “No vocals, no spoken words, no sound effects, no fade out.”
7. “An entirely original composition.”

Set the option for instrumental music as well as the words. Do not name an artist, a film or a studio: describe tempo, instruments and feeling.

A description that gave us the piece we used, 90 seconds, at the first try:

```text
Original instrumental for a sunny seaside skate session, the kind of laid-back but punchy track skaters put on their speaker at the park. Golden-era boom-bap meets indie skate-video groove: crisp swung drum break with dusty snare and tight kick, warm round electric bass line with a catchy riff, muted funky rhythm guitar with a little spring reverb, mellow Rhodes chords, short vinyl scratches and tiny chopped horn stabs, light tape saturation. Head-nodding, confident, breezy and cool. Start straight in with the groove, no intro build. Bring in a hooky clean guitar lead in the middle, drop to bass and drums for four bars, then return to the opening groove so it loops at the same tempo and key. E minor, 4/4, steady 92 BPM. No vocals, no voice samples, no crowd noise. Entirely original.
```

For a storybook flight the same frame carried a waltz: solo celesta, harp and pizzicato first, then strings, flute and horns in “a wide, soaring, joyful statement of the same melody”, D major, 3/4, 96 BPM.

For a fight, tension words gave us only scattered hits and drones. The second description asked for rhythm instead, and worked: “Full energy from the first second to the last with a continuous, dense, busy rhythm: non-stop driving sixteenth-note staccato cello … The rhythm never stops: no pauses, no ambient sections, no breakdown”, 140 BPM, 64 seconds.

We paid for one or two attempts per piece, about 0.145 credits a second.

## Plan parts that follow the scene

Decide which states of the scene the music should know: waiting and fighting, walking and flying. Either ask for a piece with two clear sections, or use two loops from one piece, which are in the same key and tempo anyway. Two states are enough for most scenes.

## Cut

```sh
node scripts/loop_points.mjs song.mp3 --bpm 92
```

It confirms the tempo, finds bar lines and lists stretches of whole bars whose surroundings are most alike. In a repetitive groove it finds loops above 0.9. In music that keeps growing, matches stay below 0.5: then choose a stretch where a phrase ends (`--from`, `--to`), and treat the join as the start of a new section.

```sh
node scripts/cut_audio.mjs music song.mp3 theme.m4a --start 2.6207 --end 65.2294 --gain -3
```

`--loop-only` gives just the part that repeats, for players that loop a whole file. Without it the file keeps the opening. It is heard once from 0, then `[start, end]` repeats. The last 40 ms of the loop run into what came before its start, and one second of the loop follows the end as a safety margin.

Several parts in one file: cut each, join them with ffmpeg, and add the length of the first to the times of the second.

**Then listen across the join**, with headphones, three times. Numbers do not hear a bass note that is cut off or a cymbal that vanishes. Give the user the file and the two times.

## Fit it into the mix

- Music sits below the effects that tell the player something. Start at a level of 0.5 to 0.6 with effects at 0.6 to 0.9, then compare on small speakers.
- Lower the music for a moment at the most important events, with `duck()` in the mixer, instead of raising the effect until it distorts.
- Change parts on a bar line, with a fade of 0.3 to 1 second.
- Muffle it with a low-pass filter for a pause menu, under water or for low health. It costs nothing and is understood at once.
- One minute in stereo AAC at 160 kbit/s weighs about 1.2 MB. Load it only when the visitor turns sound on.
