# Making sound effects

## The prompt

In English, one event only, in this order:

1. what touches what: subject, material, surface
2. how it goes: once or lasting, how hard, how it ends
3. where the microphone is: `close microphone, dry`
4. what must not be there, in the separate negative field: `music, voice, reverb`

## In Codex: the Sound plugin first

Call the skill `$audiogen:generate-audio` and follow its own instructions. Checked in December 2026: included in paid ChatGPT plans within their usage limits, no public API, up to 180 seconds a clip in steps of 0.1. It makes no songs, imitates no artists and takes no audio as input. We have read its guide but not yet compared it by ear with the models below, so put it in the listening test.

- Describe what is touched, how hard, how far away and in which room, as above. There is no separate field for exclusions: write “no music, no voice, no reverb” at the end.
- Several sounds in one clip can be given their own times. For a game ask for one event in each clip; it is easier to cut.
- The same words with another `seed` give a close variant. Use that for the three or four versions of a hit.
- For a bed, say that it should repeat without a seam, and still cut it with `cut_audio.mjs bed`.
- One clip at a time. If the answer is unclear, look the task up; never send it again blindly. If a request is blocked, do not reword it to get round the block.
- Measure every file. One developer reports peaks between −49 and −3 dB from the same tool ([source](https://github.com/eerovil/ai-pelit/issues/736)).

If the plugin is missing, say so once and go on with another generator. Do not install or sign in for the user.

## Examples

Prompts that worked, all with `mirelo_text_to_sfx_2`, format `wav`:

| Sound | Seconds × versions | Prompt | Negative |
|---|---|---|---|
| Casing | 2 × 4 | One small brass 9mm bullet casing drops on a hard ceramic tile floor, bounces a few times and settles, close microphone, dry | music, voice, gunshot, reverb |
| Glass | 3 × 4 | A bullet breaks a glass window pane: one sharp crack, the pane shatters and small shards fall on a tile floor, close, dry | music, voice, gunshot |
| Board landing | 2 × 4 | A skateboard lands on smooth concrete after a jump: four urethane wheels and the wooden deck hit at once with one hard clack, then a very short roll, close microphone, outdoors | music, voice, reverb, crowd |
| Rail | 3 × 4 | Metal skateboard trucks grind along a steel rail, one continuous scraping metallic grind, close microphone, outdoors | music, voice, crowd, power tool |
| Waterfall | 12 × 2 | A tall waterfall drops into a pool, heard from about twenty metres away in a green valley, steady, full and deep with light spray | music, voice, birds, static hiss |
| Rain | 12 × 2 | Steady moderate rain falls on garden leaves and soil, soft and natural, single drops can be heard close by | music, voice, thunder, wind, static hiss |
| Large bell | 4 × 4 | One bronze Japanese temple bell is struck once by its clapper, clear and slightly uneven ring, long natural decay | music, melody, voice, several bells |

Voices without words came out better from `seed_audio_1_5`. It has no negative field, so begin with the limits:

> Sound effect only, no words and no music: one low hoarse groan from an adult man, wet throat, breathy and menacing, close microphone, about three seconds

For a short shout give a preset voice and a style: “out of breath, half laughing, shouted across a street”. Keep it to one or two words and cut it in front of the first consonant.

## What our listeners chose

Gun shot and small bell: CC0 recording. Casing, glass, landing, wheels, rail, waterfall, rain, large bell: Mirelo. Groan: Seed Audio, with a CC0 recording close behind. For wheels the CC0 recording was equally liked and steadier, so it was used. This was one listener and ten sounds. It says that both kinds belong in every comparison, not which one wins the next.

## Cost

Price follows length times versions: 2 s × 4 cost 3.8 credits, 12 s × 2 cost 11.4. Two seconds are plenty for a hit. Beds are expensive: make one of twelve seconds and let the scene vary it. Make one batch, listen, and correct the prompt only if none is usable. Our full set of ten sounds cost about 68 credits.

## Before cutting

`measure_audio.mjs` shows when the sound really begins. It differs in every version, from 0.01 to 1.7 seconds in one batch, so an uncut file always comes late.

| Check | Limit we use |
|---|---|
| Silence in front, after cutting | Below 5 ms |
| Peak | −1 dB or lower |
| Versions of one event | Within 1.5 LU |
| End of a hit | The last 50 ms are nearly silent |
| Join of a bed | Within 1 dB, no click |

## Difficult material

- **Less than a second is usable** (a scrape that swells and dies): `cut_audio.mjs texture` evens out the level and lays short grains in a ring. Four seconds from 0.88 held up for a rail.
- **The level wanders** in a wheel or engine recording: use the steadiest stretch and let the scene set the level.
- **A tail with a room in it**: cut it early and let the shared room of the mixer replace it.
- **A gun sounds thin**: it needs three parts, a crack in the first 10 ms, a low thump, and the room. Keep the recording dry, and send more to the room indoors.

## Compare fairly

Play each candidate through the room of the scene. A dry and a wet version cannot be compared, because the wet one wins. `OfflineAudioContext` renders the sound code of the scene without a screen. Level all by the loudest 0.4 seconds; `listening_test.mjs` does that. Read the notes as well as the votes: “if the bell were larger, the other one” gave us a second bell.
