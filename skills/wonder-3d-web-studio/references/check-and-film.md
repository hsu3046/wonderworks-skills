# Checking, measuring, filming

## The three scripts

All three take a web address, a folder or an HTML file, open Chrome without a window, and end it by force when they are done. `--do` carries out a line of actions, for example:

```sh
node scripts/shot.mjs http://localhost:4173 out/ --name play --do "click:#start;wait:2;key:w:1.5;drag:600,300>800,300"
```

`until:` waits for a condition in the page. Give your scene a small handle for tests, such as `window.scene = {ready, time, seed}`. Then a test can go to a fixed moment, and two pictures can be compared.

Set `CHROME` when the program is in an unusual place.

## Pictures

- Take the same view, time and random seed before and after. Otherwise you compare the weather.
- Three sizes: 1280×720, 390×844, and the size of the user's screen.
- Look at details at full size: face, hands, contact with the ground, borders of shadows, text.
- A black picture usually means a hidden window. A browser that is not visible stops drawing.
- `headless shell` has no WebGL. The scripts use the full Chrome with the graphics card.

## Speed

- Close what you started yourself, and note other load. If the computer is busy, compare counts only.
- For two versions use `--against`. Heat and other programs move a single measurement more than most changes do, so we compare many short turns.
- Frame limits hide gains: at 60 or 120 frames a second both versions look alike. `--against` lifts the limit.
- Long tasks tell about loading, not about running.
- Whatever headless Chrome says, a phone may differ. Heat, memory and Safari need a real device.

## Checks that pay for themselves

Write a small script for each complaint that came twice:

- **Sliding feet**: the largest path of a planted foot, in centimetres.
- **Popping**: the number of objects that appear nearer than a given distance along a fixed route.
- **Fair hits**: rays against the visible mesh and against the simple body, compared.
- **Flicker**: the largest change of brightness between neighbouring frames in a still view.
- **Same play**: a recorded input must lead to the same score.

Prove each check once by breaking the thing on purpose. A check that never failed may be looking at nothing.

## Preview films

A gallery that runs ten live scenes is slow. Show films, and start the scene on a click.

**Smooth films are drawn, not recorded.** A recording in real time catches the frames that the computer managed just then: they sit unevenly, and fast things jump. On a heavy test page, a bar that should move 4 pixels a frame moved between 0 and 16, and 66 of 180 frames stood still; drawn, it moved 4.0 every time. Instead advance the scene by exactly 1/60 second, take the picture, and repeat, however long each one takes:

```sh
node scripts/record.mjs http://localhost:4173 preview.mp4 --draw renderAt --size 1200x800 --seconds 6 --fps 60
```

The page offers `renderAt(seconds)`. If the scene has a fixed step, let it run the missing steps with the same seed and a scripted input, then draw once. Clocks (`performance.now`, `Date.now`) and unseeded chance must not reach the scene.

**Drawn alone, a moment must look the same.** Afterwards the script opens the page anew and draws a middle and the last moment without what came before. A warning means that something is carried from frame to frame: a canvas setting that is not put back, unseeded chance, a clock, a file still loading. The film may look right today and different after the next cut. In our test one forgotten `lineCap` changed all later frames, and nobody would have seen why. `--check 0` skips it where a long simulation has to run again.

**Fast things need blur.** Without it, something that moves 40 pixels a frame is seen as a row of copies. `--blur 8` draws each frame eight times while the shutter is open and mixes them as light, so that bright things leave bright trails. It takes eight times as long. Raise it until steps disappear: about one sample for every 2 to 3 pixels moved during the open half of the frame. `--shutter 0.5` is the usual look of film; less is harsher. Leave it out if the scene blurs by itself. Judge it in `--still 2.5 --blur 8`, which saves one moment as a PNG, before you render the whole.

HyperFrames renders the same way: it moves a paused timeline from frame to frame. If its skill is installed, use it to join several shots, or for titles, captions and cuts that the user wants to edit by hand; feed it shots made as above. A film recorded in real time stays uneven, whatever assembles it.

Record in real time when a scene cannot be advanced by hand, and for reviews:

```sh
node scripts/record.mjs http://localhost:4173 preview.mp4 --size 1200x800 --seconds 6 --before "click:#start;wait:2" --do "drag:500,400>800,380:2500"
```

- Five to seven seconds, no cuts, one clear action in the first second, and an end that resembles the beginning so that it can repeat.
- Hide the interface: `--before "run:document.body.classList.add('bare')"`, with a style for it.
- For equal weight on a wall of cards compress again:
  ```sh
  ffmpeg -i preview.mp4 -an -c:v libx264 -crf 22 -maxrate 2650k -bufsize 4800k -pix_fmt yuv420p -movflags +faststart small.mp4
  ```
- Play it muted, inline and only while it is visible. Provide a still picture for reduced motion and for slow lines.
- Chrome's inner height can shrink once about 20 seconds after it starts, which stretches a film. The script stops with an error when that happens; `--warm 22` waits it out.

Look at start, middle and end of each film yourself:

```sh
ffmpeg -i preview.mp4 -vf "fps=2,scale=480:-1,tile=4x3" -frames:v 1 sheet.jpg
```
