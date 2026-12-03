using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.Player;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>The town's craftsmen and traders (see ServiceUi for their windows).</summary>
    public enum Service { Forge, Enchanter, Salvage, Shop, Stash, Artisan, Craft }

    /// <summary>
    /// Rules of the town services: the Blacksmith raises an item's level up to the hero's, the Enchanter enchants
    /// it (+1..+10, risky past +5), re-rolls its random stats and rolls its prefix, the scrapper breaks items into abyss crystals, the merchant buys and sells,
    /// the stash keeps items safe. Prices in gold and crystals grow with the item's level and quality.
    /// </summary>
    public static class TownServices
    {
        public const int MaxUpgrade = 10;

        // ---------------------------------------------------------------- blacksmith
        /// <summary>Gold to raise an item by this many levels: every level raised already makes the next one dearer.</summary>
        public static int RaiseGold(Item it, int levels)
        {
            double sum = 0;
            for (int i = 0; i < levels; i++)
                sum += Balance.RaiseGold * (it.level + i + 5) * (1 + (int)it.rarity * 0.3) * System.Math.Pow(Balance.RaiseGrowth, it.raised + i);
            return (int)System.Math.Min(2e9, System.Math.Round(sum));
        }

        /// <summary>Levels the item can still gain: up to the hero's own.</summary>
        public static int RaiseRoom(Item it) => Mathf.Max(0, HeroProgress.Level - it.level);

        public static string Raise(Item it, int levels)
        {
            if (levels <= 0 || levels > RaiseRoom(it)) return "It can't go above your own level";
            if (!Pay(RaiseGold(it, levels), 0)) return "Not enough gold";
            ItemGen.SetLevel(it, it.level + levels);
            it.raised += levels;
            Inventory.Touched();
            return $"{it.DisplayName}: level {it.level}";
        }

        // ---------------------------------------------------------------- enchanter: +1..+10
        public static int UpgradeGold(Item it) => Mathf.RoundToInt(15 * (it.level + 5) * (it.upgrade + 1) * (1 + (int)it.rarity * 0.3f));
        public static int UpgradeCrystals(Item it) => it.upgrade < 4 ? 0 : it.upgrade - 2;
        /// <summary>Sure up to +5, then 80, 65, 50, 35, 25%. A failed try costs the price but never breaks the item.</summary>
        public static float UpgradeChance(Item it) => it.upgrade < 5 ? 1f : new[] { 0.8f, 0.65f, 0.5f, 0.35f, 0.25f }[Mathf.Min(it.upgrade - 5, 4)];

        public static string Upgrade(Item it)
        {
            if (it.upgrade >= MaxUpgrade) return "Already at +10";
            if (!Pay(UpgradeGold(it), UpgradeCrystals(it))) return "Not enough gold or crystals";
            if (Random.value > UpgradeChance(it)) { Inventory.Touched(); return "The enchantment did not hold. Try again."; }
            it.upgrade++;
            Inventory.Touched();
            return $"{it.DisplayName}!";
        }

        // ---------------------------------------------------------------- enchanter: stats and prefix
        public static bool CanEnchant(Item it) => it.rarity >= Rarity.Magic && it.rarity <= Rarity.Legendary;
        public static int EnchantGold(Item it) => 10 * it.level + 20;
        public static int EnchantCrystals(Item it) => 1 + (int)it.rarity;

        /// <summary>Re-rolls the item's random stats (not its main stat, its kind's own stat or a unique's).</summary>
        public static string Enchant(Item it)
        {
            if (!CanEnchant(it)) return "Only Rare to Mythic items can be enchanted";
            if (!Pay(EnchantGold(it), EnchantCrystals(it))) return "Not enough gold or crystals";
            var fresh = ItemGen.Make(it.slot, it.rarity, it.level, new System.Random());
            // Keep this item's kind and fixed stats; take the new random ones.
            var kind = ItemCatalog.BasesFor(it.slot)[it.variant];
            int fixedCount = kind.hasImplicit ? 2 : 1;
            int freshFixed = ItemCatalog.BasesFor(fresh.slot)[fresh.variant].hasImplicit ? 2 : 1;
            it.stats.RemoveRange(fixedCount, it.stats.Count - fixedCount);
            var used = new HashSet<Stat>();
            foreach (var r in it.stats) used.Add(r.stat);
            for (int i = freshFixed; i < fresh.stats.Count; i++)
                if (used.Add(fresh.stats[i].stat)) it.stats.Add(fresh.stats[i]);
            Inventory.Touched();
            return "New enchantments!";
        }

        public static bool CanPrefix(Item it) => it.rarity != Rarity.Unique;
        public static int PrefixGold(Item it) => 20 * it.level + 50;
        public static int PrefixCrystals(Item it) => 3 + (int)it.rarity;

        /// <summary>Rolls a prefix onto the item, in place of the one it has, if any.</summary>
        public static string RollPrefix(Item it)
        {
            if (!CanPrefix(it)) return "Uniques take no prefix";
            if (!Pay(PrefixGold(it), PrefixCrystals(it))) return "Not enough gold or crystals";
            it.prefix = ItemPrefixes.Reroll(it, new System.Random());
            Inventory.Touched();
            return $"{it.prefix}!";
        }

        // ---------------------------------------------------------------- salvage
        public static int SalvageCrystals(Item it) => it.rarity switch
        {
            Rarity.Magic => 1, Rarity.Rare => 2, Rarity.Epic => 4, Rarity.Legendary => 8, Rarity.Unique => 12, _ => 0,
        } + it.upgrade / 2;
        public static int SalvageGold(Item it) => 2 + it.level / 2;
        /// <summary>Scrap for the Armorer's crafting: more from higher, better and forged items.</summary>
        public static int SalvageScrap(Item it) => 3 + it.level / 3 + (int)it.rarity * 2 + it.upgrade;

        public static string Salvage(Item it)
        {
            if (!Inventory.Take(it)) return "";
            GameState.Crystals += SalvageCrystals(it);
            GameState.Gold += SalvageGold(it);
            GameState.Scrap += SalvageScrap(it);
            foreach (var g in it.gems) Inventory.AddGem(g);   // socketed gems come back
            return $"+{SalvageScrap(it)} scrap, +{SalvageCrystals(it)} crystals, +{SalvageGold(it)} ¤";
        }

        public static string SalvageUpTo(Rarity r)
        {
            int c = 0, g = 0, n = 0, sc = 0;
            var list = new List<Item>(Inventory.Bag);
            foreach (var it in list)
                if (it.rarity <= r && it.rarity != Rarity.Unique && it.upgrade < 5 && Inventory.Take(it))   // forged +5 and up: only one by one
                {
                    c += SalvageCrystals(it); g += SalvageGold(it); sc += SalvageScrap(it); n++;
                    foreach (var gem in it.gems) Inventory.AddGem(gem);
                }
            GameState.Crystals += c;
            GameState.Gold += g;
            GameState.Scrap += sc;
            return n == 0 ? "Nothing to salvage" : $"{n} items: +{sc} scrap, +{c} crystals, +{g} ¤";
        }

        // ---------------------------------------------------------------- shop
        static List<Item> stock;
        static int stockLevel = -1;

        public static int BuyPrice(Item it) => it.SellPrice * 4;
        public static int RefreshPrice => 25 + HeroProgress.Level * 10;

        /// <summary>Eight items around the hero's level, better ones rarer; the same until refreshed or the hero levels up.</summary>
        public static List<Item> Stock
        {
            get
            {
                if (stock == null || stockLevel != HeroProgress.Level) Restock();
                return stock;
            }
        }

        public static void Restock()
        {
            var rng = new System.Random();
            stock = new List<Item>();
            stockLevel = HeroProgress.Level;
            float[] w = { 40, 35, 18, 6, 1 };
            for (int i = 0; i < 8; i++)
            {
                int lvl = Mathf.Clamp(HeroProgress.Level + rng.Next(-2, 2), 1, HeroProgress.MaxLevel);
                stock.Add(ItemGen.Make((Slot)rng.Next(7), (Rarity)LootTable.Pick(w, rng), lvl, rng));
            }
        }

        public static string Buy(Item it)
        {
            if (stock == null || !stock.Contains(it)) return "";
            if (Inventory.BagFull) return "Bag is full";
            if (GameState.Gold < BuyPrice(it)) return "Not enough gold";
            GameState.Gold -= BuyPrice(it);
            stock.Remove(it);
            Inventory.Add(it);
            return "Bought " + it.DisplayName;
        }

        public static string PaidRestock()
        {
            if (GameState.Gold < RefreshPrice) return "Not enough gold";
            GameState.Gold -= RefreshPrice;
            Restock();
            Inventory.Touched();
            return "New wares";
        }

        static bool Pay(int gold, int crystals)
        {
            if (GameState.Gold < gold || GameState.Crystals < crystals) return false;
            GameState.Gold -= gold;
            GameState.Crystals -= crystals;
            return true;
        }
    }
}
