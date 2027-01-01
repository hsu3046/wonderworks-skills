# Speak, listen and move

## Time and articulation

- Inventory the actual takes, transcript, clip order, sample rates and cue boundaries. Keep originals immutable. Use an offline audio-to-expression pass for continuous jaw and lip dynamics and forced phoneme alignment for closure constraints when available. Preserve existing workflows and confirm dependency and model permissions before setup.
- Separate jaw opening from lip sealing. Inspect P/B/M contact, F/V lower lip against incisors, rounded O/U, wide vowels, saliva highlights and mouth corners. Let the jaw anticipate the vowel while lips are closed. Lift the upper lip during opening, centre rounded vowels vertically, vary lower tooth visibility with aperture and keep tongue tip and body independent. Check profiles with the mouth half open.
- Smooth transitions with bounded lookahead. Reapply full closures after smoothing. In the café example, 14 channels were baked at 60 Hz and interpolated for 15, 20 or 24 fps. Keep baked motion independent of frame cadence. Re-align if recordings or transcript change.
- Use integer sample offsets to assemble speech. If inserting listening gaps, shift cues, gestures and captions onto the performance timeline. Convert back to each take's original time for lip sampling. Clamp at the cut, ease into a closed smile and clear text during silence. Never analyze music or crowd noise as speech. Compare decoded speech channel samples and verify silence lengths separately from the final mix.

## Direct attention

Use a single clock for scored head turns, nods, gaze, shoulders and breathing. Sample delayed posture from past timestamps so seeking returns to the same pose. Blinks have a quick descent and slower reopening. Test contact between frames at the lowest frame rate. Check finite blink depth, pupil position and lid travel on every sampled frame.

Give the eyes the fastest response, then head, then neck. When a scored look competes with pointer tracking, blend the target before filtering. Multiplying a filtered head pose by a rapidly changing weight can snap it to centre. Record frame-to-frame yaw, pitch and gaze along the same pointer path before and after.

During idle, use a separate bounded elapsed time, stagger small glances, blinks, cheek lifts and breathing and keep long stretches of eye contact. Carry the last pre-pointer orientation into speech, easing lids faster than head. Avoid sampling a new phoneme to keep a still face alive. Test manual pause, reduced motion, hidden tabs and the final listening state. Ensure replay retires previous audio nodes.

## Check the delivered scene

Place key light, fill and hair edge according to the background. Compare the wall, hair and shoulder together. For a broad window, sample more than one incoming direction. Keep the foreground chair behind both shoulders.

At the actual buffer resolution capture the same moving sequence with all sources of randomness controlled. Compare successive pixel differences in fixed garment regions, including both shoulders. Track edge detail alongside flicker. Moving seams also change pixels, so review matched playback visually. If only cloth shimmers, preserve eye and hair sharpness by changing the cloth shader.

For a standalone player, use an offline browser with a cold load. Verify asset decoding and draw completion, no remote requests, idle motion, every clip, seek and end, mute, volume, restart and failure recovery. Check the favicon at 16 px on both themes and a separately captured loading background on wide and narrow screens. Use web-media-experience if installed. Dismiss loading on the first real rendered frame. Preserve all source licenses and exclude credentials, dependency folders and scratch captures from delivery.
