using System;
using System.Collections.Generic;
using UnityEngine;

namespace Uncrowned.Player
{
    /// <summary>
    /// One passive in the Warrior's tree. Rows open with the hero's level; a node needs one point in the node
    /// above it. The last nodes of each branch are unique passives (keystones) that change how the Warrior fights.
    /// </summary>
    public class SkillNode
    {
        public string id, name;
        public int branch, row, reqLevel, maxRank;
        public string requires;
        public bool keystone;
        /// <summary>Description for a given rank (1..maxRank).</summary>
        public Func<int, string> describe;
        public Action<HeroStats, int> apply;
    }

    /// <summary>
    /// The Warrior's passive tree: three branches (Blade - offence, Bulwark - defence, Crown - skills),
    /// one point per hero level. Ranks are saved with the hero (HeroProgress). Respec is free.
    /// </summary>
    public static class SkillTree
    {
        public static readonly string[] Branches = { "BLADE", "BULWARK", "CROWN" };
        public static readonly int[] RowLevels = { 2, 5, 10, 15, 25, 35 };

        /// <summary>Points a keystone needs spent in its own branch first (row 4: 15, row 5: 20).</summary>
        public static readonly int[] KeystonePoints = { 0, 0, 0, 0, 15, 20 };

        // Balance (Docs/Darkrise.md, "Skill tree"; Tools/balance_sim.py): 4 x 5 ranks and 2 keystones per branch,
        // 66 points in all against 49 at level 50 - two branches can be finished, the third only begun. Every rank
        // of every branch is worth about the same (+3-4% to its side), keystones change how the Warrior fights.
        public static readonly List<SkillNode> Nodes = new()
        {
            // Blade: damage, crits, lifesteal; Executioner and Thousand Cuts.
            N("honed_edge", "Honed Edge", 0, 0, 5, null, r => $"+{r * 4}% damage", (s, r) => s.damageMult += 0.04f * r),
            N("brutal", "Brutal Strikes", 0, 1, 5, "honed_edge", r => $"+{r * 3}% critical chance", (s, r) => s.critChance += 0.03f * r),
            N("savage", "Savage Blows", 0, 2, 5, "brutal", r => $"+{r * 10}% critical damage", (s, r) => s.critMult += 0.10f * r),
            N("bloodlust", "Bloodlust", 0, 3, 5, "savage", r => $"+{r * 0.6f:0.#}% lifesteal", (s, r) => s.lifesteal += 0.006f * r),
            K("executioner", "Executioner", 0, 4, "bloodlust", "Enemies below 30% health take +50% damage from you.", s => s.executeBonus += 0.5f),
            K("thousand_cuts", "Thousand Cuts", 0, 5, "executioner", "The third hit of Sword Chain deals double damage and always crits.", s => { s.finisherMult *= 2f; s.finisherCrit = true; }),

            // Bulwark: health, armor, healing; Unbroken and Undying.
            N("thick_hide", "Thick Hide", 1, 0, 5, null, r => $"+{r * 4}% max health", (s, r) => s.healthMult += 0.04f * r),
            N("plated", "Plated", 1, 1, 5, "thick_hide", r => $"+{r * PlatedArmor} armor (grows with your level)", (s, r) => s.armor += PlatedArmor * r),
            N("second_wind", "Second Wind", 1, 2, 5, "plated", r => $"Each kill heals {r * 0.6f:0.#}% of max health", (s, r) => s.killHeal += 0.006f * r),
            N("stand_firm", "Stand Firm", 1, 3, 5, "second_wind", r => $"Take {r * 3}% less damage", (s, r) => s.damageTaken *= 1f - 0.03f * r),
            K("unbroken", "Unbroken", 1, 4, "stand_firm", "Below 35% health: take 40% less damage and deal 20% more.", s => s.unbroken = true),
            K("undying", "Undying", 1, 5, "unbroken", "Once per location, a killing blow leaves you at 1 health and heals 30% over a moment.", s => s.undying = true),

            // Crown: mana, cooldowns, skills; Crown's Wrath and Eternal Sovereign.
            N("focus", "Battle Focus", 2, 0, 5, null, r => $"+{r * 0.5f:0.#} mana per second, +{r * 2}% skill damage", (s, r) => { s.manaRegen += 0.5f * r; s.skillDamage += 0.02f * r; }),
            N("recovery", "Swift Recovery", 2, 1, 5, "focus", r => $"Skill cooldowns -{r * 4}%", (s, r) => s.cooldownMult *= 1f - 0.04f * r),
            N("roar", "Rallying Roar", 2, 2, 5, "recovery", r => $"War Cry lasts +{r}s", (s, r) => s.warCryBonus += 1f * r),
            N("whirling", "Whirling Steel", 2, 3, 5, "roar", r => $"+{r * 4}% skill damage" + (r >= 3 ? $", Sweeping Arc cuts +{(r >= 5 ? 2 : 1)} time{(r >= 5 ? "s" : "")}" : " (an extra cut at ranks 3 and 5)"),
                (s, r) => { s.skillDamage += 0.04f * r; s.extraCuts += r >= 5 ? 2 : r >= 3 ? 1 : 0; }),
            K("crowns_wrath", "Crown's Wrath", 2, 4, "whirling", "Crown's Judgement slams for double damage and recharges 30% faster.", s => { s.ultDamageMult *= 2f; s.ultCooldownMult *= 0.7f; }),
            K("sovereign", "Eternal Sovereign", 2, 5, "crowns_wrath", "War Cry also heals 20% health and restores 30 mana.", s => s.cryHeals = true),
        };

        /// <summary>Plated's armor per rank: 5 + half the hero's level (armor is weighed against 100 + 10 x level).</summary>
        static int PlatedArmor => 5 + HeroProgress.Level / 2;

        /// <summary>Points spent in a branch.</summary>
        public static int BranchPoints(int branch)
        {
            int n = 0;
            foreach (var node in Nodes) if (node.branch == branch) n += HeroProgress.Rank(node.id);
            return n;
        }

        /// <summary>Why a node can't be learned yet ("" when only points are missing or it is open).</summary>
        public static string Lock(SkillNode n)
        {
            if (HeroProgress.Level < n.reqLevel) return $"Needs level {n.reqLevel}";
            if (n.requires != null && HeroProgress.Rank(n.requires) == 0) return $"Needs {Get(n.requires).name}";
            if (n.keystone && BranchPoints(n.branch) < KeystonePoints[n.row]) return $"Needs {KeystonePoints[n.row]} points in {Branches[n.branch]} ({BranchPoints(n.branch)} now)";
            return "";
        }

        static SkillNode N(string id, string name, int branch, int row, int max, string req, Func<int, string> desc, Action<HeroStats, int> apply) =>
            new() { id = id, name = name, branch = branch, row = row, reqLevel = RowLevels[row], maxRank = max, requires = req, describe = desc, apply = apply };

        static SkillNode K(string id, string name, int branch, int row, string req, string desc, Action<HeroStats> apply) =>
            new() { id = id, name = name, branch = branch, row = row, reqLevel = RowLevels[row], maxRank = 1, requires = req, keystone = true, describe = _ => desc, apply = (s, _) => apply(s) };

        public static SkillNode Get(string id) => Nodes.Find(n => n.id == id);

        public static bool CanRaise(SkillNode n)
        {
            int rank = HeroProgress.Rank(n.id);
            if (rank >= n.maxRank || HeroProgress.FreePoints <= 0) return false;
            return Lock(n) == "";
        }

        public static void ApplyAll(HeroStats s)
        {
            foreach (var n in Nodes)
            {
                int r = HeroProgress.Rank(n.id);
                if (r > 0) n.apply(s, r);
            }
        }
    }
}
