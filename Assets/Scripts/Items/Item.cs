using System;
using System.Collections.Generic;
using UnityEngine;

namespace Uncrowned.Items
{
    public enum Slot { Weapon, Helmet, Armor, Gloves, Boots, Ring, Amulet }

    /// <summary>
    /// Quality. Shown to the player as Common, Rare, Epic, Legendary, Mythic (see <see cref="Item.RarityName"/>):
    /// the code names are the old ones, kept so saves and balance tables stay as they are.
    /// Unique items are named, hand-made ones (ItemCatalog) with fixed stats.
    /// </summary>
    public enum Rarity { Common, Magic, Rare, Epic, Legendary, Unique }

    public enum Stat
    {
        Damage,        // flat weapon damage, adds to every hit
        DamagePct,     // % more damage
        Health,        // flat max health
        HealthPct,
        Armor,         // reduces damage taken
        CritChance,    // %
        CritDamage,    // % on top of the base x1.5
        AttackSpeed,   // %
        MoveSpeed,     // %
        Lifesteal,     // % of damage dealt
        ManaRegen,     // per second
        CooldownReduction, // %
        GoldFind,      // %
        MagicFind,     // % better rarity
        // Offence
        SkillDamage,   // % to Dash, Sweeping Arc, Crown's Judgement
        BasicDamage,   // % to Sword Chain
        EliteDamage,   // % against empowered monsters
        BossDamage,    // % against bosses
        AreaRadius,    // % reach of swings and blasts
        // Defence
        HealthRegen,   // per second
        LifeOnKill,    // flat health per kill
        DodgeChance,   // % to avoid a hit
        BlockChance,   // % to halve a hit
        DamageReduction, // % less damage taken
        FireResist,    // % shorter and weaker burning
        FrostResist,   // % shorter and weaker slows
        PoisonResist,  // % weaker poison
        // Utility
        ManaMax,       // flat
        ManaCostReduction, // %
        XpBonus,       // %
        PickupRadius,  // %
        // Exclusive: only the Crown Shop's relics carry these (never rolled on drops or by the Enchanter).
        EchoStrike,    // % chance a Sword Chain hit strikes twice
        AbyssalWard,   // % of damage taken comes back as mana
        Rebirth,       // once per location, get up for free after a fall
        CrystalFind,   // % more abyss crystals picked up
    }

    /// <summary>One rolled stat on an item.</summary>
    [Serializable]
    public struct StatRoll
    {
        public Stat stat;
        public float value;
        public StatRoll(Stat s, float v) { stat = s; value = v; }
    }

    /// <summary>
    /// A piece of gear: slot, quality, item level (= the level of the monsters that dropped it; the hero needs
    /// that level to wear it), its base stat and the random extra stats its quality allows.
    /// Serializable so the inventory can be saved as JSON.
    /// </summary>
    [Serializable]
    public class Item
    {
        public string id;
        public string name;
        /// <summary>Word before the name with its own pluses and minuses (ItemPrefixes); null or empty for none.</summary>
        public string prefix;
        public Slot slot;
        public Rarity rarity;
        public int level;
        /// <summary>Material of the icon 0..2 (iron, ashen steel, royal gold), from the level it dropped at: the levels the
        /// Blacksmith adds do not change its look.</summary>
        public int Tier => ItemGen.TierFor(level - raised);
        /// <summary>Which of the slot's 8 kinds it is (ItemCatalog base): picks the icon's shape.</summary>
        public int variant;
        public List<StatRoll> stats = new();
        /// <summary>Set on unique items: their line of lore.</summary>
        public string unique;
        /// <summary>Enchantment +0..+10 (the Enchanter): every stat of the item is 8% stronger per level.</summary>
        public int upgrade;
        /// <summary>Levels the Blacksmith added: each makes the next one dearer.</summary>
        public int raised;

        /// <summary>Sockets (0..3) and the gems set in them (Gems.cs).</summary>
        public int sockets;
        public List<GemStone> gems = new();

        public float UpgradeMult => 1f + 0.08f * upgrade;
        public string DisplayName => (upgrade > 0 ? $"+{upgrade} " : "") + (string.IsNullOrEmpty(prefix) ? "" : prefix + " ") + name;

        /// <summary>The hero wears nothing above his own level.</summary>
        public int RequiredLevel => Mathf.Clamp(level, 1, Player.HeroProgress.MaxLevel);
        public string IconPath => ItemCatalog.IsCrown(this) ? ItemCatalog.CrownIcon : $"Items/{slot.ToString().ToLowerInvariant()}_{variant}_{Tier}" + (Look > 0 ? "_" + Look : "");

        /// <summary>Swords and armor come in three looks, told apart by the item's name and the level it dropped at, so an item keeps its look for life. Named uniques keep the first.</summary>
        int Look => (slot is Slot.Weapon or Slot.Armor) && string.IsNullOrEmpty(unique) ? NameHash % 3 : 0;

        int NameHash { get { int h = (level - raised) * 7; foreach (char c in name ?? "") h = (h * 31 + c) & 0xffffff; return h; } }
        public Color Color => RarityColor(rarity);

        public int SellPrice => Mathf.RoundToInt((4 + level * 1.5f) * (1 + (int)rarity * (int)rarity * 0.8f) * (1 + upgrade * 0.25f));

        /// <summary>The quality's name for the player: Common, Rare, Epic, Legendary, Mythic, Unique.</summary>
        public static string RarityName(Rarity r) => r switch
        {
            Rarity.Magic => "Rare",
            Rarity.Rare => "Epic",
            Rarity.Epic => "Legendary",
            Rarity.Legendary => "Mythic",
            Rarity.Unique => "Unique",
            _ => "Common",
        };

        /// <summary>Grey, light blue, violet, yellow; Mythic shifts through the rainbow (read it every frame to see it move).</summary>
        public static Color RarityColor(Rarity r) => r switch
        {
            Rarity.Magic => new Color(0.45f, 0.8f, 1f),
            Rarity.Rare => new Color(0.75f, 0.42f, 1f),
            Rarity.Epic => new Color(1f, 0.86f, 0.3f),
            Rarity.Legendary => Mythic(),
            Rarity.Unique => new Color(0.3f, 0.95f, 0.7f),
            _ => new Color(0.66f, 0.66f, 0.7f),
        };

        /// <summary>The Mythic colour right now: a slow loop through the hues, offset by <paramref name="shift"/> (0..1).</summary>
        public static Color Mythic(float shift = 0f) => Color.HSVToRGB(Mathf.Repeat(Time.unscaledTime * 0.25f + shift, 1f), 0.55f, 1f);

        /// <summary>
        /// Rich-text colour of a quality. Mythic gives <see cref="MythicHex"/>, a placeholder that texts made by
        /// UiKit.Text (MythicShimmer) swap every frame for the current rainbow colour.
        /// </summary>
        public static string Hex(Rarity r) => r == Rarity.Legendary ? MythicHex : "#" + ColorUtility.ToHtmlStringRGB(RarityColor(r));
        public const string MythicHex = "#FE01FE";

        public float Get(Stat s)
        {
            float v = 0;
            foreach (var r in stats) if (r.stat == s) v += r.value * UpgradeMult;
            return v;
        }

        public static string StatText(Stat s, float v) => v < 0 ? "-" + StatText(s, -v).TrimStart('+') : s switch
        {
            Stat.Damage => $"+{UI.UiKit.Num(v)} damage",
            Stat.DamagePct => $"+{v:0}% damage",
            Stat.Health => $"+{UI.UiKit.Num(v)} health",
            Stat.HealthPct => $"+{v:0}% health",
            Stat.Armor => $"+{v:0} armor",
            Stat.CritChance => $"+{v:0.#}% critical chance",
            Stat.CritDamage => $"+{v:0}% critical damage",
            Stat.AttackSpeed => $"+{v:0}% attack speed",
            Stat.MoveSpeed => $"+{v:0}% movement speed",
            Stat.Lifesteal => $"+{v:0.#}% lifesteal",
            Stat.ManaRegen => $"+{v:0.#} mana per second",
            Stat.CooldownReduction => $"-{v:0}% skill cooldowns",
            Stat.GoldFind => $"+{v:0}% gold found",
            Stat.MagicFind => $"+{v:0}% better item quality",
            Stat.SkillDamage => $"+{v:0}% skill damage",
            Stat.BasicDamage => $"+{v:0}% Sword Chain damage",
            Stat.EliteDamage => $"+{v:0}% damage to elites",
            Stat.BossDamage => $"+{v:0}% damage to bosses",
            Stat.AreaRadius => $"+{v:0}% attack reach",
            Stat.HealthRegen => $"+{UI.UiKit.Num(v)} health per second",
            Stat.LifeOnKill => $"+{UI.UiKit.Num(v)} health per kill",
            Stat.DodgeChance => $"+{v:0.#}% dodge chance",
            Stat.BlockChance => $"+{v:0.#}% block chance",
            Stat.DamageReduction => $"-{v:0.#}% damage taken",
            Stat.FireResist => $"+{v:0}% fire resistance",
            Stat.FrostResist => $"+{v:0}% frost resistance",
            Stat.PoisonResist => $"+{v:0}% poison resistance",
            Stat.ManaMax => $"+{v:0} maximum mana",
            Stat.ManaCostReduction => $"-{v:0}% mana cost",
            Stat.XpBonus => $"+{v:0}% experience",
            Stat.PickupRadius => $"+{v:0}% pickup radius",
            Stat.EchoStrike => $"{v:0}% chance a Sword Chain hit strikes twice",
            Stat.AbyssalWard => $"{v:0}% of damage taken returns as mana",
            Stat.Rebirth => "Once per location: rise again for free after a fall",
            Stat.CrystalFind => $"+{v:0}% abyss crystals found",
            _ => s + " " + v,
        };

        /// <summary>The same for a row of the item card: "+333 health" as ("Health", "+333"). A line without a number has no value.</summary>
        public static (string label, string value) StatRow(Stat s, float v)
        {
            string t = StatText(s, v);
            int cut = t.IndexOf(' ');
            if (cut < 0 || !char.IsDigit(t[cut - 1]) && t[cut - 1] != '%' && t[cut - 1] != 'K' && t[cut - 1] != 'M') return (t, "");
            string label = t[(cut + 1)..];
            return (char.ToUpperInvariant(label[0]) + label[1..], t[..cut]);
        }

        /// <summary>The stat's sign in the windows (UiKit.Skin).</summary>
        public static string StatIcon(Stat s) => s switch
        {
            Stat.Health or Stat.HealthPct or Stat.HealthRegen or Stat.LifeOnKill or Stat.Rebirth => "i_health",
            Stat.Armor or Stat.BlockChance or Stat.DamageReduction or Stat.AbyssalWard => "i_armor",
            Stat.CritChance or Stat.CritDamage or Stat.AreaRadius => "i_crit",
            Stat.AttackSpeed => "i_speed",
            Stat.MoveSpeed or Stat.DodgeChance => "i_move",
            Stat.Lifesteal => "i_lifesteal",
            Stat.ManaRegen or Stat.ManaMax or Stat.ManaCostReduction => "i_mana",
            Stat.CooldownReduction => "i_cooldown",
            Stat.GoldFind => "i_goldfind",
            Stat.MagicFind => "i_magicfind",
            Stat.EliteDamage or Stat.BossDamage => "i_skull",
            Stat.FireResist => "s_burn",
            Stat.FrostResist => "s_slow",
            Stat.PoisonResist => "s_poison",
            Stat.XpBonus => "i_xp",
            Stat.PickupRadius => "i_magnet",
            Stat.CrystalFind => "i_crystal",
            _ => "i_damage",
        };

        public static string SlotName(Slot s) => s switch
        {
            Slot.Weapon => "Greatsword",
            Slot.Armor => "Chest Armor",
            _ => s.ToString(),
        };
    }
}
