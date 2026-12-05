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

        const string SaveKey = "uncrowned.save";
        const string ClearedPrefix = "uncrowned.cleared.";

        // ---------------------------------------------------------------- difficulty

        public static readonly string[] DifficultyNames = { "Normal", "Nightmare", "Hell" };

        /// <summary>
        /// 0 Normal, 1 Nightmare, 2 Hell. Each has its own map progress; monsters are 50 tiers stronger per step,
        /// loot is higher level, drops more often and better. Beating the king opens the next one.
        /// </summary>
        public static int Difficulty
        {
            get => Mathf.Clamp(PlayerPrefs.GetInt("uncrowned.difficulty", 0), 0, MaxDifficulty);
            set { PlayerPrefs.SetInt("uncrowned.difficulty", Mathf.Clamp(value, 0, MaxDifficulty)); PlayerPrefs.Save(); }
        }

        /// <summary>Highest difficulty opened so far.</summary>
        public static int MaxDifficulty => PlayerPrefs.GetInt("uncrowned.maxdifficulty", 0);

        static string Key(string id, int d) => ClearedPrefix + (d > 0 ? $"d{d}." : "") + id;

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
            get => PlayerPrefs.GetInt(CrystalKey, 0);
            set => PlayerPrefs.SetInt(CrystalKey, value);
        }

        /// <summary>Scrap: metal shavings from salvaged gear, for crafting at the Armorer.</summary>
        public static int Scrap
        {
            get => PlayerPrefs.GetInt("uncrowned.scrap", 0);
            set => PlayerPrefs.SetInt("uncrowned.scrap", value);
        }

        /// <summary>Gem dust: from shattered gems, for cutting new ones at the Artisan.</summary>
        public static int Dust
        {
            get => PlayerPrefs.GetInt("uncrowned.dust", 0);
            set => PlayerPrefs.SetInt("uncrowned.dust", value);
        }

        public static int Gold
        {
            get => PlayerPrefs.GetInt(GoldKey, 0);
            set => PlayerPrefs.SetInt(GoldKey, value);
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
        static void SaveOnFocusLoss() => Application.focusChanged += focused => { if (!focused) PlayerPrefs.Save(); };

        public static bool HasSave => PlayerPrefs.GetInt(SaveKey, 0) == 1;

        public static void NewGame()
        {
            foreach (var node in WorldMapData.Nodes)
            {
                for (int d = 0; d < DifficultyNames.Length; d++)
                {
                    PlayerPrefs.DeleteKey(Key(node.id, d));
                    for (int i = 1; i <= WorldMapData.LocationsPerZone; i++)
                    {
                        PlayerPrefs.DeleteKey(Key(WorldMapData.LocationId(node.id, i), d));
                        PlayerPrefs.DeleteKey(Rift.BestKey(node.id, i, d));
                    }
                }
            }
            PlayerPrefs.DeleteKey(GoldKey);
            PlayerPrefs.DeleteKey(CrystalKey);
            PlayerPrefs.DeleteKey("uncrowned.dust");
            PlayerPrefs.DeleteKey("uncrowned.difficulty");
            PlayerPrefs.DeleteKey("uncrowned.maxdifficulty");
            PlayerPrefs.DeleteKey("uncrowned.scrap");
            Story.Quests.ResetAll();
            foreach (Player.Potion p in System.Enum.GetValues(typeof(Player.Potion))) PlayerPrefs.DeleteKey("uncrowned.potion." + p.ToString().ToLowerInvariant());
            Items.Inventory.Reset();
            Player.HeroProgress.Reset();
            PlayerPrefs.SetInt(SaveKey, 1);
            PlayerPrefs.Save();
        }

        /// <summary>Cleared on the current difficulty.</summary>
        public static bool IsCleared(string id) => PlayerPrefs.GetInt(Key(id, Difficulty), 0) == 1;
        /// <summary>Cleared on any difficulty (the story counts a boss once).</summary>
        public static bool IsClearedAny(string id) => PlayerPrefs.GetInt(Key(id, 0), 0) == 1 || PlayerPrefs.GetInt(Key(id, 1), 0) == 1 || PlayerPrefs.GetInt(Key(id, 2), 0) == 1;

        public static void MarkCleared(string id)
        {
            PlayerPrefs.SetInt(Key(id, Difficulty), 1);
            // The king falls: the next difficulty opens.
            if (id == "etheraion" && Difficulty >= MaxDifficulty && MaxDifficulty < DifficultyNames.Length - 1)
            {
                PlayerPrefs.SetInt("uncrowned.maxdifficulty", MaxDifficulty + 1);
                UI.Hud.Toast(DifficultyNames[MaxDifficulty] + " difficulty is open (world map)");
            }
            PlayerPrefs.Save();
        }
    }
}
