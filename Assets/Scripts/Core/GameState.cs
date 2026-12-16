using UnityEngine;

namespace Uncrowned.Core
{
    /// <summary>Scene names and save progress (PlayerPrefs for now).</summary>
    public static class GameState
    {
        public const string MainMenuScene = "MainMenu";
        public const string WorldMapScene = "WorldMap";
        public const string TownScene = "Town";
        public const string StageScene = "Stage";

        internal const string SaveKey = "uncrowned.save";
        const string ClearedPrefix = "uncrowned.cleared.";
        static string K(string key) => SaveSlots.K(key);

        // ---------------------------------------------------------------- difficulty

        public static readonly string[] DifficultyNames = { "Normal", "Hard", "Hell" };

        /// <summary>
        /// 0 Normal, 1 Hard, 2 Hell: picked in the location window on the map for each run, any location,
        /// cleared or not. One map and one progress; the monsters keep their level and only grow stronger
        /// (Balance.DifficultyHealth, DifficultyDamage), the rewards grow with them (Balance.DifficultyReward). Hell costs HellKeys
        /// abyss keys per run.
        /// </summary>
        public static int Difficulty
        {
            get => Mathf.Clamp(PlayerPrefs.GetInt(K("uncrowned.difficulty"), 0), 0, DifficultyNames.Length - 1);
            set => PlayerPrefs.SetInt(K("uncrowned.difficulty"), Mathf.Clamp(value, 0, DifficultyNames.Length - 1));
        }

        /// <summary>Abyss keys (a resource in the pouch, Inventory): monsters drop them, Hell takes this many per run.</summary>
        public const string KeyId = "abyss_key";
        public const int HellKeys = 10;
        public static int Keys => Items.Inventory.ResCount(KeyId);

        /// <summary>Sets the difficulty for the next run; Hell takes its keys now (false and nothing taken if short).</summary>
        public static bool Enter(int difficulty)
        {
            if (difficulty >= 2 && !Items.Inventory.TakeRes(KeyId, HellKeys)) return false;
            Difficulty = difficulty;
            return true;
        }

        // Old saves kept a progress per difficulty under "d1." / "d2."; those still count as cleared.
        internal static string ClearedKey(string id, int d) => ClearedPrefix + (d > 0 ? $"d{d}." : "") + id;
        static string Key(string id, int d) => K(ClearedKey(id, d));

        const string GoldKey = "uncrowned.gold";
        const string CrystalKey = "uncrowned.crystals";

        /// <summary>Zone the player picked on the world map (a map node id: "1-2", "etheraion", "town").</summary>
        public static string CurrentStageId = "1-1";
        /// <summary>Location inside that zone, 1..WorldMapData.LocationsPerZone.</summary>
        public static int CurrentLocation = 1;

        public static string CurrentLocationId => WorldMapData.LocationId(CurrentStageId, CurrentLocation);

        /// <summary>Abyss crystals: the rarer currency (elites, bosses, chests), for the forge later.</summary>
        public static int Crystals
        {
            get => PlayerPrefs.GetInt(K(CrystalKey), 0);
            set => PlayerPrefs.SetInt(K(CrystalKey), value);
        }

        /// <summary>Scrap: metal shavings from salvaged gear, for crafting at the Armorer.</summary>
        public static int Scrap
        {
            get => PlayerPrefs.GetInt(K("uncrowned.scrap"), 0);
            set => PlayerPrefs.SetInt(K("uncrowned.scrap"), value);
        }

        /// <summary>Gem dust: from shattered gems, for cutting new ones at the Artisan.</summary>
        public static int Dust
        {
            get => PlayerPrefs.GetInt(K("uncrowned.dust"), 0);
            set => PlayerPrefs.SetInt(K("uncrowned.dust"), value);
        }

        public static int Gold
        {
            get => PlayerPrefs.GetInt(K(GoldKey), 0);
            set => PlayerPrefs.SetInt(K(GoldKey), value);
        }

        /// <summary>Takes gold and crystals if there are enough of both; false (nothing taken) if not.</summary>
        public static bool Pay(int gold, int crystals = 0)
        {
            if (Gold < gold || Crystals < crystals) return false;
            Gold -= gold;
            Crystals -= crystals;
            return true;
        }

        // Currency, bag and hero setters only write PlayerPrefs in memory (a coin shower would hit the disk dozens of
        // times); the disk write happens on every scene change (SceneTransition), on focus loss and on quit (Unity).
        [RuntimeInitializeOnLoadMethod]
        static void SaveOnFocusLoss() => Application.focusChanged += focused => { if (!focused) { SaveSlots.Touch(); PlayerPrefs.Save(); } };

        /// <summary>Any save in any slot (the menu's Continue).</summary>
        public static bool HasSave => SaveSlots.Any;

        /// <summary>Starts a new game in `slot` (SaveSlots.FirstFree()); the other saves are left alone.</summary>
        public static void NewGame(int slot)
        {
            SaveSlots.Select(slot);
            foreach (var node in WorldMapData.Nodes)
            {
                for (int d = 0; d < DifficultyNames.Length; d++)
                {
                    PlayerPrefs.DeleteKey(Key(node.id, d));
                    for (int i = 1; i <= WorldMapData.LocationsPerZone; i++)
                        PlayerPrefs.DeleteKey(Key(WorldMapData.LocationId(node.id, i), d));
                }
            }
            PlayerPrefs.DeleteKey(K(GoldKey));
            PlayerPrefs.DeleteKey(K(CrystalKey));
            PlayerPrefs.DeleteKey(K("uncrowned.dust"));
            PlayerPrefs.DeleteKey(K("uncrowned.difficulty"));
            PlayerPrefs.DeleteKey(K("uncrowned.maxdifficulty"));   // (old saves)
            PlayerPrefs.DeleteKey(K("uncrowned.scrap"));
            Tries.Reset();
            Items.ItemDrop.ForgetCrown();
            Story.Quests.ResetAll();
            foreach (Player.Potion p in System.Enum.GetValues(typeof(Player.Potion))) PlayerPrefs.DeleteKey(K("uncrowned.potion." + p.ToString().ToLowerInvariant()));
            Items.Inventory.Reset();
            Player.HeroProgress.Reset();
            PlayerPrefs.SetInt(K(SaveKey), 1);
            PlayLog.Add("newgame");
            SaveSlots.Touch(force: true);
            PlayerPrefs.Save();
        }

        /// <summary>Cleared on any difficulty: there is one progress.</summary>
        public static bool IsCleared(string id) => IsClearedAny(id);
        /// <summary>Cleared on any difficulty (the story counts a boss once).</summary>
        public static bool IsClearedAny(string id) => PlayerPrefs.GetInt(Key(id, 0), 0) == 1 || PlayerPrefs.GetInt(Key(id, 1), 0) == 1 || PlayerPrefs.GetInt(Key(id, 2), 0) == 1;

        /// <summary>Cleared on this difficulty or a harder one: the marks under a stop on the map.</summary>
        public static bool IsClearedOn(string id, int difficulty)
        {
            for (int d = difficulty; d < DifficultyNames.Length; d++) if (PlayerPrefs.GetInt(Key(id, d), 0) == 1) return true;
            return false;
        }

        public static void MarkCleared(string id)
        {
            PlayerPrefs.SetInt(Key(id, 0), 1);
            PlayerPrefs.SetInt(Key(id, Difficulty), 1);
            PlayerPrefs.Save();
        }
    }
}
