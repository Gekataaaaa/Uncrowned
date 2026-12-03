using System;
using System.Collections.Generic;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>Kinds of socket gems. Same order as Tools/ArtGen/gem_icons.py.</summary>
    public enum GemKind { Ruby, Bloodstone, Sunstone, Onyx, Jade, Sapphire, Emerald, Amethyst, Diamond }

    /// <summary>Which gear a gem fits into.</summary>
    public enum GemFit { Weapon, Armor, Artifact, Any }

    /// <summary>A gem set into an item's socket.</summary>
    [Serializable]
    public struct GemStone
    {
        public GemKind kind;
        public int tier;   // 1..5
        public GemStone(GemKind k, int t) { kind = k; tier = t; }
    }

    /// <summary>
    /// Socket gems: 9 kinds, each with its own bonus and the gear it fits (weapon only, armor pieces only,
    /// rings and amulets only, or anything), in 5 tiers. At the Artisan any gem breaks into dust, and dust
    /// raises a gem one tier or cuts a new chipped one. Gems wait in a pouch
    /// (Inventory.Gem*), not in the bag, until they are set into an item.
    /// </summary>
    public static class Gems
    {
        public const int MaxTier = 5;
        public const int MaxSockets = 3;
        static readonly string[] TierNames = { "Chipped", "Flawed", "", "Flawless", "Perfect" };
        static readonly float[] TierMult = { 1f, 2f, 3.5f, 5.5f, 8f };

        public static (string name, GemFit fit, Stat stat, float perTier) Info(GemKind k) => k switch
        {
            GemKind.Ruby => ("Ruby of Fury", GemFit.Weapon, Stat.DamagePct, 2.5f),
            GemKind.Bloodstone => ("Bloodstone", GemFit.Weapon, Stat.Lifesteal, 0.5f),
            GemKind.Sunstone => ("Sunstone", GemFit.Weapon, Stat.CritDamage, 5f),
            GemKind.Onyx => ("Onyx", GemFit.Armor, Stat.Armor, 8f),
            GemKind.Jade => ("Jade", GemFit.Armor, Stat.HealthPct, 2f),
            GemKind.Sapphire => ("Sapphire", GemFit.Artifact, Stat.CritChance, 1f),
            GemKind.Emerald => ("Emerald", GemFit.Artifact, Stat.CooldownReduction, 1.5f),
            GemKind.Amethyst => ("Amethyst", GemFit.Artifact, Stat.MagicFind, 5f),
            _ => ("Diamond", GemFit.Any, Stat.Health, 120f),
        };

        public static string Name(GemStone g)
        {
            string t = TierNames[g.tier - 1];
            return (t.Length > 0 ? t + " " : "") + Info(g.kind).name;
        }

        /// <summary>A gem's quality follows its tier: Chipped is Common, Flawed Rare, plain Epic, Flawless Legendary, Perfect Mythic.</summary>
        public static Rarity Quality(GemStone g) => (Rarity)Mathf.Clamp(g.tier - 1, 0, (int)Items.Rarity.Legendary);
        /// <summary>Rich-text colour of the gem's quality (Mythic shimmers, see Item.Hex).</summary>
        public static string Hex(GemStone g) => Item.Hex(Quality(g));
        public static Color Color(GemStone g) => Item.RarityColor(Quality(g));

        public static float Value(GemStone g) => Info(g.kind).perTier * TierMult[g.tier - 1];
        public static string Bonus(GemStone g) => Item.StatText(Info(g.kind).stat, Value(g));
        public static string Icon(GemStone g) => $"Gems/{g.kind.ToString().ToLowerInvariant()}_{g.tier}";

        public static string FitName(GemFit f) => f switch
        {
            GemFit.Weapon => "weapons only",
            GemFit.Armor => "helmet, armor, gloves, boots",
            GemFit.Artifact => "rings and amulets only",
            _ => "any gear",
        };

        public static bool Fits(GemKind k, Slot s) => Info(k).fit switch
        {
            GemFit.Weapon => s == Slot.Weapon,
            GemFit.Armor => s is Slot.Helmet or Slot.Armor or Slot.Gloves or Slot.Boots,
            GemFit.Artifact => s is Slot.Ring or Slot.Amulet,
            _ => true,
        };

        /// <summary>Dust from breaking a gem; making a chipped gem costs DustForNew.</summary>
        public static int DustFrom(int tier) => 5 * (int)Mathf.Pow(3, tier - 1);
        public const int DustForNew = 30;
        /// <summary>Dust to raise a gem one tier: twice what the better gem would give back, so shattering and re-cutting never pays.</summary>
        public static int UpgradeDust(int tier) => 2 * DustFrom(tier + 1);
        public static int SocketCrystals(Item it) => 3 * (it.sockets + 1);
        public static int SocketGold(Item it) => 50 + it.level * 10 * (it.sockets + 1);
        public static int UnsetGold(Item it) => 20 + it.level * 2;

        /// <summary>How many sockets a fresh item gets: better quality, more sockets.</summary>
        public static int RollSockets(Rarity r, System.Random rng) => r switch
        {
            Rarity.Common => rng.NextDouble() < 0.15 ? 1 : 0,
            Rarity.Magic => rng.NextDouble() < 0.5 ? 1 : 0,
            Rarity.Rare => 1 + (rng.NextDouble() < 0.35 ? 1 : 0),
            Rarity.Epic => 2,
            Rarity.Legendary => 2 + (rng.NextDouble() < 0.4 ? 1 : 0),
            _ => 1 + (rng.NextDouble() < 0.5 ? 1 : 0),
        };

        /// <summary>A gem that drops: tier follows the monster level, now and then one better.</summary>
        public static GemStone Roll(int monsterLevel, System.Random rng)
        {
            int tier = Mathf.Clamp(1 + monsterLevel / 26 + (rng.NextDouble() < 0.15 ? 1 : 0) - (rng.NextDouble() < 0.3 ? 1 : 0), 1, MaxTier);
            return new GemStone((GemKind)rng.Next(Enum.GetValues(typeof(GemKind)).Length), tier);
        }

        public static float GemDropChance(Enemies.EnemyKind kind, bool elite) => kind == Enemies.EnemyKind.Boss ? 1f : elite ? Core.Balance.GemElite : kind == Enemies.EnemyKind.Brute ? Core.Balance.GemBrute : Core.Balance.GemMonster;

        // ---------------------------------------------------------------- the Artisan's work

        /// <summary>Raises one gem a tier for dust (the Artisan's only way to make better gems).</summary>
        public static string Upgrade(GemStone g)
        {
            if (g.tier >= MaxTier) return "Already perfect";
            if (GameState.Dust < UpgradeDust(g.tier)) return "Not enough dust";
            if (!Inventory.TakeGem(g, 1)) return "";
            GameState.Dust -= UpgradeDust(g.tier);
            var up = new GemStone(g.kind, g.tier + 1);
            Inventory.AddGem(up);
            return Name(up) + "!";
        }

        public static string Shatter(GemStone g)
        {
            if (!Inventory.TakeGem(g, 1)) return "";
            GameState.Dust += DustFrom(g.tier);
            Inventory.Touched();
            return $"+{DustFrom(g.tier)} dust";
        }

        public static string CraftNew(GemKind k)
        {
            if (GameState.Dust < DustForNew) return "Not enough dust";
            GameState.Dust -= DustForNew;
            var g = new GemStone(k, 1);
            Inventory.AddGem(g);
            return Name(g) + " cut from dust";
        }

        public static string AddSocket(Item it)
        {
            if (it.sockets >= MaxSockets) return "No room for another socket";
            if (GameState.Gold < SocketGold(it) || GameState.Crystals < SocketCrystals(it)) return "Not enough gold or crystals";
            GameState.Gold -= SocketGold(it);
            GameState.Crystals -= SocketCrystals(it);
            it.sockets++;
            Inventory.Touched();
            return "A new socket";
        }

        public static string Insert(Item it, GemStone g)
        {
            if (!Fits(g.kind, it.slot)) return $"{Info(g.kind).name} fits {FitName(Info(g.kind).fit)}";
            if (it.gems.Count >= it.sockets) return "No free socket";
            if (!Inventory.TakeGem(g, 1)) return "";
            it.gems.Add(g);
            Inventory.Touched();
            return Name(g) + " set";
        }

        /// <summary>Takes one gem out of an item, whole, back into the pouch (for the same small fee).</summary>
        public static string TakeOut(Item it, int index)
        {
            if (index < 0 || index >= it.gems.Count) return "";
            if (GameState.Gold < UnsetGold(it)) return "Not enough gold";
            GameState.Gold -= UnsetGold(it);
            var g = it.gems[index];
            it.gems.RemoveAt(index);
            Inventory.AddGem(g, save: false);
            Inventory.Touched();
            return Name(g) + " back in the pouch";
        }

        /// <summary>Takes every gem out of an item, back into the pouch (for a small fee).</summary>
        public static string Unset(Item it)
        {
            if (it.gems.Count == 0) return "No gems to remove";
            if (GameState.Gold < UnsetGold(it)) return "Not enough gold";
            GameState.Gold -= UnsetGold(it);
            foreach (var g in it.gems) Inventory.AddGem(g, save: false);
            it.gems.Clear();
            Inventory.Touched();
            return "Gems returned to the pouch";
        }
    }
}
