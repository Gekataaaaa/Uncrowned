using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.Core.Levels;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.Scenes
{
    /// <summary>
    /// The picture of a location on the map card, put together from what the location is built of: a stretch of its own
    /// backdrop, its ground, two of its own scenery pieces and a couple of the zone's monsters; a lair shows the arena and
    /// the boss, a town its houses. Every location has its own backdrop and scenery, so no two pictures are alike.
    /// </summary>
    public static class LocationPreview
    {
        const float S = 2f;          // screen units per art pixel
        const float Ground = 44f;    // the road's top over the picture's bottom edge
        const float DrawnGround = 30f * S;   // where the backdrops' own ground line is

        /// <summary>Fills `frame` (a masked box; cleared first).</summary>
        public static void Build(RectTransform frame, string zone, int index, bool open)
        {
            foreach (Transform c in frame) Object.Destroy(c.gameObject);
            float w = frame.sizeDelta.x;
            bool town = index == 0, lair = !town && WorldMapData.IsBossLocation(index);
            var rng = new System.Random((zone + "#" + index).Length * 31 + index * 97 + zone[^1]);
            var light = open ? Color.white : new Color(0.3f, 0.33f, 0.36f);   // a place not reached yet stays in the dark

            var theme = town ? null : StageTheme.For(zone);
            string folder = town ? zone switch { "town2" => "Towns/GallowsRest", "town3" => "Towns/Cinderwatch", "town4" => "Towns/Lowgate", _ => "Town" }
                : lair ? theme.arena : ZoneScenery.Has(zone) ? ZoneScenery.Folder(zone, index) : theme.folder;

            float along = (float)rng.NextDouble();
            foreach (var layer in new[] { "0_sky", "1_far", "1_back", "2_mid" })
            {
                var s = ArtKit.Sprite(folder + "/" + layer, warnIfMissing: false);
                if (s == null) continue;
                var size = s.rect.size * S;
                var img = UiKit.Image(frame, layer, light, Vector2.zero, new Vector2(-(size.x - w) * (size.x > w * 2f ? along : 0.5f), Ground - DrawnGround), size, s);
                img.rectTransform.pivot = Vector2.zero;
                img.raycastTarget = false;
            }

            if (town)
            {
                string houses = folder == "Town" ? "Towns/Lastlight" : folder;
                Stand(frame, houses + "/house_large", w * 0.22f, light);
                Stand(frame, houses + "/landmark", w * 0.55f, light);
                Stand(frame, houses + "/house_small", w * 0.83f, light);
            }
            else if (!lair && ZoneScenery.Has(zone))
            {
                // Two pieces of this very location, on either side.
                var pieces = ZoneScenery.Standing(zone, index);
                int first = pieces.Count > 0 ? rng.Next(pieces.Count) : 0;
                var dim = new Color(light.r / 1.15f, light.g / 1.15f, light.b / 1.15f);
                if (pieces.Count > 0) Stand(frame, pieces[first], w * 0.2f, dim);
                if (pieces.Count > 1) Stand(frame, pieces[(first + 1 + rng.Next(pieces.Count - 1)) % pieces.Count], w * 0.8f, dim);
            }

            var tile = ArtKit.Sprite(folder + "/ground_tile", warnIfMissing: false);
            if (tile != null)
                for (float x = 0; x < w; x += tile.rect.width * S)
                {
                    var g = UiKit.Image(frame, "Ground", light, Vector2.zero, new Vector2(x, Ground), tile.rect.size * S, tile);
                    g.rectTransform.pivot = new Vector2(0, 1);
                    g.raycastTarget = false;
                }

            if (town) Stand(frame, "Hero/knight_idle0", w * 0.4f, light, -3f);
            else if (lair) Stand(frame, "Mobs/" + theme.boss, w * 0.58f, light, -3f);
            else
            {
                // The pair changes from location to location; every third one shows the zone's heavy.
                int n = theme.grunts.Length;
                string a = theme.grunts[index % n], b = index % 3 == 0 ? theme.brute : theme.grunts[(index + 1 + index / n) % n];
                float mid = 0.44f + 0.08f * (float)rng.NextDouble();
                Stand(frame, "Mobs/" + a, w * (mid - 0.09f), light, StageTheme.Flies(a) ? 46f : -3f, flip: true);
                if (b != a) Stand(frame, "Mobs/" + b, w * (mid + 0.13f), light, StageTheme.Flies(b) ? 54f : -3f);
            }
        }

        /// <summary>A sprite standing on the road at x (its own pivot: the feet), `up` units over it.</summary>
        static void Stand(Transform frame, string path, float x, Color color, float up = 0f, bool flip = false)
        {
            var s = ArtKit.Sprite(path, warnIfMissing: false);
            if (s == null) return;
            // the tallest bosses (the king, the stag) are drawn smaller, in quarter steps, to show them whole
            float room = ((RectTransform)frame).rect.height - Ground - 8f;
            float k = Mathf.Min(S, Mathf.Floor(room / s.rect.height * 4f) / 4f);
            var img = UiKit.Image(frame, path, color, Vector2.zero, new Vector2(Mathf.Round(x), Ground + up), s.rect.size * k, s);
            img.rectTransform.pivot = new Vector2(s.pivot.x / s.rect.width, s.pivot.y / s.rect.height);
            if (flip) img.rectTransform.localScale = new Vector3(-1, 1, 1);
            img.raycastTarget = false;
        }
    }
}
