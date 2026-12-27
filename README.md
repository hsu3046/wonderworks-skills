# Wonderworks Skills

[한국어](README.ko.md)

Seven skills that teach a coding agent how to make 3D web works: models, places, games, sound and films. They hold what we learned while building [Wonderworks](https://github.com/hsu3046/WonderWorks), a gallery of interactive 3D pieces, together with the scripts we wish we had had from the start.

They follow the open [Agent Skills](https://agentskills.io/specification) format. Claude Code and Codex read them as they are, and so should any other agent that supports the format.

| Skill | Use it to |
|---|---|
| [wonder-3d-web-studio](skills/wonder-3d-web-studio/SKILL.md) | Plan, direct, check and finish a 3D web work |
| [wonder-tripo-higgsfield](skills/wonder-tripo-higgsfield/SKILL.md) | Generate models, pictures and sound with Tripo and Higgsfield, or do without them |
| [wonder-blender-models](skills/wonder-blender-models/SKILL.md) | Turn a raw mesh into a light, textured, moving character or object |
| [wonder-3d-worlds](skills/wonder-3d-worlds/SKILL.md) | Build places: rooms, streets, forests, water, fog, light |
| [wonder-threejs-games](skills/wonder-threejs-games/SKILL.md) | Make a scene playable and fair |
| [wonder-music-sfx](skills/wonder-music-sfx/SKILL.md) | Find, make, cut and mix music and sound effects |
| [wonder-motion-graphics](skills/wonder-motion-graphics/SKILL.md) | Make motion graphics films with code |

## Install

You need [Node.js](https://nodejs.org) 22.18 or later. Get this folder and keep it where it can stay, then link it for the agent you use:

```bash
git clone https://github.com/hsu3046/wonderworks-skills.git
cd wonderworks-skills
node tools/link.mjs claude codex
```

Start a new session afterwards. The command makes links, so `git pull` in this folder updates the skills. `node tools/link.mjs --help` shows how to install for one project, how to copy instead, and how to take the links away.

Some steps need more, and each skill says so before it begins:

| For | You need |
|---|---|
| Sound, recording, sheets | [ffmpeg](https://ffmpeg.org) |
| Screenshots, speed, recording | Chrome or Chromium |
| Models, baked light, 3D shots in films | [Blender](https://www.blender.org) 5.2 or later |
| Motion graphics films | Python 3.10 or later, numpy, skia-python |
| Generated models, pictures, sound | An account with Tripo or Higgsfield. Optional, and costs credits. In Codex, sound effects come first from the Sound plugin of a paid ChatGPT plan |

Every skill also describes a way without paid services.

## Use

Say what you want. The agent chooses the skill from its description:

> Build a small harbour at dusk that I can walk through in the browser.

> Turn these four drawings into a fox that runs, under 30,000 triangles.

> The rain in my scene sounds like static. Find something better that I may publish.

You can also name one: `/wonder-blender-models` in Claude Code, `$wonder-blender-models` in Codex.

An agent with these skills still asks before it spends credits, uploads your pictures or publishes anything.

## Limits

- Numbers come from our own works, mostly on an M1 Pro with Chrome. Where something is only a rule of thumb, the text says so.
- Prices, models and terms were checked on 26 December 2026. The skills tell the agent to check again.
- What they say about rights describes how we decide. It is not legal advice.
- No generated model, picture or sound is included.

## Contribute

[AUTHORING.md](AUTHORING.md) has the rules for text and scripts. Before you commit:

```bash
node tools/check.mjs
```

## Licence

[GNU GPL v3](LICENSE) © 2026 [AIB Inc.](https://www.aib.vote) What you make with the skills is yours. If you copy a file from `assets/` into your work, that file keeps the GPL.
