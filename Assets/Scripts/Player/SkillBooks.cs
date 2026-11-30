using Uncrowned.Items;
using UnityEngine;

namespace Uncrowned.Player
{
    /// <summary>
    /// Active skill levels (1..10) for the Warrior's five skills. Points come from reading tomes (Minor 1,
    /// Greater 3, Ancient 8), which drop from elites, bosses and hidden caches. Every level costs more than the
    /// last and makes its skill stronger (see Describe); WarriorCombat reads the levels when the hero is built.
    /// </summary>
    public static class SkillBooks
    {
        public const int MaxLevel = 10;
        static readonly int[] TomePoints = { 1, 3, 8 };
        static readonly string[] TomeNames = { "Minor Tome", "Greater Tome", "Ancient Tome" };

        public static string TomeId(int t) => "tome_" + (t + 1);
        public static string TomeName(string id) => TomeNames[Mathf.Clamp(id[^1] - '1', 0, 2)];
        public static int PointsOf(int t) => TomePoints[t];

        /// <summary>Points to go from level L to L+1: 1, 2, 4, 7, 11, 16, 22, 29, 37.</summary>
        public static int Cost(int level) => 1 + level * (level - 1) / 2;

        public static string Describe(Ability a, int level)
        {
            int l = level - 1;   // bonus levels above 1
            return a switch
            {
                Ability.Combo => $"+{l * 8}% damage",
                Ability.Dash => $"+{l * 8}% damage, -{l * 3}% cooldown",
                Ability.WideSwing => $"+{l * 8}% damage, +{l / 4} cut{(l / 4 == 1 ? "" : "s")}",
                Ability.WarCry => $"+{l * 0.5f:0.#}s duration, +{l * 2}% damage bonus",
                _ => $"+{l * 10}% damage, -{l * 3}% cooldown",
            };
        }

        public static string TomeIdFor(int t) => TomeId(t);

        /// <summary>Reads one tome of this kind from the pouch: its points go to the skill pool.</summary>
        public static string Read(int t)
        {
            if (!Inventory.TakeRes(TomeId(t), 1)) return "No such tome";
            HeroProgress.AddTomePoints(TomePoints[t]);
            return $"+{TomePoints[t]} skill points from the {TomeNames[t]}";
        }

        public static string Upgrade(Ability a)
        {
            int lvl = HeroProgress.AbilityLevel(a);
            if (lvl >= MaxLevel) return "Mastered";
            if (HeroProgress.TomePoints < Cost(lvl)) return "Not enough tome points";
            HeroProgress.SpendTomePoints(Cost(lvl));
            HeroProgress.SetAbilityLevel(a, lvl + 1);
            return $"Level {lvl + 1}: {Describe(a, lvl + 1)}";
        }

        static readonly System.Random Rng = new();

        public static void MaybeDrop(Enemies.EnemyKind kind, bool elite, Vector2 pos)
        {
            if (kind == Enemies.EnemyKind.Boss) ItemDrop.SpawnResource(TomeId(Rng.NextDouble() < 0.3 ? 2 : 1), pos);
            else if (elite && Rng.NextDouble() < 0.15) ItemDrop.SpawnResource(TomeId(0), pos);
            else if (Rng.NextDouble() < 0.008) ItemDrop.SpawnResource(TomeId(0), pos);
        }
    }
}
