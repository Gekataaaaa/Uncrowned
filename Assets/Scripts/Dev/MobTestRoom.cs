using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using Uncrowned.Enemies;
using Uncrowned.Player;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Uncrowned.Dev
{
    /// <summary>
    /// Test room for mob and boss animations (Assets/Scenes/MobTest.unity, Docs/MobTestRoom.md): a flat floor between
    /// two walls on a zone's backdrop, the real knight (immortal, every hit deals 1), and a panel (F1) that calls any
    /// mob or boss with 20 HP by default. Kills give no XP, gold or loot, so the save is not touched by the fights.
    /// From the Unity CLI while in Play: <c>Uncrowned.Dev.MobTestRoom.Spawn("hollow_crawler")</c>.
    /// </summary>
    public class MobTestRoom : MonoBehaviour
    {
        public static readonly string[] Mobs =
        {
            "hollow_crawler", "gloomling", "chainbound_ghoul", "despair_wisp", "weeping_sentinel", "tear_leech", "murmur_moth", "drowned_mourner",
            "shrieker", "echo_bat", "echo_shade", "bridge_hanged", "turnkey", "brander", "escaped_prisoner", "brazier_imp", "living_cage", "eye_courtier", "lidless_eye", "spine_crawler", "tear_bearer",
            "cinder_wolf", "ash_wraith", "scorched_deserter", "smoulder_spore", "hollow_legionnaire", "trench_rat", "carrion_crow",
            "royal_halberdier", "gilded_hound", "watcher_sigil", "eye_zealot",
            "abyssal_hulk", "mother_brood", "abyss_bellringer", "living_cage", "eye_hoarder", "rampart_brute", "ember_treant", "bastion_knight",
        };
        public static readonly string[] Bosses =
        {
            "grave_gnawer", "mother_of_murmurs", "echo_wyrm", "the_jailer", "eyeless_sovereign",
            "ashen_stag", "iron_marshal", "ser_halvard", "high_seer", "king_aurelian",
        };
        static readonly HashSet<string> Brutes = new() { "abyssal_hulk", "mother_brood", "abyss_bellringer", "living_cage", "eye_hoarder", "rampart_brute", "ember_treant", "bastion_knight" };
        static readonly string[] Zones =
        {
            "1-1_PitOfExiles", "1-2_WeepingHollows", "1-3_ChasmOfEchoes", "1-4_JailersDescent", "1-5_HallOfEyes",
            "2-1_AshenWilds", "2-2_ShatteredMarch", "3-1_GildedGate", "3-2_CathedralOfTheEye", "3-3_RoyalHalls",
        };

        const float Wall = 13f;
        public static MobTestRoom Instance { get; private set; }

        public float mobHealth = 20f;
        public float heroDamage = 1f;
        public bool standStill;   // spawned mobs do not notice the hero (idle); hitting one wakes it up

        Health hero;
        Transform backdrop, ground;
        string zone = Zones[0];
        int tab;                  // 0 mobs, 1 bosses
        bool panel = true;
        string hpText = "20";
        Vector2 scroll;
        readonly List<Enemy> spawned = new();

        void Awake()
        {
            Instance = this;
            Physics2D.IgnoreLayerCollision(Arena.CharacterLayer, Arena.CharacterLayer, true);
            Time.timeScale = 1f;
            Arena.MinX = -Wall;
            Arena.MaxX = Wall;
            Enemy.NoRewards = true;
            WarriorCombat.TestDamage = heroDamage;

            var player = PlayerFactory.Create(new Vector2(-5f, 1.5f), withCombat: true);
            hero = player.GetComponent<Health>();
            HeroStats.Current.ApplyTo(player);
            LevelHero.Player = hero;
            hero.preventDeath = _ => true;   // immortal: he still flinches, his health is topped up below

            LevelKit.SetupCamera(LevelKit.Abyss, player.transform);
            LevelKit.EnsureGlobalLight();
            new GameObject("GameFeel").AddComponent<GameFeel>();

            // the floor (top at y = 0) and two walls; the visible ground is the zone's tile
            Solid("Floor", new Vector2(0, -2f), new Vector2(Wall * 2 + 8, 4f));
            Solid("Wall L", new Vector2(-Wall - 1f, 4f), new Vector2(2f, 12f));
            Solid("Wall R", new Vector2(Wall + 1f, 4f), new Vector2(2f, 12f));
            SetZone(zone);
        }

        void OnDestroy()
        {
            Enemy.NoRewards = false;
            WarriorCombat.TestDamage = 0f;
            if (Instance == this) Instance = null;
        }

        static void Solid(string name, Vector2 pos, Vector2 size)
        {
            var go = new GameObject(name) { layer = 0 };
            go.transform.position = pos;
            var c = go.AddComponent<BoxCollider2D>();
            c.size = size;
            c.sharedMaterial = LevelKit.Slippery;
        }

        void SetZone(string z)
        {
            zone = z;
            if (backdrop != null) Destroy(backdrop.gameObject);
            if (ground != null) Destroy(ground.gameObject);
            backdrop = ArtKit.Backdrop("Backgrounds/" + z, Camera.main);
            ground = new GameObject("Ground art").transform;
            ArtKit.GroundStrip(ground, "Backgrounds/" + z + "/ground_tile", -Wall - 6f, Wall + 6f);
        }

        /// <summary>Calls a mob or boss a few steps in front of the hero. hp &lt;= 0: the room's default (20).</summary>
        public static Enemy Spawn(string look, float hp = 0f)
        {
            var room = Instance;
            if (room == null) { Debug.LogWarning("MobTestRoom: open Assets/Scenes/MobTest.unity and press Play"); return null; }
            var kind = System.Array.IndexOf(Bosses, look) >= 0 ? EnemyKind.Boss : Brutes.Contains(look) ? EnemyKind.Brute : EnemyKind.Grunt;
            bool flies = StageTheme.Flies(look);
            float x = Mathf.Clamp(room.hero.transform.position.x + 6f, -Wall + 2f, Wall - 2f);
            var e = Enemy.Create(kind, new Vector2(x, flies ? 2.4f : 1.5f), room.hero, look, flies);
            e.Health.SetMax(hp > 0 ? hp : room.mobHealth);
            if (room.standStill) e.aggroRange = 0f;
            room.spawned.Add(e);
            return e;
        }

        /// <summary>Removes every mob and boss in the room.</summary>
        public static void Clear()
        {
            foreach (var e in FindObjectsByType<Enemy>()) Destroy(e.gameObject);
            Instance?.spawned.Clear();
        }

        /// <summary>Hits every mob for `amount` (the hit animation), or kills them (the death animation).</summary>
        public static void HitAll(float amount)
        {
            foreach (var e in FindObjectsByType<Enemy>())
                if (!e.Health.IsDead) e.Health.TakeDamage(amount);
        }

        public static void KillAll() => HitAll(1e9f);

        void Update()
        {
            if (hero != null && hero.Current < hero.max) hero.Heal(hero.max, silent: true);
            var kb = Keyboard.current;
            if (kb == null) return;
            if (kb.f1Key.wasPressedThisFrame) panel = !panel;
        }

        void OnGUI()
        {
            if (!panel) return;
            float s = Mathf.Max(1f, Screen.height / 720f);
            GUI.matrix = Matrix4x4.Scale(new Vector3(s, s, 1));
            GUILayout.BeginArea(new Rect(8, 8, 300, 700), GUI.skin.box);
            GUILayout.Label("Тестовая комната   (F1 скрыть)");
            tab = GUILayout.Toolbar(tab, new[] { "Мобы", "Боссы" });
            scroll = GUILayout.BeginScrollView(scroll, GUILayout.Height(300));
            foreach (var look in tab == 0 ? Mobs : Bosses)
                if (GUILayout.Button(look)) Spawn(look);
            GUILayout.EndScrollView();

            GUILayout.BeginHorizontal();
            GUILayout.Label("HP нового", GUILayout.Width(80));
            hpText = GUILayout.TextField(hpText, GUILayout.Width(60));
            if (float.TryParse(hpText, out var v) && v > 0) mobHealth = v;
            GUILayout.EndHorizontal();
            standStill = GUILayout.Toggle(standStill, "Новые стоят на месте (idle)");

            GUILayout.BeginHorizontal();
            if (GUILayout.Button("Удар 1")) HitAll(1f);
            if (GUILayout.Button("Убить")) KillAll();
            if (GUILayout.Button("Убрать")) Clear();
            GUILayout.EndHorizontal();

            GUILayout.Label($"Скорость игры: {Time.timeScale:0.##}");
            GUILayout.BeginHorizontal();
            foreach (var t in new[] { 1f, 0.5f, 0.25f, 0.1f })
                if (GUILayout.Button(t.ToString("0.##"))) Time.timeScale = t;
            GUILayout.EndHorizontal();

            GUILayout.Label("Фон зоны: " + zone);
            GUILayout.BeginHorizontal();
            for (int i = 0; i < Zones.Length; i++)
            {
                if (GUILayout.Button(Zones[i].Substring(0, 3))) SetZone(Zones[i]);
                if (i == 4) { GUILayout.EndHorizontal(); GUILayout.BeginHorizontal(); }
            }
            GUILayout.EndHorizontal();
            GUILayout.EndArea();
        }
    }
}
