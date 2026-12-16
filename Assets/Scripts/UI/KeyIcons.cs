using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// Pixel key caps for the HUD, drawn in code: a light key with a dark glyph and a shaded front edge
    /// ("Q", "1", "Esc", "F1", "Shift"), and a mouse with the pressed button lit for LMB / RMB.
    /// Glyphs are baked into the texture (not the font), so a key reads the same whatever the font
    /// (Alagard's I looks like a 1 and its M like an m).
    /// </summary>
    public static class KeyIcons
    {
        /// <summary>Screen units per art pixel of a key cap (on the 1920x1080 reference canvas).</summary>
        public const float Unit = 3f;

        static readonly Dictionary<string, Sprite> Cache = new();

        // A light grey key cap: a dark grey rim, a bright top face with a white lip, a darker front skirt.
        static readonly Color Rim = new(0.2f, 0.19f, 0.25f);
        static readonly Color Lip = new(1f, 1f, 1f);
        static readonly Color Face = new(0.9f, 0.9f, 0.93f);
        static readonly Color FaceEdge = new(0.79f, 0.79f, 0.85f);
        static readonly Color Skirt = new(0.6f, 0.6f, 0.67f);
        static readonly Color SkirtDark = new(0.47f, 0.47f, 0.55f);
        static readonly Color Ink = new(0.26f, 0.25f, 0.32f);
        static readonly Color Lit = new(1f, 0.8f, 0.32f);
        static readonly Color LitLip = new(1f, 0.93f, 0.62f);
        static readonly Color LitShade = new(0.85f, 0.58f, 0.18f);

        // 5x7 glyphs for single keys, top row first.
        static readonly Dictionary<char, string[]> Big = new()
        {
            ['1'] = new[] { "..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###." },
            ['2'] = new[] { ".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####" },
            ['3'] = new[] { "####.", "....#", "....#", ".###.", "....#", "....#", "####." },
            ['4'] = new[] { "...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#." },
            ['5'] = new[] { "#####", "#....", "####.", "....#", "....#", "#...#", ".###." },
            ['6'] = new[] { ".###.", "#....", "#....", "####.", "#...#", "#...#", ".###." },
            ['A'] = new[] { ".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#" },
            ['D'] = new[] { "####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####." },
            ['S'] = new[] { ".####", "#....", "#....", ".###.", "....#", "....#", "####." },
            ['E'] = new[] { "#####", "#....", "#....", "####.", "#....", "#....", "#####" },
            ['I'] = new[] { ".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###." },
            ['K'] = new[] { "#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#" },
            ['M'] = new[] { "#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#" },
            ['Q'] = new[] { ".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#" },
            ['R'] = new[] { "####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#" },
            ['U'] = new[] { "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###." },
        };

        // 3x5 glyphs for multi-letter keys.
        static readonly Dictionary<char, string[]> Small = new()
        {
            ['E'] = new[] { "###", "#..", "##.", "#..", "###" },
            ['S'] = new[] { "###", "#..", "###", "..#", "###" },
            ['C'] = new[] { "###", "#..", "#..", "#..", "###" },
            ['F'] = new[] { "###", "#..", "##.", "#..", "#.." },
            ['H'] = new[] { "#.#", "#.#", "###", "#.#", "#.#" },
            ['L'] = new[] { "#..", "#..", "#..", "#..", "###" },
            ['R'] = new[] { "##.", "#.#", "##.", "#.#", "#.#" },
            ['I'] = new[] { "###", ".#.", ".#.", ".#.", "###" },
            ['T'] = new[] { "###", ".#.", ".#.", ".#.", ".#." },
            ['1'] = new[] { ".#.", "##.", ".#.", ".#.", "###" },
        };

        // o rim, L / R the buttons, d the seam, f the body, s the skirt (its last row darker).
        static readonly string[] Mouse =
        {
            "..ooooooo..",
            ".oLLLdRRRo.",
            "oLLLLdRRRRo",
            "oLLLLdRRRRo",
            "oLLLLdRRRRo",
            "odddddddddo",
            "offfffffffo",
            "offfffffffo",
            "offfffffffo",
            "offfffffffo",
            "ossssssssso",
            "ossssssssso",
            ".ossssssso.",
            "..ooooooo..",
        };

        /// <summary>The key cap sprite for a key label ("Q", "1", "Esc", "F1", "Shift", "Space", "LMB", "RMB", "Wheel").</summary>
        public static Sprite Get(string key)
        {
            if (Cache.TryGetValue(key, out var s) && s != null) return s;
            s = key switch
            {
                "LMB" => MouseSprite(true),
                "RMB" => MouseSprite(false),
                "Wheel" => MouseSprite(false, wheel: true),
                "Space" => Cap(new[] { SpaceBar }, 0),
                "Enter" => Cap(new[] { Return }, 0),
                _ when key.Length == 1 && Big.ContainsKey(char.ToUpperInvariant(key[0])) => Cap(new[] { Big[char.ToUpperInvariant(key[0])] }, 0),
                _ => Cap(SmallGlyphs(key), 1),
            };
            s.name = "Key_" + key;
            return Cache[key] = s;
        }

        /// <summary>An Image showing the key cap at <see cref="Unit"/> screen units per art pixel.</summary>
        public static Image Place(Transform parent, string key, Vector2 anchor, Vector2 pos)
        {
            var sprite = Get(key);
            var img = UiKit.Image(parent, "Key " + key, Color.white, anchor, pos,
                new Vector2(sprite.rect.width * Unit, sprite.rect.height * Unit), sprite);
            img.raycastTarget = false;
            return img;
        }

        static List<string[]> SmallGlyphs(string key)
        {
            var list = new List<string[]>();
            foreach (var ch in key.ToUpperInvariant())
                if (Small.TryGetValue(ch, out var g)) list.Add(g);
            if (list.Count == 0) list.Add(new[] { "...", "...", "...", "...", "..." });   // no glyph for it: a blank cap
            return list;
        }

        /// <summary>
        /// A key cap 15 art pixels tall with rounded corners: rim, side bevels, a bright face with a white top lip,
        /// a two-row front skirt. The glyphs sit centred on the face with two pixels of room on each side.
        /// </summary>
        static Sprite Cap(IList<string[]> glyphs, int gap)
        {
            int gw = 0;
            for (int i = 0; i < glyphs.Count; i++) gw += glyphs[i][0].Length + (i > 0 ? Mathf.Max(1, gap) : 0);
            int w = gw + 8, h = 15;
            var p = new Color[w * h];
            bool Inside(int x, int row)
            {
                if (x < 0 || row < 0 || x >= w || row >= h) return false;
                int cx = x < 2 ? x : x > w - 3 ? w - 1 - x : 2;
                int cy = row < 2 ? row : row > h - 3 ? h - 1 - row : 2;
                return cx + cy >= 2;   // cut a 3-pixel corner: radius 2
            }
            int faceL = 2, faceR = w - 3, faceT = 1, faceB = h - 5;
            for (int row = 0; row < h; row++)
                for (int x = 0; x < w; x++)
                {
                    Color c;
                    if (!Inside(x, row)) c = Color.clear;
                    else if (!Inside(x - 1, row) || !Inside(x + 1, row) || !Inside(x, row - 1) || !Inside(x, row + 1)) c = Rim;
                    else
                    {
                        bool face = x >= faceL && x <= faceR && row >= faceT && row <= faceB
                            && !((x == faceL || x == faceR) && (row == faceT || row == faceB));
                        if (face) c = row == faceT ? Lip : row == faceB ? FaceEdge : Face;
                        else c = row >= h - 2 ? SkirtDark : Skirt;
                    }
                    p[(h - 1 - row) * w + x] = c;
                }
            int gh = glyphs[0].Length;
            int top = faceT + 1 + (faceB - faceT - 1 - gh + 1) / 2;
            int gx = 4;
            foreach (var g in glyphs)
            {
                for (int r = 0; r < g.Length; r++)
                    for (int c = 0; c < g[r].Length; c++)
                        if (g[r][c] == '#') p[(h - 1 - (top + r)) * w + gx + c] = Ink;
                gx += g[0].Length + Mathf.Max(1, gap);
            }
            return ToSprite(p, w, h);
        }

        // The signs printed on the space bar and the Enter key.
        static readonly string[] SpaceBar = { "...........", "...........", "...........", "#.........#", "#.........#", "###########", "..........." };
        static readonly string[] Return = { "........#", "........#", "..#.....#", ".##.....#", "#########", ".##......", "..#......" };

        static Sprite MouseSprite(bool left, bool wheel = false)
        {
            int w = Mouse[0].Length, h = Mouse.Length;
            var p = new Color[w * h];
            for (int row = 0; row < h; row++)
                for (int x = 0; x < w; x++)
                {
                    char ch = x < Mouse[row].Length ? Mouse[row][x] : '.';
                    bool lit = !wheel && ((ch == 'L' && left) || (ch == 'R' && !left));
                    Color c = ch switch
                    {
                        'o' => Rim,
                        'd' => SkirtDark,
                        'L' or 'R' => lit ? (row == 1 ? LitLip : row == 4 ? LitShade : Lit) : (row == 1 ? Lip : row == 4 ? FaceEdge : Face),
                        'f' => row == 9 ? FaceEdge : Face,
                        's' => row == h - 2 ? SkirtDark : Skirt,
                        _ => Color.clear,
                    };
                    if (wheel && x >= 4 && x <= 6 && row >= 2 && row <= 5) c = x == 5 ? Lit : Rim;
                    p[(h - 1 - row) * w + x] = c;
                }
            return ToSprite(p, w, h);
        }

        static Sprite ToSprite(Color[] p, int w, int h)
        {
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            tex.SetPixels(p);
            tex.Apply();
            return Sprite.Create(tex, new Rect(0, 0, w, h), new Vector2(0.5f, 0.5f), 100f);
        }
    }
}
