# How the zone backdrops were drawn (lessons from the 1-1..3-2 pass)

All paths are relative to `C:\Users\20260183\Uncrowned`. The generators live in `Tools/ArtGen`. Coordinates are in px at 16 PPU, and the hero is about 30 px tall.

## 1. What a location's art is

Each location has three parallax layers plus the floor, in `Assets/Resources/Art/Backgrounds/<zone>/cave<n>/`:

- `0_sky.png`: W x H, one screen. It repeats and barely moves.
- `1_far.png`: `WW = W * 11` = 3520 px wide, and it must tile seamlessly.
- `2_mid.png`: the same width as the far layer. It is the near ridge and the big near shapes.
- The floor art (`ground_tile.png`, `road_top.png`, ledges and so on) is copied from the zone folder by `copy_floor(out)`. It must skip `mass_*` files, which belong to the platform session.

The one-off props standing on the floor are not part of the backdrop. They are drawn by `<zone>_scenes.py` and placed by `Assets/Scripts/Core/Levels/ZoneScenery.cs`.

Boss arenas are different: a single `1_back` layer fixed in the world, laid per screen by `PrototypeBootstrap.BuildBossArena`. Rerun `Tools/ArtGen/arena_fade.py` after redrawing any arena whose left edge is drawn. It writes `1_back_in.png`.

## 2. Files per zone and where to start

| What | Start from | Notes |
|---|---|---|
| Cave or interior with a vault | `pit_rooms.py` (`open_cave`) | vault: `Open.ceiling` + `Open.clusters`; `column()` runs from vault to floor |
| Outdoor (sky, hills, trees) | `ashen_rooms.py` (`open_wilds`) | no vault; the ridges are hills |
| City wall / skyline | `gate_rooms.py` | `masonry(L, wall)`, `battlements(L, hs, col)`, `windows()` |
| Nave / church interior | `cathedral_rooms.py` | `glass()` stained glass, `f_lancets`, `f_rose`, `m_pier`, `m_pews` |
| Organic / flesh walls | `eyes_rooms.py` | `membrane(L, wall, seed)`, `watching(L, wall, seed)` scatters eyes on the wall |
| Forts, palisades | `march_rooms.py` | imports `tree` from `ashen_rooms` |
| Props | `halls_scenes.py` | class `P` (`r` rect, `e` ellipse, `p` poly, `l` line, `legs`, `d`, `candle`) and the `@item(w, h)` decorator; SCALE about 0.58 |

The kit is in `pit_rooms.py`:

- **`Open(w=WW)`** is a layer sheet with `ridge`, `teeth`, `clusters`, `ceiling`, `chain`, `poly`, `line`, `rect` and `ell`.
- **`Open.ridge(seed, base, amp, color, rim, step, rough, harm, masses, lift)`** draws a wrapping skyline, fills everything under it, and returns the heights `hs`. Its `masses` / `lift` arguments break the line into heavy rises and open low stretches. Use this so the wall is not one even band.
- **`scatter(layer, seed, n, pool, hs)`** places n sights on the ridge top (`hs`), choosing painters from `pool` so the same one never comes twice in a row. Each sight gets its own size and lean from `r`. It draws on a wider sheet and folds the overhang round, so a sight on the seam is not cut. Use it for every row of things.
- **`every(seed, n, start)`** gives n places spread unevenly over the width, for things seen once or twice per location.
- **`sky_of(top, bot, shaft, seed, mote)`** makes the sky bands, an optional light shaft polygon at alpha 22, and motes. Each zone has its own `sky_of` with its own weather (stars, glow, smoke bands, ash).
- **`mix(a, b, t)`** blends hex colours. Haze is `mix(fill, sky_bot, 0.5)` and the vault is `mix(fill, "#000", 0.4)`.
- **Painter signature:** `f_*(L, x, y, r)` is far, `m_*(L, x, y, r)` is mid, where y is the ground at x and r is the rng.
- **`CAVES = {n: (sky colours, (ridge base, amp, fill, rim), far pool, far count, (mid base, amp), mid pool, mid count)}`** is one row per location. Every location gets its own motif set and sky colour.

From `ashen_rooms.py`:

- `tree(L, x, base, h, w, r, crown=True)` draws a tapering trunk with a recursive `limb()` crown. Any tree is built from this.
- `f_smoke` is the accepted smoke: a thin thread that the wind bends into a long dithered drift.

## 3. Layer order inside one location (`open_cave` / `open_wilds`)

1. Haze ridge: the farthest peaks, in `mix(fill, sky_bot, 0.5)` with `step=3, rough=3` and fine harmonics.
2. The main far ridge (`hs = f.ridge(...)`, `masses=3, lift~50`), then `scatter(f, ..., fpool, hs)` with about 30 sights.
3. For interiors, the vault: `ceiling` + `clusters` in the vault colour, and two `column`s from `every(...)`. Leave them out in open locations such as a chasm or fields.
4. The zone's special wall pass (`membrane`/`watching`, `masonry`/`battlements`, `glass`) on the far layer.
5. The mid ridge (`masses=4, lift~44`), darker than the far ridge, with a lighter rim, then `scatter(m, ..., mpool, mh)` with about 12–14 sights.
6. Set `f.fills = [fill, haze]` and `m.fills = [mid fill]`, then `depth_shade(img, fills)` on each layer. Save `0_sky`, `1_far`, `2_mid` and call `copy_floor`.

## 4. Palette and shading recipe

- **Palette.** Take the colours from the zone's old backdrop (git history or `act1` / `act2` layer code) and its lore. Each zone has a small dict like `AC = dict(far=..., far_rim=..., mid=..., mid_rim=...)`. The far layer is lighter and greyer, the mid layer darker. The rim is one step lighter than the fill and goes on the top edge only.
- **`depth_shade(img, fills, win=60)`.** Rock darkens downward from the smoothed ridge top in dithered steps (`DEPTH_STEPS` 12/26/42/60 px → .9/.8/.7/.62, with a checkerboard band 3 px wide at each step). Slopes facing the light (left) get ×1.14 for 30 px, the far sides ×0.86. It only touches pixels whose colour is exactly one of `fills`, so keep the fill colours exact until this pass.
- **Dither instead of gradients.** Use `(x + y) % 2` checkerboards at the band edges. Smoke and glow are dithered too, so the sky shows through.
- **Crisp pass.** `halls_rooms.crisp(img, k=1.35, thr, line, hi)` raises contrast around the mean, puts a dark 1 px line on the dark side of borders and a light line on the top edges. The hand-built rooms (`ROOMS`) and `halls_rooms` use it. Without it the shapes melted into murk once the game darkened the layer. Open layers rely on `depth_shade` and rims instead.
- `dim_up(img, top)` makes an interior go up into the dark in five flat bands.
- **Props.** All scenery is drawn 1.3x darker in game (`ZoneScenery.Dim`, multiplied with the zone's `Wash`). Draw props at normal brightness. Do not darken the PNGs as well.

## 5. Rules the user gave (and what they rejected)

- **Each location gets its own backdrop.** Keep the style of the zone's old backdrop. Make it mostly open terrain, with at most 1–2 room-like locations per zone.
- **Vary the motifs.** The same one never twice in a row (`scatter` handles this). Do not thin them out: about 30 far sights and 12–14 mid sights per location.
- **Nothing floats.** Every sight stands on `hs[x]`. Hanging things hang from a drawn vault or beam.
- **Human scale.** Doors, windows, steps and furniture are sized against the 30 px hero.
- **Big objects appear once in the whole game.** Add 3 kinds of small things per location.
- **Lore and palette.** Objects come from the zone's lore (`Docs/Act1.md`, `Act2.md`, `Kingdom.md`) and use its palette. Never invent a setting.
- **No long solid 1 px lines.** The user reads them as render bugs. Break them, dither them, or make them 2 px and textured. Watch for this in railings, ropes, horizons and rims on flat stretches.
- **Rejected: "the forest looks like sticks, not a forest" (2-1).** Bare trunks were replaced with `tree()` and its branching crowns, and the far wood became a dense band of small crowns.
- **Rejected: "the smoke from the tree looks like a hurricane".** A stacked-ellipse column was replaced with a thin thread that bends into a dithered drift.
- **Rejected: a collapsed tree that read as a spider.** It was redrawn. Check silhouettes at 1x.
- **Rejected: a 1-5 statue too dark to read.** It was moved to the pale ramp.
- **Rejected: an off-palette post under the skull niches.** The niches got a stone base in the zone's own colours.
- **Interview first.** Show options before big changes, and do no drive-by rewrites of other zones.

## 6. How each result was checked

1. **Contact sheet.** Each `<zone>_rooms.py` writes a contact sheet to `Art/Previews/<zone>_rooms.png`: all 10 locations as `LW`-wide shots of sky + far + mid + ground tile. Each `<zone>_scenes.py` writes `Art/Previews/<zone>_scenes.png`. Open both with Read and look before anything goes into Unity.
2. **Delete stale PNGs** at the start of `main()` in the scenes scripts, so renamed items do not linger.
3. **Unity must be open:**
   ```powershell
   Start-Process "C:\Program Files\Unity\Hub\Editor\6000.5.6f1\Editor\Unity.exe" -ArgumentList '-projectPath "C:\Users\20260183\Uncrowned"'
   ```
   It is ready when `unity command eval --project-path ... --code 'return "ok";' --result-only` answers.
4. **`run4.sh`** (in the scratchpad `C:/Users/20260183/AppData/Local/Temp/claude/s/554158833490/scratchpad`) refuses to run if Play mode is on or the scene is dirty. Otherwise it refreshes the AssetDatabase and checks that compilation passed.
5. **`ZONE=<id> bash run5.sh "loc:obj1,obj2 3:obj3"`** works like this:
   - enters Play mode and loads each location with the hero invulnerable and enemies removed;
   - walks the hero to each named object (or to an x coordinate);
   - writes `e_<loc>_<zone>_<obj>.png` screenshots and a 3-column grid `E0.png`, then exits Play mode;
   - checks via a registry export that the player's save was not touched.

   The first frame can be stale while the camera is still moving, so retake it before judging.
6. **Never stop Play mode if the user is playing.** Both scripts check for this.
7. **Final preview.** Copy the best in-game frames into `Art/Previews/<zone>_in_game.png`, then commit the zone on its own (no push). Do not stage the platform session's files (`TerrainMass.cs`, `mass_styles.py`, `mass_*`, `ground_tile.meta` / `road_top.png`, `PixelArtImporter.cs`, `LocationBuilder.cs`, `PrototypeBootstrap.cs`).
