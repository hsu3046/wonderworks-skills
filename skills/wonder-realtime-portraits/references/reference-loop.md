# From a capture to a stable target

## 1. Establish identity

Capture a relaxed front view and a speaking three-quarter frame without controls or captions. Prefer a modest closed smile and a frame showing the upper lip, cheek lift and eyelid tension. Keep the untouched renders, captions or annotations in separate files. If the user marks a crop, preserve it alongside the corresponding full frame. Distinguish “current” from “desired” by evidence. Attachment order can change between messages.

Make a short list of invariants and approved exceptions. Examples are the off-centre part, which ear is exposed, a beauty mark, the collar opening and removed jewelry. Note whether “right” means screen right or the subject's right. Lock both once verified. A later decision to remove an earring outranks its appearance in the photo.

## 2. Author the images

When exploring styles, keep camera, background, face and light fixed. One useful set is a tucked bob and striped shirt, soft waves and knitwear, and tied hair with tailoring. Save separate results and prompts with input order, generator settings if known, chosen variant and rejection reasons. For edits, pass the actual selected images. Do not regenerate the target after every mesh change.

**Front prompt template**

> Produce a single photographic portrait of the same fictional adult shown in the supplied neutral and speaking captures. Preserve brow spacing, orbital depth, jaw width, nose projection, lip proportions and individual asymmetry. Use [selected hair and garment], [part and ear], [expression], [head orientation], eye-level portrait optics and [framing]. Let a wide window on [side] illuminate the hair and shoulder. Show pores, broken highlights on the lip, individual lash roots, graduated hair ends and matte fabric. Preserve space for the shoulders. Avoid beauty retouching, text and interface elements.

**Side prompt template**

> Input one governs identity, grooming, clothes and light. Input two governs the approved profile anatomy if available. The final input is a renderer capture governing only the camera and crop. Turn the same adult so the nose points to screen [left/right]. The near ear is [visible/covered]. Keep forehead, eye socket, nasal tip, chin and rear hair contour legible. Look along the face direction. Match the supplied yaw and pitch. Keep the opposite eye visible only to the extent justified by the angle.

Reject a changed person, mirrored part or incompatible lens. A generated profile is a design constraint with uncertainty. A disagreement between two generated views calls for a confidence decision. Preserve the strongest reference for each feature and document disagreements.

## 3. Register once

- Save one manifest row per view. Include render revision, reference ID, viewport, canvas buffer, device scale, camera target, field of view, yaw, pitch, roll, pose time, exposure, quality tier and random seed or frozen gesture state. Disable pointer input, idle movement, subtitles and adaptive changes during controlled captures.
- Use identical crops and projection for the two renders. In one workflow, front and ±72° used 1086 × 1448 pixels and time zero. The ±72° views were oblique profiles. Record the angle sign and nose direction. Keep an intermediate angle for validation.
- Translate using stable landmarks, estimate roll from the eye axis, then uniform scale from anchor separation. Check nose root, lip seam, ears and chin. At profile use near-eye, ear and chin anchors. Exclude the feature being edited from the fitting anchors. Correct yaw, pitch and lens in the camera when depth-dependent errors remain. Save the transform and apply it equally to both versions. Never stretch a jaw or warp a lid to improve the score.

## 4. Compare, repair, recheck

1. At reading size inspect likeness and light. At half opacity, paired contours reveal displacement. Sweep from 0 to 100 percent to distinguish the direction. Use a wipe for subtle material changes. Inspect at native pixels and magnify a troublesome contact up to four times for diagnosis.
2. Record signed offsets at fixed landmarks, for example the lateral canthus and three points along the jaw. A millimetre claim needs a calibrated camera and local depth. Keep pixel errors in pixels otherwise.
3. Freeze rectangular regions before tuning. Measure the mean absolute channel error over RGB in each region. Values are in 8-bit display units. Error can reward blur, punish a deliberate mole or mistake a lighting change for a shape change. Inspect edge displacement, sharpness and temporal stability separately.
4. Log a row for each attempted edit. Use the same acceptance tests for the old and new build.

| View and time | Difference | Test and cause | Change | Target result | Protected regions | Decision |
|---|---|---|---|---|---|---|
| Profile, neutral | Lash floats over iris | Hide lashes, inspect moving upper rim | Rebind roots | Roots touch through blink | Opposite lid, frontal curl | Keep only after closure test |

5. When a target improves and another angle regresses, return to the last accepted version, isolate the shared geometry or material and test a spatially limited correction. Finish by recapturing every accepted angle from one final build. Report the largest remaining mismatch, even when the average improves.
