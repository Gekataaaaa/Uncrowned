using System;
using System.Collections.Generic;
using Uncrowned.UI;
using UnityEngine;

namespace Uncrowned.Player
{
    /// <summary>
    /// Hero level (1..50), experience from kills, and the ranks spent in the skill tree (one point per level).
    /// Saved in PlayerPrefs.
    /// </summary>
    public static class HeroProgress
    {
        public const int MaxLevel = 50;
        const string Key = "uncrowned.hero";

        [Serializable]
        class Save
        {
            public int level = 1;
            public int xp;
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
        public static event Action Changed;

        static Save D
        {
            get
            {
                if (data != null) return data;
                var json = PlayerPrefs.GetString(Key, "");
                data = string.IsNullOrEmpty(json) ? new Save() : JsonUtility.FromJson<Save>(json) ?? new Save();
                return data;
            }
        }

        public static int Level => D.level;
        public static int Xp => D.xp;
        /// <summary>30 x L^1.7: one clear of all 100 locations reaches about level 43; level 50 is endgame farming (balance_sim.py).</summary>
        public static int XpToNext => Level >= MaxLevel ? 0 : Mathf.RoundToInt(30f * Mathf.Pow(Level, 1.7f));

        public static int SpentPoints
        {
            get { int n = 0; foreach (var r in D.skillRanks) n += r; return n; }
        }
        public static int FreePoints => Level - 1 - SpentPoints;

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

        public static void Reset()
        {
            data = new Save();
            Commit();
        }

        static void Commit()
        {
            PlayerPrefs.SetString(Key, JsonUtility.ToJson(D));
            PlayerPrefs.Save();
            Changed?.Invoke();
        }
    }
}
