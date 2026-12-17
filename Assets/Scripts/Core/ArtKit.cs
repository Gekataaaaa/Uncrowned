using System.Collections.Generic;
using UnityEngine;

namespace Uncrowned.Core
{
    /// <summary>
    /// Loads the pixel art from Resources/Art (made by Tools/ArtGen/world.py) and places it in the world.
    /// 16 px = 1 unit. The art is drawn for a 320x180 screen with the ground line 30 px above the bottom.
    /// The camera shows <see cref="ViewScale"/> times more than that (384x216 px: an integer 5x at 1080p), so the
    /// view feels wide; the screen-sized layers (backdrop, arena walls, light pools) are scaled up by the same
    /// factor from their bottom edge so they still fill it.
    /// Sprites import with a bottom-centre pivot (PixelArtImporter); other pivots are given in pixels here.
    /// </summary>
    public static class ArtKit
    {
        public const float PPU = 16f;
        public const float ScreenW = 320 / PPU;
        public const float ScreenH = 180 / PPU;
        public const float GroundBelow = 30 / PPU;
        /// <summary>How far the camera may sink after the hero into a dip; the ground art reaches this much lower.</summary>
        public const float MaxDip = 1.25f;
        /// <summary>How much more than the art's 320x180 screen the camera sees.</summary>
        public const float ViewScale = 1.2f;
        /// <summary>Width of a screen-sized layer as placed in the world (scaled by ViewScale).</summary>
        public const float LayerW = ScreenW * ViewScale;
        public const float CameraSize = ScreenH * ViewScale / 2f;
        /// <summary>
        /// How far the camera stands below the art's own framing: the road runs a quarter of the way up the screen, clear of
        /// the skill bar, instead of 14%. The art stays where it is in the world; the ground rock (6 units deep) fills the rest.
        /// </summary>
        public const float CameraDrop = 24 / PPU;
        public const float CameraY = Arena.GroundY - GroundBelow + CameraSize - CameraDrop;
        /// <summary>Top of the backdrop's screen in the world, where ropes and cages hang from; the view's own top is CameraDrop lower.</summary>
        public const float ScreenTop = Arena.GroundY - GroundBelow + 2f * CameraSize;
        /// <summary>
        /// The two-plane road: the top of the road is seen as a band this tall above the ground line (road_top art).
        /// Scenery (houses, townsfolk, props, gates) stands on its far edge, ground line + RoadDepth; the hero, mobs,
        /// chests and pickups walk on its near edge, the ground line itself (the colliders don't change).
        /// </summary>
        public const float RoadDepth = 12 / PPU;
        /// <summary>
        /// Where things on the far edge stand in a level: the road band's top 3 rows are a dark kerb that melts into
        /// the cave behind, so a foot on RoadDepth itself hung 3 px over the stone everyone sees as the edge. Two rows
        /// further in, so a foot that is one pixel wide (a stalagmite's tip, a chair leg) is set into the stone, not touching it.
        /// </summary>
        public const float FarEdge = RoadDepth - 5 / PPU;
        /// <summary>Sorting order of the road band: behind houses (-30) and props (-28), in front of far walls and gates.</summary>
        public const int RoadOrder = -40;
        /// <summary>
        /// Backdrop layers are scaled up by ViewScale from the screen's bottom edge, so the ground line drawn in them
        /// (row 150) already sits this far above the world's; a layer whose buildings stand on that line is lifted by
        /// the rest of RoadDepth to stand on the far edge of the road with the town's own houses.
        /// </summary>
        public const float StandingLift = RoadDepth - GroundBelow * (ViewScale - 1f);

        static readonly Dictionary<string, Sprite> Cache = new();

        /// <summary>Sprite at Resources/Art/<paramref name="path"/> (no extension), cached.</summary>
        public static Sprite Sprite(string path, bool warnIfMissing = true)
        {
            if (!Cache.TryGetValue(path, out var s) || s == null)
            {
                s = Resources.Load<Sprite>("Art/" + path);
                if (s == null && warnIfMissing) Debug.LogWarning("Missing sprite: Resources/Art/" + path);
                Cache[path] = s;
            }
            return s;
        }

        /// <summary>
        /// New sprite object with pixel <paramref name="pivotPx"/> (counted from the sprite's top-left)
        /// sitting on <paramref name="pos"/>. Without a pivot the feet sit there: the bottom centre, or for scenery
        /// the lowest opaque row (PixelArtImporter).
        /// </summary>
        public static SpriteRenderer Place(Transform parent, string path, Vector2 pos, int order, Vector2? pivotPx = null)
        {
            var sprite = Sprite(path);
            var go = new GameObject(System.IO.Path.GetFileName(path));
            go.transform.SetParent(parent, false);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sprite = sprite;
            sr.sortingOrder = order;
            if (sprite != null && pivotPx.HasValue)
            {
                // From the sprite's own pivot (bottom centre, or its lowest opaque row for scenery: PixelArtImporter).
                var r = sprite.rect;
                pos -= new Vector2(pivotPx.Value.x - sprite.pivot.x, (r.height - pivotPx.Value.y) - sprite.pivot.y) / PPU;
            }
            go.transform.position = pos;
            return sr;
        }

        /// <summary>
        /// Ground made of a seamless tile, top edge on the ground line, from x0 to x1: its face darkens downward,
        /// and the top of the road (the folder's road_top) is drawn above the line.
        /// </summary>
        public static SpriteRenderer GroundStrip(Transform parent, string tilePath, float x0, float x1, int order = -10)
        {
            if (x1 <= x0) return null;
            var sr = Place(parent, tilePath, new Vector2((x0 + x1) / 2f, Arena.GroundY - GroundBelow), order);
            sr.drawMode = SpriteDrawMode.Tiled;
            sr.size = new Vector2(x1 - x0, GroundBelow);
            FaceShade(parent, x0, x1, Arena.GroundY, GroundBelow);
            // Under the strip, seen when the camera sinks into a dip: the zone's rock, as dark as the strip's bottom edge.
            string ledge = tilePath.Substring(0, tilePath.LastIndexOf('/')) + "/ledge";
            if (Sprite(ledge, false) != null)
            {
                var rock = Place(parent, ledge, new Vector2((x0 + x1) / 2f, Arena.GroundY - 6f), order - 1);
                rock.drawMode = SpriteDrawMode.Tiled;
                rock.size = new Vector2(x1 - x0, 6f);
                var dark = new GameObject("Deep Shade");
                dark.transform.SetParent(parent, false);
                dark.transform.position = new Vector3((x0 + x1) / 2f, Arena.GroundY - GroundBelow - 1.5f, 0);
                dark.transform.localScale = new Vector3(x1 - x0, 3f, 1);
                SpriteFactory.AddRenderer(dark, SpriteFactory.Square, new Color(0, 0, 0, 0.55f), -9);
            }
            if (tilePath.EndsWith("/ground_tile")) RoadTop(parent, tilePath.Substring(0, tilePath.Length - "/ground_tile".Length), x0, x1, Arena.GroundY);
            return sr;
        }

        /// <summary>The top of the road seen going back, from the ground line y up to y + RoadDepth, from x0 to x1.</summary>
        public static SpriteRenderer RoadTop(Transform parent, string folder, float x0, float x1, float y)
        {
            if (x1 <= x0 || Sprite(folder + "/road_top", false) == null) return null;
            var sr = Place(parent, folder + "/road_top", new Vector2((x0 + x1) / 2f, y), RoadOrder);
            sr.drawMode = SpriteDrawMode.Tiled;
            sr.size = new Vector2(x1 - x0, RoadDepth);
            Depth.Push(sr, Depth.Road);
            return sr;
        }

        static Sprite faceShade;

        /// <summary>A shadow over the face of the ground, clear at the top edge, ~55% black at the bottom.</summary>
        public static void FaceShade(Transform parent, float x0, float x1, float top, float height)
        {
            if (faceShade == null)
            {
                const int n = 16;
                var tex = new Texture2D(1, n, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
                for (int i = 0; i < n; i++)   // row 0 is the bottom
                    tex.SetPixel(0, i, new Color(0, 0, 0, 0.55f * Mathf.Pow(1f - (i + 0.5f) / n, 1.3f)));
                tex.Apply();
                faceShade = UnityEngine.Sprite.Create(tex, new Rect(0, 0, 1, n), new Vector2(0.5f, 1f), 1f);
            }
            var go = new GameObject("Face Shade");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3((x0 + x1) / 2f, top, 0);
            go.transform.localScale = new Vector3(x1 - x0, height / 16f, 1);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sprite = faceShade;
            sr.sortingOrder = -9;
        }

        /// <summary>A full 320x180 layer fixed in the world, centred on x (boss colonnade, light pools), scaled to fill the view.</summary>
        public static SpriteRenderer WorldLayer(Transform parent, string path, float x, int order)
        {
            var sr = Place(parent, path, new Vector2(x, Arena.GroundY - GroundBelow), order);
            sr.transform.localScale = new Vector3(ViewScale, ViewScale, 1);
            if (path.EndsWith("/1_back") || path.EndsWith("/1_back_in"))
            {
                var whole = path.EndsWith("_in") ? Sprite(path.Substring(0, path.Length - 3)) : sr.sprite;   // the fade-in copy sits and tints like the layer it fades into
                sr.color = BackdropTint(whole, 0.12f);
                if (CloseToBlocks.Contains(path.Substring(0, path.LastIndexOf('/'))))
                    sr.color = new Color(sr.color.r / 1.3f, sr.color.g / 1.3f, sr.color.b / 1.3f, sr.color.a);
                if (Stands(whole)) sr.transform.position += Vector3.up * StandingLift;
            }
            return sr;
        }

        static readonly Dictionary<Sprite, bool> Standing = new();

        /// <summary>
        /// Whether a backdrop layer has things standing on its ground line (row 150 of 180: opaque just above it,
        /// clear lower down) in at least a tenth of its width, rather than being filled to the bottom of the screen.
        /// </summary>
        public static bool Stands(Sprite s)
        {
            if (s == null || !s.texture.isReadable) return false;
            if (Standing.TryGetValue(s, out bool v)) return v;
            var t = s.texture;
            var r = s.textureRect;
            int above = (int)r.y + 30, below = (int)r.y + 18;   // texture rows count from the bottom: row 150 from the top is 29
            int n = 0, w = (int)r.width;
            for (int i = 0; i < w; i++)
                if (t.GetPixel((int)r.x + i, above).a > 0.5f && t.GetPixel((int)r.x + i, below).a < 0.1f) n++;
            return Standing[s] = n >= w / 10;
        }

        /// <summary>How much of a layer's very top row is drawn (0..1).</summary>
        static float TopRow(Sprite s)
        {
            if (s == null || !s.texture.isReadable) return 0f;
            var r = s.textureRect;
            if (r.height < 180) return 0f;
            int n = 0;
            for (int i = 0; i < (int)r.width; i++)
                if (s.texture.GetPixel((int)r.x + i, (int)r.yMax - 1).a > 0.05f) n++;
            return n / r.width;
        }

        static readonly Dictionary<Sprite, float> Brightness = new();

        /// <summary>
        /// Keeps a backdrop layer behind the action: if its opaque pixels are brighter on average than
        /// <paramref name="target"/> (luminance 0..1), it is tinted down toward it (never below x0.45, a hint cooler),
        /// so heroes, monsters, townsfolk and labels read against it. The dark Abyss layers stay as they are;
        /// the white halls of Etheraion and the walls of Lowgate get dimmed.
        /// </summary>
        public static Color BackdropTint(Sprite s, float target)
        {
            if (s == null) return Color.white;
            float lum = Luminance(s);
            if (lum <= target) return Color.white;
            float f = Mathf.Clamp(target / lum, 0.45f, 1f);
            return new Color(f, f, Mathf.Min(1f, f * 1.08f));
        }

        /// <summary>Average luminance (0..1) of a readable sprite's opaque pixels, cached; 0 if unreadable.</summary>
        public static float Luminance(Sprite s)
        {
            if (!Brightness.TryGetValue(s, out float lum))
            {
                lum = 0f;
                if (s.texture.isReadable)
                {
                    var px = s.texture.GetPixels32();
                    double sum = 0; int n = 0;
                    for (int i = 0; i < px.Length; i += 3)
                    {
                        var c = px[i];
                        if (c.a < 128) continue;
                        sum += (0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b) / 255.0;
                        n++;
                    }
                    lum = n > 0 ? (float)(sum / n) : 0f;
                }
                Brightness[s] = lum;
            }
            return lum;
        }

        /// <summary>
        /// Parallax backdrop from a folder of layers that follow the camera: 0_sky (fixed to the screen),
        /// 1_far or 1_back and 2_mid (slower than the world, tiled sideways). What passes between the lens and the hero
        /// moves with the world (GroundLife's Foreground); nothing is glued to the screen in front (the old 4_fg frame).
        /// </summary>
        public static Transform Backdrop(string folder, Camera cam)
        {
            var root = new GameObject("Backdrop").transform;
            var c = cam.transform.position;
            float bottom = Arena.GroundY - GroundBelow;   // by the ground, not by the camera, which stands lower (CameraDrop)
            float widen = Mathf.Max(1f, cam.orthographicSize * 2f * cam.aspect / LayerW); // wider than 16:9
            float dark = CloseToBlocks.Contains(folder) ? BackDark * 1.3f : BackDark;
            Layer(root, folder + "/0_sky", c.x, bottom, -100, 1f, 1f, false, dark, widen, 0.15f);
            Layer(root, folder + "/1_far", c.x, bottom, -90, 0.8f, 0.9f, true, dark, 1f, 0.12f);
            Layer(root, folder + "/1_back", c.x, bottom, -90, 0.8f, 0.9f, true, dark, 1f, 0.12f);
            Layer(root, folder + "/2_mid", c.x, bottom, -80, 0.55f, 0.8f, true, dark, 1f, 0.11f);
            return root;
        }

        const float BackDark = 1.3f;   // every backdrop layer is this many times darker than drawn

        /// <summary>
        /// Locations whose backdrop is as bright as their blocks (mass_body less than 1.3x brighter, as drawn in game):
        /// another 1.3x darker so the blocks stand out. Measured by Tools/backdrop_contrast.py; re-run it after redrawing.
        /// </summary>
        static readonly HashSet<string> CloseToBlocks = new()
        {
            "Backgrounds/3-3_RoyalHalls/room1", "Backgrounds/3-3_RoyalHalls/room4", "Backgrounds/3-3_RoyalHalls/room5",
            "Backgrounds/3-3_RoyalHalls/room9", "Backgrounds/3-3_RoyalHalls/room10", "Backgrounds/1-5_BossArena",
            "Backgrounds/1-1_PitOfExiles/cave7",
        };

        static void Layer(Transform root, string path, float x, float y, int order, float fx, float fy, bool tile, float dark, float widen = 1f, float dimTo = 0f)
        {
            var sprite = Sprite(path, warnIfMissing: false);
            if (sprite == null) return;
            var tint = dimTo > 0f ? BackdropTint(sprite, dimTo) : Color.white;
            tint = new Color(tint.r / dark, tint.g / dark, tint.b / dark, tint.a);   // the backdrop sits further back than the play plane
            var layer = new GameObject(System.IO.Path.GetFileName(path)).transform;
            layer.SetParent(root, false);
            // A layer of buildings standing on the ground stands on the road's far edge and stays put in height
            // when the camera rises after the hero, so its feet never slide off the road.
            // A cave ceiling (its top row all drawn) rises with the camera even so: its cut edge would show first.
            float top = order < 0 ? TopRow(sprite) : 0f;
            bool stands = order > -100 && order < 0 && (path.Contains("/room") || path.Contains("/cave") && sprite.rect.height > ScreenH * PPU || top < 0.9f && Stands(sprite));   // a room's walls stand on its floor, doors and all
            layer.position = new Vector3(x, y + (stands ? StandingLift : 0f), 0);
            var p = layer.gameObject.AddComponent<ParallaxLayer>();
            p.factor = fx;
            // A layer that reaches the screen's top (a cave ceiling, shafts of light) rises with the camera: slower, it
            // showed its cut edge when the hero climbed high.
            p.factorY = stands ? 0f : top > 0f ? 1f : fy;
            float wide = sprite.rect.width / PPU;   // a layer may be several screens wide (Etheraion's rooms)
            p.tileWidth = tile ? wide * ViewScale : 0;
            layer.localScale = new Vector3(ViewScale, ViewScale, 1);
            int copies = tile ? 1 : 0;
            for (int i = -copies; i <= copies; i++)
            {
                var go = new GameObject("Tile " + i);
                go.transform.SetParent(layer, false);
                go.transform.localPosition = new Vector3(i * wide, 0, 0);   // local units: the layer is scaled
                go.transform.localScale = new Vector3(widen, 1, 1);
                var sr = go.AddComponent<SpriteRenderer>();
                sr.sprite = sprite;
                sr.sortingOrder = order;
                sr.color = tint;
                // Its feet stay on the road, so its columns go on up instead: the top row of pixels, drawn out.
                if (stands && top > 0f) DrawOut(sr, true, 100f);
                // The view's bottom is CameraDrop under the layer's own: high on a ledge its cut edge showed over the road.
                DrawOut(sr, false, 48f);
                if (LayerLights.TryGetValue(path, out var lights))
                    foreach (var (px, color, radius, intensity) in lights)
                    {
                        // Image pixels (from the top-left of the 320x180 screen; a taller layer goes on above it) to the tile's local units.
                        var local = new Vector2((px.x - sprite.pivot.x) / PPU, (ScreenH * PPU - px.y - sprite.pivot.y) / PPU);
                        // Additive (Renderer2D blend style 1): a multiplied light barely shows on the layer's dark
                        // walls, while an added one reads as the candles' halo.
                        Ambience.FireLight(go.transform, go.transform.TransformPoint(local), color, radius, intensity).blendStyleIndex = 1;
                    }
            }
        }

        /// <summary>The layer's top (or bottom) row of pixels drawn out past its edge, so many pixels far.</summary>
        static void DrawOut(SpriteRenderer sr, bool up, float length)
        {
            var sprite = sr.sprite;
            var r = sprite.rect;
            var more = new GameObject(up ? "Up" : "Down").AddComponent<SpriteRenderer>();
            more.transform.SetParent(sr.transform, false);
            more.transform.localPosition = new Vector3(0, ((up ? r.height : 0f) - sprite.pivot.y) / PPU, 0);
            more.transform.localScale = new Vector3(1, length, 1);
            more.sprite = UnityEngine.Sprite.Create(sprite.texture, new Rect(r.x, up ? r.yMax - 1 : r.y, r.width, 1), new Vector2(0.5f, up ? 0f : 1f), sprite.pixelsPerUnit, 0, SpriteMeshType.FullRect);
            more.sortingOrder = sr.sortingOrder;
            more.color = sr.color;
        }

        /// <summary>
        /// Flames painted into a parallax layer (its painted glow is off, see world.PAINTED_LIGHT): a Light2D on
        /// each tile, so the light rides with the layer. Positions are image pixels from the top-left.
        /// </summary>
        static readonly Dictionary<string, (Vector2 px, Color color, float radius, float intensity)[]> LayerLights = new()
        {
            // Etheraion's rooms (halls_rooms.py): the ballroom's chandeliers, and the sky's colour round big windows.
            ["Backgrounds/3-3_RoyalHalls/room1/1_far"] = new[] { (new Vector2(116, 106), new Color(1f, 0.5f, 0.3f), 3.0f, 0.16f), (new Vector2(358, 112), new Color(1f, 0.5f, 0.3f), 1.8f, 0.12f), (new Vector2(388, 112), new Color(1f, 0.5f, 0.3f), 1.8f, 0.12f) },
            ["Backgrounds/3-3_RoyalHalls/room4/2_mid"] = new[] { (new Vector2(105, 73), new Color(1f, 0.72f, 0.29f), 2.4f, 0.3f), (new Vector2(378, 69), new Color(1f, 0.72f, 0.29f), 2.4f, 0.3f), (new Vector2(700, 73), new Color(1f, 0.72f, 0.29f), 2.4f, 0.3f), (new Vector2(973, 69), new Color(1f, 0.72f, 0.29f), 2.4f, 0.3f), (new Vector2(1295, 73), new Color(1f, 0.72f, 0.29f), 2.4f, 0.3f), (new Vector2(1568, 69), new Color(1f, 0.72f, 0.29f), 2.4f, 0.3f), (new Vector2(1890, 73), new Color(1f, 0.72f, 0.29f), 2.4f, 0.3f), (new Vector2(2163, 69), new Color(1f, 0.72f, 0.29f), 2.4f, 0.3f), (new Vector2(2485, 73), new Color(1f, 0.72f, 0.29f), 2.4f, 0.3f), (new Vector2(2758, 69), new Color(1f, 0.72f, 0.29f), 2.4f, 0.3f), (new Vector2(3080, 73), new Color(1f, 0.72f, 0.29f), 2.4f, 0.3f), (new Vector2(3353, 69), new Color(1f, 0.72f, 0.29f), 2.4f, 0.3f) },
            ["Backgrounds/3-3_RoyalHalls/room5/1_far"] = new[] { (new Vector2(65, 102), new Color(0.55f, 0.65f, 1f), 3.0f, 0.18f), (new Vector2(430, 102), new Color(0.55f, 0.65f, 1f), 2.6f, 0.18f) },
            ["Backgrounds/3-3_RoyalHalls/room7/1_far"] = new[] { (new Vector2(192, 101), new Color(0.35f, 0.8f, 0.8f), 3.0f, 0.2f) },
            ["Backgrounds/3-3_RoyalHalls/room9/1_far"] = new[] { (new Vector2(54, 96), new Color(1f, 0.4f, 0.45f), 3.0f, 0.2f), (new Vector2(170, 96), new Color(0.4f, 0.6f, 1f), 2.6f, 0.2f), (new Vector2(326, 96), new Color(1f, 0.8f, 0.4f), 3.8f, 0.22f), (new Vector2(469, 96), new Color(0.5f, 0.9f, 0.5f), 2.6f, 0.18f), (new Vector2(585, 96), new Color(0.65f, 0.45f, 1f), 3.0f, 0.2f) },
            ["Backgrounds/3-3_RoyalHalls/room10/1_far"] = new[] { (new Vector2(306, 96), new Color(1f, 0.35f, 0.2f), 4.5f, 0.25f) },
        };
    }
}
