using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace Uncrowned.Core
{
    /// <summary>One location on the big world map.</summary>
    public class MapLoc
    {
        public string zone;
        /// <summary>1..10 (10 = boss lair); 0 for the town.</summary>
        public int index;
        /// <summary>Position on the map art in pixels, from the top-left.</summary>
        public Vector2 px;
        /// <summary>Locations the road comes from ("zone#index"). It opens once any of them is cleared.</summary>
        public string[] parents;
        public string Id => zone + "#" + index;
        public bool IsTown => index == 0;
        public bool IsBoss => index == WorldMapData.LocationsPerZone;
    }

    /// <summary>
    /// The big map's layout, made by Tools/ArtGen/big_map.py together with its art
    /// (Resources/Art/WorldMap/Big/map.png and nodes.txt): every location, the roads between them
    /// (they branch and merge), and how far down each region reaches.
    /// </summary>
    public static class MapLayout
    {
        public static readonly Vector2 ArtSize = new(1280, 1080);
        /// <summary>The left part of the art that holds the road and the locations; the rest is plain zone art.</summary>
        public const float RoadWidth = 640;

        static List<MapLoc> nodes;
        static Dictionary<string, MapLoc> byId;
        static readonly List<(int region, float y0, float y1)> regions = new();
        static readonly Dictionary<string, (float y0, float y1)> zones = new();

        public static IReadOnlyList<MapLoc> Nodes { get { Load(); return nodes; } }

        public static MapLoc Get(string id)
        {
            Load();
            return id != null && byId.TryGetValue(id, out var n) ? n : null;
        }

        public static MapLoc Get(string zone, int index) => Get(zone + "#" + index);

        /// <summary>Region (0..3) whose strip contains this map pixel row.</summary>
        public static int RegionAt(float y)
        {
            Load();
            foreach (var r in regions) if (y >= r.y0 && y < r.y1) return r.region;
            return 0;
        }

        public static (float y0, float y1) RegionSpan(int region)
        {
            Load();
            foreach (var r in regions) if (r.region == region) return (r.y0, r.y1);
            return (0, 0);
        }

        /// <summary>The editor enters Play without a domain reload: read nodes.txt afresh each time (it is regenerated).</summary>
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetCache() { nodes = null; byId = null; regions.Clear(); zones.Clear(); }

        /// <summary>The vertical strip of a zone's art on the map (map pixels), or null if nodes.txt has none.</summary>
        public static (float y0, float y1)? ZoneSpan(string zone)
        {
            Load();
            return zones.TryGetValue(zone, out var z) ? z : null;
        }

        static void Load()
        {
            if (nodes != null) return;
            nodes = new List<MapLoc>();
            byId = new Dictionary<string, MapLoc>();
            var asset = Resources.Load<TextAsset>("Art/WorldMap/Big/nodes");
            if (asset == null) { Debug.LogWarning("Missing Resources/Art/WorldMap/Big/nodes.txt"); return; }
            foreach (var raw in asset.text.Split('\n'))
            {
                var f = raw.Trim().Split(' ');
                if (f.Length >= 6 && f[0] == "node")
                {
                    var n = new MapLoc
                    {
                        zone = f[1],
                        index = int.Parse(f[2], CultureInfo.InvariantCulture),
                        px = new Vector2(float.Parse(f[3], CultureInfo.InvariantCulture), float.Parse(f[4], CultureInfo.InvariantCulture)),
                        parents = f[5] == "-" ? new string[0] : f[5].Split(','),
                    };
                    nodes.Add(n);
                    byId[n.Id] = n;
                }
                else if (f.Length >= 4 && f[0] == "zone")
                {
                    zones[f[1]] = (float.Parse(f[2], CultureInfo.InvariantCulture), float.Parse(f[3], CultureInfo.InvariantCulture));
                }
                else if (f.Length >= 4 && f[0] == "region")
                {
                    regions.Add((int.Parse(f[1]), float.Parse(f[2], CultureInfo.InvariantCulture), float.Parse(f[3], CultureInfo.InvariantCulture)));
                }
            }
        }
    }
}
