using Uncrowned.Items;
using Uncrowned.Core;
using Uncrowned.Player;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Uncrowned.Scenes
{
    /// <summary>
    /// A town: houses, a forge, the campfire square, townsfolk and the road back to the world map.
    /// Four towns on the map (Lastlight, Gallows Rest, Cinderwatch, Lowgate) share this scene and its art
    /// for now; the name comes from the map node. Services (forge, merchant...) will be decided later.
    /// </summary>
    public class TownBootstrap : MonoBehaviour
    {
        const float Length = 60f;
        const float ExitX = Length - 3f;
        const float CampfireX = 28f;

        /// <summary>
        /// The town's relief (LocationBuilder.BuildTerrain draws it, with ramps at each step): a raised square around
        /// the campfire and the landmark, and a lower yard at the forge. Townsfolk and props stand on it via <see cref="Floor"/>;
        /// the gaps between them (17, 21.8, 36, 50.3...) stay off the ramps.
        /// </summary>
        static readonly (float x0, float x1, float y)[] Relief =
            { (-20f, 23.2f, 0f), (23.2f, 34.6f, 0.75f), (34.6f, 37f, 0f), (37f, 49f, 0.4f), (49f, Length + 20f, 0f) };

        static float Floor(float x)
        {
            foreach (var g in Relief) if (x >= g.x0 && x < g.x1) return g.y;
            return 0f;
        }

        /// <summary>The far edge of the road at x, where houses, townsfolk and props stand (the hero walks on Floor).</summary>
        static float Back(float x) => Floor(x) + ArtKit.RoadDepth;

        /// <summary>
        /// Stone steps over each ramp of the relief (Tools/ArtGen/ground_life.py steps_12 / steps_6), so the square and
        /// the yard read as built terraces with their retaining walls (the town's ledge art) in front.
        /// </summary>
        static void Steps(Transform level, string folder)
        {
            for (int i = 1; i < Relief.Length; i++)
            {
                float lo = Relief[i - 1].y, hi = Relief[i].y;
                if (Mathf.Approximately(lo, hi)) continue;
                bool up = hi > lo;
                float rise = Mathf.Abs(hi - lo);
                var sr = ArtKit.Place(level, folder + (rise > 0.6f ? "/steps_12" : "/steps_6"), new Vector2(Relief[i].x0, Mathf.Min(lo, hi)), ArtKit.RoadOrder + 1);
                sr.flipX = !up;   // drawn climbing to the right
            }
        }

        const float BackX = -4f;
        MapLoc behind;   // where the gate back leads, if anywhere
        Transform hero;
        readonly System.Collections.Generic.List<(float x, Service? svc, string name, float top, SpriteRenderer sr)> npcs = new();
        string townId;
        Text elderMark;

        /// <summary>
        /// A house with its foot (bottom of the left wall, 16 px in) at x, and its life: smoke from the chimney and
        /// candle-lit windows (pixel spots from Tools/ArtGen/towns.py; Gallows Rest's tents glow at the door instead).
        /// </summary>
        static void House(Transform level, string path, float x, Color window)
        {
            var s = ArtKit.Sprite(path);
            if (s == null) return;
            float h = s.rect.height;
            float y = Back(x);
            Depth.Push(ArtKit.Place(level, path, new Vector2(x, y), -30, new Vector2(16, h - 1)), Depth.Building);
            Vector2 At(float px, float py) => new(x + (px - 16f) / ArtKit.PPU, y + (h - 1f - py) / ArtKit.PPU);
            bool large = path.EndsWith("house_large");
            if (path.Contains("GallowsRest"))
            {
                Ambience.Window(level, At(large ? 49.5f : 39.5f, large ? 85f : 75f), window, 0.5f);
                return;
            }
            Ambience.Smoke(level, large ? At(68.5f, 18f) : At(53.5f, 16f), new Color(0.62f, 0.6f, 0.68f, 0.45f));   // light enough to read on the dark cave towns
            var windows = large
                ? new[] { At(29.6f, 67.6f), At(29.6f, 87.6f), At(69.6f, 67.6f) }
                : new[] { At(29.4f, 64.5f), At(49.6f, 63.6f) };
            foreach (var w in windows) Ambience.Window(level, w, window);
            if (large) Ambience.FireLight(level, At(55f, 82f), window, 1.6f, 0.35f);   // the lantern by the door
        }

        /// <summary>A townsperson with a service, and their name over their head.</summary>
        Text Npc(Transform level, string sprite, float x, Service? svc, string name, Color tint, bool flip, float scale = 1f)
        {
            var sr = ArtKit.Place(level, sprite, new Vector2(x, Back(x)), 4);
            sr.color = tint;
            sr.flipX = flip;
            sr.transform.localScale = Vector3.one * scale;
            if (sprite.Contains("/npc_"))   // breathes, looks about, turns to the hero; the smith hammers (Core/Ambience.cs)
                sr.gameObject.AddComponent<Townsfolk>().hammer = svc == Service.Forge;
            float labelY = Back(x) + (sr.sprite != null ? sr.sprite.rect.height / ArtKit.PPU * scale : 2f) + 0.45f;
            npcs.Add((x, svc, name, labelY - 0.3f, sr));   // the "E" plate hangs just under the name
            var label = new GameObject(name + " Label", typeof(RectTransform));
            label.transform.position = new Vector3(x, labelY, 0);
            var canvas = label.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.WorldSpace;
            canvas.sortingOrder = 40;
            ((RectTransform)label.transform).sizeDelta = new Vector2(500, 60);
            label.transform.localScale = Vector3.one * 0.0075f;
            var t = UiKit.Text(label.transform, name, 40, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(500, 60), color: UiKit.Gold);
            t.font = UiKit.TitleFont;
            t.fontSize = 34;
            t.rectTransform.anchoredPosition = new Vector2(0, 2);
            TextPlate.Nameplate(t);
            return t;
        }

        void Awake()
        {
            Physics2D.IgnoreLayerCollision(Arena.CharacterLayer, Arena.CharacterLayer, true);
            Time.timeScale = 1f;
            var place = WorldMapData.Get(GameState.CurrentStageId);
            string here = (place != null && place.kind == NodeKind.Town ? place.id : "town") + "#0";
            bool atFarEnd = Travel.Arrive(here);
            behind = Travel.Behind(here);
            Arena.MinX = behind != null ? -8f : 0f;   // room for the gate back, left of the first house
            Arena.MaxX = Length;

            var player = PlayerFactory.Create(new Vector2(atFarEnd ? ExitX - 3f : 4f, 1.5f), withCombat: true);
            hero = player.transform;
            HeroStats.Current.ApplyTo(player);
            LevelHero.Player = player.GetComponent<Combat.Health>();
            LevelKit.SetupCamera(LevelKit.Town, hero);
            LevelKit.EnsureGlobalLight();
            if (atFarEnd) FindAnyObjectByType<CameraFollow>().SnapTo(hero.position);
            new GameObject("GameFeel").AddComponent<GameFeel>();

            // Each town has its own look (Tools/ArtGen/towns.py); Lastlight keeps its cave (Art/Town).
            var town = WorldMapData.Get(GameState.CurrentStageId);
            if (town == null || town.kind != NodeKind.Town) town = WorldMapData.Get("town");
            string folder = town.id switch { "town2" => "Towns/GallowsRest", "town3" => "Towns/Cinderwatch", "town4" => "Towns/Lowgate", _ => "Town" };
            string houses = folder == "Town" ? "Towns/Lastlight" : folder;

            var level = LevelKit.LevelRoot();
            ArtKit.Backdrop(folder, Camera.main);
            var layout = new LocationLayout();
            foreach (var g in Relief) layout.ground.Add(g);
            LocationBuilder.BuildTerrain(level, layout, folder, Length + 20f);
            Steps(level, folder);
            // Pebbles, grass and cracks on the ground, dark shapes near the lens, birds or bats far off
            // (Core/GroundLife.cs), and a faint light on the hero if the town is too dark to see him.
            GroundLife.Build(level, folder, -14f, Length + 10f, Floor, _ => true, town.id.GetHashCode());
            BackgroundLife.Create(folder);
            HeroLight.Add(folder, hero);

            // Buildings: pivots are the bottom of the left wall (the sprites leave room for glow and smoke).
            var windowLight = town.id switch { "town2" => new Color(0.5f, 1f, 0.9f), "town4" => new Color(1f, 0.85f, 0.6f), _ => new Color(1f, 0.72f, 0.4f) };
            House(level, houses + "/house_large", 1f, windowLight);
            House(level, houses + "/house_small", 14f, windowLight);
            float yard = Back(38f);
            Depth.Push(ArtKit.Place(level, "Town/Objects/forge", new Vector2(38f, yard), -30, new Vector2(10, 91)), Depth.Building);
            // The forge breathes: its mouth glows and throws sparks, its stack smokes.
            Ambience.FireLight(level, new Vector2(39.2f, yard + 1.2f), new Color(1f, 0.5f, 0.2f), 3f, 0.7f);
            Ambience.SparksAt(level, new Vector2(39.2f, yard + 1.3f), new Color(1f, 0.6f, 0.2f), 1.5f);
            Ambience.Smoke(level, new Vector2(40.25f, yard + 5.75f), new Color(0.5f, 0.48f, 0.54f, 0.45f));
            // The altar of salvage stands alone by the road out (x 52.4).
            if (folder != "Town") Depth.Push(ArtKit.Place(level, folder + "/landmark", new Vector2(30.5f, Back(30.5f)), -32), Depth.Building);
            if (folder == "Towns/Cinderwatch")   // the watchfire on top of the tower (Tools/ArtGen/towns.py landmark)
            {
                var fireTop = new Vector2(30.5f, Back(30.5f) + 104f / ArtKit.PPU);
                Ambience.FireLight(level, fireTop, new Color(1f, 0.55f, 0.25f), 5f, 0.7f);
                Ambience.SparksAt(level, fireTop, new Color(1f, 0.6f, 0.25f), 3f);
                Ambience.Smoke(level, fireTop + new Vector2(0, 0.6f), new Color(0.35f, 0.3f, 0.32f, 0.35f));
            }
            // Between the houses and round the landmark, each on one level of the relief.
            LanternString(level, 5.6f, -25);
            LanternString(level, 25.2f, -33);

            // Campfire in the square, with its light pool (drawn at x = 150 px of the 320 px layer).
            float square = Back(CampfireX);
            var fire = ArtKit.Place(level, "Town/Objects/campfire_0", new Vector2(CampfireX, square), -5);
            SpriteFrames.Play(fire, "Town/Objects/campfire_", 3, 8f);
            Ambience.SparksAt(level, new Vector2(CampfireX, square + 0.7f), new Color(1f, 0.65f, 0.25f), 3.5f);

            // The same townsfolk in every town (E to talk), and the altar of salvage.
            Npc(level, "Town/Objects/npc_merchant", 11f, Service.Shop, "Merchant", Color.white, false);
            Npc(level, "Backgrounds/Props/chest_closed", 19.5f, Service.Stash, "Stash", Color.white, false, 2f);
            Npc(level, "Town/Objects/npc_enchanter", 24.5f, Service.Enchanter, "Enchanter", Color.white, false);
            Npc(level, "Town/Objects/npc_artisan", 33.5f, Service.Artisan, "Artisan", Color.white, true);
            Npc(level, "Town/Objects/npc_blacksmith", 42.5f, Service.Forge, "Blacksmith", Color.white, false);   // faces the forge
            Npc(level, "Town/Objects/npc_armorer", 47f, Service.Craft, "Armorer", Color.white, false);
            Npc(level, "Town/Objects/salvage_altar", 52.4f, Service.Salvage, "Altar of Salvage", Color.white, false, 1.4f);
            Ambience.Pulse(level, new Vector2(52.4f, Back(52.4f) + 26f / ArtKit.PPU * 1.4f), new Color(0.7f, 0.42f, 1f), 3f, 0.6f, 1.6f);   // its abyss flame

            // Things of the town's own land between the townsfolk, and its air (Core/Ambience.cs).
            BiomeProps(level, town.id);
            Ambience.ForTown(town.id);
            Ambience.FireLight(level, new Vector2(CampfireX, square + 0.8f), new Color(1f, 0.6f, 0.3f), 4.5f, 0.45f);
            Ambience.Smoke(level, new Vector2(CampfireX, square + 1.4f), new Color(0.35f, 0.32f, 0.36f, 0.35f));

            // The town's elder tells the story and gives quests (Story/Quests.cs); a gold "!" or "?" over the name.
            townId = town.id;
            var elder = Story.Talk.ElderOf(town.id);
            var elderName = Npc(level, elder.sprite, 7.6f, null, elder.title, Color.white, false);
            elderMark = UiKit.Text(elderName.transform.parent, "", 96, new Vector2(0.5f, 0.5f), new Vector2(0, 70), new Vector2(120, 110), color: new Color(1f, 0.85f, 0.3f));
            elderMark.verticalOverflow = VerticalWrapMode.Overflow;
            elderMark.font = UiKit.TitleFont;

            // Road out.
            float road = Back(ExitX);
            Waygate.ForTown(level, town.id, new Vector2(ExitX, road));
            if (behind != null) Waygate.ForTown(level, town.id, new Vector2(BackX, Back(BackX)));

            var hud = new GameObject("HUD").AddComponent<Hud>();
            hud.player = LevelHero.Player;
            hud.combat = player.GetComponent<WarriorCombat>();
            hud.placeName = town.title.ToUpperInvariant();

            var ui = UiKit.Canvas("Town UI");
            townUi = ui.GetComponent<Canvas>();
            TextPlate.Add(UiKit.Text(ui, WorldMapData.Regions[town.region], 22, new Vector2(0.5f, 1), new Vector2(0, -118), new Vector2(800, 30), color: UiKit.Muted));
        }

        /// <summary>A rope of lanterns between its two posts (8 units wide, left edge at x), each bulb with its own flickering light.</summary>
        static void LanternString(Transform level, float x, int order)
        {
            var foot = new Vector2(x, Back(x + 0.5f));
            ArtKit.Place(level, "Town/Objects/lantern_string", foot, order, new Vector2(0, 71));
            // Bulb centres in the 128x72 sprite (Tools/ArtGen/world.py lantern_string).
            for (int i = 0; i < 7; i++)
            {
                float t = (i + 0.5f) / 7f;
                var bulb = new Vector2(8f + t * 111f, 71f - (16.5f + Mathf.Sin(t * Mathf.PI) * 10f));
                Ambience.FireLight(level, foot + bulb / ArtKit.PPU, new Color(1f, 0.8f, 0.45f), 1.6f, 0.55f);
            }
        }

        /// <summary>
        /// The town's props in the gaps between the townsfolk (x 17, 21.8, 26.2, 36, 40.3, 44.8, 50.3): crystals and
        /// stalagmites in Lastlight's cave, cages on the ropes of Gallows Rest, braziers and banners at Cinderwatch,
        /// lamp posts and puddles in Lowgate. Hanging things swing, fires flicker and smoke.
        /// </summary>
        static void BiomeProps(Transform level, string town)
        {
            const string P = "Backgrounds/Props/";
            void Put(string name, float x, int order = -28)
            {
                // Things stand on the far edge of the road; a puddle lies on the road itself.
                var sr = ArtKit.Place(level, P + name, new Vector2(x, name == "puddle" ? Floor(x) + ArtKit.RoadDepth * 0.35f : Back(x)), order);
                Depth.PushProp(sr, name, Depth.Prop);
                if (name == "puddle") Ambience.Puddle(level, sr);   // splashes and rings
            }
            void Lamp(float x)
            {
                Put("lamp_post", x);
                Ambience.FireLight(level, new Vector2(x, Back(x) + 2.5f), new Color(1f, 0.78f, 0.45f), 3f, 0.5f);
            }
            void Brazier(float x)
            {
                Put("iron_brazier", x, -6);
                Ambience.FireLight(level, new Vector2(x, Back(x) + 1.6f), new Color(1f, 0.55f, 0.25f), 3.5f, 0.55f);
                Ambience.Smoke(level, new Vector2(x, Back(x) + 2f), new Color(0.3f, 0.28f, 0.3f, 0.3f));
            }
            switch (town)
            {
                case "town2":   // Gallows Rest
                    Ambience.Hang(level, P + "hanging_rope", 17f, ArtKit.ScreenTop + 0.3f, -27, 2.5f, 0.6f);
                    Ambience.Hang(level, P + "hanging_cage", 36f, ArtKit.ScreenTop - 0.2f, -27, 3.5f, 0.7f);
                    Ambience.Hang(level, P + "hanging_keys", 45.5f, ArtKit.ScreenTop + 0.2f, -27, 4f, 0.9f);
                    Lamp(21.8f); Put("stake_fence", 26.2f); Put("skull_pile", 44.8f, -6); Lamp(50.3f);
                    break;
                case "town3":   // Cinderwatch
                    Brazier(21.8f); Put("ember_pile", 36f, -6); Put("charred_stump", 17.6f, -6);   // nothing stands in front of the forge (38..41.3)
                    Put("march_banner", 44.8f); Brazier(50.3f);
                    break;
                case "town4":   // Lowgate
                    Lamp(21.8f); Put("puddle", 26.2f, -6); Put("banner_post", 36f); Put("stake_fence", 17.6f); Put("puddle", 44.8f, -6); Lamp(50.3f);
                    break;
                default:        // Lastlight, in the cave
                    Ambience.Hang(level, P + "hanging_cage", 17f, ArtKit.ScreenTop + 0.2f, -27, 3f, 0.6f);
                    Ambience.Hang(level, P + "hanging_rope", 45.8f, ArtKit.ScreenTop + 0.3f, -27, 2f, 0.5f);
                    Put("crystal_violet_large", 21.8f); Put("crystal_teal_small", 26.2f, -6); Put("stalagmite", 36f);
                    Put("skull_pile", 44.8f, -6); Put("crystal_teal_large", 50.3f);
                    break;
            }
        }

        /// <summary>What a townsperson does, as a picture beside the key.</summary>
        static Sprite Sign(Service? svc) => svc switch
        {
            Service.Shop => UiKit.Skin("i_gold"),
            Service.Stash => UiKit.Skin("i_chest"),
            Service.Enchanter => UiKit.Skin("i_xp"),
            Service.Artisan => ArtKit.Sprite("Gems/ruby_5"),
            Service.Forge => UiKit.Skin("i_up"),
            Service.Craft => UiKit.Skin("i_armor"),
            Service.Salvage => ArtKit.Sprite("Craft/scrap"),
            _ => UiKit.Skin("icon_scroll"),
        };

        /// <summary>E at a townsperson: the chest and the altar open at once, everyone else talks first.</summary>
        void TalkTo(Service? svc, string name, SpriteRenderer sr)
        {
            if (svc is Service.Stash or Service.Salvage) { ServiceUi.Open(svc.Value); return; }
            var node = svc.HasValue ? Story.Talk.ForService(svc.Value, townId) : Story.Talk.Elder(townId);
            DialogueUi.Open(name, sr.sprite, sr.color, node);
        }

        Canvas townUi;

        void Update()
        {
            townUi.enabled = !GameMenus.AnyOpen;   // its banner showed under the windows
            if (SceneTransition.Busy) return;
            if (GameMenus.Handle() || Time.frameCount == WorldMapBootstrap.LastClosedFrame) return;
            bool atExit = hero.position.x > ExitX - 2.5f, atBack = behind != null && Mathf.Abs(hero.position.x - BackX) < 2.5f;
            elderMark.text = Story.Quests.Marker(Story.Talk.ElderOf(townId).name);
            (float x, Service? svc, string name, float top, SpriteRenderer sr)? near = null;
            foreach (var n in npcs)
                if (Mathf.Abs(hero.position.x - n.x) < 1.6f) near = n;
            if (atExit) InteractPrompt.Show(new Vector3(ExitX, Back(ExitX) + 2.6f, 0), "", icon: UiKit.Skin("icon_map"));
            else if (atBack) InteractPrompt.Show(new Vector3(BackX, Back(BackX) + 2.6f, 0), Travel.Name(behind), icon: UiKit.Skin(behind.IsTown ? "icon_town" : "icon_door"));
            else if (near.HasValue) InteractPrompt.Show(new Vector3(near.Value.x, near.Value.top, 0), "", icon: Sign(near.Value.svc));

            var kb = Keyboard.current;
            if (kb == null) return;
            if (kb.escapeKey.wasPressedThisFrame && Time.frameCount != GameMenus.ConsumedFrame) { PauseMenu.Open(); return; }
            if (kb.mKey.wasPressedThisFrame) { WorldMapBootstrap.OpenOverlay(); return; }
            if (near.HasValue && kb.eKey.wasPressedThisFrame && Time.frameCount != GameMenus.ConsumedFrame) { TalkTo(near.Value.svc, near.Value.name, near.Value.sr); return; }
            if (atExit && kb.eKey.wasPressedThisFrame && Time.frameCount != GameMenus.ConsumedFrame)
                SceneTransition.Load(GameState.WorldMapScene);
            else if (atBack && kb.eKey.wasPressedThisFrame && Time.frameCount != GameMenus.ConsumedFrame)
                Travel.GoBack(behind);
        }
    }
}
