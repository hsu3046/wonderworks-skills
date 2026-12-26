# From photographs or a plan to a measured layout, and a visit through it

A place convinces when its proportions are right. Settle them in grey boxes before any surface work.

## Collect, then rank

1. Sort the photographs by viewpoint. Read the capture time from the files: with the place's coordinates it gives the direction of the sun, and the shadows then check the orientation of the building.
2. Find outlines of buildings on an open map, and their orientation. One building of ours stood 21° wrong until two photographs were measured against the map.
3. Take one measured drawing over any number of beautiful pictures. When plan and picture disagree (ours said 14 m and drew 21.5 m), choose one and write down why.

## Scale from known things

Rules of thumb; standards differ by country and age, so confirm with one thing that is truly known.

| Thing | Usual size |
|---|---|
| Door leaf | 2.0–2.1 m high, 0.8–0.9 m wide |
| Step | 15–18 cm up, 26–30 cm deep |
| Railing | 0.9–1.1 m |
| Table, seat | 72–75 cm, 43–46 cm |
| Brick with joint | read the local standard; count ten courses, not one |
| Parking bay | 2.5 × 5 m |

A rectangle of known size on a wall or floor gives everything else on that same surface:

```
python3 scripts/scale_from_photo.py --known 0.9x2.1 --corners "412,980 611,966 606,402 409,371" --measure "wall=120,1010,1490,930"
```

It prints each length with the range that a click error causes. On a rendered test, a 2.54 m bay came out as 2.540 ± 0.053 m. It knows nothing about lens distortion, so stay away from the edge of wide pictures. A thing in front of or behind the surface comes out wrong.

For a whole street, solve the cameras from points seen in several photographs and align them with the map outline. Ours fitted with a median error of 0.44 pixels, and map and photographs still differed by about 1 m. Two independent scales should agree within a few per cent. A value that lies at the limit of its search range is not a result.

## The estimates list

Keep one table from the first day, and show it with the work. Nobody can tell later which numbers were guesses.

| Item | Value | Source | Error | What would settle it |
|---|---|---|---|---|
| Alley width | 3.0 m | photograph | ± 8 % | one tape measure |

Sources: **M** measured, **D** drawing, **P** computed from a photograph, **L** literature, **E** estimate. Build E values so that they are easy to change.

## Map data, names and people

- OpenStreetMap needs a visible credit, and a database made from it must stay under the same licence. Read the current terms on its copyright page.
- Look at commercial street imagery and 3D maps to understand a place. Do not download, trace or project them; their terms normally forbid it.
- Government height and building data has its own licence for each set, and some countries restrict detailed 3D data. Keep raw files out of public repositories and public hosting until that is clear.
- Replace shop names, house numbers, advertisements and phone numbers with invented ones of the same length, colour and weight. Leave out faces and licence plates. Ordinary road signs may stay.

## Compare

Render from the solved camera and lay the photograph beside it at the same size. Collect every difference, then fix them in one batch before the long bake. Judge in this order: silhouette, proportion, brightness, colour, detail.

## The visit

- **Spawn.** The first view is the promise. Put the visitor where the main thing is seen at an angle, with something near on one side and depth beyond, never facing a wall. Eye height 1.6 m standing, 1.2 m seated.
- **Route.** Draw a line through the best views and check it from end to end; ours were 125 to 171 m long. Doors want 0.9 m of free width, or visitors catch their shoulders.
- **Where one can walk.** Compute it from the finished model:

```
blender --background --python scripts/walk_grid.py -- --in place.blend --out walk.json --route "0,-6; 0,-3; 3,3" --no-floor "water,table"
```

  It fails when a stop on the route cannot be reached, which finds the step that is 35 cm high and the doorway that is 40 cm wide. Look at the picture it writes. On the page, `heights` decodes to signed 16-bit millimetres, row by row towards +z, and −32768 means no way; blend the four cells around the visitor for the eye height.
- **Limits.** Stop people with something that would stop them there: a rail, a hedge, a parked cart. An invisible wall in open ground breaks the place.
- **Controls** belong to the `wonder-threejs-games` skill, if it is installed. Without it: drag to look, keys or a tap on the floor to move, 1.4 m/s walking, and no head bobbing.

## Loading order

1. A still picture of the first view, taken from the scene itself, with the start button.
2. What the first view shows, then what the first ten metres show. One of our works went from 42.1 to 4.6 MB before the first picture.
3. The rest in the order of the route.
4. Compile and draw everything once behind the cover, looking from each area: `compileAsync`, then one hidden frame for each stop. Otherwise the first glance into each room freezes; our longest stall fell from 47 s to 1.9 s.

Aim at 40 MB in all for a large place (our own limit). Measure a first visit with a changed shader, because the system remembers compiled ones and hides the wait.
