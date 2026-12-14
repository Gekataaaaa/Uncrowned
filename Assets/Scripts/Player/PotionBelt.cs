using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Player
{
    public enum Potion { Heal, Mana }

    /// <summary>
    /// The potion belt (keys 1-2): a healing flask and a mana flask, each with its own cooldown. Counts are
    /// saved; the Merchant sells them, monsters rarely drop them (see <see cref="MaybeDrop"/>). Prices and
    /// strengths: Docs/Darkrise.md, "Potions".
    /// </summary>
    public class PotionBelt : MonoBehaviour
    {
        public struct Info
        {
            public string name, icon, desc;
            public float cooldown;
            public int stack;
        }

        public static readonly Info[] All =
        {
            new() { name = "Healing Draught", icon = "p_heal", cooldown = 12f, stack = 10, desc = "Restores 35% of maximum health at once." },
            new() { name = "Mana Flask", icon = "p_mana", cooldown = 12f, stack = 10, desc = "Restores 60% of maximum mana at once." },
        };
        public const int Count = 2;

        // ---------------------------------------------------------------- saved counts and prices

        static string Key(Potion p) => Core.SaveSlots.K("uncrowned.potion." + p.ToString().ToLowerInvariant());
        public static int Have(Potion p) => PlayerPrefs.GetInt(Key(p), p == Potion.Heal ? 3 : 0);
        static void Set(Potion p, int n) { PlayerPrefs.SetInt(Key(p), Mathf.Clamp(n, 0, All[(int)p].stack)); }

        /// <summary>Gold at the Merchant: flasks follow the hero's level (they heal a share of a growing pool).</summary>
        public static int Price(Potion p)
        {
            int lvl = HeroProgress.Level;
            return p switch
            {
                Potion.Heal => Mathf.RoundToInt(8 + 1.5f * lvl),
                _ => Mathf.RoundToInt(6 + 1.2f * lvl),
            };
        }

        public static bool Full(Potion p) => Have(p) >= All[(int)p].stack;

        /// <summary>Adds potions found or bought; false when the belt holds no more of that kind.</summary>
        public static bool Add(Potion p, int n = 1)
        {
            if (Full(p)) return false;
            Set(p, Have(p) + n);
            return true;
        }

        public static string Buy(Potion p)
        {
            var info = All[(int)p];
            if (Full(p)) return $"The belt holds only {info.stack} of {info.name}";
            int price = Price(p);
            if (!GameState.Pay(price)) return "Not enough gold";
            Add(p);
            return $"Bought {info.name} ({Have(p)}/{info.stack})";
        }

        // ---------------------------------------------------------------- drops

        /// <summary>
        /// A dead monster sometimes leaves a potion (walked over to pick up): from 3% of monsters, 5% of brutes,
        /// 25% of elites and every boss.
        /// </summary>
        public static void MaybeDrop(Enemies.EnemyKind kind, bool elite, Vector2 pos)
        {
            bool boss = kind == Enemies.EnemyKind.Boss;
            float flask = boss ? 1f : elite ? 0.25f : kind == Enemies.EnemyKind.Brute ? 0.05f : 0.03f;
            if (Random.value < flask) Items.ItemDrop.SpawnResource(DropId(Random.value < 0.6f ? Potion.Heal : Potion.Mana), pos);
        }

        public const string DropPrefix = "potion_";
        public static string DropId(Potion p) => DropPrefix + (int)p;
        public static bool IsDrop(string id, out Potion p)
        {
            p = Potion.Heal;
            if (id == null || !id.StartsWith(DropPrefix)) return false;
            if (!int.TryParse(id.Substring(DropPrefix.Length), out int i) || i < 0 || i >= Count) return false;   // old elixir ids
            p = (Potion)i;
            return true;
        }

        // ---------------------------------------------------------------- the live belt on the hero

        public static PotionBelt Live { get; private set; }

        readonly float[] cooldown = new float[Count];
        Health hp;
        Mana mana;

        public float CooldownFraction(Potion p) => All[(int)p].cooldown > 0 ? Mathf.Clamp01(cooldown[(int)p] / All[(int)p].cooldown) : 0f;
        public float CooldownLeft(Potion p) => cooldown[(int)p];

        void Awake()
        {
            Live = this;
            hp = GetComponent<Health>();
            mana = GetComponent<Mana>();
            foreach (var old in new[] { "rage", "stoneskin", "swift", "regen" }) PlayerPrefs.DeleteKey(Core.SaveSlots.K("uncrowned.potion." + old));   // removed elixirs in old saves
        }

        void OnDestroy() { if (Live == this) Live = null; }

        /// <summary>Drinks one: false (with a hint) when none are left, it is cooling down or would do nothing.</summary>
        public bool Drink(Potion p)
        {
            int i = (int)p;
            if (hp == null || hp.IsDead || Time.timeScale == 0f) return false;
            if (Have(p) <= 0) { UI.Hud.Toast($"No {All[i].name} left - the Merchant sells them"); return false; }
            if (cooldown[i] > 0) return false;
            if (p == Potion.Heal && hp.Current >= hp.max) { UI.Hud.Toast("Health is full"); return false; }
            if (p == Potion.Mana && (mana == null || mana.Current >= mana.max)) { UI.Hud.Toast("Mana is full"); return false; }

            Set(p, Have(p) - 1);
            cooldown[i] = All[i].cooldown;
            if (p == Potion.Heal) hp.Heal(hp.max * 0.35f);
            else mana.Restore(mana.max * 0.6f);
            var c = Tint(p);
            for (int k = 0; k < 10; k++)
                FadeAndDie.Spawn(SpriteFactory.Circle, new Color(c.r, c.g, c.b, 0.8f),
                    (Vector2)transform.position + new Vector2(Random.Range(-0.5f, 0.5f), Random.Range(-0.8f, 0.6f)), 0f, 0.14f, 0.6f, 0.3f, 12);
            return true;
        }

        public static Color Tint(Potion p) => p == Potion.Heal ? new Color(1f, 0.35f, 0.35f) : new Color(0.4f, 0.6f, 1f);

        void Update()
        {
            float dt = Time.deltaTime;
            for (int i = 0; i < Count; i++)
                if (cooldown[i] > 0) cooldown[i] -= dt;

            var kb = UnityEngine.InputSystem.Keyboard.current;
            if (kb != null && !UI.GameMenus.AnyOpen)
            {
                if (kb.digit1Key.wasPressedThisFrame) Drink(Potion.Heal);
                if (kb.digit2Key.wasPressedThisFrame) Drink(Potion.Mana);
            }
        }
    }
}
