# Rights and notices

This page describes how we decide. It is not legal advice. Terms change: open the page of the service on the day you publish.

## Three questions

1. **Can visitors take the file?** Everything in a public repository or on a web page can be downloaded alone. Many licences allow a sound or model inside a finished work and forbid passing on the file. For them a public repository is not allowed.
2. **Does the licence follow the code?** A GPL notice on the code does not cover a generated file. Name generated media separately.
3. **Was the plan paid?** Services treat results of a free plan differently. Tripo's [help page](https://www.tripo3d.ai/help/privacy-policy/how-to-use-tripo-models-commercially) gives paid users the rights to their results; its pages contradict each other about free plans, so treat free results as not cleared. We read search summaries on 26 December 2026, not the full terms. Open them, and keep a copy of the version that applied on the day.

## What we put into a public repository

| Source | In a public repository | Note |
|---|---|---|
| Your own code, drawing, recording, model | Yes | |
| CC0 and public domain | Yes | Credit is polite and makes later checks possible |
| CC BY | Yes | Name author, title, licence, link and changes |
| CC BY-SA, ODbL | Usually | The derived file or data keeps that licence |
| CC BY-NC, “free for personal use” | No | A company site is commercial |
| Generated 3D models and pictures, paid plan | Yes, with a separate notice | Original designs only |
| Generated sound, ChatGPT Sound in Codex | Yes, with a separate notice | The [terms](https://openai.com/policies/terms-of-use/) give you the output; read on 27 December 2026. Not CC0 |
| Generated sound (Mirelo, Seed Audio via Higgsfield), paid plan | With conditions | See below |
| ElevenLabs sound effects | No | Their [terms](https://elevenlabs.io/creative-terms) forbid offering effects as separate files |
| Epidemic Sound, Sonniss, BOOM, Pixabay, Mixkit | No | Use inside a work only; the file itself may not be passed on |
| Tools under AGPL or GPL inside an asset pack | Check each file | Pack lists can say CC0 while a file header says something else |

**Open question.** Section 5.2(iv) of the [Higgsfield terms](https://higgsfield.ai/terms-of-use-agreement) asks users not to let others train AI on the results. Section D.4 of the [GitHub terms](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service) contains permissions for GitHub's own features. Whether they conflict was not answered. Tell the owner about it and let them decide. CC0 files and sound made in code avoid the question.

## Notices to copy

Put them beside the work, for example in `SOURCE_NOTICE.md`.

> `<file>` (<size>, <triangles>) is an original character made for this work with generative tools on paid accounts of <owner>. It is not based on a photograph or a real person and shows no brand. 1. <owner> chose a concept picture. 2. <image model> redrew it as four views with the prompt below. 3. <3D model> turned the views into a mesh of <n> triangles. 4. Scripts written for this work reduced, unwrapped, baked, corrected and rigged it. The service terms apply to generated output.

> The sound effects in `<folder>` listed below were generated for this work with <model> via <service> on a paid plan in <month year>, then cut and levelled by <owner>. They are separate recordings subject to the service terms. The code licence does not extend to them. They are here to be played inside this work. Do not offer them as standalone files or use them to train AI models.

> `<file>` is cut from [“<title>”](<page>) by <name>, released under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Checked on <date>.

Do not remove marks that say a file was made with AI, and do not present it as made by hand.

## Real people, places and brands

- No likeness of a real person without consent. No voice cloning for a joke or a filler line.
- Do not rebuild real shop names, licence plates or faces from reference photographs.
- For a branded product, follow the shape from published photographs only if the client asked for it, and leave the marks out of public work.
