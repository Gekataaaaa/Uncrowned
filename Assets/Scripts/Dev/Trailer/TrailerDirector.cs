#if UNITY_EDITOR
using System.Collections;
using System.Collections.Generic;
using System.IO;
using Uncrowned.Core;
using Uncrowned.Enemies;
using Uncrowned.Items;
using Uncrowned.Player;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Uncrowned.Dev.Trailer
{
    /// <summary>
    /// Trailer shoot only (editor): runs a shot list in Play mode and records each shot to Recordings/Trailer/*.mp4
    /// with the Unity Recorder (1920x1080, constant 60 fps). Shots, one per line in Recordings/Trailer/shots.txt:
    ///   biome 1-2 3        location 3 of zone 1-2: its title card, then 10 s of the autopilot walking and fighting
    ///   boss 1-2           the zone's lair: 10 s of the fight (the hero starts at the arena gate, not recorded)
    ///   npc Merchant       Lastlight: the hero walks up, talks, the service window opens (5 s)
    ///   tree | skills | inventory   5 s of the window with the cursor moving over it
    /// </summary>
    public class TrailerDirector : MonoBehaviour
    {
        public static string OutDir => Path.GetFullPath(Path.Combine(Application.dataPath, "..", "Recordings", "Trailer"));

        public List<string> shots = new();
        TrailerPilot pilot;

        void Start()
        {
            DontDestroyOnLoad(gameObject);
            pilot = gameObject.AddComponent<TrailerPilot>();
            StartCoroutine(Run());
        }

        /// <summary>Every skill at its mastery (the shoot runs on a backed-up save, see TrailerMenu).</summary>
        static void PrepareHero()
        {
            foreach (Ability a in System.Enum.GetValues(typeof(Ability))) HeroProgress.SetAbilityLevel(a, SkillBooks.MaxLevel);
        }

        IEnumerator Run()
        {
            Directory.CreateDirectory(OutDir);
            int n = 0;
            foreach (var line in shots)
            {
                var a = line.Trim().Split(' ', System.StringSplitOptions.RemoveEmptyEntries);
                if (a.Length == 0 || a[0].StartsWith("#")) continue;
                n++;
                string name = $"{n:00}_{string.Join("_", a)}";
                Debug.Log("[Trailer] shot " + name);
                switch (a[0])
                {
                    case "biome": yield return Biome(name, a[1], int.Parse(a[2]), a.Length > 3 ? float.Parse(a[3]) : 10f); break;
                    case "boss": yield return BossShot(name, a[1], a.Length > 2 ? float.Parse(a[2]) : 10f); break;
                    case "npc": yield return Npc(name, a[1]); break;
                    case "tree": yield return Window(name, Key.K); break;
                    case "skills": yield return Window(name, Key.U); break;
                    case "inventory": yield return Window(name, Key.I); break;
                    case "town": yield return TownWalk(name, a[1], a.Length > 2 ? float.Parse(a[2]) : 8f); break;
                }
            }
            Debug.Log("[Trailer] done");
            File.WriteAllText(Path.Combine(OutDir, "done.txt"), System.DateTime.Now.ToString("s"));
            Finished?.Invoke();
        }

        // ---- recording

        /// <summary>Set by the editor side (TrailerMenu): start recording a clip with this name, stop it.</summary>
        public static System.Action<string> StartClip;
        public static System.Action StopClip;
        public static System.Action Finished;

        bool recording;
        void Record(string name) { StartClip?.Invoke(Path.Combine(OutDir, name).Replace('\\', '/')); recording = true; }
        void Stop() { if (recording) StopClip?.Invoke(); recording = false; }

        static IEnumerator WaitLoaded()
        {
            yield return null;
            while (SceneTransition.Busy) yield return null;
            yield return null;
        }

        IEnumerator Go(MapNode node, int location, bool record, string name)
        {
            pilot.autoplay = false;
            pilot.ReleaseAll();
            while (UI.GameMenus.AnyOpen) { CloseMenus(); yield return null; }
            GameState.CurrentStageId = node.id;
            GameState.CurrentLocation = location;
            if (record) Record(name);
            if (node.kind == NodeKind.Town) SceneTransition.Load(node);
            else SceneTransition.LoadLocation(node, location);
            yield return WaitLoaded();
        }

        static void CloseMenus()
        {
            if (DialogueUi.IsOpen) DialogueUi.Close();
            if (InventoryUi.IsOpen) InventoryUi.Close();
            if (SkillTreeUi.IsOpen) SkillTreeUi.Close();
            if (SkillsUi.IsOpen) SkillsUi.Close();
            if (ServiceUi.IsOpen) ServiceUi.Close();
            if (ShopUi.IsOpen) ShopUi.Close();
            if (PauseMenu.IsOpen) PauseMenu.Close();
        }

        // ---- shots

        IEnumerator Biome(string name, string zone, int location, float seconds)
        {
            yield return Go(WorldMapData.Get(zone), location, true, name);
            pilot.walkDir = 1;
            pilot.NewClip();
            pilot.autoplay = true;
            yield return new WaitForSeconds(seconds);
            Stop();
            pilot.autoplay = false;
            pilot.ReleaseAll();
        }

        IEnumerator BossShot(string name, string zone, float seconds)
        {
            // Not recorded: the lair loads, the hero steps through the arena gate and the boss arrives.
            yield return Go(WorldMapData.Get(zone), WorldMapData.LocationsPerZone, false, name);
            var stage = FindAnyObjectByType<StageDirector>();
            var hero = WarriorCombat.Live;
            if (stage == null || hero == null || !stage.HasBoss) { Debug.LogWarning("[Trailer] no boss in " + zone); yield break; }
            float x = stage.BossArenaStart + 4f;
            hero.transform.position = new Vector3(x, stage.Layout.FloorAt(x) + 2f, 0);
            FindAnyObjectByType<CameraFollow>()?.SnapTo(hero.transform.position);
            float wait = 0;
            while (stage.Boss == null && wait < 6f) { wait += Time.deltaTime; yield return null; }
            var boss = stage.Boss;
            if (boss == null) { Debug.LogWarning("[Trailer] boss did not come in " + zone); yield break; }
            boss.Health.preventDeath = _ => true;   // the clip is the fight, not the kill
            yield return new WaitForSeconds(0.6f);   // let him land, then put the hero in front of him (not recorded)
            float bx = boss.transform.position.x - 5f;
            hero.transform.position = new Vector3(bx, stage.Layout.FloorAt(bx) + 2f, 0);
            FindAnyObjectByType<CameraFollow>()?.SnapTo(hero.transform.position);
            yield return new WaitForSeconds(0.3f);
            pilot.Boss = boss;
            pilot.bossOnly = true;
            pilot.walkDir = 1;
            pilot.NewClip();
            pilot.autoplay = true;
            // Close in first, then 10 s of the fight itself.
            wait = 0;
            while (wait < 3f && Mathf.Abs(boss.transform.position.x - hero.transform.position.x) > 3f) { wait += Time.deltaTime; yield return null; }
            ClearRoadMobs(boss, stage.BossArenaStart, true);
            pilot.NewClip();
            Record(name);
            float t = 0;
            while (t < seconds)
            {
                ClearRoadMobs(boss, stage.BossArenaStart, false);   // stragglers from the road, never his own minions
                t += Time.deltaTime;
                yield return null;
            }
            Stop();
            pilot.autoplay = false;
            pilot.bossOnly = false;
            pilot.ReleaseAll();
            if (boss != null) boss.Health.preventDeath = null;
        }

        /// <summary>Boss clips: the road's monsters leave the shot (all of them before it starts, then any that wander in from behind the gate).</summary>
        static void ClearRoadMobs(Enemy boss, float arenaStart, bool all)
        {
            foreach (var e in FindObjectsByType<Enemy>())
                if (e != boss && (all || e.transform.position.x < arenaStart + 1f)) Destroy(e.gameObject);
        }

        static readonly Dictionary<string, float> NpcX = new()
        {
            { "Elder", 7.6f }, { "Merchant", 11f }, { "Stash", 19.5f }, { "Enchanter", 24.5f }, { "Artisan", 33.5f },
            { "Blacksmith", 42.5f }, { "Armorer", 47f }, { "Altar", 52.4f },
        };

        static readonly Dictionary<string, Service?> NpcService = new()
        {
            { "Elder", null }, { "Merchant", Service.Shop }, { "Stash", Service.Stash }, { "Enchanter", Service.Enchanter },
            { "Artisan", Service.Artisan }, { "Blacksmith", Service.Forge }, { "Armorer", Service.Craft }, { "Altar", Service.Salvage },
        };

        IEnumerator Npc(string name, string who)
        {
            yield return InTown("town", name);
            CloseMenus();
            Stock();
            yield return null;
            var hero = WarriorCombat.Live != null ? WarriorCombat.Live.transform : FindAnyObjectByType<PlayerController>()?.transform;
            float npc = NpcX[who];
            if (hero != null)
            {
                hero.position = new Vector3(npc - 2.2f, hero.position.y + 0.3f, 0);
                FindAnyObjectByType<CameraFollow>()?.SnapTo(hero.position);
            }
            yield return new WaitForSeconds(0.4f);
            Record(name);
            float t = 0;
            pilot.MouseTo(new Vector2(1500, 600), true);
            while (hero != null && hero.position.x < npc - 0.6f && t < 1f) { pilot.Hold(Key.D, true); t += Time.deltaTime; yield return null; }
            pilot.Hold(Key.D, false);
            yield return new WaitForSeconds(0.15f);
            pilot.Tap(Key.E);
            var svc = NpcService[who];
            if (svc.HasValue)
            {
                yield return new WaitForSeconds(0.7f);   // the greeting, then the window
                if (!ServiceUi.IsOpen)
                {
                    if (DialogueUi.IsOpen) DialogueUi.Close();
                    ServiceUi.Open(svc.Value);
                }
                yield return new WaitForSeconds(0.5f);
            }
            else yield return new WaitForSeconds(0.9f);
            yield return who switch
            {
                "Elder" => Steps(Btn("1."), Wait(1.2f), Btn("1."), Wait(1.0f)),
                "Merchant" => Steps(Click(Bag(0), true), Click(Bag(0), true), Click(Bag(1), true), Wait(0.5f)),
                "Stash" => Steps(Bag(0), Bag(0), Bag(0), Wait(0.6f)),
                "Enchanter" => Steps(Bag(0), Btn("Enchant"), Btn("Enchant"), Btn("Enchant"), Btn("Roll prefix"), Wait(0.5f)),
                "Artisan" => Artisan(),
                "Blacksmith" => Steps(Bag(0), Btn("Raise"), Btn("Raise"), Btn("Raise"), Wait(0.5f)),
                "Armorer" => Steps(Named("Recipe 1-5"), Named("Slot Weapon"), Btn("Craft"), Named("Slot Ring"), Btn("Craft"), Wait(0.6f)),
                "Altar" => Steps(Bag(3), Btn("Salvage"), Btn("Break it"), Bag(3), Btn("Salvage"), Btn("Break it"), Wait(0.5f)),
                _ => Wait(2f),
            };
            Stop();
            CloseMenus();
        }

        /// <summary>A Diamond (fits any gear) to set, a socket opened if the piece has no free one.</summary>
        IEnumerator Artisan()
        {
            yield return Click(Bag(0));
            if (Named("+")() is { } plus && FindDrop() == null) yield return Click(() => plus);
            yield return Click(Btn("GEMS"));
            yield return Drag(GemIcon("diamond_3"), FindDrop);
            yield return new WaitForSeconds(0.4f);
            yield return Click(GemIcon("ruby_3"));
            yield return new WaitForSeconds(0.8f);
        }

        /// <summary>What the town shots spend: gems, the Armorer's materials and scrap, tome points, a few skill points.</summary>
        static bool stocked;
        static void Stock()
        {
            if (stocked) return;
            stocked = true;
            for (int i = 0; i < 4; i++) { Inventory.AddGem(new GemStone(GemKind.Diamond, 3)); Inventory.AddGem(new GemStone(GemKind.Ruby, 3)); }
            Inventory.AddRes(Crafting.Mat("1-5"), 15);
            GameState.Scrap += 800;
            HeroProgress.AddTomePoints(40);
            var rng = new System.Random(7);
            var slots = (Slot[])System.Enum.GetValues(typeof(Slot));
            for (int i = 0; i < 16; i++) Inventory.Add(ItemGen.Make(slots[i % slots.Length], (Rarity)(1 + i % 4), Mathf.Max(1, HeroProgress.Level - 6 - i % 5), rng));
            HeroProgress.AddXp(HeroProgress.XpToNext * 3 + 1);
        }

        IEnumerator InTown(string town, string name)
        {
            if (FindAnyObjectByType<Scenes.TownBootstrap>() == null || GameState.CurrentStageId != town)
                yield return Go(WorldMapData.Get(town), 1, false, name);
        }

        IEnumerator TownWalk(string name, string town, float seconds)
        {
            yield return Go(WorldMapData.Get(town), 1, true, name);   // its title card is part of the clip
            pilot.MouseTo(new Vector2(1700, 560), true);
            float t = 0;
            var hero = FindAnyObjectByType<PlayerController>()?.transform;
            float lastX = hero != null ? hero.position.x : 0, stuck = 0;
            while (t < seconds)
            {
                pilot.Hold(Key.D, true);
                if (hero != null)
                {
                    stuck = Mathf.Abs(hero.position.x - lastX) < 0.01f ? stuck + Time.deltaTime : 0;
                    lastX = hero.position.x;
                    if (stuck > 0.3f) { pilot.Tap(Key.Space); stuck = 0; }
                }
                t += Time.deltaTime;
                yield return null;
            }
            pilot.ReleaseAll();
            Stop();
        }

        IEnumerator Window(string name, Key key)
        {
            yield return InTown("town", name);
            CloseMenus();
            Stock();
            yield return null;
            Record(name);
            yield return new WaitForSeconds(0.3f);
            pilot.Tap(key);
            yield return new WaitForSeconds(0.5f);
            yield return key switch
            {
                Key.K => TreeSteps(),
                Key.U => Steps(Btn("Upgrade"), Btn("Upgrade"), Wait(0.4f), Btn("Upgrade"), Wait(0.6f)),
                _ => Steps(Bag(0), Btn("Wear"), Wait(0.5f), Bag(1), Btn("Wear"), Wait(0.8f)),
            };
            Stop();
            CloseMenus();
        }

        /// <summary>Learns the stars that are open and on screen, one after another.</summary>
        IEnumerator TreeSteps()
        {
            for (int k = 0; k < 3; k++)
            {
                RectTransform node = null;
                foreach (var n in SkillTree.Nodes)
                {
                    if (!SkillTree.CanRaise(n)) continue;
                    var go = GameObject.Find(n.id);
                    if (go == null) continue;
                    var p = ScreenOf((RectTransform)go.transform);
                    if (p.x > 200 && p.x < 1720 && p.y > 200 && p.y < 900) { node = (RectTransform)go.transform; break; }
                }
                if (node == null) break;
                yield return Click(() => node);
                yield return Click(Btn("Learn"));
            }
            yield return new WaitForSeconds(0.6f);
        }

        // ---- clicking the real UI with the pilot's mouse

        static Vector2 ScreenOf(RectTransform rt)
        {
            var canvas = rt.GetComponentInParent<Canvas>()?.rootCanvas;
            Camera cam = canvas == null || canvas.renderMode == RenderMode.ScreenSpaceOverlay ? null : canvas.worldCamera;
            return RectTransformUtility.WorldToScreenPoint(cam, rt.TransformPoint(rt.rect.center));
        }

        static string Plain(string s) => System.Text.RegularExpressions.Regex.Replace(s ?? "", "<.*?>", "").Trim();

        static IEnumerable<UnityEngine.UI.Button> Buttons()
        {
            foreach (var b in FindObjectsByType<UnityEngine.UI.Button>())
                if (b.isActiveAndEnabled && b.interactable) yield return b;
        }

        /// <summary>The button whose label starts with this text.</summary>
        static System.Func<RectTransform> Btn(string label) => () =>
        {
            foreach (var b in Buttons())
            {
                var t = b.GetComponentInChildren<UnityEngine.UI.Text>();
                if (t != null && Plain(t.text).StartsWith(label, System.StringComparison.OrdinalIgnoreCase)) return (RectTransform)b.transform;
            }
            return null;
        };

        static System.Func<RectTransform> Named(string goName) => () =>
        {
            foreach (var b in Buttons())
            {
                if (b.name == goName) return (RectTransform)b.transform;
                var t = b.GetComponentInChildren<UnityEngine.UI.Text>();
                if (goName == "+" && b.name == "Socket" && t != null && t.text == "+") return (RectTransform)b.transform;
            }
            return null;
        };

        /// <summary>Filled item cells of the bag (the right-hand column), top row first.</summary>
        static List<RectTransform> BagCells()
        {
            var list = new List<RectTransform>();
            foreach (var b in Buttons())
                if (b.name == "Cell" && b.transform.Find("Icon") != null && (b.transform.parent.name == "Cells" || ScreenOf((RectTransform)b.transform).x > 1290)) list.Add((RectTransform)b.transform);
            list.Sort((x, y) =>
            {
                Vector2 a = ScreenOf(x), c = ScreenOf(y);
                return Mathf.Abs(a.y - c.y) > 10 ? c.y.CompareTo(a.y) : a.x.CompareTo(c.x);
            });
            return list;
        }

        static System.Func<RectTransform> Bag(int i) => () => { var l = BagCells(); return l.Count > i ? l[i] : null; };
        static System.Func<RectTransform> BagLast() => () => { var l = BagCells(); return l.Count > 0 ? l[^1] : null; };

        static System.Func<RectTransform> GemIcon(string icon) => () =>
        {
            foreach (var b in Buttons())
                if (b.name == "Gem" && b.transform.Find("Icon")?.GetComponent<UnityEngine.UI.Image>()?.sprite is { } sp && sp.name.StartsWith(icon))
                    return (RectTransform)b.transform;
            return null;
        };

        static RectTransform FindDrop()
        {
            foreach (var b in Buttons())
                foreach (var c in b.GetComponents<MonoBehaviour>())
                    if (c.GetType().Name == "GemDropTarget") return (RectTransform)b.transform;
            return null;
        }

        IEnumerator Steps(params object[] steps)
        {
            foreach (var s in steps)
            {
                if (s is System.Func<RectTransform> f) yield return Click(f);
                else if (s is IEnumerator e) yield return e;
            }
        }

        static IEnumerator Wait(float s) { yield return new WaitForSeconds(s); }

        /// <summary>Glides the cursor onto the element, lets it hover a moment, clicks.</summary>
        IEnumerator Click(System.Func<RectTransform> find, bool right = false)
        {
            var rt = find();
            if (rt == null) { Debug.LogWarning("[Trailer] nothing to click"); yield break; }
            pilot.MouseTo(ScreenOf(rt));
            yield return new WaitForSeconds(0.32f);
            rt = find();
            if (rt == null) yield break;
            pilot.MouseTo(ScreenOf(rt), true);
            yield return null;
            if (right) pilot.RightClick(); else pilot.Click();
            yield return new WaitForSeconds(0.28f);
        }

        IEnumerator Drag(System.Func<RectTransform> from, System.Func<RectTransform> to)
        {
            var a = from();
            if (a == null) { Debug.LogWarning("[Trailer] nothing to drag"); yield break; }
            pilot.MouseTo(ScreenOf(a));
            yield return new WaitForSeconds(0.35f);
            pilot.LeftButton(true);
            yield return new WaitForSeconds(0.12f);
            var b = to();
            if (b != null) pilot.MouseTo(ScreenOf(b));
            yield return new WaitForSeconds(0.5f);
            if (b != null) pilot.MouseTo(ScreenOf(b), true);
            yield return null;
            pilot.LeftButton(false);
            yield return new WaitForSeconds(0.3f);
        }
    }
}
#endif
