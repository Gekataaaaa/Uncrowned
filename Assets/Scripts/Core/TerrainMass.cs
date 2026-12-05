using UnityEngine;

namespace Uncrowned.Core
{
    /// <summary>
    /// The ground and every rock block of a location drawn as one mass instead of a sprite per block. Each pixel
    /// column gets one height (the ground's relief and the solid blocks on it together), and the column is filled
    /// with the zone's ground tile laid on the world grid: the lit cap follows the top, the brick courses under it
    /// run on across steps, stacked rocks and the ground, and one light lies over all the stone: a lit lip under the road, the same shade below.
    /// A dark rim is drawn only where a face is open to the air; where a block touches another block or stands on
    /// the ground there is no seam.
    /// False walls are drawn the same way but on their own sprite (the FalseWall fades it to show the cave).
    /// A zone with its own mass art (mass_cap: tiles sideways from the top down, clear where the body shows;
    /// mass_body: seamless, on the world grid; Tools/ArtGen/mass_styles.py) uses that instead of the ground tile.
    /// </summary>
    public class TerrainMass
    {
        const int Px = 16;              // pixels per unit
        const int Bottom = -6 * Px;     // lowest row drawn, as deep as the old ground rock went
        const int Cap = 18;             // rows of the tile that follow the top (rim, top course, checker band)
        const int Course = 12;          // the tile's lower rows repeat downward on the world grid
        const int Tuck = 8;             // the coping's solid rows (mass_cap): a face's rim runs this far past a lower top
        const int Lip = 6;              // one light over all the stone: only these top rows under the road are lit
        const float Flat = 0.28f, FlatCool = 0.5f;   // and everything under them, blocks, slabs and posts alike
        const int ChunkW = 512;
        static readonly Color32 Out = new(39, 40, 51, 255);   // the rim colour of ledge_edge (level_kit.OUT)

        readonly int x0p, w, h;
        readonly int[] stand, look;     // top row (counted from Bottom) per column: real rock only / with false walls
        readonly float[] nook;          // shadow in the inner corner at the foot of a higher face (0..1)
        readonly Color32[] tile, cap, body;   // row 0 is the top row
        readonly int tw, th, cw, ch, bw, bh;
        string folder;

        /// <summary>
        /// The mass for the art in `folder`: its mass_cap and mass_body if it has them, else its ground tile.
        /// Null if neither can be read (PixelArtImporter makes them readable).
        /// </summary>
        public static TerrainMass Make(LocationLayout L, string folder, float x0, float x1)
        {
            if (x1 <= x0) return null;
            Sprite c = ArtKit.Sprite(folder + "/mass_cap", false), b = ArtKit.Sprite(folder + "/mass_body", false), t = ArtKit.Sprite(folder + "/ground_tile", false);
            bool Ok(Sprite s) => s != null && s.texture.isReadable;
            if (Ok(c) && Ok(b)) return new TerrainMass(L, null, c, b, x0, x1) { folder = folder };
            return Ok(t) ? new TerrainMass(L, t, null, null, x0, x1) { folder = folder } : null;
        }

        static Color32[] Read(Sprite s, out int w, out int h)
        {
            if (s == null) { w = h = 0; return null; }
            var r = s.textureRect;
            w = (int)r.width;
            h = (int)r.height;
            var all = s.texture.GetPixels32();
            int texW = s.texture.width;
            var px = new Color32[w * h];
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                    px[y * w + x] = all[((int)r.y + h - 1 - y) * texW + (int)r.x + x];
            return px;
        }

        TerrainMass(LocationLayout L, Sprite groundTile, Sprite capArt, Sprite bodyArt, float x0, float x1)
        {
            tile = Read(groundTile, out tw, out th);
            cap = Read(capArt, out cw, out ch);
            body = Read(bodyArt, out bw, out bh);

            x0p = Mathf.FloorToInt(x0 * Px);
            w = Mathf.CeilToInt(x1 * Px) - x0p;
            stand = new int[w];
            look = new int[w];
            int max = 0;
            for (int c = 0; c < w; c++)
            {
                float wx = (x0p + c + 0.5f) / Px;
                int s = Row(L.FloorAt(wx)), f = s;
                foreach (var b in L.blocks)
                {
                    if (wx < b.x0 || wx >= b.x1) continue;
                    if (b.kind == BlockKind.Solid) s = Mathf.Max(s, Row(b.y));
                    else if (b.kind == BlockKind.FalseWall) f = Mathf.Max(f, Row(b.y));
                }
                stand[c] = s;
                look[c] = Mathf.Max(s, f);
                max = Mathf.Max(max, look[c]);
            }
            h = max;


            // The foot of a higher face casts a short shadow over the lower top beside it.
            nook = new float[w];
            const int reach = 6;
            for (int c = 1; c < w - 1; c++)
            {
                if (look[c - 1] > look[c])
                    for (int j = 0; j < reach && c + j < w && look[c + j] == look[c]; j++) nook[c + j] = Mathf.Max(nook[c + j], 1f - j / (float)reach);
                if (look[c + 1] > look[c])
                    for (int j = 0; j < reach && c - j >= 0 && look[c - j] == look[c]; j++) nook[c - j] = Mathf.Max(nook[c - j], 1f - j / (float)reach);
            }
        }

        static int Row(float y) => Mathf.RoundToInt(y * Px) - Bottom;

        /// <summary>The ground and the real rock, with the top of the road over every stretch; false walls are left to <see cref="FalseWallArt"/>.</summary>
        public void Build(Transform parent, string folder, int order = -11)
        {
            var root = new GameObject("Terrain Mass").transform;
            root.SetParent(parent, false);
            for (int c0 = 0; c0 < w; c0 += ChunkW) Piece(root, c0, Mathf.Min(w, c0 + ChunkW), false, order);
            RoadTops(parent, folder, 0, w, false);
        }

        /// <summary>The look of a false wall over the real ground behind it, and the road on its top, under `parent` (the FalseWall fades them).</summary>
        public void FalseWallArt(Transform parent, string folder, Block b, int order = -10)
        {
            int c0 = Mathf.Clamp(Mathf.FloorToInt(b.x0 * Px) - x0p, 0, w), c1 = Mathf.Clamp(Mathf.CeilToInt(b.x1 * Px) - x0p, 0, w);
            while (c0 < c1 && look[c0] == stand[c0]) c0++;
            while (c1 > c0 && look[c1 - 1] == stand[c1 - 1]) c1--;
            if (c1 <= c0) return;
            Piece(parent, c0, c1, true, order);
            RoadTops(parent, folder, c0, c1, true);
        }

        /// <summary>
        /// A one-way slab cut from the same stone: the opaque top rows of the cap on the world grid, so a slab that
        /// meets rock at its own height carries the rock's top straight on; a short rough underside; a rim only at an
        /// end that is open to the air. False if the mass has no cap art (the old platform sprite is used then).
        /// </summary>
        public bool Slab(Transform parent, Block b, int order = -12)
        {
            if (cap == null) return false;
            int thick = 0;   // rows of the cap that are solid all the way across
            while (thick < ch && System.Array.TrueForAll(Row(cap, thick), p => p.a > 0)) thick++;
            if (thick < 3) return false;
            int top = Row(b.y), c0 = Mathf.FloorToInt(b.x0 * Px) - x0p, c1 = Mathf.CeilToInt(b.x1 * Px) - x0p;
            if (c1 <= c0) return true;
            const int drip = 3;
            int hgt = thick + drip + 1, cw2 = c1 - c0;
            var px = new Color32[cw2 * hgt];   // row 0 at the bottom
            bool openL = Look(c0 - 1) < top - 1, openR = Look(c1) < top - 1;
            for (int c = c0; c < c1; c++)
            {
                int wx = x0p + c, i = c - c0;
                int under = thick + ((wx * 7) % 5 < 2 ? 1 : 0) + ((wx * 3) % 11 == 0 ? 1 : 0);
                int edge = openL && i < 3 ? i : openR && c1 - 1 - c < 3 ? c1 - 1 - c : 3;
                for (int d = 0; d <= under; d++)
                {
                    Color32 col;
                    if (d == under || edge == 0) col = Out;
                    else
                    {
                        col = d < thick ? cap[d * cw + Mod(wx, cw)] : Dark(cap[(thick - 1) * cw + Mod(wx, cw)], 0.7f);
                        if (edge == 1) col = Dark(col, 0.8f);
                        else if (edge == 2) col = Dark(col, 0.4f);
                        col = Lit(col, d);
                    }
                    px[(hgt - 1 - d) * cw2 + i] = col;
                }
            }
            var tex = new Texture2D(cw2, hgt, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            tex.SetPixels32(px);
            tex.Apply(false, true);
            var go = new GameObject("Slab");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3((x0p + c0) / (float)Px, (top + Bottom) / (float)Px, 0f);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sprite = Sprite.Create(tex, new Rect(0, 0, cw2, hgt), new Vector2(0f, 1f), Px, 0, SpriteMeshType.FullRect);
            sr.sortingOrder = order;
            // The road on it too, as on the rock: a bridge then reads as one stone with the piers it meets.
            ArtKit.RoadTop(parent, folder, b.x0, b.x1, (top + Bottom) / (float)Px);
            // Nothing hangs in the air: an end that is not held by rock stands on a stone post down to whatever is
            // below it. Where the slab meets rock there is nothing; its end goes into the rock.
            int foot = top - hgt + drip;   // the row under the slab's underside
            if (openL) Post(parent, c0 + 3, foot + 1, order);
            if (openR) Post(parent, c1 - 9, foot + 1, order);
            return true;
        }

        /// <summary>A stone post 6 px wide at column c, from row `top` down to the mass under it, in the cap's own colours. No collider.</summary>
        void Post(Transform parent, int c, int top, int order)
        {
            const int pw = 8;   // the post (6) and its caps (one more each side)
            int bottom = Mathf.Max(Look(c), Look(c + 5));
            int hgt = top - bottom;
            if (hgt < 4 || c < 0 || c + 6 > w) return;
            // Tones from the cap: the darkest quarter, the middle, the light quarter.
            var tones = (Color32[])cap.Clone();
            System.Array.Sort(tones, (a, b2) => (a.r + a.g + a.b).CompareTo(b2.r + b2.g + b2.b));
            tones = System.Array.FindAll(tones, t => t.a > 0);
            Color32 dark = Lit(tones[tones.Length / 5], Lip), mid = Lit(tones[tones.Length / 2], Lip), lit = Lit(tones[tones.Length * 4 / 5], Lip);
            var px = new Color32[pw * hgt];   // row 0 at the bottom
            for (int y = 0; y < hgt; y++)
                for (int k = 0; k < pw; k++)
                {
                    bool capRow = y == 0 || y == hgt - 1;
                    Color32 col;
                    if (capRow) col = k == 0 || k == pw - 1 ? Out : mid;
                    else if (k == 0 || k == pw - 1) continue;
                    else if (k == 1 || k == pw - 2) col = Out;
                    else col = k == 2 ? lit : k == pw - 3 ? dark : mid;
                    if (!capRow && (top - y) % 16 == 0 && k > 1 && k < pw - 2) col = dark;   // a joint between drums
                    px[y * pw + k] = col;
                }
            var tex = new Texture2D(pw, hgt, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            tex.SetPixels32(px);
            tex.Apply(false, true);
            var go = new GameObject("Slab Post");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3((x0p + c - 1) / (float)Px, (bottom + Bottom) / (float)Px, 0f);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sprite = Sprite.Create(tex, new Rect(0, 0, pw, hgt), Vector2.zero, Px, 0, SpriteMeshType.FullRect);
            sr.sortingOrder = order;
        }

        int Look(int c) => c >= 0 && c < w ? look[c] : 0;

        Color32[] Row(Color32[] img, int r)
        {
            var row = new Color32[cw];
            System.Array.Copy(img, r * cw, row, 0, cw);
            return row;
        }

        void Piece(Transform parent, int c0, int c1, bool fake, int order)
        {
            int cw = c1 - c0;
            var px = new Color32[cw * h];
            for (int c = c0; c < c1; c++)
            {
                int top = fake ? look[c] : stand[c];
                for (int y = 0; y < top; y++) px[y * cw + c - c0] = Pixel(c, y, top);
            }
            var tex = new Texture2D(cw, h, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            tex.SetPixels32(px);
            tex.Apply(false, true);
            var go = new GameObject(fake ? "False Wall Mass" : "Mass");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3((x0p + c0) / (float)Px, Bottom / (float)Px, 0f);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sprite = Sprite.Create(tex, new Rect(0, 0, cw, h), Vector2.zero, Px, 0, SpriteMeshType.FullRect);
            sr.sortingOrder = order;
        }

        Color32 Pixel(int c, int y, int top)
        {
            int d = top - 1 - y;                           // rows under this column's top
            int wx = x0p + c, wy = Bottom + y;             // world pixel (the ground line is wy = 0)
            Color32 col;
            if (body != null)
            {
                col = d < ch ? cap[d * cw + Mod(wx, cw)] : default;
                if (col.a == 0) col = body[Mod(-wy - 1, bh) * bw + Mod(wx, bw)];
            }
            else
            {
                int row = d < Cap ? d : Cap + Mod(-wy - 1 - Cap, Course);
                if (row >= th) row = th - 1;
                col = tile[row * tw + Mod(wx, tw)];
            }

            // One light over all the stone: a lit lip under the road, then the same shade everywhere, so neighbouring
            // blocks of any height, slabs and posts read as one stone.
            Light(d, out float black, out float cool);
            if (d < Cap) black = Mathf.Max(black, 0.45f * nook[c]);
            col = Dark(col, cool);

            // The rim of an open face: outline, then two softer columns into the rock (ledge_edge).
            int rim = Rim(c, y);
            if (rim == 0) return Out;
            if (rim == 1) col = Dark(col, 0.8f);
            else if (rim == 2) col = Dark(col, 0.4f);
            float k = 1f - black;
            return new Color32((byte)(col.r * k), (byte)(col.g * k), (byte)(col.b * k), 255);
        }

        static void Light(int d, out float black, out float cool)
        {
            float t = Mathf.Clamp01(d / (float)Lip);
            black = Flat * t;
            cool = FlatCool * t;
        }

        static Color32 Lit(Color32 col, int d)
        {
            Light(d, out float black, out float cool);
            col = Dark(col, cool);
            float k = 1f - black;
            return new Color32((byte)(col.r * k), (byte)(col.g * k), (byte)(col.b * k), col.a);
        }

        /// <summary>0..2: how far this pixel is into the rock from a face open to the air at its height; 3 if none is.</summary>
        int Rim(int c, int y)
        {
            for (int j = 0; j < 3; j++)
            {
                // The face's edge runs on down through the neighbour's coping (to its first joint), so a lower cap tucks in behind the
                // wall instead of ending against it in a straight cut.
                int f = c - j;   // a face looking left, at column f
                if (f >= 1 && look[f - 1] < look[f] && y >= look[f - 1] - Tuck && y < look[f]) return j;
                f = c + j;       // a face looking right
                if (f < w - 1 && look[f + 1] < look[f] && y >= look[f + 1] - Tuck && y < look[f]) return j;
            }
            return 3;
        }

        void RoadTops(Transform parent, string folder, int c0, int c1, bool fake)
        {
            int a = c0;
            for (int c = c0 + 1; c <= c1; c++)
            {
                if (c < c1 && look[c] == look[a] && (look[c] != stand[c]) == (look[a] != stand[a])) continue;
                if ((look[a] != stand[a]) == fake)
                    ArtKit.RoadTop(parent, folder, (x0p + a) / (float)Px, (x0p + c) / (float)Px, (look[a] + Bottom) / (float)Px);
                a = c;
            }
        }

        static int Mod(int a, int m) => ((a % m) + m) % m;

        /// <summary>lighting.dark of the art scripts: darker and cooler.</summary>
        static Color32 Dark(Color32 c, float k) =>
            new((byte)(c.r * (1 - 0.36f * k)), (byte)(c.g * (1 - 0.40f * k)), (byte)Mathf.Min(255, c.b * (1 - 0.26f * k) + 6 * k), c.a);
    }
}
