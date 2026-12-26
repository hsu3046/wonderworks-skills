# Tripo Studio over MCP

Checked on 26 December 2026 against the connected tools and the [official repository](https://github.com/Tripo-Developer/Tripo-Studio-MCP). Models, prices and plan limits change; the schemas of the connected tools win over this page.

## Connect

The server is `https://msapi.tripo3d.ai/mcp`. It uses the personal Studio subscription and a browser sign-in, not an API key. The separate developer API and its command line tool are paid for elsewhere and cannot see Studio assets.

```sh
codex mcp add tripo --url https://msapi.tripo3d.ai/mcp
```
```sh
claude mcp add --transport http --scope user tripo https://msapi.tripo3d.ai/mcp
claude mcp login tripo
```

The user completes the sign-in. Then open a new session and test with a read-only call such as `tripo_list_model_assets`.

## Choose a model

| Use | Family and version | Notes |
|---|---|---|
| A hero character or prop that you will reduce and bake yourself | `hd`, `v3.5-20261108` | Triangles only. Up to 2 million at standard geometry |
| Quads wanted from the generator | `hd`, `v3.1-20260211` | Up to 50,000 quads |
| A light mesh without work in Blender | `smart_mesh`, Nexus v2 | Costs about three times as much. Clean, but you give up control over face and hands |

Our settings for a skater that ended at 36,822 triangles: multiview, HD v3.5, standard geometry, `face_limit` 400000, `texture` and `pbr` true, `texture_quality` detailed, `delight` true — 55 credits by the table below. For an animal with fur we left `pbr` off, because its roughness was painted by position.

## What it costs

Base credits from the official table. Add the rows that apply.

| Operation | Credits |
|---|---|
| HD v3.5 from one image or several views | 30 |
| HD v2.5 to v3.1 from one image or several views | 15 |
| Smart Mesh P1 / P2 from images | 35 / 100 |
| Texture 2K / 4K / 8K | 10 / 20 / 30 |
| Detailed geometry | 15 |
| PBR maps | 5 |
| Smart low-poly, triangles / quads | 35 / 40, with Smart UV 20 more |
| Rigging | 20 |
| Export of your own model, making four views from one image | 0 on paid plans, with limits |

So HD v3.5 with 4K textures is about 50, and Smart Mesh P2 with 2K textures about 110. Multiview needs a paid plan. **No tool reads the balance.** State the estimate as an estimate, and have the user check the usage page.

## Run a task

1. **Upload.** `tripo_create_image_upload_grant` with the exact `size_bytes` and `content_type`, then an HTTP PUT of the file with the headers it returns. Use the grant's `object_key`. An image generated inside Tripo has to be downloaded and uploaded again first.
2. **Submit.** `tripo_multiview_to_model` with `front` and at least one more view. `left` shows the subject's own left side: in that picture the subject faces the left edge.
3. **Wait.** Poll `tripo_get_model_task` at a calm pace. `submit` means accepted, not finished. The end is `success`, `fail`, `expire` or `cancel`.
4. **Look.** `tripo_get_model_asset` returns a preview picture and part names, never the file.
5. **Export.** `tripo_export_model` with `source_model_id` and `format: glb`. Poll the task, then pass its `export_id`, not the `task_id`, to `tripo_get_model_export`.

One `idempotency_key` per intention. If the answer was lost, ask with `tripo_get_model_task_by_idempotency_key`. Submit one task after another, because plans limit how many run together.

## Download

The export link is signed and short-lived. Treat it like a password: no logs, no documents, no chat.

From 25 December 2026 the file server answered command line clients with HTTP 403 while the same link worked in a normal browser ([issue 79](https://github.com/Tripo-Developer/Tripo-Studio-MCP/issues/79), still open the next day). So:

1. Try once: `curl --disable --http2 --fail --output model.glb --config -` with the address passed on standard input.
2. On 403, read the issue. If it is unchanged, ask the user whether you may open the link in their own browser, and open it there (`open`, `xdg-open` or `start`). They can also do it themselves.
3. Do not imitate a browser with a false user agent. The block is the provider's decision, and it may cost the user the account.
4. Run `scripts/check_glb.mjs` on the file.

The GLB uses `EXT_meshopt_compression`. Decode a copy before Blender:

```sh
npx @gltf-transform/cli copy model.glb model-plain.glb
```

If the importer also refuses quantised attributes, use `dequantize` on the original instead.

## Rigging, parts, motion

Automatic rigging takes models below 300,000 faces and offers skeletons for Mixamo, Unity, Unreal and VRM. It is quick for background figures. For a hero we made our own skeleton, because we needed extra bones for a hood, cords and eyelids and wanted stiff shoes. Splitting into parts works for hard objects; on a clothed body the cut edges need repair.
