using Uncrowned.UI;

namespace Uncrowned.Core
{
    /// <summary>
    /// The way back along the map's roads: the waygate at the start of a location or a town leads to the place
    /// its road comes from (MapLayout parents).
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
            var zone = WorldMapData.Get(n.zone);
            GameState.CurrentStageId = n.zone;
            if (n.IsTown) { SceneTransition.Load(zone); return; }
            GameState.CurrentLocation = n.index;
            // A new location is a new run: Hell takes its keys again, or the hero goes on Normal.
            if (!GameState.Enter(GameState.Difficulty))
            {
                GameState.Difficulty = 0;
                Hud.Toast($"Not enough abyss keys for Hell: {Travel.Name(n)} on Normal");
            }
            SceneTransition.LoadLocation(zone, n.index);
        }
    }
}
