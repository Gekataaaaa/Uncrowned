using System.Collections.Generic;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>
    /// Gear crafting at the Armorer. Every zone has its own material (dropped only there); salvaging gear gives
    /// scrap. Material + scrap + gold craft an item of the zone's level and better quality than usual. A boss's
    /// relic (rare boss drop) + materials + scrap + crystals craft that boss's unique.
    /// Resources live in the inventory's resource stacks (Inventory.Res*), ids "mat_&lt;zone&gt;", "relic_&lt;zone&gt;".
    /// </summary>
    public static class Crafting
    {
        public static readonly string[] Zones = { "1-1", "1-2", "1-3", "1-4", "1-5", "2-1", "2-2", "3-1", "3-2", "etheraion" };
        static readonly string[] MatNames = { "Abyss Iron", "Weeping Silk", "Echo Bone", "Jailer's Chain", "Eye Shard", "Ash Wood", "Banner Cloth", "Gilded Steel", "Stained Glass", "Royal Velvet" };
        static readonly string[] RelicNames = { "Heart of the Gnawer", "The Mother's Last Tear", "Ear of the Echo Wyrm", "The Warden's Seal", "Crown of Stolen Eyes",
                                                "Ember Antler", "The Marshal's Medal", "Halvard's Oathring", "The Seer's Painted Eye", "Aurelian's Glass Eye" };

        public static string Mat(string zone) => "mat_" + zone;
        public static string Relic(string zone) => "relic_" + zone;
        public static string Icon(string id) => Player.PotionBelt.IsDrop(id, out var p) ? "UI/" + Player.PotionBelt.All[(int)p].icon : "Craft/" + id;

        public static string Name(string id)
        {
            if (Player.PotionBelt.IsDrop(id, out var potion)) return Player.PotionBelt.All[(int)potion].name;
            int i = System.Array.IndexOf(Zones, id.Substring(id.IndexOf('_') + 1));
            if (id.StartsWith("mat_") && i >= 0) return MatNames[i];
            if (id.StartsWith("relic_") && i >= 0) return RelicNames[i];
            if (id.StartsWith("tome_")) return Player.SkillBooks.TomeName(id);
            if (id == GameState.KeyId) return "Abyss Key";
            return id;
        }

        /// <summary>Where a thing is spent, for its tip.</summary>
        public static string Use(string id) =>
            id.StartsWith("relic_") ? "The Armorer makes the boss's unique of it"
            : id.StartsWith("tome_") ? $"+{Player.SkillBooks.PointsOf(id[^1] - '1')} skill points when read"
            : id == GameState.KeyId ? $"{GameState.HellKeys} open a location on Hell"
            : "The Armorer makes gear of it";

        /// <summary>The level of what this zone crafts: its lair's monster level.</summary>
        public static int ZoneLevel(string zone) => LootTable.MonsterLevel(WorldMapData.PowerTier(zone, WorldMapData.LocationsPerZone));

        // ---------------------------------------------------------------- drops

        static readonly System.Random Rng = new();

        /// <summary>Resources a dead monster leaves in its zone: materials often, the boss's relic rarely.</summary>
        public static void MaybeDrop(Enemies.EnemyKind kind, bool elite, Vector2 pos)
        {
            string zone = GameState.CurrentStageId;
            if (System.Array.IndexOf(Zones, zone) < 0) return;
            int mats = kind == Enemies.EnemyKind.Boss ? 5 : elite ? 2 + Rng.Next(0, 2)
                     : Rng.NextDouble() < (kind == Enemies.EnemyKind.Brute ? Balance.MaterialBrute : Balance.MaterialMonster) * Balance.Reward ? 1 : 0;
            for (int i = 0; i < mats; i++) ItemDrop.SpawnResource(Mat(zone), pos);
            if (kind == Enemies.EnemyKind.Boss && Rng.NextDouble() < 0.2) ItemDrop.SpawnResource(Relic(zone), pos);
            Player.SkillBooks.MaybeDrop(kind, elite, pos);
        }

        // ---------------------------------------------------------------- recipes

        public static int CraftScrap(string zone) => 20 + ZoneLevel(zone);
        public const int CraftMats = 5;
        public static int CraftGold(string zone) => 100 + ZoneLevel(zone) * 20;

        public static int UniqueScrap(string zone) => 100 + ZoneLevel(zone) * 2;
        public const int UniqueMats = 10;
        public const int UniqueCrystals = 10;

        public static bool CanCraft(string zone) =>
            GameState.Scrap >= CraftScrap(zone) && Inventory.ResCount(Mat(zone)) >= CraftMats && GameState.Gold >= CraftGold(zone);

        public static bool CanCraftUnique(string zone) =>
            Inventory.ResCount(Relic(zone)) >= 1 && Inventory.ResCount(Mat(zone)) >= UniqueMats &&
            GameState.Scrap >= UniqueScrap(zone) && GameState.Crystals >= UniqueCrystals;

        /// <summary>A crafted item: never Common or Magic (Rare 60%, Epic 30%, Legendary 10%).</summary>
        public static string Craft(string zone, Slot slot)
        {
            if (Inventory.BagFull) return "Bag is full";
            if (!CanCraft(zone)) return "Missing materials, scrap or gold";
            GameState.Scrap -= CraftScrap(zone);
            GameState.Gold -= CraftGold(zone);
            Inventory.TakeRes(Mat(zone), CraftMats);
            var r = (Rarity)(2 + LootTable.Pick(new[] { 60f, 30f, 10f }, Rng));
            var it = ItemGen.Make(slot, r, ZoneLevel(zone), Rng);
            Inventory.Add(it);
            return "Crafted " + it.DisplayName;
        }

        public static string CraftUnique(string zone)
        {
            var def = ItemCatalog.BossUnique(zone);
            if (def == null) return "";
            if (Inventory.BagFull) return "Bag is full";
            if (!CanCraftUnique(zone)) return "Missing the relic, materials, scrap or crystals";
            Inventory.TakeRes(Relic(zone), 1);
            Inventory.TakeRes(Mat(zone), UniqueMats);
            GameState.Scrap -= UniqueScrap(zone);
            GameState.Crystals -= UniqueCrystals;
            var it = ItemGen.MakeUnique(def, ZoneLevel(zone), Rng);
            Inventory.Add(it);
            return "Forged " + it.name + "!";
        }
    }
}
