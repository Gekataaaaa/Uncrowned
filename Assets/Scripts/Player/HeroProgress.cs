using System;
using System.Collections.Generic;
using Uncrowned.UI;
using UnityEngine;

namespace Uncrowned.Player
{
    /// <summary>
    /// Hero level (1..150), experience from kills, and the stars learned in the passive constellation (one point per level and Balance.StartPoints at the start).
    /// Saved in PlayerPrefs.
    /// </summary>
    public static class HeroProgress
    {
        public const int MaxLevel = 150;
        static string Key => Core.SaveSlots.K("uncrowned.hero");

        [Serializable]
        class Save
        {
            public int level = 1;
            public int xp;
            public bool xpGrown;   // xp is on the scale with Balance.XpPower (saves before 2026-12-17 were not)
            public List<string> skillIds = new();
            public List<int> skillRanks = new();
            public List<int> abilityLevels = new();   // Sword Chain, Dash, Sweeping Arc, War Cry, Crown's Judgement
            public int tomePoints;
        }

        // ---------------------------------------------------------------- active skill levels (tomes)

        public static int TomePoints => D.tomePoints;
        public static void AddTomePoints(int n) { D.tomePoints += n; Commit(); }
        public static void SpendTomePoints(int n) { D.tomePoints = Mathf.Max(0, D.tomePoints - n); Commit(); }

        public static int AbilityLevel(Ability a)
        {
            int i = (int)a;
            return i < D.abilityLevels.Count ? Mathf.Max(1, D.abilityLevels[i]) : 1;
        }

        public static void SetAbilityLevel(Ability a, int level)
        {
            while (D.abilityLevels.Count <= (int)a) D.abilityLevels.Add(1);
            D.abilityLevels[(int)a] = level;
            Commit();
        }

        static Save data;
        /// <summary>The save held nodes of the old tree: they were taken back (the tree window says so once).</summary>
        public static bool TreeWasReset;
        public static event Action Changed;

        static Save D
        {
            get
            {
                if (data != null) return data;
                var json = PlayerPrefs.GetString(Key, "");
                data = string.IsNullOrEmpty(json) ? new Save() : JsonUtility.FromJson<Save>(json) ?? new Save();
                if (!data.xpGrown)   // an older save keeps the share of the level it had
                {
                    data.xp = Mathf.RoundToInt(data.xp * Core.Balance.XpPower(data.level));
                    data.xpGrown = true;
                }
                // The passive tree became a star web: points spent in nodes that no longer exist come back.
                foreach (var id in data.skillIds)
                    if (SkillTree.Get(id) == null)
                    {
                        data.skillIds.Clear();
                        data.skillRanks.Clear();
                        TreeWasReset = true;
                        PlayerPrefs.SetString(Key, JsonUtility.ToJson(data));
                        break;
                    }
                return data;
            }
        }

        public static int Level => D.level;
        public static int Xp => D.xp;
        /// <summary>About one location of the hero's own level up to level 45, then more and more (Core/Balance.cs, balance_sim.py).</summary>
        public static int XpToNext => Level >= MaxLevel ? 0 : Core.Balance.XpToNext(Level);

        public static int SpentPoints
        {
            get { int n = 0; foreach (var r in D.skillRanks) n += r; return n; }
        }
        public static int FreePoints => Core.Balance.StartPoints + SkillTree.PointsPerLevel * (Level - 1) - SpentPoints;

        public static int Rank(string id)
        {
            int i = D.skillIds.IndexOf(id);
            return i < 0 ? 0 : D.skillRanks[i];
        }

        public static bool Raise(string id)
        {
            var n = SkillTree.Get(id);
            if (n == null || !SkillTree.CanRaise(n)) return false;
            int i = D.skillIds.IndexOf(id);
            if (i < 0) { D.skillIds.Add(id); D.skillRanks.Add(1); }
            else D.skillRanks[i]++;
            Commit();
            return true;
        }

        /// <summary>Takes every point back (free).</summary>
        public static void Respec()
        {
            D.skillIds.Clear();
            D.skillRanks.Clear();
            Commit();
        }

        /// <summary>Adds experience; returns how many levels were gained.</summary>
        public static int AddXp(int amount)
        {
            if (Level >= MaxLevel || amount <= 0) return 0;
            D.xp += amount;
            int gained = 0;
            while (Level < MaxLevel && D.xp >= XpToNext)
            {
                D.xp -= XpToNext;
                D.level++;
                gained++;
            }
            if (Level >= MaxLevel) D.xp = 0;
            Commit();
            if (gained > 0)
            {
                Hud.Toast($"Level {Level}!  +{gained} skill point{(gained > 1 ? "s" : "")} (K)");
                var hp = Core.LevelHero.Player;   // a level-up heals fully
                if (hp != null && !hp.IsDead) hp.Heal(hp.max, silent: true);
            }
            return gained;
        }

        /// <summary>Drops the cached hero so the next read loads him from the current save slot.</summary>
        public static void Forget() { data = null; TreeWasReset = false; }

        public static void Reset()
        {
            data = new Save { xpGrown = true };
            Commit();
        }

        static void Commit()
        {
            PlayerPrefs.SetString(Key, JsonUtility.ToJson(D));
            Changed?.Invoke();
        }
    }
}
