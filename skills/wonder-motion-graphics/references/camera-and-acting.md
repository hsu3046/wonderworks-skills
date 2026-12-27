# Camera and simple characters

Marks: **(tested)** we rendered and measured it for this page in December 2026. Everything else is a first value from practice; move it until the shot works.

## Camera: why it moves

To make room, to follow, or to reveal. One move at a time, eased at both ends, and still while words must be read. Zoom about the point of interest, not the middle of the frame. When something must appear, let the edge of the frame bring it in: a lamp that pops up inside the picture is the most common fault in 3D films.

- **Three lenses are enough:** 35 mm for the place, 50 for most shots, 85 for one beautiful detail. Change them at a cut. A zoom inside a shot needs a reason.
- **Size:** at rest the hero fills 45 to 70 % of the height. Smaller is a thumbnail, larger loses its outline. Turn objects 6 to 10 degrees; exactly frontal looks like a catalogue.
- **Height:** 8 to 18 degrees above an object on a table. Level looks like a plan, straight down like a map.
- **Surprise and accident play in a locked frame.** A moving camera hides the joke.
- **Shift of focus:** 0.4 to 0.8 s, to where the next thing happens, just before it happens.
- Long hold: drift by a few millimetres. Not on the last words.
- Keep one line for each shot: seconds, subject, lens, height, move, focus. Two shots with the same line are one too many.

## How deep is sharp

Everything nearer or farther than this from the focus blurs by more than 4 pixels in a picture 1440 wide **(tested against rendered cards)**:

```python
sharp = 0.03 * fstop * distance**2 * (50 / lens)**2      # metres, to each side
```

| 50 mm, distance | f/2.8 | f/5.6 |
|---|---|---|
| 0.3 m | 0.8 cm | 1.5 cm |
| 0.6 m | 3 cm | 6 cm |
| 1 m | 8 cm | 17 cm |
| 2 m | 34 cm | 67 cm |

At 85 mm take a third, at 35 mm double. Results above a quarter of the distance are rough: behind the focus far more is sharp than the rule says. Blur the background and never half of the hero: a card with one sharp corner looks like a mistake. In a shot use true metres (`unit`), or everything looks like a toy.

## Fast camera, readable picture

A moving camera smears everything at once. Detail survives as long as the smear, speed in pixels a frame × shutter, is shorter than the thinnest stroke. Strokes of 12 pixels kept 80 % of their contrast at 24 pixels a frame and 2 % at 48 **(tested, shutter 0.5)**.

Give the camera a shorter exposure than the things. With 0.4 of it, the same strokes stayed fully clear at 48 pixels a frame while a flying ball kept its blur **(tested)**:

```python
def eye(t, share=0.4):                 # the time that the camera sees
    now = round(t * FPS) / FPS
    return now + (t - now) * share
# film.py: draw the world at -speed * eye(t), and things in it at t
# shader shots: begin camera(t) with  t = eye(t)
```

Scene shots with meshes have one shutter for all: slow the camera, or lower `--shutter`.

## A character that thinks

Human faces and hands belong to filmed footage. A box with two eyes can act, if it does one thing after the other:

1. **It notices.** Only the eyes go there, in about 0.08 s.
2. **It turns.** Head or face follows 0.1 s later, the body 0.1 s after that.
3. **It prepares.** Half a second after it saw, it crouches for 0.2 s, against the direction it will take.
4. **It acts**, then settles.

We showed four versions of a creature that sees a ball and hops to it, as unlabelled frames, to an agent that knew nothing **(tested once)**. Eyes 0.1 s ahead, with a crouch, won. All parts together looked like a reflex. Eyes 0.35 s ahead looked absent-minded. Without the crouch it seemed lifted by a string.

```python
eyes = k.ramp(t, SEE, SEE + 0.08)
head = k.ramp(t, SEE + 0.1, SEE + 0.38)
body = k.ramp(t, SEE + 0.2, SEE + 0.6)
```

- **Give times in seconds, not frames.** 0.1 s is 6 frames at 60 and only 2 to 3 at 24.
- **One pose, one thought.** Fill the figure with black. If nobody can say what it is doing, turn it or move the arms away from the body.
- **Alive at rest:** breathe by 0.5 to 1.5 % of the height, 3 to 5 s a breath; 2.4 s looks excited or small. Even 0.5 % keeps the review from calling a hold still **(tested)**. Add a blink of 0.1 s every few seconds, at uneven times.
- **A foot on the ground does not move.** Fix the foot and compute the body from it, never the other way round.

## Weight and size

Weight is seen in starting and stopping, not in falling: light and heavy things fall equally fast. Heavy ones need longer to get going, pass their mark less, and move what they land on. For the overshoot see the spring table in `movement.md`.

**Falling tells the size.** A thing drops its own height in:

| 10 cm | 1 m | 3 m | 10 m |
|---|---|---|---|
| 0.14 s | 0.45 s | 0.8 s | 1.4 s |

Ten times larger is about three times slower. A giant that falls like a cup is a toy. Choose one size for the world, `sqrt(2 * height / 9.8)`, and use it for everything that drops.

## When it looks wrong

| You see | Do |
|---|---|
| A slide show | Give every shot a reason to move, or cut on an action |
| Seasick | One move at a time, 0.6 s or longer, horizon level |
| A pan of nothing | Have the next thing lit and in frame before leaving the last |
| A puppet | Eyes first, then head, then body |
| Soft hero | Use the depth rule, or step back and take a longer lens |

Several first values for lenses, framing and depth come from [Glint](https://github.com/flxrnc/glint) (MIT). We kept those that agreed with our own films and with the lens formula.
