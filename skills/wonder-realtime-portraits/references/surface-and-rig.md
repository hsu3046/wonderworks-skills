# Fit structure before surface detail

## Establish a deformable head

Fit a topology with stable correspondence to the face and expressions. In one reconstruction, three mesh renders associated 478 landmarks with triangles. A joint least-squares fit used 100 identity coefficients, two cameras, front and side landmarks and a side silhouette. A smooth residual fit followed. Use these numbers only with compatible assets. Keep depth regularized where reference evidence is weak. Retain visible asymmetry in the lids, lips and grooming. A small frontal landmark residual cannot validate depth.

Review the unoccluded head with flat light. Rotate under the chin and above the crown. Inspect the throat transition, ear rim and nostril interiors before putting the hair back. Test blendshapes and collision safety whenever changing the neutral surface. Keep vertex order, units, pivot conventions and contact maps stable or regenerate dependents. For general rig/export help use wonder-blender-models if installed.

## Isolate the layer that owns the defect

| Symptom | Diagnostic pass | Correction and regression check |
|---|---|---|
| Angled jaw or double contour | Hide hair and texture. Compare silhouette and normal views through several yaw angles. | Smooth the mandible-to-cheek transition and check overlapping neck surfaces. Test head pitch, jaw opening and underside lighting. |
| Bruise beneath chin or scratch beside nose | Compare flat albedo, diffuse light, surface normals and projected corrections individually. | Limit side corrections by visibility and surface orientation at overhangs. Feather the return to local light. Check both nostril rims from below. |
| Eye smaller in profile | Measure near-eye aperture, iris coverage, outer corner and projection against nose root. | Fit orbital depth and lid rims on the globe. Verify front gaze before scaling the iris. |
| Angular crease, dirty corner, lashes over pupil | Scrub open, half closed, contact and reopening with lash pass disabled. | Drive crease and shadow from lid travel. Anchor roots on the animated rim. Peak lash length away from both ends. Check the lower fan and tear line at grazing angles. |
| Waxy crown, exposed ear patch, abrupt hair ends | Inspect silhouette, opacity coverage, tangent highlights and depth order separately. | Put overlapping curved cards in dense regions. Keep part, temple, hairline and flyaways as tapered strands. Vary clump width, tip length and reflection direction. Check both tucks in motion. |
| Thick tendon or gray neck | Separate muscle shading from mesh, jaw shadow and collar contact. | Weaken paired ridges independently of clavicle relief. Keep any subtle color variation irregular in rest space, fading before the jaw and collar. |
| Double collar, hollow shirt, floating button | Inspect side and underside with diffuse-only shading. | Fit torso under opening, sew collar to stand, anchor buttons to placket and check shadow width at the shoulder. |
| Moving stripes sparkle | Hold the pose and vary render resolution. Isolate stripe and scanned weave separately. | Filter each stripe harmonic by projected cycles per pixel and soften fine thread mip selection. Test low resolution while moving. |

## Refine material response

Render a neutral material pass under fixed light. Estimate low-frequency pigment separately from pores, specular response and shadows. Transfer only visible skin samples. Exclude eye, lip, hair and occlusion boundaries. Limit correction strength and smooth the mask across shared edges. Keep highlights moving with surface normals. A baked catchlight plus a shader catchlight can make two pupils appear to look in different directions.

For hair, fit shared fibre pigment from broad residuals toward fine residuals. Rebuild and recapture between updates. In the example workflow the two side views were fitted first, followed by frontal passes and a revisit to both sides. Reject a correction that paints the background into the hair or makes the highlight stay fixed to the scalp.

Keep silhouette, face color, garment and light changes separable. Validate a material pass on a turn absent from the fitting set, then at the final framing. Rebuild geometry before recalculating UV-dependent corrections or any lid, lip and strand bindings. Re-export the embedded player last.
