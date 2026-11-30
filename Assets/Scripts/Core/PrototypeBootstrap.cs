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
                exitGate = ArtKit.Place(level, "Transitions/stage_gate", new Vector2(exitX, layout.FloorAt(exitX)), -50, new Vector2(42, 66)).gameObject;
            }

            Ambience.ForZone(stage.stageId);   // fireflies, drips, embers, ash, fog: the zone's air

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
            for (float x = R(2f, 5f); x < roadEnd - 3f; x += R(2.5f, 7f))
            {
                if (!layout.FlatGround(x)) continue;
                var p = theme.groundProps[rng.Next(theme.groundProps.Length)];
                ArtKit.Place(level, p.path, new Vector2(x, layout.FloorAt(x)), -12, p.pivot);
            }
            if (theme.ceilingProp.path != null)
                for (float x = R(8f, 14f); x < roadEnd - 5f; x += R(18f, 30f))
                    if (!layout.UnderCeiling(x))
                        ArtKit.Place(level, theme.ceilingProp.path, new Vector2(x, ArtKit.ScreenTop), -15, theme.ceilingProp.pivot);
            if (theme.wallProp.path != null)
                for (float x = R(6f, 12f); x < roadEnd - 5f; x += R(14f, 24f))
                    ArtKit.Place(level, theme.wallProp.path, new Vector2(x, Arena.GroundY), -75, theme.wallProp.pivot);
        }

        void BuildBossArena(Transform level, StageTheme theme, float start, float end)
        {
            for (float x = start; x < end + 10f; x += ArtKit.LayerW)
                ArtKit.WorldLayer(level, theme.arena + "/1_back", x + ArtKit.LayerW / 2f, -70);
            float throneX = end - 6f;
            if (theme.throne.path != null)
                ArtKit.Place(level, theme.throne.path, new Vector2(throneX, Arena.GroundY), -60, theme.throne.pivot);
            // The light pools are drawn around the throne at x = 230 px of the 320 px layer.
            ArtKit.WorldLayer(level, theme.arena + "/5_lights", throneX - (230 - 160) / ArtKit.PPU * ArtKit.ViewScale, -55);

            exitX = end - 1.5f;
            exitGate = ArtKit.Place(level, "Transitions/stage_gate", new Vector2(exitX, Arena.GroundY), -50, new Vector2(42, 66)).gameObject;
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
