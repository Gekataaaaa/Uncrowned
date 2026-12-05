using System.Collections.Generic;
using UnityEngine;

namespace Uncrowned.Core
{
    public enum RiftMod { Swift, Armored, Brutal, Empowered }

    /// <summary>
    /// Abyssal Rifts: a timed run through a location the hero has already cleared (picked on the world map).
    /// Two modifiers make the monsters harder and each adds 25% to the reward. The clock starts at the first
    /// step; reaching the exit gate closes the rift:
    ///   Gold   - at or under par: x1.5 reward and an extra elite-grade item;
    ///   Silver - under 1.5 x par: x1;
    ///   Bronze - slower: x0.5.
    /// At 2 x par the rift collapses (no reward; the location stays playable). Par follows the location's
    /// length and monster count. The best time per location is kept. See Docs/Darkrise.md, "Abyssal Rifts".
    /// </summary>
    public static class Rift
    {
        public static bool Active { get; private set; }
        public static string Zone { get; private set; }
        public static int Location { get; private set; }
        public static readonly List<RiftMod> Mods = new();
        public static float Elapsed { get; private set; }
        public static float Par { get; private set; }
        public static bool Collapsed { get; private set; }
        public static string Result { get; private set; }

        public static readonly string[] ModNames = { "Frenzied", "Ironhide", "Brutal", "Empowered" };
        public static readonly string[] ModText =
        {
            "monsters move and strike 30% faster",
            "monsters have 40% more health",
            "monsters hit 30% harder",
            "a third of the groups are led by an empowered monster",
        };

        internal static string BestKey(string zone, int loc, int difficulty) => $"uncrowned.rift.best.{difficulty}.{zone}.{loc}";
        public static float Best(string zone, int loc) => PlayerPrefs.GetFloat(BestKey(zone, loc, GameState.Difficulty), 0f);

        /// <summary>Opens a rift on this (cleared, non-boss) location with two random modifiers.</summary>
        public static void Begin(string zone, int loc)
        {
            Active = true;
            Zone = zone;
            Location = loc;
            Elapsed = 0f;
            Collapsed = false;
            Result = null;
            Mods.Clear();
            var all = new List<RiftMod> { RiftMod.Swift, RiftMod.Armored, RiftMod.Brutal, RiftMod.Empowered };
            for (int i = 0; i < 2; i++)
            {
                int k = Random.Range(0, all.Count);
                Mods.Add(all[k]);
                all.RemoveAt(k);
            }
        }

        /// <summary>Whether the location being loaded is the rift's; otherwise the rift is dropped.</summary>
        public static bool IsHere(string zone, int loc)
        {
            if (Active && (zone != Zone || loc != Location || Result != null)) Active = false;
            if (!Active) Result = null;   // the last rift's result belongs to its own visit
            return Active;
        }

        public static void End() => Active = false;
        public static bool Has(RiftMod m) => Active && Mods.Contains(m);

        /// <summary>Par in seconds: walking the road plus about 1.5 s for every monster, rounded to 5 s.</summary>
        public static float ParFor(LocationLayout L)
        {
            int monsters = 0;
            foreach (var g in L.spawns) monsters += g.grunts + g.brutes;
            foreach (var a in L.ambushes) monsters += a.waves * a.perWave;
            foreach (var p in L.portals) monsters += p.count;
            return Mathf.Round((L.length / 5.5f + monsters * 1.5f + 15f) / 5f) * 5f;
        }

        public static void Start(LocationLayout L) { Par = ParFor(L); Elapsed = 0f; }

        public static void Tick(float dt)
        {
            if (!Active || Collapsed || Result != null) return;
            Elapsed += dt;
            if (Elapsed >= Par * 2f)
            {
                Collapsed = true;
                Result = "The rift collapsed - too slow";
                UI.Hud.Toast("The rift collapsed!");
            }
        }

        /// <summary>Monsters of the rift: the modifiers on top of the tier.</summary>
        public static void Apply(Enemies.Enemy e)
        {
            if (!Active) return;
            if (Has(RiftMod.Swift)) { e.speed *= 1.3f; e.attackCooldown /= 1.3f; e.windup /= 1.15f; }
            if (Has(RiftMod.Armored)) e.Health.SetMax(e.Health.max * 1.4f);
            if (Has(RiftMod.Brutal)) e.damage *= 1.3f;
        }

        public static string Rank(float t) => t <= Par ? "GOLD" : t <= Par * 1.5f ? "SILVER" : "BRONZE";

        /// <summary>The exit gate reached: rank, reward, best time. Returns the summary line.</summary>
        public static string Finish(int tier, Vector2 heroPos)
        {
            if (!Active || Result != null) return Result;
            string rank = Rank(Elapsed);
            float mult = (rank == "GOLD" ? 1.5f : rank == "SILVER" ? 1f : 0.5f) * (1f + 0.25f * Mods.Count);
            int crystals = Mathf.RoundToInt((3 + tier / 8f) * mult);
            int gold = Mathf.RoundToInt((50 + tier * 6f) * mult);
            GameState.Crystals += crystals;
            GameState.Gold += gold;
            Story.Quests.OnRift();
            if (rank == "GOLD") Items.ItemDrop.Spawn(Items.DropSource.Elite, heroPos + Vector2.up);
            float best = Best(Zone, Location);
            bool record = best <= 0f || Elapsed < best;
            if (record) { PlayerPrefs.SetFloat(BestKey(Zone, Location, GameState.Difficulty), Elapsed); PlayerPrefs.Save(); }
            Result = $"Rift closed in {Clock(Elapsed)} - {rank}{(record ? "  (new best!)" : "")}\n+{crystals} crystals   +{gold} {UI.UiKit.Coin}";
            return Result;
        }

        public static string Clock(float t) => $"{(int)t / 60}:{(int)t % 60:00}";
    }
}
