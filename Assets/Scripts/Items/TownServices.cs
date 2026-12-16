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
    /// it (+1..+10, risky past +5), the scrapper breaks items into abyss crystals, the merchant buys and sells,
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
        public static int RaiseRoom(Item it) => ItemCatalog.IsCrown(it) ? 0 : Mathf.Max(0, HeroProgress.Level - it.level);   // the crown stays at -100

        public static string Raise(Item it, int levels)
        {
            if (levels <= 0 || levels > RaiseRoom(it)) return "It can't go above your own level";
            if (!GameState.Pay(RaiseGold(it, levels), 0)) return "Not enough gold";
            ItemGen.SetLevel(it, it.level + levels);
            it.raised += levels;
            Inventory.Touched();
            return $"{it.DisplayName}: level {it.level}";
        }

        // ---------------------------------------------------------------- enchanter: +1..+10
        public static int UpgradeGold(Item it) => Mathf.RoundToInt(Balance.UpgradeGold * (it.level + 5) * (it.upgrade + 1) * (1 + (int)it.rarity * 0.3f));
        public static int UpgradeCrystals(Item it) => it.upgrade < 4 ? 0 : it.upgrade - 2;
        /// <summary>Sure up to +5, then 80, 65, 50, 35, 25%. A failed try costs the price but never breaks the item.</summary>
        public static float UpgradeChance(Item it) => it.upgrade < 5 ? 1f : new[] { 0.8f, 0.65f, 0.5f, 0.35f, 0.25f }[Mathf.Min(it.upgrade - 5, 4)];

        public static string Upgrade(Item it)
        {
            if (ItemCatalog.IsCrown(it)) return "The crown takes no enchantment";
            if (it.upgrade >= MaxUpgrade) return "Already at +10";
            if (!GameState.Pay(UpgradeGold(it), UpgradeCrystals(it))) return "Not enough gold or crystals";
            if (Random.value > UpgradeChance(it)) { Inventory.Touched(); return "It did not hold"; }
            it.upgrade++;
            Inventory.Touched();
            return $"{it.DisplayName}!";
        }

        // ---------------------------------------------------------------- salvage
        public static int SalvageCrystals(Item it) => Balance.SalvageCrystals[(int)it.rarity] + it.upgrade / 2;
        public static int SalvageGold(Item it) => 2 + it.level / 2;
        /// <summary>Scrap for the Armorer's crafting: more from higher, better and forged items.</summary>
        public static int SalvageScrap(Item it) => 3 + it.level / 3 + (int)it.rarity * 2 + it.upgrade;

        public static string Salvage(Item it)
        {
            if (Inventory.IsShopRelic(it)) return "A Crown Shop relic can't be broken";
            if (ItemCatalog.IsCrown(it)) return "The crown can't be broken";
            if (!Inventory.Take(it)) return "";
            GameState.Crystals += SalvageCrystals(it);
            GameState.Gold += SalvageGold(it);
            GameState.Scrap += SalvageScrap(it);
            foreach (var g in it.gems) Inventory.AddGem(g);   // socketed gems come back
            return $"+{SalvageScrap(it)} {UI.UiKit.Scrap}   +{SalvageCrystals(it)} {UI.UiKit.Crystal}   +{SalvageGold(it)} {UI.UiKit.Coin}";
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
            return n == 0 ? "" : $"+{sc} {UI.UiKit.Scrap}   +{c} {UI.UiKit.Crystal}   +{g} {UI.UiKit.Coin}";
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
            if (!GameState.Pay(BuyPrice(it))) return "Not enough gold";
            stock.Remove(it);
            Inventory.Add(it);
            return "";
        }

        public static string PaidRestock()
        {
            if (!GameState.Pay(RefreshPrice)) return "Not enough gold";
            Restock();
            Inventory.Touched();
            return "";
        }

    }
}
