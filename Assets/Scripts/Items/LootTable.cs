using System.Collections.Generic;
using System.Text;
using Uncrowned.Core;
using Uncrowned.Player;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>Who dropped it: sets the chance to drop at all and how good the quality can be.</summary>
    public enum DropSource { Monster, Brute, Elite, Boss, Chest, SecretChest }

    /// <summary>
    /// What a location drops and how items are made. Monster level and item level grow with the location's
    /// power tier (level 1..150), the item level stops at the hero's; every zone drops two kinds of gear more often; every boss has its own
    /// unique. The world map shows all of this before the player goes in (Preview).
    /// </summary>
    public static class LootTable
    {
        /// <summary>Monster level of a power tier (WorldMapData.PowerTier): tiers 0..99 are levels 1..100, then two tiers a level up to 150.</summary>
        public static int MonsterLevel(int tier) => Mathf.Clamp(tier < 100 ? 1 + tier : 101 + (tier - 100) / 2, 1, Player.HeroProgress.MaxLevel);

        /// <summary>Level of what drops in a location: its monsters', but never above the hero's own.</summary>
        public static int DropLevel(int tier) => Mathf.Min(MonsterLevel(tier), HeroProgress.Level);

        public const float BossUniqueChance = 0.06f;

        /// <summary>Chance to drop anything; each difficulty step adds to it (Balance, "drop chances"), and the map's first
        /// locations (worldTier = WorldMapData.Tier, 0-based) add Balance.EarlyDropMult, and Balance.DressDropChance while a slot is empty.</summary>
        public static float DropChance(DropSource s, int worldTier = int.MaxValue) => Mathf.Max(
            worldTier < Balance.EarlyDropLocations && EmptySlots().Count > 0 ? Balance.DressDropChance : 0f, Mathf.Min(1f, DifficultyDrop
            * (worldTier < Balance.EarlyDropLocations ? Balance.EarlyDropMult : 1f) * s switch
        {
            DropSource.Monster => Balance.DropMonster,
            DropSource.Brute => Balance.DropBrute,
            DropSource.Elite => Balance.DropElite,
            DropSource.Chest => Balance.DropChest,
            _ => 1f,
        }));

        /// <summary>Slots the hero has nothing for: not worn, not in the bag, not lying in the location.</summary>
        static List<Slot> EmptySlots()
        {
            var empty = new List<Slot>((Slot[])System.Enum.GetValues(typeof(Slot)));
            foreach (var it in Inventory.AllEquipped) empty.Remove(it.slot);
            foreach (var it in Inventory.Bag) empty.Remove(it.slot);
            if (empty.Count > 0)
                foreach (var d in Object.FindObjectsByType<ItemDrop>())
                    if (d.IsGear) empty.Remove(d.item.slot);
            return empty;
        }

        static float DifficultyDrop => Balance.Reward;

        static int DropCount(DropSource s, System.Random rng) => s switch
        {
            DropSource.Boss => 2 + rng.Next(0, 2),
            _ => 1,
        };

        /// <summary>Weights of Common..Unique for this source, location tier and magic find.</summary>
        public static float[] RarityWeights(DropSource s, int tier, float magicFind)
        {
            // Deeper locations drop fewer Commons and Rares and more of the rest (Balance.RarityFirst / RarityLast),
            // from the map's first location (level 1) to its last (level 150).
            float k = Mathf.Clamp01((MonsterLevel(tier) - 1f) / (HeroProgress.MaxLevel - 1f));
            var w = new float[Balance.RarityFirst.Length];
            for (int r = 0; r < w.Length; r++) w[r] = Mathf.Lerp(Balance.RarityFirst[r], Balance.RarityLast[r], k);
            float better = (1f + magicFind / 100f) * s switch
            {
                DropSource.Elite => 2.5f,
                DropSource.Boss => 6f,
                DropSource.SecretChest => 3f,
                DropSource.Chest => 1.5f,
                _ => 1f,
            };
            better *= Balance.Reward;   // the difficulty raises the better qualities as much as the drop chances
            for (int r = 1; r < w.Length; r++) w[r] *= better;
            if (s == DropSource.Boss) { w[0] = 0; w[1] = 0; }   // bosses drop Rare or better
            return w;
        }

        // Two kinds of gear each zone drops three times as often.
        static readonly Dictionary<string, Slot[]> Featured = new()
        {
            ["1-1"] = new[] { Slot.Weapon, Slot.Boots }, ["1-2"] = new[] { Slot.Helmet, Slot.Amulet },
            ["1-3"] = new[] { Slot.Ring, Slot.Gloves }, ["1-4"] = new[] { Slot.Armor, Slot.Gloves },
            ["1-5"] = new[] { Slot.Ring, Slot.Amulet }, ["2-1"] = new[] { Slot.Weapon, Slot.Gloves },
            ["2-2"] = new[] { Slot.Armor, Slot.Helmet }, ["3-1"] = new[] { Slot.Weapon, Slot.Armor },
            ["3-2"] = new[] { Slot.Amulet, Slot.Helmet }, ["etheraion"] = new[] { Slot.Ring, Slot.Weapon },
        };

        // ---------------------------------------------------------------- rolling

        /// <summary>What this source drops, already rolled: none, one or several items.</summary>
        public static List<Item> Roll(DropSource source, string zone, int locationIndex, float magicFind, System.Random rng)
        {
            var list = new List<Item>();
            if (rng.NextDouble() > DropChance(source, WorldMapData.Tier(zone, locationIndex))) return list;
            var empty = WorldMapData.Tier(zone, locationIndex) < Balance.EarlyDropLocations ? EmptySlots() : new List<Slot>();
            int tier = WorldMapData.PowerTier(zone, locationIndex);
            int level = DropLevel(tier);
            int n = DropCount(source, rng);
            for (int i = 0; i < n; i++)
            {
                var own = ItemCatalog.BossUnique(zone);
                if (source == DropSource.Boss && i == 0 && own != null && rng.NextDouble() < BossUniqueChance)
                {
                    list.Add(ItemGen.MakeUnique(own, level, rng));
                    continue;
                }
                var rarity = (Rarity)Pick(RarityWeights(source, tier, magicFind), rng);
                var slot = empty.Count > 0 ? empty[rng.Next(empty.Count)] : PickSlot(zone, rng);
                if (rarity == Rarity.Unique)
                {
                    var u = PickUnique(slot, level, rng);
                    if (u != null) { list.Add(ItemGen.MakeUnique(u, level, rng)); continue; }
                    rarity = Rarity.Legendary;
                }
                var item = ItemGen.Make(slot, rarity, level, rng);
                item.prefix = ItemPrefixes.Roll(rarity, rng);
                list.Add(item);
            }
            return list;
        }

        public static List<UniqueDef> UniquesAt(int level) =>
            ItemCatalog.Uniques.FindAll(u => u.bossZone == null && u.minLevel <= level);

        static UniqueDef PickUnique(Slot slot, int level, System.Random rng)
        {
            var pool = UniquesAt(level).FindAll(u => u.slot == slot);
            if (pool.Count == 0) pool = UniquesAt(level);
            return pool.Count == 0 ? null : pool[rng.Next(pool.Count)];
        }

        public static int Pick(float[] weights, System.Random rng)
        {
            float total = 0;
            foreach (var w in weights) total += w;
            float r = (float)rng.NextDouble() * total;
            for (int i = 0; i < weights.Length; i++) { r -= weights[i]; if (r <= 0) return i; }
            return weights.Length - 1;
        }

        static Slot PickSlot(string zone, System.Random rng)
        {
            var slots = (Slot[])System.Enum.GetValues(typeof(Slot));
            var w = new float[slots.Length];
            Featured.TryGetValue(zone, out var feat);
            for (int i = 0; i < slots.Length; i++) w[i] = feat != null && System.Array.IndexOf(feat, slots[i]) >= 0 ? 3f : 1f;
            return slots[Pick(w, rng)];
        }

        // ---------------------------------------------------------------- preview on the world map

        static string Plural(string s) => s.EndsWith("s") ? s : s + "s";

        /// <summary>For the map card, in two short lines: item level and drop chances, then the share of each quality.</summary>
        public static string Summary(string zone, int index)
        {
            int tier = WorldMapData.PowerTier(zone, index), world = WorldMapData.Tier(zone, index);
            bool boss = WorldMapData.IsBossLocation(index);
            if (boss && zone == ItemCatalog.CrownZone)   // the king drops his crown and nothing else (Enemy.OnDied)
                return ItemDrop.CrownTaken ? "Already yours. The king has nothing more to give." : "The king drops nothing else.";
            var sb = new StringBuilder($"<color=#94aab4>Item level {DropLevel(tier)}  |  drops: monster {DropChance(DropSource.Monster, world) * 100:0.#}%, elite {DropChance(DropSource.Elite, world) * 100:0}%{(boss ? ", boss 2-3 items" : "")}</color>\n");
            var w = RarityWeights(boss ? DropSource.Boss : DropSource.Monster, tier, HeroStats.Current.magicFind);
            float total = 0;
            foreach (var x in w) total += x;
            for (int r = 0; r < w.Length; r++)
            {
                if (w[r] <= 0) continue;
                float pct = w[r] / total * 100f;
                sb.Append($"<color={Item.Hex((Rarity)r)}>{Item.RarityName((Rarity)r)} {(pct >= 1 ? pct.ToString("0") : pct.ToString("0.0#"))}%</color>  ");
            }
            return sb.ToString().TrimEnd();
        }

        /// <summary>Everything the location drops, for the cells of the map card, from the rarest to the most
        /// common: uniques (the boss's own and its relic first in a lair), the abyss key, tomes, gems, gear (the two kinds the
        /// zone drops most go first), flasks, the zone's material.</summary>
        public static List<(string icon, string name, Color color)> Drops(string zone, int index)
        {
            var list = new List<(string, string, Color)>();
            bool boss = WorldMapData.IsBossLocation(index);
            var unique = Item.RarityColor(Rarity.Unique);
            if (boss && zone == ItemCatalog.CrownZone)
            {
                list.Add((ItemCatalog.CrownIcon, ItemCatalog.Crown.name, unique));
                return list;
            }
            int level = DropLevel(WorldMapData.PowerTier(zone, index));
            string Icon(Slot slot, int variant) => $"Items/{slot.ToString().ToLowerInvariant()}_{variant}_{ItemGen.TierFor(level)}";
            void Gear(Slot slot, Color color)
            {
                var kinds = ItemCatalog.BasesFor(slot).FindAll(b => b.minLevel <= level);
                if (kinds.Count > 0) list.Add((Icon(slot, kinds[index % kinds.Count].variant), Plural(Item.SlotName(slot)), color));
            }
            void Resource(string id, Color color) => list.Add((Crafting.Icon(id), Crafting.Name(id), color));
            var plain = new Color(0.6f, 0.66f, 0.7f);
            var keyColor = new Color(0.75f, 0.42f, 1f);
            Featured.TryGetValue(zone, out var feat);
            var own = boss ? ItemCatalog.BossUnique(zone) : null;
            if (own == null)
            {
                var pool = UniquesAt(level);
                var fav = feat == null ? pool : pool.FindAll(u => System.Array.IndexOf(feat, u.slot) >= 0);
                if (fav.Count > 0) pool = fav;
                if (pool.Count > 0) own = pool[index % pool.Count];
            }
            if (own != null) list.Add((Icon(own.slot, own.variant), own.name, unique));
            if (boss) Resource(Crafting.Relic(zone), unique);
            foreach (var u in UniquesAt(level))
                if (u != own) list.Add((Icon(u.slot, u.variant), u.name, unique));
            Resource(GameState.KeyId, keyColor);
            for (int t = 2; t >= 0; t--) Resource(SkillBooks.TomeId(t), Item.RarityColor(Rarity.Rare));
            list.Add((Gems.Icon(new GemStone((GemKind)(index % System.Enum.GetValues(typeof(GemKind)).Length), 1)), "Gems", Item.RarityColor(Rarity.Magic)));
            if (feat != null)
                foreach (var slot in feat) Gear(slot, new Color(0.62f, 0.78f, 0.83f));
            foreach (Slot slot in System.Enum.GetValues(typeof(Slot)))
                if (feat == null || System.Array.IndexOf(feat, slot) < 0) Gear(slot, plain);
            for (int i = 0; i < PotionBelt.Count; i++) Resource(PotionBelt.DropId((Potion)i), new Color(0.61f, 0.91f, 0.61f));
            Resource(Crafting.Mat(zone), plain);
            return list;
        }
    }

    /// <summary>Builds items: a kind (ItemCatalog base) by slot and level, its stats, random extra stats by quality, a name.</summary>
    public static class ItemGen
    {
        static readonly Dictionary<Stat, (string adj, string of)> Words = new()
        {
            [Stat.Damage] = ("Brutal", "Slaughter"), [Stat.DamagePct] = ("Vicious", "Ruin"),
            [Stat.Health] = ("Sturdy", "the Bear"), [Stat.HealthPct] = ("Hale", "Vigor"),
            [Stat.Armor] = ("Warded", "the Wall"), [Stat.CritChance] = ("Keen", "Precision"),
            [Stat.CritDamage] = ("Savage", "Carnage"), [Stat.AttackSpeed] = ("Quick", "Fury"),
            [Stat.MoveSpeed] = ("Fleet", "the Wind"), [Stat.Lifesteal] = ("Thirsting", "the Leech"),
            [Stat.ManaRegen] = ("Mystic", "Clarity"), [Stat.CooldownReduction] = ("Tireless", "Haste"),
            [Stat.GoldFind] = ("Gilded", "Greed"), [Stat.MagicFind] = ("Fortunate", "Fortune"),
            [Stat.SkillDamage] = ("Masterful", "Mastery"), [Stat.BasicDamage] = ("Honed", "the Blade"),
            [Stat.EliteDamage] = ("Slayer's", "the Hunt"), [Stat.BossDamage] = ("Regicide", "Kings"),
            [Stat.AreaRadius] = ("Sweeping", "Reach"), [Stat.HealthRegen] = ("Mending", "Renewal"),
            [Stat.LifeOnKill] = ("Ravenous", "Feasting"), [Stat.DodgeChance] = ("Elusive", "Shadows"),
            [Stat.BlockChance] = ("Stalwart", "the Shield"), [Stat.DamageReduction] = ("Unyielding", "Iron"),
            [Stat.FireResist] = ("Ashproof", "Embers"), [Stat.FrostResist] = ("Rimeproof", "Winter"),
            [Stat.PoisonResist] = ("Pure", "the Antidote"), [Stat.ManaMax] = ("Deep", "the Well"),
            [Stat.ManaCostReduction] = ("Frugal", "Thrift"), [Stat.XpBonus] = ("Learned", "Wisdom"),
            [Stat.PickupRadius] = ("Grasping", "Gathering"),
        };
        static readonly string[] LegendaryWords = { "Ancient", "Abyssal", "Exalted", "Forsaken", "Sovereign", "Eternal" };

        static readonly System.Random SocketRng = new();

        public static int TierFor(int level) => level < 14 ? 0 : level < 32 ? 1 : 2;

        static Stat MainStat(Slot s) => s switch
        {
            Slot.Weapon => Stat.Damage,
            Slot.Helmet => Stat.Health,
            Slot.Armor => Stat.Armor,
            Slot.Gloves => Stat.Armor,
            Slot.Boots => Stat.MoveSpeed,
            Slot.Ring => Stat.CritChance,
            _ => Stat.Health,
        };

        /// <summary>
        /// Stat curves run on half the item level (p = level / 2, 0.5..75): percentages end where they did when
        /// levels stopped at 75. Flat damage, health, health regen and life per kill are x10 (Big numbers:
        /// hero and monsters have ten times the health and damage they used to).
        /// </summary>
        const float Big = 10f;

        static float MainValue(Slot s, int level)
        {
            float lvl = level * 0.5f;
            return s switch
            {
                Slot.Weapon => (6 + lvl * 1.6f) * Big,
                Slot.Helmet => (10 + lvl * 4f) * Big,
                Slot.Armor => 6 + lvl * 2.5f,
                Slot.Gloves => 3 + lvl * 1.2f,
                Slot.Boots => 4 + lvl * 0.08f,
                Slot.Ring => 2 + lvl * 0.05f,
                _ => (8 + lvl * 3f) * Big,
            };
        }

        public static float AffixValue(Stat s, int level)
        {
            float lvl = level * 0.5f;
            return s switch
        {
            Stat.Damage => (2 + lvl * 0.6f) * Big,
            Stat.DamagePct => 3 + lvl * 0.15f,
            Stat.Health => (8 + lvl * 3f) * Big,
            Stat.HealthPct => 3 + lvl * 0.12f,
            Stat.Armor => 3 + lvl * 1.5f,
            Stat.CritChance => 1 + lvl * 0.06f,
            Stat.CritDamage => 6 + lvl * 0.4f,
            Stat.AttackSpeed => 3 + lvl * 0.1f,
            Stat.MoveSpeed => 2 + lvl * 0.08f,
            Stat.Lifesteal => 0.5f + lvl * 0.03f,
            Stat.ManaRegen => 0.5f + lvl * 0.05f,
            Stat.CooldownReduction => 2 + lvl * 0.1f,
            Stat.GoldFind => 5 + lvl * 0.4f,
            Stat.MagicFind => 4 + lvl * 0.3f,
            Stat.SkillDamage => 4 + lvl * 0.2f,
            Stat.BasicDamage => 4 + lvl * 0.2f,
            Stat.EliteDamage => 5 + lvl * 0.25f,
            Stat.BossDamage => 5 + lvl * 0.25f,
            Stat.AreaRadius => 3 + lvl * 0.1f,
            Stat.HealthRegen => (0.5f + lvl * 0.2f) * Big,
            Stat.LifeOnKill => (2 + lvl * 1f) * Big,
            Stat.DodgeChance => 1 + lvl * 0.06f,
            Stat.BlockChance => 1.5f + lvl * 0.08f,
            Stat.DamageReduction => 1 + lvl * 0.05f,
            Stat.FireResist or Stat.FrostResist or Stat.PoisonResist => 6 + lvl * 0.4f,
            Stat.ManaMax => 5 + lvl * 0.8f,
            Stat.ManaCostReduction => 2 + lvl * 0.12f,
            Stat.XpBonus => 3 + lvl * 0.15f,
            Stat.EchoStrike => 10 + lvl * 0.2f,
            Stat.AbyssalWard => 8 + lvl * 0.24f,
            Stat.Rebirth => 1f,
            Stat.CrystalFind => 15 + lvl * 0.5f,
            _ => 8 + lvl * 0.5f,   // pickup radius
        };
        }

        /// <summary>Stats only the Crown Shop's relics have: never rolled as random affixes.</summary>
        public static bool IsExclusive(Stat s) => s is Stat.EchoStrike or Stat.AbyssalWard or Stat.Rebirth or Stat.CrystalFind;

        static float Round(Stat s, float v) => s is Stat.Rebirth ? 1f : s is Stat.CritChance or Stat.Lifesteal or Stat.ManaRegen or Stat.HealthRegen or Stat.DodgeChance or Stat.BlockChance or Stat.DamageReduction
            ? Mathf.Round(v * 10) / 10 : Mathf.Round(v);

        /// <summary>Takes an item to another level, every roll as good as it was. Not rounded: single levels would round away to nothing.</summary>
        public static void SetLevel(Item it, int level)
        {
            for (int i = 0; i < it.stats.Count; i++)
            {
                var r = it.stats[i];
                float from = i == 0 && r.stat == MainStat(it.slot) ? MainValue(it.slot, it.level) : AffixValue(r.stat, it.level);
                float to = i == 0 && r.stat == MainStat(it.slot) ? MainValue(it.slot, level) : AffixValue(r.stat, level);
                it.stats[i] = new StatRoll(r.stat, r.stat == Stat.Rebirth ? r.value : r.value * to / from);
            }
            it.level = level;
        }

        /// <summary>The kind: one that has opened by this level, the newest ones more often.</summary>
        static ItemBase PickBase(Slot slot, int level, System.Random rng)
        {
            var open = ItemCatalog.BasesFor(slot).FindAll(b => b.minLevel <= level);
            var w = new float[open.Count];
            for (int i = 0; i < w.Length; i++) w[i] = i >= w.Length - 3 ? 3f : 1f;
            return open[LootTable.Pick(w, rng)];
        }

        static Item Shell(ItemBase b, Rarity rarity, int level)
        {
            var it = new Item
            {
                id = System.Guid.NewGuid().ToString("N"), slot = b.slot, rarity = rarity, level = level,
                variant = b.variant,
                sockets = Gems.RollSockets(rarity, SocketRng),
            };
            float q = 1f + Mathf.Min((int)rarity, 4) * 0.12f;
            var main = MainStat(b.slot);
            it.stats.Add(new StatRoll(main, Round(main, MainValue(b.slot, level) * b.mainMult * q)));
            if (b.hasImplicit) it.stats.Add(new StatRoll(b.implicitStat, Round(b.implicitStat, AffixValue(b.implicitStat, level) * b.implicitMult)));
            return it;
        }

        public static Item Make(Slot slot, Rarity rarity, int level, System.Random rng)
        {
            var b = PickBase(slot, level, rng);
            var item = Shell(b, rarity, level);
            int fixedCount = item.stats.Count;
            var pool = new List<Stat>((Stat[])System.Enum.GetValues(typeof(Stat)));
            foreach (var r in item.stats) pool.Remove(r.stat);
            pool.RemoveAll(IsExclusive);
            for (int i = 0; i < (int)rarity && pool.Count > 0; i++)
            {
                var s = pool[rng.Next(pool.Count)];
                pool.Remove(s);
                float v = AffixValue(s, level) * (0.7f + (float)rng.NextDouble() * 0.45f) * (1f + (int)rarity * 0.08f);
                item.stats.Add(new StatRoll(s, Round(s, v)));
            }
            Stat A(int k) => item.stats[fixedCount + k].stat;
            item.name = rarity switch
            {
                Rarity.Common => b.name,
                Rarity.Magic => $"{b.name} of {Words[A(0)].of}",
                Rarity.Legendary => $"{LegendaryWords[rng.Next(LegendaryWords.Length)]} {b.name} of {Words[A(0)].of}",
                _ => $"{Words[A(0)].adj} {b.name} of {Words[A(1)].of}",
            };
            return item;
        }

        /// <summary>Aurelian's Crown (ItemCatalog.Crown): built at item level -100, no random spread, no sockets.</summary>
        public static Item MakeCrown()
        {
            var u = ItemCatalog.Crown;
            int lvl = ItemCatalog.CrownLevel;
            var it = new Item
            {
                id = System.Guid.NewGuid().ToString("N"), slot = u.slot, rarity = Rarity.Unique, level = lvl,
                variant = u.variant, name = u.name, unique = u.lore,
            };
            var main = MainStat(u.slot);
            it.stats.Add(new StatRoll(main, Round(main, MainValue(u.slot, lvl))));
            foreach (var (stat, mult) in u.stats) it.stats.Add(new StatRoll(stat, Round(stat, AffixValue(stat, lvl) * mult)));
            return it;
        }

        public static Item MakeUnique(UniqueDef u, int level, System.Random rng)
        {
            var b = ItemCatalog.BasesFor(u.slot)[u.variant];
            var item = Shell(b, Rarity.Unique, level);
            item.name = u.name;
            item.unique = u.lore;
            foreach (var (stat, mult) in u.stats)
                item.stats.Add(new StatRoll(stat, Round(stat, AffixValue(stat, level) * mult * (0.95f + (float)rng.NextDouble() * 0.15f))));
            return item;
        }
    }
}
