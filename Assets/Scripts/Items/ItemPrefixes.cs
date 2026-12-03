using System.Collections.Generic;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>
    /// A word before an item's name that gives one stat and takes another: some drops have one, the Enchanter rolls one onto any. Only the word is saved: its
    /// numbers come from the item level. The enchantment level does not touch them.
    /// </summary>
    public static class ItemPrefixes
    {
        sealed class Def
        {
            public string name;
            public float weight;
            public (Stat stat, float mult)[] stats;   // shares of ItemGen.AffixValue, minus takes away
            public Rarity worst = Rarity.Common, best = Rarity.Legendary;
        }

        static readonly Def[] All =
        {
            new() { name = "Heavy", weight = 10, stats = new[] { (Stat.Armor, 1.3f), (Stat.MoveSpeed, -0.7f) } },
            new() { name = "Swift", weight = 10, stats = new[] { (Stat.AttackSpeed, 1.3f), (Stat.DamagePct, -0.8f) } },
            new() { name = "Cruel", weight = 10, stats = new[] { (Stat.CritDamage, 1.4f), (Stat.CritChance, -0.5f) } },
            new() { name = "Vampiric", weight = 6, stats = new[] { (Stat.Lifesteal, 1f), (Stat.HealthPct, -1f) } },
            new() { name = "Reckless", weight = 10, stats = new[] { (Stat.DamagePct, 1.4f), (Stat.Armor, -1f) } },
            new() { name = "Warden's", weight = 10, stats = new[] { (Stat.BlockChance, 1.3f), (Stat.AttackSpeed, -0.8f) } },
            new() { name = "Sage's", weight = 8, stats = new[] { (Stat.ManaRegen, 1f), (Stat.CooldownReduction, 0.8f), (Stat.BasicDamage, -1.2f) } },
            new() { name = "Lucky", weight = 8, stats = new[] { (Stat.MagicFind, 1.4f), (Stat.DamagePct, -0.7f) } },
            new() { name = "Greedy", weight = 8, stats = new[] { (Stat.GoldFind, 1.8f), (Stat.HealthRegen, -1f) } },
            new() { name = "Cursed", weight = 5, stats = new[] { (Stat.DamagePct, 2.4f), (Stat.HealthPct, -2f) } },
            new() { name = "Royal", weight = 2, worst = Rarity.Rare, stats = new[] { (Stat.DamagePct, 0.8f), (Stat.HealthPct, 0.8f) } },
            new() { name = "Rusty", weight = 14, best = Rarity.Magic, stats = new[] { (Stat.DamagePct, -0.8f) } },
            new() { name = "Cracked", weight = 14, best = Rarity.Magic, stats = new[] { (Stat.Armor, -0.8f) } },
        };

        /// <summary>A random prefix for a dropped item of this quality, or null.</summary>
        public static string Roll(Rarity rarity, System.Random rng)
        {
            if (rarity == Rarity.Unique || rng.NextDouble() > Core.Balance.PrefixChance) return null;
            var w = new float[All.Length];
            for (int i = 0; i < w.Length; i++) w[i] = rarity >= All[i].worst && rarity <= All[i].best ? All[i].weight : 0f;
            return All[LootTable.Pick(w, rng)].name;
        }

        /// <summary>The Enchanter's roll: always a prefix, another than the item has, never one that only takes away.</summary>
        public static string Reroll(Item it, System.Random rng)
        {
            var w = new float[All.Length];
            for (int i = 0; i < w.Length; i++)
            {
                var d = All[i];
                bool gives = System.Array.Exists(d.stats, s => s.mult > 0);
                w[i] = gives && d.name != it.prefix && it.rarity >= d.worst && it.rarity <= d.best ? d.weight : 0f;
            }
            return All[LootTable.Pick(w, rng)].name;
        }

        /// <summary>What the prefix of an item gives and takes; empty without one.</summary>
        public static IEnumerable<StatRoll> Stats(Item it)
        {
            if (string.IsNullOrEmpty(it.prefix)) yield break;
            foreach (var d in All)
                if (d.name == it.prefix)
                    foreach (var (stat, mult) in d.stats)
                        yield return new StatRoll(stat, Mathf.Round(ItemGen.AffixValue(stat, it.level) * mult * 10f) / 10f);
        }
    }
}
