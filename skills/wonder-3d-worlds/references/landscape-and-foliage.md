# Landscape and vegetation

## Terrain

1. Draw the plan by hand: where the visitor stands, what they look at, which ridge closes the view. Pure noise has no composition.
2. Build a height field: broad shapes from curves, then ridged noise with a warped domain, then erosion. Hydraulic erosion at 256², continued at 512² and 1024², costs little and gives valleys that join; a final limit on slope makes scree.
3. Store 16-bit heights. 8 bits make terraces. Differences between neighbours compress well.
4. Derive masks from it: slope, height, sky visibility, how much water collects. Put rock on steep ground, grass on flat, gravel along water, damp green in hollows. Two masks with a noisy border beat ten textures.
5. Give it fine triangles near the route (20–30 cm) and coarse ones far away. Hide the edges of coarse patches with a skirt.

Far hills are a silhouette plus haze. Avoid flat tops and equal spacing.

## Rocks

Start with a subdivided ball, displace it with ridged noise, cut a few planes, reduce it to 3,000–9,000 triangles, and bake the difference into a normal map. Merge double vertices first (distance 0.01 mm), or the reduction tears seams. Three to five rocks, turned and scaled, make a whole bank. Sink each by a quarter to a third, bury the largest in a group deepest, and add small ones around it.

## Cards

A tree with real leaves has half a million triangles. Photograph its boughs onto cards instead:

```
blender --background --python scripts/bake_cards.py -- --in plants.blend --out cards --size 2048 --view "front; litter=top" --density "grass=2; tree=0.6" --solid rock
```

It writes one atlas for colour and cover, one for direction, openness and thickness, a JSON of rectangles in metres, and a check picture. Look at that before placing anything.

- A card holds a bough with dozens of twigs. A few big lobes read as one giant leaf.
- 40–60 % cover is good. Below 25 % the graphics card pays for air: cut the plant into two cards.
- A tree of 3–5 m needs 80–250 boughs around real trunk and limb meshes. Hang each at a point of a limb, pointing outwards, with `pin: 'left'`. Limbs under 3 cm vanish at 25 m and leave boughs floating.
- Flowers seen from above look like crosses. Tilt their cards, or model the few near the path.

## On the page

```js
const atlas = await loadCards('/cards.json'), wind = new Wind(4, 0.5);
const boughs = new Foliage(atlas, near, wind, {to: [26, 36], smooth: true});
const trees = new Foliage(atlas, far, wind, {from: [26, 36], facing: true, crown: .35, self: .7, smooth: true});
const grass = new Foliage(atlas, tufts, wind, {to: [30, 48], shrink: true, crown: .8, bend: .06, smooth: true});
bendTrunks(trunks, wind);
// each frame: wind.update(dt); for (const f of [boughs, trees, grass]) f.update(camera);
```

- `out` is the direction from the middle of the crown to the bough. It gives the tree one round shading; with the normals of single leaves it looks like confetti.
- `smooth` needs a multisampled target. Without one leave it off.
- `carry` for a bough at height h is 0.02 h², the same as in `bendTrunks`, or boughs leave their tree in a gust.

## Levels without popping

A change is seen when the outline, the colour or the time jumps. So:

1. **Outline.** Bake the far card from the same tree, built from the same boughs. Another tree model never matches.
2. **Colour.** Draw all trees near, then all far, from one camera, and compare mean colours. In our test the far card was a quarter brighter, because a card cannot shade itself; `self: 1` brought it within 2 %.
3. **Time.** Cross-fade over 10 m or more. Both levels use one screen pattern, so each pixel shows exactly one of them, without sorting.
4. Grass does not fade: it sinks into ground of the same mean colour (`shrink`).
5. Let the shadow range end where a fade hides it. A far card turns to the visitor and its shadow turns too, so keep it outside that range.

Distances for a street-size place: boughs to 30 m, cards to 150 m, painted silhouettes beyond.

## Placement

Plants stand where they can live: thick at a wall foot, along water and in shade, none on the path. Use clumps with gaps, one main kind and two companions, ± 30 % size, ± 15 % tint. An even lawn of equal tufts looks like a carpet. Put shrubs under tree lines, or sky shows below the crowns. Add dead leaves under trees.

## Wind

One wind for all: gusts travel across the place and reach grass, tree and water in turn. Trunks lean slowly, tips flutter fast, and nothing moves in step. A light breeze (3–4 m/s) is enough for a calm place.

## Cost

Our river test: 90 trees, 26,000 tufts, water with its mirror, one shadow map, 1.5 million triangles counted over all passes, 42 draw calls, 8.6 ms for a 1280 × 800 frame with 4 samples on an M1 Pro. The price is overlap, not triangles: leaves in front of leaves are shaded again and again.

- One Foliage is one draw call but is never skipped in part. For larger places make one for each clump of 15–30 m.
- Let grass cast no shadow.
- On phones, halve tufts and distances first.
- If overlap dominates, draw foliage depth first with the same vertex code and `invariant gl_Position`, then colour with `EqualDepth`.
