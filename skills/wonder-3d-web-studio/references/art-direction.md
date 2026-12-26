# Why a scene looks cheap, and what to do

Go through this list from the top. The first points change more than all later ones. Numbers are rules of thumb.

## Light

- **One idea of light.** A key with a direction, a sky that fills, and shadows with a colour. Two suns or an even white glow look like a tool window.
- **Shadows are never black.** Outdoors they take the colour of the sky. If a shadow looks pasted on, soften it with distance from the contact and lift it to 35–50% of the lit value.
- **Contact.** Things float when the dark line under them is missing. Add a small soft shadow or baked occlusion where feet, wheels and walls meet the ground.
- **Tone mapping once**, at the end, in linear colour. Colour textures are sRGB; normal, roughness and masks are not.
- **Exposure**: the hero belongs in the middle third of brightness, and pure white is only for lamps and sun glints.

## Surface

- Real things differ in **roughness** more than in colour. A constant roughness is the plastic look.
- Break every large plane at three sizes: slow colour change over metres, material at centimetres, wear at edges and joints.
- Texture density must match among neighbours. One sharp brick beside a blurred wall gives both away.
- Bevel edges by a few millimetres. Highlights live on edges.
- Metal needs something to reflect. Give it a picture of the surroundings, also in a dark scene.
- No text from a generator. Draw signs and labels as vector or canvas.

## Form

- The outline has to be readable as a black shape at the size of a thumb.
- State proportions in numbers and measure them in the model.
- Avoid perfect repetition: turn, scale by 5–15%, shift the hue slightly, leave gaps.
- Nothing ends in the air: walls have a thickness, roofs an eave, ground an edge.

## Distance

- Three depths in the first picture: something near, the subject, something far.
- Air: far things lose contrast and take the colour of the horizon. Fog that hides the end of the world must have the same colour as the sky there.
- **Nothing pops up.** Let distant versions fade over a stretch, keep the outline of the forest when single trees go, and move the change to where it is one pixel wide.
- A horizon picture must fit the height of the eye and the direction of the sun.

## Motion

- Slow in, slow out; the heavy thing starts late and stops late.
- Overlap: head, then shoulders, then cloth and tail.
- A foot that carries weight does not move on the ground. Measure it.
- The world breathes: leaves, dust, water, a lamp. Small and out of step.
- Water needs its motion in the surface pattern, not only in the light on it: threads that stretch, foam that is born, travels and dies.

## Camera

- Eye height 1.6 m for people, lower for speed, higher for overview.
- 35–50° vertical field of view. A wide angle makes rooms look large and models small.
- Keep a quarter of the picture calm for text and controls.
- Follow with a delay, never cut through a wall, and never move while the user drags.

## Colour

Choose three: a large quiet one, a second for depth, a small loud one for what matters. If the interface has its own colours, they may appear in the scene only where you want the eye to go.

## Comparing with a reference

Put both pictures side by side at the same size, then look at each in grey, blurred, and as a thumbnail. Grey shows light, blur shows composition, thumbnail shows the outline. Name the three largest differences in words a layman uses. Repair the largest first; it is seldom the detail you were about to add.
