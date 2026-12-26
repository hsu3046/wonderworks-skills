# Process: sketches, division, handing over

## Sketches that lead to a decision

- Make pictures of **the scene as it will be framed**, with the hero in it, not a character on white. People choose a mood, not an anatomy.
- Two or three. With five, everybody picks parts of each.
- For every sketch say what it would cost: new model, new surroundings, both; and what happens to speed.
- Ask one question at a time and recommend one answer.
- After the choice, write the parts that were chosen into the brief: “seven heads tall, matte cloth, warm evening light, no outlines”. Every later picture is judged against these words.

If the work follows a reference film or photograph, take out what carries it (camera height, colour of the shadows, rhythm of cuts) and rebuild that. Do not copy the figure, the logo or the text.

## Keep, change, leave

For an existing work make three lists first. **Keep** protects what people already like: controls, route, jokes, timing. When the user says “keep the present state”, prove it: same input, same number of steps, same score, before and after.

## Dividing work between agents

Divide by **file ownership**, not by topic. Two agents once improved the same work of ours on two branches, and joining them took longer than either change. One work, one branch, one owner.

Good borders:

| Can run side by side | Must follow one another |
|---|---|
| Different works | Hero model, then animation, then play |
| Hero in Blender and the landscape in code, if one file joins them | Light, then materials |
| Sound files and gameplay | Final sizes, then collision |
| Research and building | Performance, after content |

Give each agent: the goal in one paragraph, the folders it owns and those it must not touch, the interface (names, axes, units, sizes), a budget (triangles, megabytes, credits), what to show at the end, and what needs the user's yes. Agree on the interface first: “origin between the feet, one unit is one metre, looks along +Z, clips `idle`, `walk`, `run`”.

Rendering, Blender and headless browsers fight for one graphics card. Let one heavy job run at a time, at low priority, and stop only programs that you started.

The agent's report is not proof. Open the pictures, run the checks, read the diff.

## Order of merging

1. Every branch passes its own checks.
2. Merge into a fresh branch from the newest main line, one after the other, and run everything again. Two correct branches can break each other without a text conflict.
3. Show the user the joined version on their own machine, with three to five things to try.
4. Commit, push, open a review and publish only on their word. Each is a separate yes.

## Showing it

Serve the built site for the user, not the development server: frames, headers and buttons differ. Give the address, what to press first, and what changed. When the feedback comes, repeat each point as a numbered list and answer each with what was the cause. “The shadow is too strong” may be the light, the contact shadow or the tone mapping: find out which before turning a knob.

## What to write down

Beside the work: origin and licence of each asset, prompts, scripts that made derived files, measured numbers with date and machine. Outside the repository: raw models, takes and renders, with a second copy. Temporary folders vanish on restart; scripts that made an asset do not belong there.
