using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.Player;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>The town's craftsmen and traders (see ServiceUi for their windows).</summary>
    public enum Service { Forge, Enchanter, Salvage, Shop, Stash, Artisan, Craft }

    /// <summary>
    /// Rules of the town services: the forge raises an item's level (+1..+10, risky past +5), the enchanter
    /// re-rolls its random stats, the scrapper breaks items into abyss crystals, the merchant buys and sells,
    /// the stash keeps items safe. Prices in gold and crystals grow with the item's level and quality.
    /// </summary>
    public static class TownServices
    {
        public const int MaxUpgrade = 10;

        // ---------------------------------------------------------------- forge
        public static int ForgeGold(Item it) => Mathf.RoundToInt(15 * (it.level + 5) * (it.upgrade + 1) * (1 + (int)it.rarity * 0.3f));
        public static int ForgeCrystals(Item it) => it.upgrade < 4 ? 0 : it.upgrade - 2;
        /// <summary>Sure up to +5, then 80, 65, 50, 35, 25%. A failed try costs the price but never breaks the item.</summary>
        public static float ForgeChance(Item it) => it.upgrade < 5 ? 1f : new[] { 0.8f, 0.65f, 0.5f, 0.35f, 0.25f }[Mathf.Min(it.upgrade - 5, 4)];

        public static string Forge(Item it)
        {
            if (it.upgrade >= MaxUpgrade) return "Already at +10";
            if (!Pay(ForgeGold(it), ForgeCrystals(it))) return "Not enough gold or crystals";
            if (Random.value > ForgeChance(it)) { Inventory.Touched(); return "The steel did not take it. Try again."; }
            it.upgrade++;
            Inventory.Touched();
            return $"{it.DisplayName}!";
        }

        // ---------------------------------------------------------------- enchanter
        public static bool CanEnchant(Item it) => it.rarity >= Rarity.Magic && it.rarity <= Rarity.Legendary;
        public static int EnchantGold(Item it) => 10 * it.level + 20;
        public static int EnchantCrystals(Item it) => 1 + (int)it.rarity;

        /// <summary>Re-rolls the item's random stats (not its main stat, its kind's own stat or a unique's).</summary>
        public static string Enchant(Item it)
        {
            if (!CanEnchant(it)) return "Only Magic to Legendary items can be enchanted";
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
                if (it.rarity <= r && it.rarity != Rarity.Unique && Inventory.Take(it))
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
