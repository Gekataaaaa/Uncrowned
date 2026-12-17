using Uncrowned.UI;

namespace Uncrowned.Core
{
    /// <summary>
    /// The way along the map's roads (MapLayout parents): the waygate at the start of a location or a town leads to the place
    /// its road comes from, the one at a location's end straight on to the next location.
    /// </summary>
    public static class Travel
    {
        static string previous, current;
        static bool atExit;

        /// <summary>Call when a place starts. Returns true if the hero came back into it through a back gate (so he stands at its far end).</summary>
        public static bool Arrive(string id)
        {
            if (id != current) { previous = current; current = id; }
            bool r = atExit;
            atExit = false;
            return r;
        }

        /// <summary>
        /// Where the gate back from this place leads, or null. Where two roads meet: the one the hero came by,
        /// else one he has cleared.
        /// </summary>
        public static MapLoc Behind(string id)
        {
            var here = MapLayout.Get(id);
            if (here == null) return null;
            MapLoc best = null;
            int bestScore = -1;
            foreach (var p in here.parents)
            {
                var n = MapLayout.Get(p);
                if (n == null || !Open(n)) continue;
                int score = p == previous ? 2 : !n.IsTown && GameState.IsCleared(p) ? 1 : 0;
                if (score > bestScore) { best = n; bestScore = score; }
            }
            return best;
        }

        /// <summary>
        /// Where the gate at the end of location `id` leads once it is cleared: the next location on its road, never a town
        /// (those are reached from the map and the pause menu). Where the road forks, one not cleared yet, the main road
        /// first; a branch that ends leads to one still to clear: in its own zone, else further on, else anywhere.
        /// Null when nothing is left: the map.
        /// </summary>
        public static MapLoc Ahead(string id)
        {
            string zone = MapLayout.Get(id)?.zone;
            MapLoc on = null, here = null, further = null, left = null;
            bool passed = false;   // the list has come to this zone
            foreach (var n in MapLayout.Nodes)   // in the order of the climb
            {
                passed |= n.zone == zone;
                if (n.IsTown || n.Id == id || !Open(n)) continue;
                bool fresh = !GameState.IsCleared(n.Id);
                if (System.Array.IndexOf(n.parents, id) >= 0 && (on == null || (fresh && GameState.IsCleared(on.Id)))) on = n;
                if (!fresh) continue;
                left ??= n;
                if (n.zone == zone) here ??= n;
                else if (passed) further ??= n;
            }
            return on ?? here ?? further ?? left;
        }

        static bool Open(MapLoc n)
        {
            var zone = WorldMapData.Get(n.zone);
            return zone != null && (n.IsTown ? WorldMapData.IsUnlocked(zone) : WorldMapData.IsLocationUnlocked(zone, n.index));
        }

        public static string Name(MapLoc n)
        {
            var zone = WorldMapData.Get(n.zone);
            return n.IsTown ? zone.title : WorldMapData.LocationName(zone, n.index);
        }

        /// <summary>Through the gate back: the hero comes out at the far end of that place.</summary>
        public static void GoBack(MapLoc n)
        {
            if (SceneTransition.Busy) return;
            atExit = true;
            Go(n);
        }

        /// <summary>To the start of a location, or to a town. A new location is a new run: Hell takes its keys again, or the hero
        /// goes on Normal.</summary>
        public static void Go(MapLoc n)
        {
            if (SceneTransition.Busy) return;
            var zone = WorldMapData.Get(n.zone);
            GameState.CurrentStageId = n.zone;
            if (n.IsTown) { SceneTransition.Load(zone); return; }
            GameState.CurrentLocation = n.index;
            if (!GameState.Enter(GameState.Difficulty))
            {
                GameState.Difficulty = 0;
                Hud.Toast($"{UiKit.Key} {GameState.Keys} / {GameState.HellKeys}: Normal");
            }
            SceneTransition.LoadLocation(zone, n.index);
        }
    }
}
