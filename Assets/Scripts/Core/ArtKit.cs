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
        /// <summary>How much more than the art's 320x180 screen the camera sees.</summary>
        public const float ViewScale = 1.2f;
        /// <summary>Width of a screen-sized layer as placed in the world (scaled by ViewScale).</summary>
        public const float LayerW = ScreenW * ViewScale;
        public const float CameraSize = ScreenH * ViewScale / 2f;
        public const float CameraY = Arena.GroundY - GroundBelow + CameraSize;
        public const float ScreenTop = CameraY + CameraSize;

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
        /// sitting on <paramref name="pos"/>. Without a pivot the bottom centre (the feet) sits there.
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
                var r = sprite.rect;
                pos -= new Vector2(pivotPx.Value.x - r.width / 2f, r.height - pivotPx.Value.y) / PPU;
            }
            go.transform.position = pos;
            return sr;
        }

        /// <summary>Ground made of a seamless tile, top edge on the ground line, from x0 to x1.</summary>
        public static SpriteRenderer GroundStrip(Transform parent, string tilePath, float x0, float x1, int order = -10)
        {
            var sr = Place(parent, tilePath, new Vector2((x0 + x1) / 2f, Arena.GroundY - GroundBelow), order);
            sr.drawMode = SpriteDrawMode.Tiled;
            sr.size = new Vector2(x1 - x0, GroundBelow);
            return sr;
        }

        /// <summary>A full 320x180 layer fixed in the world, centred on x (boss colonnade, light pools), scaled to fill the view.</summary>
        public static SpriteRenderer WorldLayer(Transform parent, string path, float x, int order)
        {
            var sr = Place(parent, path, new Vector2(x, Arena.GroundY - GroundBelow), order);
            sr.transform.localScale = new Vector3(ViewScale, ViewScale, 1);
            if (path.EndsWith("/1_back")) sr.color = BackdropTint(sr.sprite, 0.16f);
            return sr;
        }

        static readonly Dictionary<Sprite, float> Brightness = new();

        /// <summary>
        /// Keeps a backdrop layer behind the action: if its opaque pixels are brighter on average than
        /// <paramref name="target"/> (luminance 0..1), it is tinted down toward it (never below x0.55, a hint cooler),
        /// so heroes, monsters, townsfolk and labels read against it. The dark Abyss layers stay as they are;
        /// the white halls of Etheraion and the walls of Lowgate get dimmed.
        /// </summary>
        public static Color BackdropTint(Sprite s, float target)
        {
            if (s == null) return Color.white;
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
            if (lum <= target) return Color.white;
            float f = Mathf.Clamp(target / lum, 0.55f, 1f);
            return new Color(f, f, Mathf.Min(1f, f * 1.08f));
        }

        /// <summary>
        /// Parallax backdrop from a folder of layers that follow the camera: 0_sky (fixed to the screen),
        /// 1_far or 1_back and 2_mid (slower than the world, tiled sideways) and 4_fg (screen frame on top).
        /// </summary>
        public static Transform Backdrop(string folder, Camera cam)
        {
            var root = new GameObject("Backdrop").transform;
            var c = cam.transform.position;
            float bottom = c.y - cam.orthographicSize;
            float widen = Mathf.Max(1f, cam.orthographicSize * 2f * cam.aspect / LayerW); // wider than 16:9
            Layer(root, folder + "/0_sky", c.x, bottom, -100, 1f, 1f, false, widen, 0.2f);
            Layer(root, folder + "/1_far", c.x, bottom, -90, 0.8f, 0.9f, true, 1f, 0.16f);
            Layer(root, folder + "/1_back", c.x, bottom, -90, 0.8f, 0.9f, true, 1f, 0.16f);
            Layer(root, folder + "/2_mid", c.x, bottom, -80, 0.55f, 0.8f, true, 1f, 0.14f);
            Layer(root, folder + "/4_fg", c.x, bottom, 50, 1f, 1f, false, widen);
            return root;
        }

        static void Layer(Transform root, string path, float x, float y, int order, float fx, float fy, bool tile, float widen = 1f, float dimTo = 0f)
        {
            var sprite = Sprite(path, warnIfMissing: false);
            if (sprite == null) return;
            var tint = dimTo > 0f ? BackdropTint(sprite, dimTo) : Color.white;
            var layer = new GameObject(System.IO.Path.GetFileName(path)).transform;
            layer.SetParent(root, false);
            layer.position = new Vector3(x, y, 0);
            var p = layer.gameObject.AddComponent<ParallaxLayer>();
            p.factor = fx;
            p.factorY = fy;
            p.tileWidth = tile ? LayerW : 0;
            layer.localScale = new Vector3(ViewScale, ViewScale, 1);
            int copies = tile ? 1 : 0;
            for (int i = -copies; i <= copies; i++)
            {
                var go = new GameObject("Tile " + i);
                go.transform.SetParent(layer, false);
                go.transform.localPosition = new Vector3(i * ScreenW, 0, 0);   // local units: the layer is scaled
                go.transform.localScale = new Vector3(widen, 1, 1);
                var sr = go.AddComponent<SpriteRenderer>();
                sr.sprite = sprite;
                sr.sortingOrder = order;
                sr.color = tint;
            }
        }
    }
}
