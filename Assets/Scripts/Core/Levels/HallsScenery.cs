using System.Collections.Generic;
using UnityEngine;

namespace Uncrowned.Core.Levels
{
    /// <summary>
    /// Etheraion's ten rooms: every location has its own walls and floor (Tools/ArtGen/halls_rooms.py) and its own
    /// furniture (halls_scenes.py). The big pieces stand once in the whole game; the small ones belong to one room
    /// and lie in it two or three times, far apart.
    /// </summary>
    public static class HallsScenery
    {
        public static bool Has(string zone) => zone == "etheraion";

        const string Rooms = "Backgrounds/3-3_RoyalHalls/room", Art = "Backgrounds/Scenes/Etheraion/";

        public static string Folder(int location) => Rooms + Mathf.Clamp(location, 1, 10);

        enum On { Floor, Wall, Hook }

        /// <summary>One big piece and where along the road (0..1) it would like to be. Wall: fixed to the face of a stone block. Hook: under a slab. Nothing hangs in the air.</summary>
        readonly struct Piece
        {
            public readonly string name; public readonly float at; public readonly On on;
            public Piece(string name, float at, On on = On.Floor) { this.name = name; this.at = at; this.on = on; }
        }

        static Piece F(string name, float at) => new(name, at);
        static Piece W(string name, float at) => new(name, at, On.Wall);
        static Piece H(string name, float at) => new(name, at, On.Hook);

        static Piece[] Pieces(int location) => location switch
        {
            1 => new[] { F("guest_desk", 0.06f), F("luggage_pile", 0.16f), F("sedan_chair", 0.38f), F("tall_clock", 0.55f), F("cloak_stand", 0.74f), F("toppled_king", 0.88f) },
            2 => new[] { F("flour_sacks", 0.07f), F("great_oven", 0.2f), F("dumbwaiter", 0.3f), F("butcher_block", 0.42f), W("pot_rack", 0.55f), F("laundry_line", 0.83f) },
            3 => new[] { F("unfinished_portrait", 0.06f), F("painters_ladder", 0.2f), F("sheeted_statue", 0.4f), W("cut_portrait", 0.52f), F("leaning_frames", 0.64f), F("horseman_statue", 0.86f) },
            4 => new[] { F("grand_piano", 0.1f), F("orchestra_chairs", 0.2f), F("harp", 0.28f), F("fallen_chandelier", 0.45f), F("glass_tower", 0.66f), F("wax_dancers", 0.85f) },
            5 => new[] { F("telescope", 0.05f), F("toy_soldiers", 0.2f), H("star_mobile", 0.42f), F("cradle", 0.44f), F("rocking_horse", 0.55f), F("toy_palace", 0.73f), F("canopy_bed", 0.9f) },
            6 => new[] { F("high_chair", 0.05f), F("banquet_table", 0.14f), F("puppet_booth", 0.34f), W("stag_trophy", 0.45f), F("great_hearth", 0.6f), F("wine_fountain", 0.86f) },
            7 => new[] { F("burst_cask", 0.05f), F("tun_stack", 0.25f), W("chained_bones", 0.36f), F("alchemy_still", 0.5f), F("open_tomb", 0.68f), F("coffin_stack", 0.9f) },
            8 => new[] { F("dice_table", 0.05f), F("bunk_beds", 0.14f), F("weapon_rack", 0.3f), F("training_dummy", 0.46f), F("war_table", 0.6f), F("kneeling_armor", 0.75f), F("ballista", 0.9f) },
            9 => new[] { F("offerings", 0.06f), F("faceless_king", 0.16f), F("broken_coach", 0.36f), W("torn_tapestry", 0.5f), F("crown_case", 0.66f), F("stone_hand", 0.88f) },
            _ => new[] { F("petitions", 0.08f), F("black_standard", 0.24f), F("heirs_chairs", 0.45f), F("lion_bones", 0.68f), F("headsmans_block", 0.9f) },
        };

        static string[] Small(int location) => location switch
        {
            1 => new[] { "potted_palm", "hat_boxes", "umbrella_stand" },
            2 => new[] { "onion_crate", "pumpkins", "broom_bucket" },
            3 => new[] { "cracked_bust", "rolled_canvases", "paint_stool" },
            4 => new[] { "masks", "toppled_chair", "bottles" },
            5 => new[] { "toy_blocks", "book_pile", "globe" },
            6 => new[] { "bread_basket", "tipped_bench", "ale_keg" },
            7 => new[] { "cellar_crates", "bone_heap", "urns" },
            8 => new[] { "boots_helm", "arrow_barrel", "grindstone" },
            9 => new[] { "marble_chunks", "wreath", "prayer_candles" },
            _ => new[] { "flag_heap", "broken_crowns", "black_candles" },
        };

        /// <summary>The room's light on its furniture: a faint wash of the colour its windows let in.</summary>
        static Color Wash(int location) => location switch
        {
            1 => new Color(1f, 0.88f, 0.84f),
            2 => new Color(1f, 0.9f, 0.78f),
            3 => new Color(0.92f, 1f, 0.9f),
            4 => new Color(0.95f, 0.9f, 1f),
            5 => new Color(0.86f, 0.92f, 1f),
            6 => new Color(1f, 0.86f, 0.76f),
            7 => new Color(0.82f, 0.96f, 0.96f),
            8 => new Color(0.9f, 0.94f, 1f),
            9 => new Color(1f, 0.94f, 0.82f),
            _ => new Color(1f, 0.82f, 0.78f),
        };

        public static void Build(Transform level, LocationLayout layout, int location, float roadStart, float roadEnd)
        {
            location = Mathf.Clamp(location, 1, 10);
            var taken = new List<(float a, float b)>();
            float x0 = Mathf.Max(roadStart, 5f), x1 = roadEnd - 4f;
            float At(float k) => Mathf.Lerp(x0, x1, k);

            foreach (var p in Pieces(location))
            {
                var s = ArtKit.Sprite(Art + p.name);
                if (s == null) continue;
                float half = s.rect.width / ArtKit.PPU / 2f, tall = s.rect.height / ArtKit.PPU;
                if (p.on == On.Wall)
                {
                    if (Face(layout, At(p.at), half, tall) is Vector2 on) { Place(level, p.name, on, -11, location); continue; }
                    // No wall here (only steps and terraces, which are walked on): it stands on the floor, on a post or an easel.
                    var st = ArtKit.Sprite(Art + p.name + "_stand", false);
                    if (st != null && Spot(layout, taken, At(p.at), st.rect.width / ArtKit.PPU / 2f, st.rect.height / ArtKit.PPU, x0, x1, 0.8f, true) is Vector2 floor)
                        Place(level, p.name + "_stand", floor, -24, location);
                    continue;
                }
                if (p.on == On.Hook)
                {
                    HangUnder(level, layout, p.name, At(p.at), half, tall, location);
                    continue;
                }
                if (Spot(layout, taken, At(p.at), half, tall, x0, x1, 0.8f) is Vector2 pos) Place(level, p.name, pos, -24, location);
            }

            // Small things: each three or four times, at uneven steps, one kind never twice running.
            var small = Small(location);
            var rng = new System.Random(location * 101);
            int n = 0;
            for (float x = x0 + 6f + (float)rng.NextDouble() * 10f; x < x1 && n < 11; x += 13f + (float)rng.NextDouble() * 18f, n++)
            {
                string name = small[(n * 2 + location) % 3];
                var s = ArtKit.Sprite(Art + name);
                if (s == null || Spot(layout, taken, x, s.rect.width / ArtKit.PPU / 2f, s.rect.height / ArtKit.PPU, x0, x1, 0.3f) is not Vector2 pos) continue;
                Place(level, name, pos, -22, location).flipX = rng.Next(2) == 0;
            }
        }

        /// <summary>
        /// Where a picture's foot goes on a wall: a stone block that rises above the hero's head (3.4 and more) with open floor
        /// in front of at least one side, not a step or a terrace that is walked on. Hung from just under its top band,
        /// on the open side, clear of slabs in front.
        /// </summary>
        const float UnderBand = 0.85f, WallH = 3.4f;   // the top band of a block (cloth and trim) is ~13 px

        static Vector2? Face(LocationLayout L, float want, float half, float tall)
        {
            Vector2? best = null;
            float bestCost = float.MaxValue;
            foreach (var b in L.blocks)
            {
                if (b.kind != BlockKind.Solid || b.x1 - b.x0 < half * 2f + 0.5f) continue;
                float baseY = L.FloorAt((b.x0 + b.x1) / 2f);
                bool openL = b.y - Top(L, b.x0 - 0.3f, true) >= 3f, openR = b.y - Top(L, b.x1 + 0.3f, true) >= 3f;
                if (b.y - baseY < WallH || !openL && !openR) continue;
                for (float x = b.x0 + half + 0.25f; x <= b.x1 - half - 0.25f + 0.01f; x += 0.5f)
                {
                    float floor = Mathf.Max(L.FloorAt(x - half), L.FloorAt(x + half));
                    float room = b.y - floor - tall;
                    if (room < 0.7f) continue;   // a hand at least between its foot and the floor
                    float side = openL && openR ? (b.x0 + b.x1) / 2f : openL ? b.x0 : b.x1;
                    float cost = Mathf.Abs(x - want) + Mathf.Abs(x - side) * 2f;
                    foreach (var o in L.blocks)
                        if (o.kind != BlockKind.Ceiling && (o.x0 != b.x0 || o.y != b.y) && x + half > o.x0 && x - half < o.x1 && o.y > floor && (o.kind != BlockKind.Platform || o.y < b.y)) cost += 60f;
                    if (cost >= bestCost) continue;
                    bestCost = cost;
                    best = new Vector2(x, b.y - Mathf.Min(UnderBand, room - 0.1f) - tall);   // hung from just under the block's top band
                }
            }
            return best;
        }

        /// <summary>Hangs a thing from the underside of the nearest slab high enough to walk under it; it swings a little.</summary>
        static void HangUnder(Transform level, LocationLayout L, string name, float want, float half, float tall, int location)
        {
            Block? best = null;
            foreach (var b in L.blocks)
                if (b.kind == BlockKind.Platform && b.x1 - b.x0 > half * 2f + 0.4f && b.y - L.FloorAt((b.x0 + b.x1) / 2f) > tall + 2f
                    && (best is not Block o || Mathf.Abs((b.x0 + b.x1) / 2f - want) < Mathf.Abs((o.x0 + o.x1) / 2f - want))) best = b;
            if (best is not Block slab) return;
            var top = new Vector2((slab.x0 + slab.x1) / 2f, slab.y - 8f / ArtKit.PPU);
            var hook = new GameObject("Hook " + name).transform;
            hook.SetParent(level, false);
            hook.position = top;
            var sr = Place(hook, name, top - new Vector2(0, tall), -13, location);
            sr.transform.position = top - new Vector2(0, tall);
            var sw = hook.gameObject.AddComponent<Sway>();
            sw.degrees = 3f; sw.speed = 0.7f;
        }

        /// <summary>The free place nearest to `want`: level ground or the top of a ledge, clear of everything put down before, preferably with no slab across it.</summary>
        static Vector2? Spot(LocationLayout L, List<(float a, float b)> taken, float want, float half, float tall, float x0, float x1, float gap, bool low = false)
        {
            Vector2? best = null;
            float bestCost = 40f;
            for (int i = 0; i < 240; i++)
            {
                float d = (i + 1) / 2 * 0.25f;
                float x = want + (i % 2 == 0 ? d : -d);
                if (d >= bestCost) break;
                if (x - half < x0 || x + half > x1) continue;
                bool hit = false;
                foreach (var (a, b) in taken) hit |= x + half + gap > a && x - half - gap < b;
                if (hit) continue;
                float y = Top(L, x);
                for (float q = -half - 0.4f; q <= half + 0.41f && !hit; q += 0.4f) hit = !Mathf.Approximately(Top(L, x + q), y);
                if (hit) continue;
                float cost = d + (low && y > L.FloorAt(x) + 0.1f ? 14f : 0f);   // a tall thing on a post: down on the floor, not up a terrace into the wall's hangings
                foreach (var b in L.blocks)
                {
                    if (x + half < b.x0 || x - half > b.x1) continue;
                    if (b.kind == BlockKind.Ceiling && b.y < y + tall + 1f) cost += 100f;
                    if (b.kind == BlockKind.Platform && b.y > y && b.y - 0.6f < y + tall + ArtKit.RoadDepth) cost += 18f;
                }
                if (cost < bestCost) { bestCost = cost; best = new Vector2(x, y + ArtKit.RoadDepth); }
            }
            if (best is Vector2 v) taken.Add((v.x - half, v.x + half));
            return best;
        }

        /// <summary>The height one would stand at: the ground or the ledge over it. A false wall counts as a step nothing fits across.</summary>
        static float Top(LocationLayout L, float x, bool slabs = false)
        {
            float y = L.FloorAt(x);
            foreach (var b in L.blocks)
                if ((b.kind is BlockKind.Solid or BlockKind.FalseWall || slabs && b.kind == BlockKind.Platform) && x >= b.x0 && x < b.x1) y = Mathf.Max(y, b.y);
            return y;
        }

        static SpriteRenderer Place(Transform level, string name, Vector2 foot, int order, int location)
        {
            var sr = ArtKit.Place(level, Art + name, foot, order);
            float k = order == -11 || name.EndsWith("_stand") ? 0.82f : name is "great_oven" or "great_hearth" ? 0.72f : Depth.Prop;
            Depth.Push(sr, k);
            sr.color *= Wash(location);
            Live(level, sr, name);
            return sr;
        }

        /// <summary>What burns, bubbles, drips or rocks.</summary>
        static void Live(Transform level, SpriteRenderer sr, string name)
        {
            var b = sr.bounds;
            Vector2 P(float u, float v) => new(b.min.x + b.size.x * u, b.min.y + b.size.y * v);
            var fire = new Color(1f, 0.62f, 0.3f);
            var candle = new Color(1f, 0.76f, 0.45f);
            switch (name)
            {
                case "great_oven":
                    Ambience.FireLight(level, P(0.5f, 0.18f), fire, 5f, 1.1f);
                    Ambience.SparksAt(level, P(0.5f, 0.2f), new Color(1f, 0.65f, 0.25f));
                    Ambience.Smoke(level, P(0.5f, 1f), new Color(0.3f, 0.28f, 0.3f, 0.28f));
                    break;
                case "great_hearth":
                    Ambience.FireLight(level, P(0.5f, 0.2f), fire, 5.5f, 1.2f);
                    Ambience.SparksAt(level, P(0.5f, 0.22f), new Color(1f, 0.65f, 0.25f));
                    break;
                case "guest_desk": Ambience.FireLight(level, P(0.87f, 0.95f), candle, 2.2f, 0.5f); break;
                case "grand_piano": Ambience.FireLight(level, P(0.42f, 0.6f), candle, 2.4f, 0.5f); break;
                case "fallen_chandelier":
                    Ambience.FireLight(level, P(0.22f, 0.4f), candle, 2f, 0.45f);
                    Ambience.FireLight(level, P(0.82f, 0.4f), candle, 2f, 0.45f);
                    break;
                case "banquet_table":
                    Ambience.FireLight(level, P(0.56f, 1f), candle, 3f, 0.6f);
                    break;
                case "coffin_stack": Ambience.FireLight(level, P(0.65f, 0.98f), candle, 2f, 0.45f); break;
                case "offerings":
                case "prayer_candles":
                case "cellar_crates": Ambience.FireLight(level, P(0.45f, 0.85f), candle, 2f, 0.45f); break;
                case "black_candles": Ambience.FireLight(level, P(0.5f, 0.95f), new Color(1f, 0.42f, 0.3f), 2.2f, 0.5f); break;
                case "alchemy_still":
                    Ambience.Pulse(level, P(0.68f, 0.5f), new Color(0.5f, 1f, 0.5f), 2.6f, 0.6f, 1.6f);
                    Ambience.Smoke(level, P(0.66f, 0.8f), new Color(0.4f, 0.6f, 0.4f, 0.18f));
                    break;
                case "cut_portrait_stand": Ambience.FireLight(level, P(0.5f, 0.75f), new Color(1f, 0.8f, 0.55f), 2.2f, 0.45f); break;   // a lamp left by the easel: it reads apart from the pictures on the wall
                case "crown_case": Ambience.Pulse(level, P(0.5f, 0.6f), new Color(1f, 0.88f, 0.5f), 2.2f, 0.4f, 0.7f); break;
                case "wine_fountain": sr.gameObject.AddComponent<Drip>().Init(new Color(0.6f, 0.12f, 0.22f)); break;
                case "burst_cask": sr.gameObject.AddComponent<Drip>().Init(new Color(0.5f, 0.1f, 0.2f)); break;
                case "rocking_horse":
                    var sway = sr.gameObject.AddComponent<Sway>();   // pivot at its feet: it rocks
                    sway.degrees = 3.5f; sway.speed = 1.3f; sway.windFactor = 0f;
                    break;
            }
        }
    }

    /// <summary>Drops falling from a picture now and then.</summary>
    public class Drip : MonoBehaviour
    {
        Color color;
        Bounds b;
        float t;

        public void Init(Color c) { color = c; b = GetComponent<SpriteRenderer>().bounds; }

        void Update()
        {
            if ((t -= Time.deltaTime) > 0f || !Ambience.NearView(transform.position)) return;
            t = Random.Range(0.12f, 0.5f);
            Spark.Emit(new Vector2(Random.Range(b.min.x + b.size.x * 0.25f, b.max.x - b.size.x * 0.25f), b.min.y + b.size.y * 0.4f), new Vector2(0, -0.2f), color, 0.6f, 5f);
        }
    }
}
