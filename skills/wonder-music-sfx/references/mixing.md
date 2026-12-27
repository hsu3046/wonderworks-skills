# Mixing in the browser

[assets/sound.ts](../assets/sound.ts) is a mixer of about 450 lines in plain Web Audio. Copy it. It has no packages and compiles under TypeScript strict.

## Connect it

```ts
import {chance, createSound} from './sound';

interface State {rolling: boolean; pace: number; grounded: boolean}
const sound = createSound<State>(button, mixer => {
  const rolling = mixer.loop('sounds/wheels.m4a', 6.5);      // address, seconds that repeat
  const landing = mixer.takes('sounds/land-1.m4a', 'sounds/land-2.m4a');
  const roar = mixer.noise({filter: 'bandpass', hz: 780});   // stands in until the file is there
  const music = mixer.track('sounds/theme.m4a');
  const calm = {from: 0, loop: [2.62, 65.23]} as const;
  return (now, before, seconds) => {
    rolling.level(now.rolling ? now.pace * .06 : 0);
    rolling.speed(.84 + now.pace * .027);
    roar.level(now.rolling && !rolling.ready ? now.pace * .02 : 0);
    if (now.grounded && !before.grounded && !landing({level: .6, echo: .15}))
      mixer.burst({filter: 'lowpass', hz: 1300, to: 130, length: .17, level: .4});
    if (chance(.2, seconds)) mixer.strike({hz: 2400, to: 3100, length: .09, level: .02, pan: .6});
    music.play(calm); music.level(.5);
  };
}, {room: 1.2});

// once a frame, also while paused
sound.update(!paused, () => ({rolling, pace, grounded}));
```

The function you return is called once a frame with the state now and in the last frame. Give it a new object each time, or both are the same object and no change is ever seen.

| Part | For |
|---|---|
| `noise` | Wind, surf, tyres, fire. Move `level` and `tone` with the scene |
| `drone` | Motors, hum, tension |
| `loop` | A recorded bed. `speed` also raises the pitch |
| `takes` | A recorded hit in several versions. Returns false when none has loaded |
| `strike` | One pitched hit: drop, bell partial, chirp |
| `burst` | One hit of filtered noise: step, splash, crunch |
| `track` | Music in parts, changed on bar lines |
| `muffle` | Everything through a low-pass: under water, pause menu |
| `duck` | Music steps back at once to 40% and returns within a second |

## Why it is built this way

- **One room for all.** An impulse response is heavy to compute. Each sound only decides how much it sends. Use 0.4 seconds for a small room, 1.2 for a yard, 2.5 or more for a hall.
- **Pink noise with a high-pass at 95 Hz.** White noise hisses, and the lowest part only eats headroom on small speakers.
- **Levels glide.** A level that jumps clicks. Values are scheduled only when they changed.
- **A limiter at the end** holds two loud moments below clipping.
- **It rests with the scene.** If no frame arrives for a second, the device is suspended. For a scene that draws only when something moves, pass `onDemand: true`.

## Make sound fit the picture

- Distance: multiply by `near(distance, reach)`, turn `tone` down with distance, and set `pan` from the direction to the camera.
- Impact: level follows the speed at contact, not a constant. Below a threshold play nothing.
- Speed: change a bed by 10–15% in pitch, not more, and lay a quiet noise layer over it for the rush.
- Steps: take the moment from the animation, when the foot is planted, not from a timer.
- Important moment: call `duck()` together with its sound. Two or three kinds of event deserve it. On every step or shot the music only seems to pump.
- Crowds and rain: vary slowly at random within 2 dB, so that a loop is not recognised.

## Compare before and after

Render the same moment with the old and the new sound and measure both. Replacing a synthetic sound by a recording at equal loudness keeps the balance of the scene. We kept most of them within 1 dB.

## Known problems

| Problem | Answer |
|---|---|
| Nothing is heard on iPhone | The context has to start inside the click. The silent switch may mute Web Audio |
| A loop has a small gap | MP3, or the file is longer than the loop. Use AAC and pass the true length |
| The first hits are missing | Files still loading. Keep the stand-in |
| Sound goes on in a hidden tab | Suspend on `visibilitychange` |
| Music starts late or doubled | Schedule with the audio clock, not with `setTimeout` |
| It crackles on old phones | Too many sources at once. Limit the hits per frame |

Tested by us in desktop Chrome. Try Safari and a real phone before you promise them.
