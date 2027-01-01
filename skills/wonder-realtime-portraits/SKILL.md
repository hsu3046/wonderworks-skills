---
name: wonder-realtime-portraits
description: Match a real-time 3D face to photo references and refine speaking, gaze, hair and skin in motion. Use for a WebGL portrait, front and profile concept generation, overlays, likeness corrections, eyelid or lip-sync problems and repeating render comparisons. For general mesh cleanup use a modeling skill. (실시간 인물, 시안, 겹치기, 얼굴 모델링, 립싱크)
license: GPL-3.0-only
---

# Direct a real-time portrait

Establish the target experience first. A face seen across a table has to sustain eye contact, listen, articulate and breathe for minutes. For implementation, inspect the running renderer. For a still-only review, report visible differences and explicitly defer conclusions about motion, rigging and unseen angles.

## Choose a target the team can test

1. Find the editable model, approved player, material generators, references, voice takes, license notices and commands that reproduce the current look. Record the revision and hash of the delivered model. Separate source assets, generated exports, staging captures and the public experience.
2. Capture the current neutral face and one speaking pose. Use these as identity anchors for photo concepts. When developing or revising the look, follow [reference-loop.md](references/reference-loop.md) for prompts, viewpoint roles and the comparison protocol. Generate variants only when requested or needed. Keep the chosen concept and subsequent explicit corrections fixed.
3. Build a repeatable inspection view. Select neutral, both profiles, a three-quarter turn and one angle between the fitted views. Keep the same camera model, pixel dimensions, time, light, quality, blink and gaze for every version within a view. Save a baseline before editing.

## Run one diagnosis per round

- Name the visible difference in screen coordinates. Record the side of the character separately. Identify what should change and what should stay still. Turn a crop without a full frame into a reproduction by finding the same angle and expression.
- Compare the whole frame, overlay, then crop. Use the included offline tool on opaque, aligned PNGs. Run from this skill folder with Node.js 22+ and open the result in a browser. The sample box is an example in source pixels.

```sh
node scripts/compare.mjs target.png baseline.png candidate.png round-02.html 120,90,200,96
```

- Open the output locally. Switch Before and After against the same reference. Inspect the wipe, RGB residual and unzoomed face. Use the crop menu and 2× or 4× for lash roots and lip contact. Record each region number and its anatomical label with the measurement. The report embeds the three images. Keep private captures local.
- If anchors disagree in the same direction, fix the camera. If the silhouette differs, inspect geometry. If the outline matches, isolate shadows, albedo, normals, texture filtering and motion. For specific symptoms and build dependencies use [surface-and-rig.md](references/surface-and-rig.md).
- Change the smallest responsible layer. Rebuild its downstream products into a fresh location, reload the actual entrypoint, verify its hash and recapture. A parameter change alone proves nothing about the visible result.
- Compare the target region and protected regions across all relevant views. Keep the better version only if it survives playback. When the same complaint repeats, identify why the last intervention missed the cause before adjusting it again.

## Check the living face

For speech alignment, motion transitions, idle behavior, pixel shimmer and delivery, read [performance.md](references/performance.md). Sample closures and reopening at actual display cadence. Exercise start, pause, seek, replay, short clips and end of speech. Check pointer and no-pointer behavior. Include a lower quality tier and a narrow viewport.

## Hand off

Show matched before and after captures, the working player and the residual differences. Distinguish tested conditions from assumptions. Save the prompt, decision, camera manifest, reusable source and measurements. Keep inspection controls separate from audience controls. Respect the project's own requirements for sound, loading, icons and credits. Treat a public source push, listing, download archive and deployment as separate decisions.
