using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Player
{
    public enum Potion { Heal, Mana, Rage, Stoneskin, Swift, Regen }

    /// <summary>
    /// The potion belt (keys 1-6): healing and mana flasks for the moment, and four elixirs that last a while
    /// (Rage: damage, Stoneskin: less damage taken, Swift: movement and attack speed, Renewal: health over
    /// time). Each potion has its own cooldown. Counts are saved; the Merchant sells them, monsters rarely drop
    /// them (see <see cref="MaybeDrop"/>). Prices and strengths: Docs/Darkrise.md, "Potions".
    /// </summary>
    public class PotionBelt : MonoBehaviour, IStatusSource
    {
        public struct Info
        {
            public string name, icon, buff, desc;
            public float cooldown, duration;
            public int stack;
        }

        public static readonly Info[] All =
        {
            new() { name = "Healing Draught", icon = "p_heal", cooldown = 12f, stack = 10, desc = "Restores 35% of maximum health at once." },
            new() { name = "Mana Flask", icon = "p_mana", cooldown = 12f, stack = 10, desc = "Restores 60% of maximum mana at once." },
            new() { name = "Elixir of Rage", icon = "p_rage", buff = "s_rage", cooldown = 60f, duration = 20f, stack = 5, desc = "+25% damage for 20 s." },
            new() { name = "Stoneskin Tonic", icon = "p_stoneskin", buff = "s_stoneskin", cooldown = 60f, duration = 20f, stack = 5, desc = "Takes 25% less damage for 20 s." },
            new() { name = "Quicksilver", icon = "p_swift", buff = "s_swift", cooldown = 60f, duration = 15f, stack = 5, desc = "+25% movement and +15% attack speed for 15 s." },
            new() { name = "Elixir of Renewal", icon = "p_regen", buff = "s_regen", cooldown = 45f, duration = 15f, stack = 5, desc = "Restores 4% of maximum health every second for 15 s." },
        };
        public const int Count = 6;

        // ---------------------------------------------------------------- saved counts and prices

        static string Key(Potion p) => "uncrowned.potion." + p.ToString().ToLowerInvariant();
        public static int Have(Potion p) => PlayerPrefs.GetInt(Key(p), p == Potion.Heal ? 3 : 0);
        static void Set(Potion p, int n) { PlayerPrefs.SetInt(Key(p), Mathf.Clamp(n, 0, All[(int)p].stack)); PlayerPrefs.Save(); }

        /// <summary>Gold at the Merchant: flasks follow the hero's level (they heal a share of a growing pool).</summary>
        public static int Price(Potion p)
        {
            int lvl = HeroProgress.Level;
            return p switch
            {
                Potion.Heal => Mathf.RoundToInt(8 + 1.5f * lvl),
                Potion.Mana => Mathf.RoundToInt(6 + 1.2f * lvl),
                _ => Mathf.RoundToInt(30 + 5f * lvl),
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
            if (GameState.Gold < price) return "Not enough gold";
            GameState.Gold -= price;
            Add(p);
            return $"Bought {info.name} ({Have(p)}/{info.stack})";
        }

        // ---------------------------------------------------------------- drops

        /// <summary>
        /// A dead monster sometimes leaves a potion (walked over to pick up): flasks from 3% of monsters, 25% of
        /// elites and every boss; elixirs from elites (8%) and bosses (40%).
        /// </summary>
        public static void MaybeDrop(Enemies.EnemyKind kind, bool elite, Vector2 pos)
        {
            bool boss = kind == Enemies.EnemyKind.Boss;
            float flask = boss ? 1f : elite ? 0.25f : kind == Enemies.EnemyKind.Brute ? 0.05f : 0.03f;
            float elixir = boss ? 0.4f : elite ? 0.08f : 0.004f;
            if (Random.value < flask) Items.ItemDrop.SpawnResource(DropId(Random.value < 0.6f ? Potion.Heal : Potion.Mana), pos);
            if (Random.value < elixir) Items.ItemDrop.SpawnResource(DropId((Potion)Random.Range(2, Count)), pos);
        }

        public const string DropPrefix = "potion_";
        public static string DropId(Potion p) => DropPrefix + (int)p;
        public static bool IsDrop(string id, out Potion p)
        {
            p = Potion.Heal;
            if (id == null || !id.StartsWith(DropPrefix)) return false;
            p = (Potion)int.Parse(id.Substring(DropPrefix.Length));
            return true;
        }

        // ---------------------------------------------------------------- the live belt on the hero

        public static PotionBelt Live { get; private set; }

        readonly float[] cooldown = new float[Count];
        readonly float[] buffLeft = new float[Count];
        Health hp;
        Mana mana;
        PlayerController pc;
        float fx, regenTick;

        public float DamageMult => buffLeft[(int)Potion.Rage] > 0 ? 1.25f : 1f;
        public float DamageTakenMult => buffLeft[(int)Potion.Stoneskin] > 0 ? 0.75f : 1f;
        public float AttackSpeedMult => buffLeft[(int)Potion.Swift] > 0 ? 1.15f : 1f;
        public float MoveMult => buffLeft[(int)Potion.Swift] > 0 ? 1.25f : 1f;

        public float CooldownFraction(Potion p) => All[(int)p].cooldown > 0 ? Mathf.Clamp01(cooldown[(int)p] / All[(int)p].cooldown) : 0f;
        public float CooldownLeft(Potion p) => cooldown[(int)p];

        void Awake()
        {
            Live = this;
            hp = GetComponent<Health>();
            mana = GetComponent<Mana>();
            pc = GetComponent<PlayerController>();
        }

        void OnDestroy() { if (Live == this) Live = null; }

        public void CollectStatus(List<StatusEntry> into)
        {
            for (int i = 2; i < Count; i++)
                if (buffLeft[i] > 0) into.Add(new StatusEntry { icon = All[i].buff, name = All[i].name, left = buffLeft[i], total = All[i].duration });
        }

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
            switch (p)
            {
                case Potion.Heal: hp.Heal(hp.max * 0.35f); break;
                case Potion.Mana: mana.Restore(mana.max * 0.6f); break;
                default: buffLeft[i] = All[i].duration; break;
            }
            var c = Tint(p);
            for (int k = 0; k < 10; k++)
                FadeAndDie.Spawn(SpriteFactory.Circle, new Color(c.r, c.g, c.b, 0.8f),
                    (Vector2)transform.position + new Vector2(Random.Range(-0.5f, 0.5f), Random.Range(-0.8f, 0.6f)), 0f, 0.14f, 0.6f, 0.3f, 12);
            return true;
        }

        public static Color Tint(Potion p) => p switch
        {
            Potion.Heal => new Color(1f, 0.35f, 0.35f),
            Potion.Mana => new Color(0.4f, 0.6f, 1f),
            Potion.Rage => new Color(1f, 0.55f, 0.2f),
            Potion.Stoneskin => new Color(0.75f, 0.7f, 0.6f),
            Potion.Swift => new Color(0.5f, 1f, 0.85f),
            _ => new Color(0.5f, 1f, 0.5f),
        };

        void Update()
        {
            float dt = Time.deltaTime;
            for (int i = 0; i < Count; i++)
            {
                if (cooldown[i] > 0) cooldown[i] -= dt;
                if (buffLeft[i] > 0) buffLeft[i] -= dt;
            }
            if (hp.IsDead) System.Array.Clear(buffLeft, 0, Count);
            if (pc != null) pc.PotionSpeed = MoveMult;

            var kb = UnityEngine.InputSystem.Keyboard.current;
            if (kb != null && !UI.GameMenus.AnyOpen)
            {
                if (kb.digit1Key.wasPressedThisFrame) Drink(Potion.Heal);
                if (kb.digit2Key.wasPressedThisFrame) Drink(Potion.Mana);
                if (kb.digit3Key.wasPressedThisFrame) Drink(Potion.Rage);
                if (kb.digit4Key.wasPressedThisFrame) Drink(Potion.Stoneskin);
                if (kb.digit5Key.wasPressedThisFrame) Drink(Potion.Swift);
                if (kb.digit6Key.wasPressedThisFrame) Drink(Potion.Regen);
            }

            if (buffLeft[(int)Potion.Regen] > 0 && (regenTick -= dt) <= 0)
            {
                regenTick = 1f;
                hp.Heal(hp.max * 0.04f);
            }

            if ((fx -= dt) > 0) return;
            fx = 0.2f;
            for (int i = 2; i < Count; i++)
            {
                if (buffLeft[i] <= 0) continue;
                var c = Tint((Potion)i);
                FadeAndDie.Spawn(SpriteFactory.Square, new Color(c.r, c.g, c.b, 0.7f),
                    (Vector2)transform.position + new Vector2(Random.Range(-0.45f, 0.45f), Random.Range(-0.8f, 0.5f)), 45f, 0.07f, 0.5f, 1.2f, 12);
            }
        }
    }
}
