using Uncrowned.Combat;
using Uncrowned.Enemies;
using Uncrowned.Player;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

namespace Uncrowned.Core
{
    /// <summary>
    /// Builds a location at runtime: parallax backdrop and props of the zone's theme, the planned sections
    /// (ledges, platforms, walls, secrets: LocationBuilder), hero, enemies; then either an exit gate to the
    /// next location or, in a zone's last location, the boss arena with a gate that opens once the boss falls.
    /// Lives on one GameObject in the Stage scene. (Class name kept so the scene reference stays valid.)
    /// </summary>
    public class PrototypeBootstrap : MonoBehaviour
    {
        Health playerHealth;
        StageDirector stage;
        GameObject exitGate;
        float exitX;
        MapLoc behind;   // where the gate at the start leads back to, if anywhere
        const float BackX = 3.2f;

        void Awake()
        {
            // Characters pass through each other; they only collide with the ground.
            Physics2D.IgnoreLayerCollision(Arena.CharacterLayer, Arena.CharacterLayer, true);
            Time.timeScale = 1f;
            AudioListener.volume = GameSettings.Volume;
            Arena.MinX = 0;
            Arena.MaxX = 1000;

            var player = PlayerFactory.Create(new Vector2(3, 1.5f), withCombat: true);
            playerHealth = player.GetComponent<Health>();
            HeroStats.Current.ApplyTo(player);   // level, gear, skill-tree passives
            LevelHero.Player = playerHealth;

            LevelKit.SetupCamera(LevelKit.Abyss, player.transform);
            LevelKit.EnsureGlobalLight();
            if (Rift.IsHere(GameState.CurrentStageId, GameState.CurrentLocation))
                foreach (var l in Object.FindObjectsByType<UnityEngine.Rendering.Universal.Light2D>(FindObjectsSortMode.None))
                    if (l.lightType == UnityEngine.Rendering.Universal.Light2D.LightType.Global) l.color = new Color(0.86f, 0.76f, 1f);   // the rift's violet
            new GameObject("GameFeel").AddComponent<GameFeel>();

            var theme = StageTheme.For(GameState.CurrentStageId);
            stage = new GameObject("StageDirector").AddComponent<StageDirector>();
            stage.player = playerHealth;
            stage.stageId = GameState.CurrentStageId;
            stage.locationIndex = GameState.CurrentLocation;
            stage.theme = theme;
            if (Levels.ZoneScenery.Has(stage.stageId)) theme.folder = Levels.ZoneScenery.Folder(stage.stageId, stage.locationIndex);   // each location is its own room
            stage.Init();

            var layout = stage.Layout;
            float end = layout.length;
            bool rift = Rift.IsHere(stage.stageId, stage.locationIndex);
            if (Travel.Arrive(GameState.CurrentLocationId) && !rift && !layout.hasBoss)
            {
                // Back from the next place: at the far end (a boss's lair is entered from its start).
                stage.FromExit = true;
                float x = layout.exitX - 3f;
                player.transform.position = new Vector3(x, layout.FloorAt(x) + 1.5f, 0);
                Object.FindAnyObjectByType<CameraFollow>().SnapTo(player.transform.position);
            }
            if (!rift) behind = Travel.Behind(GameState.CurrentLocationId);
            var level = LevelKit.LevelRoot();
            ArtKit.Backdrop(theme.folder, Camera.main);
            LocationBuilder.BuildTerrain(level, layout, theme.folder, layout.hasBoss ? stage.BossArenaStart : end + 30f, LocationBuilder.Joined(stage.stageId, stage.locationIndex));
            LocationBuilder.Build(level, layout, theme.folder);
            if (Levels.ZoneScenery.Has(stage.stageId)) Levels.ZoneScenery.Build(level, layout, stage.stageId, stage.locationIndex, behind != null ? BackX + 3f : 0f, stage.RoadEnd);
            else BuildRoadProps(level, theme, layout, stage.RoadEnd, behind != null ? BackX + 3f : 0f);
            if (behind != null) Waygate.ForStage(level, stage.stageId, new Vector2(BackX, layout.FloorAt(BackX) + ArtKit.RoadDepth));
            if (layout.hasBoss)
            {
                // The arena's floor is the same joined stone as the road before it, in the arena's own colours.
                var floor = TerrainMass.Make(layout, theme.arena, stage.BossArenaStart, end + 30f);
                if (floor != null) floor.Build(level, theme.arena);
                else ArtKit.GroundStrip(level, theme.arena + "/ground_tile", stage.BossArenaStart, end + 30f);
                BuildBossArena(level, theme, stage.BossArenaStart, end);
            }
            else
            {
                exitX = layout.exitX;
                exitGate = Waygate.ForStage(level, stage.stageId, new Vector2(exitX, layout.FloorAt(exitX) + ArtKit.RoadDepth)).gameObject;
            }

            Ambience.ForZone(stage.stageId);   // fireflies, drips, embers, ash, fog: the zone's air
            // Pebbles, grass and cracks on the ground, dark shapes near the lens, birds or bats far off, and a faint
            // light on the hero where the zone is too dark to see him (Core/GroundLife.cs).
            float roadArt = layout.hasBoss ? stage.BossArenaStart : end + 10f;
            GroundLife.Build(level, theme.folder, -5f, roadArt, layout.FloorAt, x => layout.FlatGround(x, 0.6f), stage.stageId.GetHashCode() + stage.locationIndex);
            if (layout.hasBoss) GroundLife.Build(level, theme.arena, stage.BossArenaStart, end + 10f, _ => 0f, _ => true, stage.stageId.GetHashCode() + 7);
            BackgroundLife.Create(theme.folder);
            HeroLight.Add(theme.folder, player.transform);

            var hud = new GameObject("HUD").AddComponent<Hud>();
            hud.player = playerHealth;
            hud.combat = player.GetComponent<WarriorCombat>();
            hud.stage = stage;

            var death = new GameObject("Death Screen").AddComponent<DeathScreen>();
            death.hero = playerHealth;
            death.zone = stage.stageId;
            death.location = stage.locationIndex;
        }

        /// <summary>Decorations only where the ground is open: not inside ledges, walls or narrow passages.</summary>
        static void BuildRoadProps(Transform level, StageTheme theme, LocationLayout layout, float roadEnd, float roadStart)
        {
            var rng = new System.Random(5);
            float R(float a, float b) => a + (float)rng.NextDouble() * (b - a);
            // Not on a ramp of the relief: a prop there would hang over its lower side.
            bool Level(float x, float half) => Mathf.Approximately(layout.FloorAt(x - half), layout.FloorAt(x)) && Mathf.Approximately(layout.FloorAt(x + half), layout.FloorAt(x));
            for (float x = R(2f, 5f); x < roadEnd - 3f; x += R(2.5f, 7f))
            {
                if (x < roadStart || !layout.FlatGround(x) || !Level(x, 1f)) continue;
                var p = theme.groundProps[rng.Next(theme.groundProps.Length)];
                var prop = ArtKit.Place(level, p.path, new Vector2(x, layout.FloorAt(x) + ArtKit.RoadDepth * (p.path.EndsWith("/puddle") ? 0.35f : 1f)), -12, p.pivot);
                Depth.PushProp(prop, p.path, Depth.Prop);
                Ambience.Animate(level, prop, p.path);   // on the far edge of the road (a puddle on the road)   // fires burn, crystals glow
            }
            if (theme.ceilingProp.path != null)
                for (float x = R(8f, 14f); x < roadEnd - 5f; x += R(18f, 30f))
                    if (!layout.UnderCeiling(x))
                        Ambience.HangProp(level, theme.ceilingProp.path, theme.ceilingProp.pivot ?? Vector2.zero, x, ArtKit.ScreenTop, -15);   // swings on its hook
            if (theme.wallProp.path != null)
                for (float x = R(6f, 12f); x < roadEnd - 5f; x += R(14f, 24f))
                    if (Level(x, 1.5f))   // on the local ground (dips and rises included), never across a step
                    {
                        var wall = ArtKit.Place(level, theme.wallProp.path, new Vector2(x, layout.FloorAt(x) + ArtKit.RoadDepth), -75, theme.wallProp.pivot);
                        Depth.PushProp(wall, theme.wallProp.path, Depth.Wall);
                        Ambience.Animate(level, wall, theme.wallProp.path);
                    }
        }

        /// <summary>
        /// Real light around the throne at the far end of a boss arena, in the arena's colours (these were painted as
        /// rings in its 5_lights layer): a big main light and a smaller accent.
        /// </summary>
        static void ThroneLights(Transform level, string arena, float throneX)
        {
            var (main, accent) = System.IO.Path.GetFileName(arena) switch
            {
                "1-3_EchoLedge" => (new Color(0.45f, 0.9f, 0.9f), new Color(0.6f, 0.5f, 1f)),
                "1-4_WardensHall" => (new Color(1f, 0.5f, 0.2f), new Color(0.9f, 0.3f, 0.3f)),
                "2-1_BurningGrove" => (new Color(1f, 0.5f, 0.2f), new Color(1f, 0.88f, 0.55f)),
                "2-2_FortCourtyard" => (new Color(0.62f, 0.88f, 0.9f), new Color(1f, 0.7f, 0.5f)),
                "3-3_ThroneRoom" => (new Color(1f, 0.85f, 0.5f), new Color(0.5f, 0.85f, 0.95f)),
                "1-1_CageGraveyard" => (new Color(0.7f, 0.42f, 1f), new Color(0.55f, 0.4f, 0.9f)),
                "1-2_TearLake" => (new Color(0.45f, 0.9f, 0.85f), new Color(0.6f, 0.95f, 0.9f)),
                "3-1_GuardYard" => (new Color(1f, 0.85f, 0.6f), new Color(0.5f, 0.7f, 1f)),
                "3-2_Apse" => (new Color(1f, 0.95f, 0.75f), new Color(0.5f, 0.7f, 1f)),
                _ => (new Color(0.7f, 0.42f, 1f), new Color(1f, 0.2f, 0.3f)),   // 1-5: the Sovereign's violet and red
            };
            float y = Arena.GroundY + ArtKit.RoadDepth;
            Ambience.Pulse(level, new Vector2(throneX, y + 3.5f), main, 8.5f, 1.2f, 0.5f);
            Ambience.Pulse(level, new Vector2(throneX + 0.2f, y + 2.2f), accent, 4.5f, 1f, 0.8f);
        }

        void BuildBossArena(Transform level, StageTheme theme, float start, float end)
        {
            float throneX = end - (theme.throne.path == "Backgrounds/Props/bone_throne" ? 7f : 6f);   // the bone throne is wide: clear of the gate
            // The copies are lined up so the throne always stands at x = 230 px of the layer (the arenas keep that
            // spot clear for it, Tools/ArtGen/arenas.py), whatever the screen's width: the first copy starts up to
            // one layer after the arena does, and the fading copy fills the gap before it.
            float atThrone = 230f / 320f * ArtKit.LayerW;
            float first = start + Mathf.Repeat(throneX - atThrone - start, ArtKit.LayerW);
            for (float x = first; x < end + 10f; x += ArtKit.LayerW)
                ArtKit.WorldLayer(level, theme.arena + "/1_back", x + ArtKit.LayerW / 2f, -70);   // lifted onto the road's far edge if it stands on the ground
            // One more copy before the first, fading in from its left edge: the zone's backdrop dissolves into the
            // arena's instead of meeting it at a hard vertical edge.
            if (ArtKit.Sprite(theme.arena + "/1_back_in", warnIfMissing: false) != null)
                ArtKit.WorldLayer(level, theme.arena + "/1_back_in", first - ArtKit.LayerW / 2f, -70);
            if (theme.throne.path != null)
                Depth.PushProp(ArtKit.Place(level, theme.throne.path, new Vector2(throneX, Arena.GroundY + ArtKit.RoadDepth), -60, theme.throne.pivot), theme.throne.path, Depth.Building);
            // The light pools are drawn around the throne at x = 230 px of the 320 px layer.
            ThroneLights(level, theme.arena, throneX);

            exitX = end - 1.5f;
            exitGate = Waygate.ForStage(level, stage.stageId, new Vector2(exitX, Arena.GroundY + ArtKit.RoadDepth)).gameObject;
            exitGate.SetActive(false);
        }

        void Update()
        {
            bool cleared = stage.Current == StageDirector.State.Cleared;
            if (cleared && !exitGate.activeSelf) exitGate.SetActive(true);
            if (SceneTransition.Busy) return;

            var kb = Keyboard.current;
            if (kb == null) return;
            // Inventory (I) and skill tree (K) pause the fight while open; Esc closes them first.
            bool menu = GameMenus.Handle();
            Time.timeScale = GameMenus.AnyOpen ? 0f : 1f;
            if (menu || Time.frameCount == Uncrowned.Scenes.WorldMapBootstrap.LastClosedFrame) return;
            // Esc pauses (menu: map, town, settings...); M opens the map over the paused location.
            if (kb.escapeKey.wasPressedThisFrame) { PauseMenu.Open(); return; }
            if (kb.mKey.wasPressedThisFrame) { Uncrowned.Scenes.WorldMapBootstrap.OpenOverlay(); return; }

            // The gates, both with E: out to the map (or the town after a boss), and back where the road came from.
            if (!playerHealth.IsDead && !Uncrowned.Items.ItemDrop.TakesE)
            {
                float x = playerHealth.transform.position.x;
                bool e = kb.eKey.wasPressedThisFrame && Time.frameCount != GameMenus.ConsumedFrame;
                if (cleared && x > exitX - 2.5f)
                {
                    var town = TownAhead;
                    InteractPrompt.Show(exitGate.transform.position + new Vector3(0, 2.6f, 0), town != null ? "Travel to " + town.title : "Leave for the world map");
                    if (e) { Leave(); return; }
                }
                else if (behind != null && x < BackX + 2f && (stage.Current is StageDirector.State.Road or StageDirector.State.Cleared))
                {
                    InteractPrompt.Show(new Vector3(BackX, stage.Layout.FloorAt(BackX) + ArtKit.RoadDepth + 2.6f, 0), "Back to " + Travel.Name(behind));
                    if (e) { Travel.GoBack(behind); return; }
                }
            }

            if (!kb.enterKey.wasPressedThisFrame) return;
            if (cleared) Leave();   // a fallen hero chooses on the death screen (DeathScreen)
        }

        MapNode TownAhead => stage.HasBoss ? WorldMapData.TownAfter(stage.stageId) : null;

        void Leave()
        {
            Rift.End();
            // The road branches, so after a location the hero picks the next one on the map;
            // after a boss he walks on to the town, if one waits there.
            var town = TownAhead;
            if (town == null) { SceneTransition.Load(GameState.WorldMapScene); return; }
            GameState.CurrentStageId = town.id;
            SceneTransition.Load(town);
        }
    }
}
