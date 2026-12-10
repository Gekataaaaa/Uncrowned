using System;
using UnityEngine;

namespace Uncrowned.Core
{
    /// <summary>
    /// Several saves side by side. Every save key ("uncrowned.gold", "uncrowned.hero"...) goes through <see cref="K"/>:
    /// slot 0 keeps the old keys (the save made before slots existed is slot 0), slot N reads "uncrowned.sN.gold".
    /// Settings (volume, shake, numbers) and the Crown Shop's paid relics stay shared by all saves.
    /// </summary>
    public static class SaveSlots
    {
        public const int Count = 5;
        const string Prefix = "uncrowned.";
        const string CurrentKey = "uncrowned.slot";

        /// <summary>The save the game reads and writes now.</summary>
        public static int Current
        {
            get => Mathf.Clamp(PlayerPrefs.GetInt(CurrentKey, 0), 0, Count - 1);
            private set => PlayerPrefs.SetInt(CurrentKey, value);
        }

        /// <summary>A save key in the current slot.</summary>
        public static string K(string key) => KeyFor(Current, key);

        public static string KeyFor(int slot, string key) =>
            slot == 0 || !key.StartsWith(Prefix) ? key : $"{Prefix}s{slot}.{key.Substring(Prefix.Length)}";

        public static bool Used(int slot) => PlayerPrefs.GetInt(KeyFor(slot, GameState.SaveKey), 0) == 1;

        public static bool Any
        {
            get { for (int i = 0; i < Count; i++) if (Used(i)) return true; return false; }
        }

        /// <summary>First empty slot, -1 when all are taken.</summary>
        public static int FirstFree()
        {
            for (int i = 0; i < Count; i++) if (!Used(i)) return i;
            return -1;
        }

        /// <summary>Makes `slot` the save the game uses; the cached hero and bag are read again from it.</summary>
        public static void Select(int slot)
        {
            PlayerPrefs.Save();
            Current = slot;
            Items.Inventory.Forget();
            Player.HeroProgress.Forget();
            PlayerPrefs.Save();
        }

        /// <summary>Marks the slot empty; its keys are wiped when a new game takes it (GameState.NewGame).</summary>
        public static void Delete(int slot)
        {
            PlayerPrefs.SetInt(KeyFor(slot, GameState.SaveKey), 0);
            PlayerPrefs.Save();
        }

        /// <summary>Stamps the current save with the time (the save card shows it). Called on each disk write.</summary>
        public static void Touch(bool force = false)
        {
            // the menu itself does not count as playing (alt-tab there would move the date)
            if (Used(Current) && (force || UnityEngine.SceneManagement.SceneManager.GetActiveScene().name != GameState.MainMenuScene)) PlayerPrefs.SetString(K("uncrowned.played"), DateTime.Now.ToString("o"));
        }

        // ---------------------------------------------------------------- what a save card shows

        [Serializable] class HeroPeek { public int level = 1; }

        public struct Info
        {
            public bool used;
            public int level, gold;
            public string stage;      // "1-3  Chasm of Echoes"
            public int location;      // 1..10 in that zone
            public DateTime? played;
        }

        public static Info Read(int slot)
        {
            var info = new Info { used = Used(slot) };
            if (!info.used) return info;
            var json = PlayerPrefs.GetString(KeyFor(slot, "uncrowned.hero"), "");
            var hero = string.IsNullOrEmpty(json) ? null : JsonUtility.FromJson<HeroPeek>(json);
            info.level = hero?.level ?? 1;
            info.gold = PlayerPrefs.GetInt(KeyFor(slot, "uncrowned.gold"), 0);
            if (DateTime.TryParse(PlayerPrefs.GetString(KeyFor(slot, "uncrowned.played"), ""), null,
                    System.Globalization.DateTimeStyles.RoundtripKind, out var t)) info.played = t;

            // The current stage: the first zone whose boss still stands, and the first location there not cleared.
            MapNode last = null;
            foreach (var n in WorldMapData.Nodes)
            {
                if (n.kind == NodeKind.Town) continue;
                last = n;
                if (Cleared(slot, n.id)) continue;
                info.stage = n.title;
                info.location = 1;
                for (int i = 1; i <= WorldMapData.LocationsPerZone; i++)
                    if (Cleared(slot, WorldMapData.LocationId(n.id, i))) info.location = Mathf.Min(WorldMapData.LocationsPerZone, i + 1);
                return info;
            }
            info.stage = last != null ? last.title : "";
            info.location = WorldMapData.LocationsPerZone;
            return info;
        }

        static bool Cleared(int slot, string id)
        {
            for (int d = 0; d < GameState.DifficultyNames.Length; d++)
                if (PlayerPrefs.GetInt(KeyFor(slot, GameState.ClearedKey(id, d)), 0) == 1) return true;
            return false;
        }
    }
}
