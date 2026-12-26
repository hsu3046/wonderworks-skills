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
- If the scene is a function of time, `--draw renderAt` draws each frame alone. The film is then smooth on any computer.
- Chrome's inner height can shrink once about 20 seconds after it starts, which stretches a film. The script stops with an error when that happens; `--warm 22` waits it out.

Look at start, middle and end of each film yourself:

```sh
ffmpeg -i preview.mp4 -vf "fps=2,scale=480:-1,tile=4x3" -frames:v 1 sheet.jpg
```
