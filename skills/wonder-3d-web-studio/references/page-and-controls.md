# The page around the canvas

## The first ten seconds

1. A still picture or a coloured background that belongs to the scene appears at once. Never white.
2. Title, one line about what it is, and START, together with the first picture. A START that comes later is overlooked.
3. While loading: what is loading, in simple words, and a bar that moves. After 20 seconds, say that the first visit takes longer.
4. START begins music and sound, because it is a click. Give a sound switch that remembers nothing and is always visible.
5. The first thing the visitor does must show an effect within half a second.

If a file cannot be loaded: say so, offer to try again, and go on without it when the scene allows.

## Controls people already know

| | |
|---|---|
| WASD | Move |
| Arrow keys | Look, or move in a game without a camera |
| Mouse drag | Look around |
| Shift | Faster; for long walks a switch and not a key to hold |
| Space | Jump, or play and pause in a film |
| Esc | Leave, release the pointer |
| M | Sound |
| Touch | Left thumb moves, right thumb looks, buttons for the rest |

- Use one set for all works of a site.
- Turning with keys needs to begin slowly and grow faster. A fixed step makes aiming impossible.
- Show the keys as small key caps, for the device in use. Hide the line after the first use, and keep a help button.
- Do not catch keys while the visitor types in a field, and leave browser shortcuts alone.
- Release all keys when the window loses focus, or the figure keeps running.

## Phones

- `touch-action: none` only on the canvas. The rest must scroll.
- Targets of 44 px, 8 px apart, away from the lower edge where the system has its gesture.
- Portrait shows less in width: move the camera back or widen the field of view so that the subject stays complete.
- Use `100dvh`, and `env(safe-area-inset-*)` for controls.
- Inputs with text of 16 px or more, or iOS zooms in.
- To close a menu with a tap outside, put a transparent button behind it. Listeners on `document` do not fire on iOS for elements that are not interactive.
- iOS allows sound only from inside the touch, and the silent switch can mute it.

## For everyone

- Real buttons with names, a visible focus, sensible order with Tab.
- The canvas gets a text that says what is to be seen.
- Text on a moving scene needs a calm place or a shade behind it, with a contrast of 4.5 to 1.
- `prefers-reduced-motion`: no swaying camera, no flashes, films start only on request.
- No flashes above three a second.
- Write one language per page. Test Korean and Japanese line breaks: `word-break: keep-all` is for Korean only.

## Panels

A scene is not a control room. Show three or four sliders that change something visible, with a name, a unit and the present value, and keep the rest in a drawer. Provide “back to the start”. Numbers that move constantly get digits of equal width.

## Sharing

A preview picture of 1200 × 630 with the scene and the title, a page title, a description of one sentence, and the language of the page. Many visitors come from a phone link: the first picture decides.
