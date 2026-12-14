# Claude kit: setting up a second developer's machine

This file is for Claude. A new developer has cloned Uncrowned and asked you to set them up. Do the setup below, then
read `CLAUDE.md` in the repo root: it holds the merge rules and the design decisions both developers follow. Talk to
the developer in Russian.

## 1. Setup (do it in this order)

1. Unity **6000.5.6f1** through Unity Hub (the version is in `ProjectSettings/ProjectVersion.txt`). Open the project
   once and let it import: `Library/` is not in git and the first import takes a while.
2. From the repo root run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File Tools\claude-kit.ps1
   ```

   It installs the project skills from `uncrowned-skills.zip` into `~/.claude/skills` (an older skill of the same name
   is moved to `~/.claude/skills-backup-<time>`), runs `Tools/setup-git.ps1` (mergiraf, UnityYAMLMerge, zdiff3,
   rerere) and lists missing tools with the command that installs each. Install what it lists, with the developer's OK.
3. `gh auth login` if `gh` is not signed in. The repo is `Gekataaaaa/Uncrowned` on GitHub; the developer needs to be a
   collaborator to push.
4. Plugins. In the `claude` CLI use `/plugin`; in the desktop app use its plugin directory.
   - `csharp-lsp@claude-plugins-official` (marketplace `anthropics/claude-plugins-official`): C# go-to-definition and
     diagnostics. Needs `csharp-ls` (`dotnet tool install --global csharp-ls`).
   - `unity` from the Anthropic plugin directory (`unity-technologies/unity-agent-plugin`): Unity skills and the
     `unity` CLI that drives the open editor (`unity command ...`: compile, eval, Play, screenshots). Its `unity-cli`
     skill says how to install the CLI. The project already has the `com.unity.pipeline` package it talks to.
   - Optional: `ponytail@ponytail` (marketplace `DietrichGebert/ponytail`): keeps changes small.
5. Recommended in `~/.claude/settings.json`, so Claude asks before reading Unity's huge generated folders:

   ```json
   "permissions": { "ask": ["Read(**/Library/**)", "Read(**/Temp/**)", "Read(**/Logs/**)"] }
   ```

6. Tell the developer what was installed and what is still missing.

## 2. Skills in the kit

Load the skill before the work it covers; each one holds rules the first developer gave after rejecting earlier art.

| Skill | Load before |
|---|---|
| `pixel-boss-animation` | drawing or animating any boss or large mob, wiring frames into `BossAnimator`. Includes `references/PIXEL_ART_GUIDELINES.md` and recording scripts. |
| `pixel-backdrops` | any location backdrop, boss arena or scenery piece |
| `pixel-art-pipeline` | any new `Tools/ArtGen` script, icons, UI skins, import problems (blurry art, wrong pivot) |
| `balance-sim` | any change to `Balance.cs` numbers, XP, drops, prices, difficulty |
| `humanizer` | optional: the first developer has their Claude run every reply, doc and commit message through it |

When you improve a skill (the user catches a new mistake), edit it in `~/.claude/skills`, also update the matching
doc in `Docs/` if there is one, then repack and commit the zip:

```powershell
powershell -ExecutionPolicy Bypass -File Tools\claude-kit.ps1 -Pack
```

`-Pack` refuses to pack a skill that contains a path from your user folder; make such paths repo-relative first.

## 3. The project in one page

- `Assets/Scripts/`: `Core` (game state, `Balance.cs`, `LocationBuilder`, `ArtKit`, levels in `Core/Levels/*.cs`,
  scenery placement in `Core/Levels/ZoneScenery.cs`), `Enemies` (mobs, bosses, `BossAnimator`, `MobMoves`), `Player`,
  `Combat`, `Items` (inventory, `TownWindow`), `UI`, `Story`, `Dev` (trailer autopilot, test helpers).
- Scenes are thin: bootstraps (`PrototypeBootstrap`, `TownBootstrap`, `MainMenuBootstrap`) build most of the world from
  code at runtime, so scene conflicts are rare and most work is in C# and art.
- Art: Python/Pillow scripts in `Tools/ArtGen` draw everything and write PNGs into `Assets/Resources/Art`.
  `Art/` at the repo root holds previews, concepts and boss sources (see `Art/README.md`). A PNG is the output of a
  script: change the script, rerun it, look at the x4 preview.
- Design docs: `Docs/Darkrise.md` (systems), `Docs/Act1.md`, `Act2.md`, `Kingdom.md` (zone lore; scenery must come
  from it), `Docs/BossAnimation.md`, `Docs/BossAttacks.md`, `Docs/backdrops_howto.md`, `Docs/MobTestRoom.md`.
- Balance: `Tools/balance_sim.py` (parses `Balance.cs`), `Tools/free_run.py` (a free player through the whole game),
  `Tools/tree_build.py` (best skill tree for a boss fight).

## 4. Branches and syncing with main

`main` is the shared line. Each developer works on their own branch and merges through a PR.

Start of a session:

```powershell
git fetch origin
git switch <your-branch>
git merge origin/main
```

Merge, do not rebase, once the branch has been pushed: the other side may have pulled it. Merge often (at least daily)
so conflicts stay small. When it stops on a conflict, follow "Resolving merge conflicts" in `CLAUDE.md`; mergiraf and
UnityYAMLMerge will already have merged what they could, so what is left is a real decision.

Finishing work:

```powershell
git push -u origin <your-branch>
gh pr create --base main
```

Let the other developer (or their Claude) look at the PR before it is merged. After a merge to `main`, both sides merge
`origin/main` into their branches at the start of the next session.

## 5. How the first developer works with Claude

- Interview first for anything new or any change of design; code after. Plain requests in the user's own words are not
  interview cases.
- Art goes step by step with approval at each: concept or silhouette, base frame (x4, beside the in-game bosses and the
  hero), animation, wiring into the game, a recording from the test room (gif). Do not skip ahead.
- Show, do not describe: render previews (x4, contact sheets) and send them.
- Small visual checks run in the user's open editor through `unity command`, not in a project copy. Back up the save
  (`reg export HKCU\Software\Unity\UnityEditor\DefaultCompany\Uncrowned`) before Play and restore it after.
- Commit only when the user asks. Big jobs get a short entry in `Docs/` when they finish, and a
  `Docs/Handoff_<date>.md` when work moves between machines.
- When the user decides something that should last, write it into `CLAUDE.md` (or the right doc) in the same commit,
  so the other developer's Claude knows it too.
- Long sessions: around 600k tokens of context, save notes and continue in a fresh session with a self-contained brief.
