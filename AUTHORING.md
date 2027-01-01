# How these skills are written

These rules apply to every skill in `skills/`. They keep the set cheap to load, portable between agents and safe to share.

## The `wonder-*` skills: 3D, sound and film

| Folder | Owns |
|---|---|
| `wonder-3d-web-studio` | The whole route from an idea to a checked web piece: brief, concepts, splitting the work, performance, visual checks, recording |
| `wonder-tripo-higgsfield` | Generation services: connection, cost, prompts, upload and download, rights, and what to use without them |
| `wonder-blender-models` | One object or character: from pictures or a raw mesh to a light, textured, rigged GLB. Vehicles and other hard surfaces |
| `wonder-realtime-portraits` | Talking faces, multi-view reference fitting and visual comparison through speech and idle motion |
| `wonder-3d-worlds` | Places: buildings, interiors, landscape, vegetation, water, fog, surfaces, baked light |
| `wonder-threejs-games` | Play: controls, camera, procedural movement, falling bodies, aiming, waves, balance, feedback |
| `wonder-music-sfx` | Music, sound effects, sound made in code, loops, levels, mixing |
| `wonder-motion-graphics` | Films made in code: titles, 2D and 3D motion design, rendering, review |

A subject lives in one skill only. When another skill is needed, name it (“use the `wonder-music-sfx` skill if it is installed”) and add one sentence that is enough to go on without it. Never link to a file of a sibling skill, because each folder can be installed alone.

## The `web-*` skills: the page around the 3D

These eleven were written before the others, and in Korean. Keep them in Korean. Do not write their subject again in a `wonder-*` skill. Point to the skill by name, “if it is installed”, and give the one or two sentences that are enough without it.

| Skill | Owns |
|---|---|
| `web-3d-interaction` | Drag rotation, pointer to scene coordinates, touch against page scroll and pinch |
| `web-glow-postprocessing` | Bloom, tone mapping, colour space, order of post-processing |
| `web-particle-morph` | GPU point clouds that change shape and react to force |
| `web-realtime-performance` | Frame loop life cycle, pausing, resizing, GPU budget experiments |
| `web-media-experience` | Favicons, loading screens, hero video, play and pause state of media, cross-fade between tracks |
| `web-reference-analysis` | Taking a site or a recording apart into scenes, states and evidence |
| `web-experience-architecture`, `web-scroll-motion`, `web-carousel-gallery`, `web-layered-layout`, `web-overlay-navigation` | Page structure, scrolling, lists, layers, dialogs |

The `wonder-*` skills own what those leave out: making the model, the place, the game, the sound and the film, and proving that the result is right.

## Layout

```
skill-name/
  SKILL.md              what to do, in order, and which file to open when
  references/*.md       one subject each, opened only when needed
  scripts/              tools that are run, not read
  assets/               files that are copied into a project
  agents/openai.yaml    display name and short description for Codex
```

- Frontmatter: `name`, `description`, `license: GPL-3.0-only`, and `compatibility` when a program is required. Nothing else, so that every agent accepts it.
- `name` equals the folder name. Some agents see only the name before they choose, so it says what the skill does.
- `description`: at most 450 characters. The first 100 characters must name the tasks by themselves: with many skills installed, Codex showed only that much of each (seen with 237 skills, December 2026), and then our sound skill was passed over. After that, when to use it and when not to. End an English description with three to six Korean search words in brackets, because many requests arrive in Korean.
- `SKILL.md` body: at most 900 words. Someone who reads only this file can do an ordinary job well.
- Each reference: at most 1,000 words, one level below `SKILL.md`. In `SKILL.md`, say for each one **when** to open it.
- No README, changelog or history inside a skill.

## Text

- English in `wonder-*`, Korean in `web-*`. Plain and imperative. Explain why a rule exists; a reason lets the reader handle a case that the rule did not foresee.
- Write for a capable agent that has never seen our projects. Leave out what it already knows, such as what a normal map is.
- Prefer numbers, thresholds and symptoms with their causes over advice such as “be careful”.
- Say where a number comes from: measured in our work, stated in documentation with a date, or a rule of thumb. Never invent one.
- Prices, plan limits and model names change. Give the date and tell the reader to check.
- Works in the public repository <https://github.com/hsu3046/WonderWorks> may be cited as examples with their path. A skill must work without them.

## Scripts

- A script earns its place when it is deterministic, was needed more than once, or is easy to get wrong. Otherwise describe the step.
- Command line arguments only. No path, character name or measurement of one model inside the code. `--help` explains everything with an example.
- First line after the shebang: `SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.`
- Python that runs inside Blender is started as `blender --background --python script.py -- <arguments>` and says so in its help. It uses only `bpy`, `bmesh`, `mathutils` and `numpy`, which come with Blender. State the version it was tested with.
- Node scripts use only built-in modules where possible. Look up anything else from the project in the current directory, and say how to install it when it is missing. Never install by themselves.
- Fail with a sentence that says what to do. Never overwrite an input.
- Print a short report that can be checked: counts, sizes, what was skipped.
- Every script has been run on a new example, not on the asset it was written for.

## What never goes in

- Names of people, clients or their brands; e-mail addresses; local paths; account names; credit balances; API keys; signed links.
- Files, pictures, drawings or text from a client. Code and methods that came out of client work are fine once they are general.
- Third-party code or assets without a compatible licence. Tell the reader where to get them instead.
