using System;
using System.Collections.Generic;
using UnityEngine;

namespace Uncrowned.Core
{
    /// <summary>
    /// The hero's falls in each location he has not cleared yet, kept in the save: how many and how far he got at
    /// best. The death screen shows it; clearing the location forgets it.
    /// </summary>
    public static class Tries
    {
        [Serializable]
        public class Entry
        {
            public string id;
            public int deaths;
            public float road;          // best share of the road
            public float bossLeft = 2;  // least health left to the boss, over 1 = never reached him
        }
        [Serializable] class Data { public List<Entry> list = new(); }

        const string Key = "uncrowned.tries";

        static string Id(string location) => location + "@" + GameState.Difficulty;

        static Data Load()
        {
            var json = PlayerPrefs.GetString(SaveSlots.K(Key), "");
            return string.IsNullOrEmpty(json) ? new Data() : JsonUtility.FromJson<Data>(json) ?? new Data();
        }
        static void Save(Data d) => PlayerPrefs.SetString(SaveSlots.K(Key), JsonUtility.ToJson(d));

        /// <summary>One more fall. `before` is what stood before it, null for the first; `road` under 0 does not count
        /// toward the best (he came in from the far end).</summary>
        public static Entry Fell(string location, float road, float bossLeft, out Entry before)
        {
            var d = Load();
            var e = d.list.Find(x => x.id == Id(location));
            before = e == null ? null : JsonUtility.FromJson<Entry>(JsonUtility.ToJson(e));
            if (e == null) d.list.Add(e = new Entry { id = Id(location) });
            e.deaths++;
            e.road = Mathf.Max(e.road, road);
            e.bossLeft = Mathf.Min(e.bossLeft, bossLeft);
            Save(d);
            return e;
        }

        public static void Cleared(string location)
        {
            var d = Load();
            if (d.list.RemoveAll(e => e.id == Id(location)) > 0) Save(d);
        }

        /// <summary>A new game in this slot.</summary>
        public static void Reset() => PlayerPrefs.DeleteKey(SaveSlots.K(Key));
    }
}
