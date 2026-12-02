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
        float clearedAt = -1f;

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
            stage.Init();

            var layout = stage.Layout;
            float end = layout.length;
            var level = LevelKit.LevelRoot();
            ArtKit.Backdrop(theme.folder, Camera.main);
            LocationBuilder.BuildTerrain(level, layout, theme.folder, layout.hasBoss ? stage.BossArenaStart : end + 30f);
            LocationBuilder.Build(level, layout, theme.folder);
            BuildRoadProps(level, theme, layout, stage.RoadEnd);
            if (layout.hasBoss)
            {
                ArtKit.GroundStrip(level, theme.arena + "/ground_tile", stage.BossArenaStart, end + 30f);
                BuildBossArena(level, theme, stage.BossArenaStart, end);
            }
            else
            {
                exitX = layout.exitX;
                exitGate = ArtKit.Place(level, "Transitions/stage_gate", new Vector2(exitX, layout.FloorAt(exitX) + ArtKit.RoadDepth), -50, new Vector2(42, 66)).gameObject;
                GateLight(exitGate.transform, new Vector2(exitX, layout.FloorAt(exitX) + ArtKit.RoadDepth));
            }

            Ambience.ForZone(stage.stageId);   // fireflies, drips, embers, ash, fog: the zone's air
            // Pebbles, grass and cracks on the ground, dark shapes near the lens, birds or bats far off, and a faint
            // light on the hero where the zone is too dark to see him (Core/GroundLife.cs).
            float roadArt = layout.hasBoss ? stage.BossArenaStart : end + 10f;
            GroundLife.Build(level, theme.folder, -5f, roadArt, layout.FloorAt, x => layout.FlatGround(x, 0.6f), stage.stageId.GetHashCode() + stage.locationIndex);
            if (layout.hasBoss) GroundLife.Build(level, theme.arena, stage.BossArenaStart, end + 10f, _ => 0f, _ => true, stage.stageId.GetHashCode() + 7);
            BackgroundLife.Create(theme.folder);
            HeroLight.IfDark(theme.folder, player.transform);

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
        static void BuildRoadProps(Transform level, StageTheme theme, LocationLayout layout, float roadEnd)
        {
            var rng = new System.Random(5);
            float R(float a, float b) => a + (float)rng.NextDouble() * (b - a);
            // Not on a ramp of the relief: a prop there would hang over its lower side.
            bool Level(float x, float half) => Mathf.Approximately(layout.FloorAt(x - half), layout.FloorAt(x)) && Mathf.Approximately(layout.FloorAt(x + half), layout.FloorAt(x));
            for (float x = R(2f, 5f); x < roadEnd - 3f; x += R(2.5f, 7f))
            {
                if (!layout.FlatGround(x) || !Level(x, 1f)) continue;
                var p = theme.groundProps[rng.Next(theme.groundProps.Length)];
                Ambience.Animate(level, ArtKit.Place(level, p.path, new Vector2(x, layout.FloorAt(x) + ArtKit.RoadDepth * (p.path.EndsWith("/puddle") ? 0.35f : 1f)), -12, p.pivot), p.path);   // on the far edge of the road (a puddle on the road)   // fires burn, crystals glow
            }
            if (theme.ceilingProp.path != null)
                for (float x = R(8f, 14f); x < roadEnd - 5f; x += R(18f, 30f))
                    if (!layout.UnderCeiling(x))
                        Ambience.HangProp(level, theme.ceilingProp.path, theme.ceilingProp.pivot ?? Vector2.zero, x, ArtKit.ScreenTop, -15);   // swings on its hook
            if (theme.wallProp.path != null)
                for (float x = R(6f, 12f); x < roadEnd - 5f; x += R(14f, 24f))
                    if (Level(x, 1.5f))   // on the local ground (dips and rises included), never across a step
                        Ambience.Animate(level, ArtKit.Place(level, theme.wallProp.path, new Vector2(x, layout.FloorAt(x) + ArtKit.RoadDepth), -75, theme.wallProp.pivot), theme.wallProp.path);
        }

        /// <summary>The violet light in the arch of the way out (it was painted into the gate's art).</summary>
        static void GateLight(Transform gate, Vector2 foot) =>
            Ambience.Pulse(gate, foot + new Vector2(0, 22f / ArtKit.PPU), new Color(0.72f, 0.45f, 1f), 3.6f, 1f, 1.4f);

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
                _ => (new Color(0.7f, 0.42f, 1f), new Color(1f, 0.2f, 0.3f)),   // 1-5: the Sovereign's violet and red
            };
            float y = Arena.GroundY + ArtKit.RoadDepth;
            Ambience.Pulse(level, new Vector2(throneX, y + 3.5f), main, 8.5f, 1.2f, 0.5f);
            Ambience.Pulse(level, new Vector2(throneX + 0.2f, y + 2.2f), accent, 4.5f, 1f, 0.8f);
        }

        void BuildBossArena(Transform level, StageTheme theme, float start, float end)
        {
            for (float x = start; x < end + 10f; x += ArtKit.LayerW)
                ArtKit.WorldLayer(level, theme.arena + "/1_back", x + ArtKit.LayerW / 2f, -70);   // lifted onto the road's far edge if it stands on the ground
            float throneX = end - 6f;
            if (theme.throne.path != null)
                ArtKit.Place(level, theme.throne.path, new Vector2(throneX, Arena.GroundY + ArtKit.RoadDepth), -60, theme.throne.pivot);
            // The light pools are drawn around the throne at x = 230 px of the 320 px layer.
            ThroneLights(level, theme.arena, throneX);

            exitX = end - 1.5f;
            exitGate = ArtKit.Place(level, "Transitions/stage_gate", new Vector2(exitX, Arena.GroundY + ArtKit.RoadDepth), -50, new Vector2(42, 66)).gameObject;
            GateLight(exitGate.transform, new Vector2(exitX, Arena.GroundY + ArtKit.RoadDepth));
            exitGate.SetActive(false);
        }

        void Update()
        {
            bool cleared = stage.Current == StageDirector.State.Cleared;
            if (cleared && !exitGate.activeSelf) exitGate.SetActive(true);
            if (SceneTransition.Busy) return;

            // A closed rift holds the hero at the gate for a moment so its result can be read.
            if (cleared && clearedAt < 0) clearedAt = Time.time;
            bool riftHold = Rift.Result != null && Rift.Zone == stage.stageId && Rift.Location == stage.locationIndex && Time.time - clearedAt < 3.5f;
            if (cleared && !riftHold && playerHealth.transform.position.x > exitX - 1.5f) { Leave(); return; }

            var kb = Keyboard.current;
            if (kb == null) return;
            // Inventory (I) and skill tree (K) pause the fight while open; Esc closes them first.
            bool menu = GameMenus.Handle();
            Time.timeScale = GameMenus.AnyOpen ? 0f : 1f;
            if (menu || Time.frameCount == Uncrowned.Scenes.WorldMapBootstrap.LastClosedFrame) return;
            // Esc pauses (menu: map, town, settings...); M opens the map over the paused location.
            if (kb.escapeKey.wasPressedThisFrame) { PauseMenu.Open(); return; }
            if (kb.mKey.wasPressedThisFrame) { Uncrowned.Scenes.WorldMapBootstrap.OpenOverlay(); return; }

            if (!kb.enterKey.wasPressedThisFrame) return;
            if (cleared) Leave();   // a fallen hero chooses on the death screen (DeathScreen)
        }

        void Leave()
        {
            Rift.End();
            // The road branches, so after a location the hero picks the next one on the map;
            // after a boss he walks on to the town, if one waits there.
            var town = stage.HasBoss ? WorldMapData.TownAfter(stage.stageId) : null;
            if (town == null) { SceneTransition.Load(GameState.WorldMapScene); return; }
            GameState.CurrentStageId = town.id;
            SceneTransition.Load(town);
        }
    }
}
