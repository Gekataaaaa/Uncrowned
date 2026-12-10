using System.Collections.Generic;
using UnityEngine;

namespace Uncrowned.Core
{
    public enum NodeKind { Stage, Town, Kingdom }

    public class MapNode
    {
        public string id;
        public string title;
        public string description;
        public NodeKind kind;
        /// <summary>Normalized map position, (0,0) bottom-left, (1,1) top-right.</summary>
        public Vector2 pos;
        /// <summary>Node that must be cleared first (null = open from the start).</summary>
        public string requires;
        /// <summary>False for content that is not built yet.</summary>
        public bool playable;
        /// <summary>Region this zone belongs to (index into WorldMapData.Regions); towns use the region they sit in.</summary>
        public int region;
    }

    /// <summary>
    /// The road out of the Abyss, from the depths at the bottom of the map to Etheraion at the top.
    /// The world is 4 regions -> 10 zones (the map nodes) -> 10 locations per zone, 100 in all.
    /// Location 10 of a zone is the boss lair; clearing it clears the zone and opens the next one.
    /// See Docs/Darkrise.md.
    /// </summary>
    public static class WorldMapData
    {
        public const int LocationsPerZone = 10;

        public static readonly string[] Regions = { "I. The Upper Abyss", "II. The Deep Abyss", "III. The Ashen Border", "IV. Etheraion" };

        public static readonly MapNode[] Nodes =
        {
            // Towns: Lastlight where the climb starts, then one inside each later region, off the road between two
            // of its levels. Which level opens a town is the map's road (TownGate); requires is only the fallback.
            new() { id = "town", region = 0, title = "Lastlight", kind = NodeKind.Town, pos = new(0.03f, 0.06f), playable = true,
                description = "A hidden refuge at the bottom of the Abyss. A fire, a forge, and people who don't ask about your eyes." },
            new() { id = "town2", region = 1, title = "Gallows Rest", kind = NodeKind.Town, pos = new(0.95f, 0.3f), requires = "1-3", playable = true,
                description = "A camp of exiles strung along the old gallows ropes, where the Upper Abyss gives way to the Deep." },
            new() { id = "town3", region = 2, title = "Cinderwatch", kind = NodeKind.Town, pos = new(0.95f, 0.5f), requires = "1-5", playable = true,
                description = "Deserters of the border keep a watchfire at the mouth of the Abyss. The first sky you have seen in years." },
            new() { id = "town4", region = 3, title = "Lowgate", kind = NodeKind.Town, pos = new(0.95f, 0.7f), requires = "2-2", playable = true,
                description = "The slums under the walls of Etheraion, where the kingdom keeps what it will not look at." },
            new() { id = "1-1", region = 0, title = "1-1  The Pit of Exiles", kind = NodeKind.Stage, pos = new(0.12f, 0.06f), playable = true,
                description = "Where the kingdom throws what it fears. You wake here, bruised and barefoot, with a rusted blade at your side." },
            new() { id = "1-2", region = 0, title = "1-2  Weeping Hollows", kind = NodeKind.Stage, pos = new(0.44f, 0.17f), requires = "1-1", playable = true,
                description = "Caverns that cry in borrowed voices. The Sentinels keep their silent watch." },
            new() { id = "1-3", region = 0, title = "1-3  Chasm of Echoes", kind = NodeKind.Stage, pos = new(0.24f, 0.27f), requires = "1-2", playable = true,
                description = "Every step answers back. Something large moves below." },
            new() { id = "1-4", region = 1, title = "1-4  The Jailer's Descent", kind = NodeKind.Stage, pos = new(0.42f, 0.33f), requires = "1-3", playable = true,
                description = "Chains, keys and the warden who never lets an exile go." },
            new() { id = "1-5", region = 1, title = "1-5  Throne of the Eyeless", kind = NodeKind.Stage, pos = new(0.6f, 0.4f), requires = "1-4", playable = true,
                description = "The Eyeless Sovereign rules the Abyss and hoards the eyes of the damned. He wants yours." },
            new() { id = "2-1", region = 2, title = "2-1  The Ashen Wilds", kind = NodeKind.Stage, pos = new(0.58f, 0.64f), requires = "1-5", playable = true,
                description = "Burnt forests between the Abyss and the old border. The crown set them alight so no exile could walk out." },
            new() { id = "2-2", region = 2, title = "2-2  Shattered March", kind = NodeKind.Stage, pos = new(0.4f, 0.74f), requires = "2-1", playable = true,
                description = "The frontier forts that once guarded your father's realm. Their dead still hold the line." },
            new() { id = "3-1", region = 3, title = "3-1  The Gilded Gate", kind = NodeKind.Stage, pos = new(0.66f, 0.8f), requires = "2-2", playable = true,
                description = "The first sky in years. The walls of Etheraion, and the knight who once carried you out through them." },
            new() { id = "3-2", region = 3, title = "3-2  Cathedral of the Eye", kind = NodeKind.Stage, pos = new(0.24f, 0.86f), requires = "3-1", playable = true,
                description = "Where the law of the eyes was written. Every window watches you." },
            new() { id = "etheraion", region = 3, title = "3-3  Throne of Etheraion", kind = NodeKind.Kingdom, pos = new(0.5f, 0.9f), requires = "3-2", playable = true,
                description = "Your father still sits on the throne. Take back the crown." },
        };

        public static MapNode Get(string id)
        {
            foreach (var n in Nodes) if (n.id == id) return n;
            return null;
        }

        /// <summary>The location whose clearing opens this town: its road on the big map (MapLayout), else requires.</summary>
        public static string TownGate(MapNode town)
        {
            var loc = MapLayout.Get(town.id, 0);
            return loc != null && loc.parents.Length > 0 ? loc.parents[0] : town.requires;
        }

        /// <summary>The town that clearing this location ("1-4#6") opens, if any: the hero walks straight there.</summary>
        public static MapNode TownAfter(string locationId)
        {
            foreach (var n in Nodes) if (n.kind == NodeKind.Town && TownGate(n) == locationId) return n;
            return null;
        }

        /// <summary>Climb order of a location id "zone#index" (or a zone id: its first location).</summary>
        static int TierOf(string id)
        {
            int h = id.IndexOf('#');
            return h < 0 ? Tier(id, 1) : Tier(id.Substring(0, h), int.TryParse(id.Substring(h + 1), out var i) ? i : 1);
        }

        /// <summary>Where a fallen hero goes back to: the open town that lies furthest along the climb but not
        /// past this zone (Lastlight if nothing else).</summary>
        public static MapNode HomeTown(string zone)
        {
            MapNode best = Get("town");
            var node = Get(zone);
            int here = node != null && node.kind != NodeKind.Town ? Tier(zone, LocationsPerZone) : int.MaxValue, bestTier = -1;
            foreach (var n in Nodes)
            {
                var gate = n.kind == NodeKind.Town ? TownGate(n) : null;
                if (gate == null || !IsUnlocked(n)) continue;
                int t = TierOf(gate);
                if (t <= here && t > bestTier) { best = n; bestTier = t; }
            }
            return best;
        }

        public static bool IsUnlocked(MapNode n)
        {
            var need = n.kind == NodeKind.Town ? TownGate(n) : n.requires;
            return need == null || GameState.IsCleared(need);
        }

        // ---- Locations inside a zone

        /// <summary>Save id of a location: "1-2#3".</summary>
        public static string LocationId(string zone, int index) => zone + "#" + index;

        public static bool IsBossLocation(int index) => index == LocationsPerZone;

        /// <summary>
        /// A location opens once any location the road comes from (inside its zone, see MapLayout) is cleared;
        /// the first one of a zone opens with the zone itself.
        /// </summary>
        public static bool IsLocationUnlocked(MapNode zone, int index)
        {
            if (!IsUnlocked(zone)) return false;
            var loc = MapLayout.Get(zone.id, index);
            if (loc == null) return index <= 1 || GameState.IsCleared(LocationId(zone.id, index - 1));
            bool hasInside = false;
            foreach (var p in loc.parents)
            {
                if (!p.StartsWith(zone.id + "#")) continue;
                hasInside = true;
                if (GameState.IsCleared(p)) return true;
            }
            return !hasInside;
        }

        /// <summary>
        /// Plays the whole map through on paper: from a new game, keeps clearing whatever is open (locations,
        /// boss lairs open the next zones) until nothing new opens. Every location and town must be reached.
        /// Uses its own record of what is cleared, so the save is untouched. Returns what can never be reached.
        /// </summary>
        public static List<string> ValidateReachability()
        {
            var cleared = new HashSet<string>();
            bool ZoneOpen(MapNode z) => z.requires == null || cleared.Contains(z.requires);
            bool Open(MapLoc n)
            {
                var z = Get(n.zone);
                if (z == null) return false;
                if (n.IsTown) { var g = TownGate(z); return g == null || cleared.Contains(g); }
                if (!ZoneOpen(z)) return false;
                bool inside = false;
                foreach (var p in n.parents)
                {
                    if (!p.StartsWith(n.zone + "#")) continue;
                    inside = true;
                    if (cleared.Contains(p)) return true;
                }
                return !inside;
            }
            bool changed = true;
            while (changed)
            {
                changed = false;
                foreach (var n in MapLayout.Nodes)
                {
                    if (cleared.Contains(n.Id) || !Open(n)) continue;
                    cleared.Add(n.Id);
                    if (n.IsBoss) cleared.Add(n.zone);
                    changed = true;
                }
            }
            var missing = new List<string>();
            foreach (var n in MapLayout.Nodes) if (!cleared.Contains(n.Id)) missing.Add(n.Id);
            foreach (var z in Nodes) if (z.kind != NodeKind.Town && !cleared.Contains(z.id)) missing.Add("zone " + z.id);
            return missing;
        }

        /// <summary>
        /// How strong a location's monsters are (0..198), the same on every difficulty: the tier of its monster level
        /// (Balance.MapLevel, 1..150 over the map) on the curves the monsters, experience and coins were tuned on
        /// (levels 1..100 one tier each, above 100 two tiers per level; LootTable.MonsterLevel turns it back).
        /// The difficulty multiplies on top (Enemy.ApplyTier); the layout comes from the plain tier.
        /// </summary>
        public static int PowerTier(string zone, int index)
        {
            return Balance.TierOfLevel(Balance.MapLevel(Tier(zone, index)));
        }

        /// <summary>0..99 across the whole world: sets enemy level and how complex the location's layout is.</summary>
        public static int Tier(string zone, int index)
        {
            int z = 0;
            foreach (var n in Nodes)
            {
                if (n.kind == NodeKind.Town) continue;
                if (n.id == zone) return z * LocationsPerZone + index - 1;
                z++;
            }
            return 0;
        }

        static readonly string[] Numerals = { "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X" };

        public static string LocationName(MapNode zone, int index)
        {
            string name = zone.title;
            int split = name.IndexOf("  ", System.StringComparison.Ordinal);
            if (split > 0) name = name.Substring(split).Trim();
            return IsBossLocation(index) ? name + " - the Lair" : name + " " + Numerals[index - 1];
        }
    }
}
