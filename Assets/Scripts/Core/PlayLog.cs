using System;
using System.IO;
using Uncrowned.Enemies;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Uncrowned.Core
{
    /// <summary>
    /// What happened in a play session, one JSON line per event, in a file of its own under
    /// persistentDataPath/PlayLog: how long people play, where they fall and where they stop (Tools/play_log.py reads
    /// it). It stays on the machine: nothing is sent, and nothing in it says who plays. See Docs/PlayLog.md.
    /// </summary>
    public static class PlayLog
    {
        [Serializable]
        class Row
        {
            public string ev;
            public float t;          // seconds since the game started
            public string loc;       // "1-3#4", empty outside a location
            public string state;     // StageDirector.State
            public float road;       // share of the road behind him
            public float boss;       // share of the boss's health left, -1 when there is no boss fight
            public int diff, slot, level;
            public string by, move;  // death: whose blow and which
            public int n;            // death: how many in this location; revive: crystals paid
            public string info;      // start: version, "editor" in the editor; scene: its name
        }

        static string file;

        /// <summary>The location being played (PrototypeBootstrap sets it).</summary>
        public static StageDirector Stage;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Begin()
        {
            Stage = null;
            try
            {
                string dir = Path.Combine(Application.persistentDataPath, "PlayLog");
                Directory.CreateDirectory(dir);
                file = Path.Combine(dir, DateTime.Now.ToString("yyyy-MM-dd_HH-mm-ss") + ".jsonl");
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException) { file = null; }
            Add("start", info: Application.version + (Application.isEditor ? " editor" : ""));
            SceneManager.sceneLoaded -= OnScene;
            SceneManager.sceneLoaded += OnScene;
            Application.focusChanged -= OnFocus;
            Application.focusChanged += OnFocus;
            Application.quitting -= OnQuit;
            Application.quitting += OnQuit;
        }

        static void OnScene(Scene s, LoadSceneMode _) => Add("scene", info: s.name);
        static void OnFocus(bool on) => Add(on ? "back" : "away");   // time in another window is not play time
        static void OnQuit() => Add("quit");

        public static void Add(string ev, string by = null, string move = null, int n = 0, string info = null)
        {
            if (file == null || Enemy.NoRewards) return;   // not the test room
            var row = new Row
            {
                ev = ev, t = Mathf.Round(Time.realtimeSinceStartup * 10f) / 10f, boss = -1f, by = by, move = move, n = n, info = info,
                diff = GameState.Difficulty, slot = SaveSlots.Current, level = Player.HeroProgress.Level,
            };
            if (Stage != null && Stage.Layout != null)
            {
                row.loc = WorldMapData.LocationId(Stage.stageId, Stage.locationIndex);
                row.state = Stage.Current.ToString();
                row.road = Stage.Progress;
                if (Stage.Boss != null) row.boss = Stage.Boss.Health.Current / Stage.Boss.Health.max;
            }
            try { File.AppendAllText(file, JsonUtility.ToJson(row) + "\n"); }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException) { file = null; }   // a full or locked disk must not stop the game
        }
    }
}
