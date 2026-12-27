---
name: wonder-tripo-higgsfield
description: "Generate 3D models, pictures, music or sound with Tripo Studio or Higgsfield: cost, upload, rights. Covers connecting over MCP, quoting credits, four-view character sheets, download, broken files and free alternatives. Use when a task needs an image-to-3D model or a generated asset. Not for cleaning the mesh or mixing sound afterwards. (트리포, 힉스필드, 3D 생성, 크레딧, 4면도)"
license: GPL-3.0-only
compatibility: Generation needs a Tripo Studio or Higgsfield account and an MCP client. The scripts need Node 22+; split_views.mjs also needs ffmpeg.
---

# Generation services for 3D work

A generator gives you raw material. The picture you feed it and the work afterwards make the result good, so spend effort there and few credits here.

## Which tool for which job

| Need | First choice | Why |
|---|---|---|
| Concept pictures, character sheets, surfaces, skies | Higgsfield image models | Cheap: 1.5–2.5 credits a picture in our work |
| A character or prop as a mesh | Tripo Studio, multiview | Four consistent views leave less to guess than one |
| Many small props | One picture each, HD model without extras | Detail beyond what survives reduction is wasted |
| Sound effects, in Codex with the Sound plugin | `$audiogen:generate-audio` | Part of paid ChatGPT plans, so other credits are saved |
| Sound effects elsewhere, music, short voices | Higgsfield audio models | See the `wonder-music-sfx` skill if it is installed |
| Parts that move: eyes, scarf, bag, tail, wings, weapon | Code or Blender, not a generator | A generated one is fused to the skin |

Tripo models also exist inside Higgsfield and draw on Higgsfield credits. When the user pays for both, ask once which account pays for what and keep to it, also when one of them fails: switching spends money that was planned for something else.

## Before you generate

1. **Check the connection** with a call that only reads, such as listing assets. A server added during a session usually appears only in a new one.
2. **Ask for a budget** in credits or in number of generations. Then quote: Higgsfield has estimate tools; Tripo has a price table but no way to read the balance. See the references.
3. **Settle rights.** Where will the file be published, and is the plan paid? Read [rights.md](references/rights.md) before anything goes into a public repository.
4. **Decide what may be uploaded.** Client drawings, private photographs and pictures of real people stay out unless their owner agreed.

Signing in, paying and accepting terms are the user's part. Never ask for a password or a key in the chat.

## Order of work for a model

For more than three models read [several-assets.md](references/several-assets.md) first: a list with a total to approve, one leading picture, and three test pieces before the rest.

1. **Concept.** Make two or three pictures that differ in idea, not in detail. Let the user choose. Changing a picture costs far less than changing a mesh.
2. **Four-view sheet.** Redraw the chosen picture as front, left, back and right in an A-pose, in flat light, without the parts that will move. Use the prompt in [character-sheets.md](references/character-sheets.md). This step decides most of the quality.
3. **Look at the sheet closely** for extra limbs, letters, logos, shadows, and arms that touch the body. Repair the picture first. A fresh agent that sees only the brief and the sheet finds more than you do.
4. **Cut it** into views of one scale. The right view is the mirrored left view, which keeps the two sides consistent:
   ```sh
   node scripts/split_views.mjs sheet.png views/ --views front,left,back --mirror-right
   ```
5. **Generate once**, wait and look. A second try with the same picture seldom fixes a fault that is in the picture.
6. **Download and check at once.** Links expire, and a blocked download can save an error page under the name of the model:
   ```sh
   node scripts/check_glb.mjs model.glb
   ```
7. **Continue in Blender.** A raw mesh of 300,000–400,000 triangles is a source, not an asset. Use the `wonder-blender-models` skill if it is installed. Otherwise reduce it to 20,000–40,000 triangles, unwrap it again, and bake colour and normals from the original.

## Rules that save credits

- Submit one job per intention. When a call times out, look the job up; never send it again blindly. Tripo takes an `idempotency_key` for this.
- Send few jobs at once. Our Higgsfield plan accepted four pictures or two audio requests at a time and answered the rest with a false “Out of credits”.
- Pay for texture quality rather than geometry detail when the mesh will be reduced anyway.
- Write down model, prompt, date and cost of every result you keep. The licence notice needs them.
- Keep raw downloads outside the repository. They are large and may not be yours to pass on.

## When it goes wrong

| Symptom | Likely cause | Do |
|---|---|---|
| File of about 5 KB that will not open | A web firewall sent its own page (HTTP 403) | See *Download* in [tripo.md](references/tripo.md). Do not disguise the client |
| Model missing on the Studio web page | Models made over MCP are not in that list | List assets through MCP |
| Blender refuses the GLB | `EXT_meshopt_compression` | Decode a copy; `check_glb.mjs` prints the command |
| Arms melt into the body, trouser legs join | No background visible between them in the sheet | Repair the sheet, generate again |
| Shadows baked into the colour | Directional light in the sheet | Ask for flat light; switch on `delight` |
| Rings embossed on the eyeballs, blurred teeth | Painted details became relief | Leave eyes and mouth out and build them yourself |

## References

- [tripo.md](references/tripo.md): connect, choose a model, price table, task flow, download. Read before the first Tripo call.
- [higgsfield.md](references/higgsfield.md): connect, choose models, quote, batches, uploads. Read before the first Higgsfield call.
- [character-sheets.md](references/character-sheets.md): prompts for concepts, four-view sheets and surfaces, with what to check. Read before drawing a sheet.
- [several-assets.md](references/several-assets.md): list, budget, test pieces, batch. Read when a scene needs more than three models.
- [rights.md](references/rights.md): what may go into a public repository, and notices to copy. Read before publishing.
- [free-route.md](references/free-route.md): the same results without a paid service.
