# Higgsfield over MCP

Checked on 26 December 2026. The catalogue changes monthly, so ask `models_explore` before you name a model.

## Connect

The server is `https://mcp.higgsfield.ai/mcp`, with a browser sign-in ([setup page](https://higgsfield.ai/mcp)). In claude.ai or the desktop app add it as a custom connector. In a command line client add it as a remote HTTP server:

```sh
codex mcp add higgsfield --url https://mcp.higgsfield.ai/mcp
```
```sh
claude mcp add --transport http --scope user higgsfield https://mcp.higgsfield.ai/mcp
```

We used the connector. The two commands follow the general form of those clients and were not tested by us. The page also offers a command line tool (`@higgsfield/cli`). The HTTP API at `docs.higgsfield.ai` is a separate product with its own keys.

## Choose a model

`models_explore` with `action: list` and a `type` gives a short list with the purpose of each. For pictures and 3D pass `model: auto` with a `use_case` unless there is a reason to name one. Audio has no `auto`.

| Need | Model id | Our experience |
|---|---|---|
| Four-view character sheet | `seedream_5_5`, `nano_banana_pro` | Both keep a character consistent. Nano Banana Pro followed “take only the left figure” well |
| Surface for a tiling texture | `auto` | 1.5 credits each; four of five were usable |
| Mesh from views | `tripo_h3_1_multiview_to_3d`, `hyper3d_rodin_v2_5_fast_image_to_3d`, `hunyuan3d_v3_1_image_to_3d` | H3.1: 9–12 credits. Rodin Fast: 3, up to 20,000 faces, enough for props |
| Instrumental music | `elevenlabs_music_v2_5` with `force_instrumental: true` | About 0.145 credits a second |
| Sound effect | `mirelo_text_to_sfx_2` | 0.475 credits for each second of each variant |
| Voice, shout, groan | `seed_audio_1_5` | 0.88 credits for 3.5 seconds |

`seed_audio` without a number is the older 1.0 model at another price. `sonilo_music` and `inworld_text_to_speech` belong to another pipeline.

## Quote, generate, wait

1. `balance`, then `estimate_image_cost` or `estimate_audio_cost`. For 3D call `generate_3d` with `get_cost: true`. A quote returns a `quote_ref`; generate with that reference and the settings cannot drift from the price.
2. Generate. Several different prompts go through the batch tool; several versions of one prompt through `count`, `batch_size` or `num_variants`.
3. `jobs_wait` with the job ids, repeated until all are finished.
4. Save the files at once. Their [API documentation](https://docs.higgsfield.ai/) promises only seven days. Result addresses can contain the account id, so keep them out of commits, documents and chat.
5. Read `balance` again and note what the batch really cost.

If a call times out, the job may still be running. Look for it in `show_generations` before sending it again.

**Limits.** Our plan accepted four pictures or two audio requests at a time. The rest came back as “Out of credits” although credits were left. Send small groups, one after the other.

## Upload

`media_upload` with the file name returns an address for an HTTP PUT. After the PUT call `media_confirm`, then use the `media_id`. Generation tools take media ids and job ids, never web addresses. For a picture on the web use `media_import_url` first.

## Traps

- `search_sound_effects` and `/sfx` search **Epidemic Sound**, a licensed library whose files may not be redistributed. For a file in a repository name the generating model yourself.
- A `seed` does not bring back the same sound or picture. Keep the file.
- The start of a generated sound varies: four landings began at 0.01, 0.10, 0.43 and 1.27 seconds. Cut every one.
- Prompts are sent to outside providers. Leave out names of people, clients and unreleased products.
