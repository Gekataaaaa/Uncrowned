using Uncrowned.Items;
using UnityEngine;

namespace Uncrowned.Player
{
    /// <summary>
    /// Active skill levels (1..10) for the Warrior's five skills. Points come from reading tomes (Minor 1,
    /// Greater 3, Ancient 8), which drop from elites, bosses and hidden caches. Every level costs more than the
    /// last and makes its skill stronger (see Describe); at levels IV and X the skill changes (Stages: a small
    /// twist, then a mastery that remakes it). WarriorCombat reads the levels when the hero is built.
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

        /// <summary>Levels at which a skill changes (as in Darkrise): a small twist, then the mastery that remakes it.</summary>
        public const int StageOne = 4, StageTwo = 10;

        /// <summary>(name, effect) of stage 0 (level IV) and stage 1 (level X) for each skill (Ability order).</summary>
        public static readonly (string name, string desc)[][] Stages =
        {
            new[]
            {
                ("Rending Blows", "The third hit makes enemies bleed for 40% of its damage over 3 s."),
                ("Blade Storm", "The third hit also looses a crescent wave that flies 8 m ahead and cuts everything in its path for 80% of its damage."),
            },
            new[]
            {
                ("Shoulder Charge", "Enemies you dash through are stunned for 1 s."),
                ("Phantom Rush", "An echo of you runs the dash again 0.3 s later for 150% damage, and your next Sword Chain hit is its heavy third one."),
            },
            new[]
            {
                ("Vortex", "The spin pulls enemies around you in, out to half again its reach."),
                ("Tempest", "The spin lasts twice as long with twice the cuts, and you run at full speed while it turns."),
            },
            new[]
            {
                ("Iron Will", "The cry also gives a shield that soaks up damage equal to 15% of your maximum health while it lasts."),
                ("Lord of War", "The cry stuns enemies within 6 m for 2 s, and they take 25% more damage from you while War Cry lasts."),
            },
            new[]
            {
                ("Royal Decree", "The slam heals you 3% of maximum health for every enemy it hits (up to 15%)."),
                ("Sovereign's Fall", "The slam leaves a crown of fire: three aftershocks, 0.5 s apart, each deal 40% of its damage and stun for 0.8 s."),
            },
        };

        /// <summary>Whether a skill at this level has stage 0 (IV) or stage 1 (X).</summary>
        public static bool Has(Ability a, int stage) => HeroProgress.AbilityLevel(a) >= (stage == 0 ? StageOne : StageTwo);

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
            if (lvl + 1 == StageOne || lvl + 1 == StageTwo)
                return $"Level {lvl + 1}: {Stages[(int)a][lvl + 1 == StageOne ? 0 : 1].name}!";
            return $"Level {lvl + 1}: {Describe(a, lvl + 1)}";
        }

        static readonly System.Random Rng = new();

        public static void MaybeDrop(Enemies.EnemyKind kind, bool elite, Vector2 pos)
        {
            if (kind == Enemies.EnemyKind.Boss) ItemDrop.SpawnResource(TomeId(Rng.NextDouble() < 0.3 ? 2 : 1), pos);
            else if (elite && Rng.NextDouble() < 0.15 * Core.Balance.Reward) ItemDrop.SpawnResource(TomeId(RollKind()), pos);
            else if (Rng.NextDouble() < Core.Balance.TomeMonster * Core.Balance.Reward) ItemDrop.SpawnResource(TomeId(RollKind()), pos);
        }

        /// <summary>Minor, Greater or Ancient (Balance.TomeKind: 50 / 35 / 15%).</summary>
        static int RollKind()
        {
            var w = Core.Balance.TomeKind;
            float r = (float)Rng.NextDouble();
            for (int i = 0; i < w.Length - 1; i++) { if (r < w[i]) return i; r -= w[i]; }
            return w.Length - 1;
        }
    }
}
