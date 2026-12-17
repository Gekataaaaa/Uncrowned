# Uncrowned: rules for every Claude session

Two people work on this repo, each with their own Claude. Neither Claude sees the other's memory, so the decisions both
must follow live here and in `Docs/`. When the user makes a lasting decision, add it to this file (or the right doc in
`Docs/`) in the same commit as the change.

Unity 6000.5.6f1, 2D, C# in `Assets/Scripts`. Art is drawn by Python/Pillow scripts in `Tools/ArtGen` and written into
`Assets/Resources/Art`. Answer the user in Russian; code, comments, docs and commit messages in English.

## Working together

- New machine: follow `Docs/ClaudeKit/README.md` (skills, plugins, tools). Its script runs `Tools/setup-git.ps1`, which
  sets the merge drivers that `.gitattributes` names (mergiraf for code, UnityYAMLMerge for scenes and assets),
  `merge.conflictStyle zdiff3` and `rerere`. Without it git falls back to line merges and scene conflicts become
  unreadable.
- Each person works on their own branch; work reaches `main` only through a PR (`gh pr create`). Keep branches short,
  and at the start of each session `git fetch` and merge `origin/main` into your branch (merge, not rebase, once the
  branch is pushed).
- Never force-push `main` or a branch the other person has pulled. Commit or push only when the user asks.
- One scene (`*.unity`) is edited by one person at a time. Say in the PR or commit which scene you changed.
- Commit a `.meta` together with its asset. Never delete and recreate a `.meta`: its GUID is what scenes reference.
- Commit messages say what changed and why, so the other Claude can tell what each side meant during a merge.
- Before working on bosses or backdrops, read the newest `Docs/Handoff_*.md` if one exists.

## Getting work into main (when the user asks)

`main` is protected on GitHub: no direct push, no force push, changes only through a PR whose branch is up to date with
`main`; no approval is needed. Do these steps only when the user asks. "влей в main" means all five; "закоммить",
"синхронизируйся с main", "открой PR" mean the matching step.

1. Commit the work on the user's own branch. If the working tree holds things that may not belong in this commit, ask
   which files to include.
2. `git fetch origin` and `git merge origin/main` into that branch. Resolve conflicts by the rules below; a design
   conflict stops here with a question to the user.
3. Check the result: Unity compiles with a clean console; if `Balance.cs` changed, rerun `python Tools/balance_sim.py`.
4. `git push` the branch and `gh pr create --base main`, listing what is in it and what is left out.
5. `gh pr merge <n> --merge` (a merge commit; never squash or rebase, or the branch's next merge conflicts with itself).
   If GitHub says the branch is out of date, the other developer merged first: repeat from step 2.

## Resolving merge conflicts

- Read the base section of each zdiff3 conflict (`|||||||`) to see what each side changed. Keep both changes when they
  touch different things; never take `--ours`/`--theirs` for a whole code file.
- Both sides changed the same number in `Assets/Scripts/Core/Balance.cs`, or the same design point: that is a design
  conflict. Stop and ask the user which value wins; do not average or pick one.
- PNG conflicts: never merge images. Merge the generating script in `Tools/ArtGen`, then rerun it. If the image has no
  script (a user drawing, files under `boss_src/` or `hero_src/`), ask the user which version to keep.
- `.meta` conflicts: keep the GUID that `main` already has; other fields can come from either side.
- Scenes and assets: UnityYAMLMerge merges changes to different objects by itself. When both sides changed the same
  field it reports a conflict and leaves no markers: ask the user which side wins, take it with
  `git checkout --ours/--theirs <file>`, and redo the other side's change in the editor. Do not hand-edit scene YAML.
- After a merge: let Unity recompile and check the console is clean. If `Balance.cs` changed, rerun
  `python Tools/balance_sim.py` and report any change in the results.

## Process rules from the user

- A big new idea or a change of design: interview the user first, code after. Clear requests in the user's own words
  are not such cases.
- Do not rewrite working parts "while at it". If the player clearly lacks something (a hint, a button, a livelier
  picture), propose it or add it and say so in the report.
- All balance numbers live in `Assets/Scripts/Core/Balance.cs`. `Tools/balance_sim.py` parses it and `Tools/free_run.py`
  simulates a free player. After editing level plans (`Core/Levels/*.cs`) re-dump `Tools/layout_counts.csv`.
- Generators can overwrite newer art. Back up `Assets/Resources/Art` before running an ArtGen script you did not just
  edit, and diff after. Do not run `Tools/ArtGen/sync_art.py`, `act2.py`, `kingdom.py` or `hero_roll.py` unless asked.
- Play mode writes into the save. Before Play, `reg export HKCU\Software\Unity\UnityEditor\DefaultCompany\Uncrowned`;
  after, restore every `uncrowned.*` value and delete new ones. Recompiling stops the user's Play session: say so.
- Show visual work to the user (x4 previews, gifs from the test room) before wiring it in.

## Art rules

- The game's own assets are the style reference. Put new art beside the in-game bosses and mobs at every stage: mid
  values, no near-black masses, broad cel planes with clear highlights, large readable heads, coloured dark outline.
  Do not reuse another boss's palette.
- Sprites: silhouette, then masses, then light, then details. The base frame is approved by the user before animating.
  When the user draws the target, snap their drawing to the grid and use it as is.
- Bosses and large mobs: rules in `Docs/BossAnimation.md` (layers, far limbs darker and drawn first, joints visible,
  hands over the prop, key poses, held impact frame, no boiling).
- Boss animation frames hold no projectiles, waves or bolts: those are separate fx sprites. Boss tells: melee has no
  floor mark (only the boss's wind-up glow); rings around the boss show a shockwave; thrown things are told by their
  flight; things falling from above cast a growing shadow (magic ones a magic circle); casts use magic circles.
- No painted glow in sprites (except skies and the world map). Glowing things get a Light2D in code
  (`Ambience`, `Enemies/MobLights.cs`).
- Backdrops and scenery: each location has its own backdrop; scenery comes from the zone's lore (`Docs/Act1.md` etc.)
  and palette; human scale (hero about 30 px); nothing floats: objects are set into the floor, wall things only on
  walls, far-edge things use `ArtKit.FarEdge`. Scenery is drawn 1.3x darker (`ZoneScenery.Dim`). Trees need tapering
  trunks and branching crowns. No long 1 px solid lines (they read as render bugs).
- Each biome has its own 5 mobs (4 regular + 1 heavy); a mob shared today stays in the first biome it appears in.
  Mob attacks live in `Enemies/MobMoves.cs`, frames in `Assets/Resources/Art/Mobs/Anim/<mob>/`. Test room: menu
  Uncrowned > Test Room, see `Docs/MobTestRoom.md`.

## Game decisions

- Difficulty: one map of 100 locations, monster level 1..150. Normal / Hard / Hell is picked per location on the map;
  Hard and Hell multiply monster health, damage and all rewards. Hell costs 10 abyss keys per entry.
- Of all monsters of one kind only two at a time use their long-range attack (`Balance.Casters`, `RangedFrom`, `Enemy.MayCast`);
  the others come in and hit. New mob attacks must go through `MobMoves` / `Enemy.Pick` so the rule covers them.
- Attacks that run along the floor move by `Grounding.Along` (they follow ramps and break off where the floor ends);
  shots test walls with `Grounding.ShotMask` or `CombatUtil.Clear`, which include the wall of an undiscovered secret room.
- An item keeps the look it dropped with: raising its level at the Forge does not change the icon.
- Start: 5000 health, 5 passive points at level 1. Resting: 5 s without taking or dealing a hit, then 10% of
  maximum health a second (`Balance.RestDelay`, `RestRegen`); in a fight only gear and passives regenerate. The first locations fill the hero's empty slots, so he is
  dressed after location 1 (`Balance.DressDropChance`). Grunts fall to 3-4 blows early and are at full health from level 50 (`Balance.MobHealthFull`).
- Mobs and bosses lock their side when a wind-up starts: plain swings, leaps and throws go only that way, so the hero can
  step behind them. Rings, waves both ways and what falls from above are not aimed. New moves use `Side()` / `Aim()` in `Enemy.Act`.
- Esc never leaves to the main menu by itself: in a location, a town and on the world map it opens the pause menu, and
  only its Main Menu tile goes there.
- Inventory (I): everything can be dragged. Letting go on the empty screen around the windows (or Throw away) puts it on
  the floor by the hero: auto-collect leaves it, E takes it back, leaving the location loses it. Crown Shop relics and
  Aurelian's Crown cannot be thrown away.
- Experience compounds per level (`Balance.XpGrowth`) for monsters, quests and the price of a level alike: weak locations give a
  strong hero next to nothing. A monster above the hero's level pays 20% more per level, up to double (`Balance.XpAbove`). New sources of experience multiply by `Balance.XpPower(level)`.
- Item qualities show to the player as Common / Rare / Epic / Legendary / Mythic / Unique while the enum is
  Common / Magic / Rare / Epic / Legendary / Unique. Use `Item.RarityName` in UI text, never the enum name.
- Town services (Forge, Enchanter, Salvage, Merchant, Stash, Artisan, Armorer) all use `Items/TownWindow.cs`: service
  panel, gear doll, hero inventory. The inventory only shows; no crafting in it.
- UI: Alagard font only at 16 px steps (`CrispText`), UI scale in fixed steps (`StepScaler`). Game windows use the
  slate + teal Hollows skin (`menu_skin.py`, `UiKit.SkinFolder`); gold only for money and item marks.
- Windows say it with pictures and numbers; words stay for lore, names, stat names and the main button. What a sign means
  goes into `Tip.On` (hover). Text inside a line can carry marks (`UiKit.Coin`, `Crystal`, `Check`...). An item is shown
  everywhere by the same card (`Items/ItemCard.cs`). No text smaller than 24 units in a window (it turns into 16 px).
- Buttons are round or have round ends, never square: `UiKit.Round`, `RoundButton`, `IconButton`, `Button`. The tree
  sign (`icon_tree`) opens the passive tree (K), the book (`icon_book`) the skills that tomes raise (U). Skill points have their own
  sign (`i_point`, `UiKit.Point`), never a tome's picture; a Read button under each tome kind reads them all.
- Passive tree: every star shows the sign of what it gives, "a+b" for two things (`SkillNode.icon`, drawn by
  `tree_icons.py`); a new star needs one, and every keystone has its own. Size and rim tell the kinds apart: a plus to a stat
  is small and never glows, a passive skill is twice as big, a keystone three times and gold.
- Nothing re-rolls an item: no stat or prefix re-roll at the Enchanter (removed 2026-12-16 at the user's word); it only
  enchants +1..+10. Crown Shop relics keep their rolls and rise with the hero by themselves (`Store.KeepUp`).
- The camera stands 1.5 units lower than the art's own framing (`ArtKit.CameraDrop`), so the road runs a quarter of the way up the
  screen, clear of the skill bar (2026-12-17). Backdrops are placed by the ground line, never by the camera's bottom edge.
- Fight HUD has no quest block (quests live in the town dialogues). The map card has no "who lives here"; it shows a
  picture built from the location itself (`Scenes/LocationPreview.cs`) and a slow-scrolling grid of everything that drops
  there, rarest first (`LootTable.Drops`).
- Every monster attack has a name, shown on the death screen: `name` in `MobMoves.Move`, `MobMoves.Swings` for plain
  swings. An effect that hurts the hero keeps `readonly Blow by = Blow.Acting` and passes it to `TakeDamage`.
- Death screen: a looped play of the fatal blow on the location's own ground, with the killer's own frames, where the hero gets
  away from it (`UI/DodgeScene.cs`; the words are in the hover tip, `Enemies/DodgeTips.cs`: a new attack or a changed hit test needs
  its line there). Under it the same road strip as in the HUD (`HudRoad`: ambush skulls, chests, the gate) with the best try
  (`Core/Tries.cs`) as a ghost. No offer to make the game easier after falls: the user
  rejected it (2026-12-16).
- The way on never goes through a town: the gate at a location's end (and Enter after a boss) leads straight to the next
  location (`Travel.Ahead`; the map only when nothing is left to clear). The death screen offers Revive and Try again (the same
  location from its start; in Hell it takes its keys again). Towns are reached from the map and the pause menu.
- Act I's locations start calmly: the first monsters stand well off the way in and notice the hero only from close by
  (`Balance.CalmFrom`, `CalmAggro`). Acts II and III do not, at the user's word (2026-12-17).
- Goal: a higher median play time. Sessions are logged on the player's machine only, nothing is sent
  (`Core/PlayLog.cs`, `Tools/play_log.py`, `Docs/PlayLog.md`).
- Keep only what the game uses: when art or a mechanic is replaced, delete the old files and code in the same change. A
  mob that gets `Mobs/Anim/<mob>/` loses its `Mobs/Attacks/<mob>/`.
- Hero: Ctrl rolls (0.36 s, 4.8 units, invulnerable, 4 s cooldown), Space jumps. Ask before moving keys.
- Abyssal Rifts were removed; do not bring back timed rift runs unless the user asks.
- King Aurelian drops only Aurelian's Crown, once per save, cursed (item level -100).
