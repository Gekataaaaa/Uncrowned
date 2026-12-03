using UnityEngine;

namespace Uncrowned.Core.Levels
{
    /// <summary>
    /// Pen for drawing a location by hand, left to right. Road() lays the next piece of ground; everything after it
    /// (blocks, platforms, monsters, chests) is placed by its distance from that piece's left end.
    /// The hero jumps 2.4 safely (LocationBuilder.SafeJump); LocationBuilder.Validate checks every plan.
    /// </summary>
    public class LevelPlan
    {
        public readonly LocationLayout L;
        readonly float screenW;
        float s, x;

        public LevelPlan(bool hasBoss, float screenW)
        {
            L = new LocationLayout { hasBoss = hasBoss };
            this.screenW = screenW;
            Road(9, 0);   // flat lead-in where the hero appears
        }

        /// <summary>The next `w` units of ground: the heights share the width evenly. Neighbours at most 0.75 apart.</summary>
        public LevelPlan Road(float w, params float[] heights)
        {
            s = x;
            float part = w / heights.Length;
            foreach (float h in heights)
            {
                int n = L.ground.Count;
                if (n > 0 && Mathf.Approximately(L.ground[n - 1].y, h)) L.ground[n - 1] = (L.ground[n - 1].x0, x + part, h);
                else L.ground.Add((x, x + part, h));
                x += part;
            }
            return this;
        }

        LevelPlan Block(BlockKind k, float a, float b, float y) { L.blocks.Add(new Block { kind = k, x0 = s + a, x1 = s + b, y = y }); return this; }
        /// <summary>Rock from the ground up to `top` (6 at most: the art is that tall).</summary>
        public LevelPlan Rock(float a, float b, float top) => Block(BlockKind.Solid, a, b, top);
        /// <summary>One-way slab.</summary>
        public LevelPlan Slab(float a, float b, float top) => Block(BlockKind.Platform, a, b, top);
        /// <summary>Wall that only looks solid, with a hidden chest inside.</summary>
        public LevelPlan Secret(float a, float b, float top)
        {
            Block(BlockKind.FalseWall, a, b, top);
            L.chests.Add(new ChestPlan { pos = new Vector2(s + (a + b) / 2f, L.FloorAt(s + (a + b) / 2f)), secret = true });
            return this;
        }

        public LevelPlan Chest(float a, float y = 0)
        {
            L.chests.Add(new ChestPlan { pos = new Vector2(s + a, Mathf.Max(y, L.FloorAt(s + a))) });
            return this;
        }

        public LevelPlan Mobs(float a, float b, int grunts, int brutes = 0, bool elite = false, float floor = 0)
        {
            L.spawns.Add(new Spawn { x0 = s + a, x1 = s + b, floor = floor, grunts = grunts, brutes = brutes, elite = elite });
            return this;
        }

        /// <summary>A portal that opens at `at` once the hero passes `trigger`.</summary>
        public LevelPlan Portal(float trigger, float at, int count)
        {
            L.portals.Add(new PortalPlan { triggerX = s + trigger, spawnX = s + at, floor = L.FloorAt(s + at), count = count });
            return this;
        }

        /// <summary>The whole last piece of road becomes an ambush.</summary>
        public LevelPlan Ambush(int waves, int perWave)
        {
            L.ambushes.Add(new AmbushPlan { x0 = s, x1 = x, trigger = s + (x - s) * 0.4f, waves = waves, perWave = perWave });
            return this;
        }

        /// <summary>A hidden chest out in the open: far up or behind something.</summary>
        public LevelPlan Nook(float a, float y = 0)
        {
            L.chests.Add(new ChestPlan { pos = new Vector2(s + a, Mathf.Max(y, L.FloorAt(s + a))), secret = true });
            return this;
        }

        /// <summary>`n` monsters between a and b, in packs of about six; brutes in the last pack.</summary>
        public LevelPlan Crowd(float a, float b, int n, float floor = 0, int brutes = 0, bool elite = false)
        {
            if (n + brutes <= 0) return this;
            int packs = Mathf.Max(1, (n + 2) / 6), left = n;
            float w = (b - a) / packs;
            for (int i = 0; i < packs; i++)
            {
                int g = left / (packs - i);
                left -= g;
                bool last = i == packs - 1;
                Mobs(a + w * i + 0.4f, a + w * (i + 1) - 0.4f, g, last ? brutes : 0, last && elite, floor);
            }
            return this;
        }

        // ---------------------------------------------------------------- whole stretches (each lays its own road)

        /// <summary>Open ground with a crowd; relief as in Road.</summary>
        public LevelPlan Field(float w, int n, int brutes = 0, bool elite = false, params float[] relief) =>
            Road(w, relief.Length > 0 ? relief : new[] { 0f }).Crowd(3, w - 2, n, 0, brutes, elite);

        /// <summary>A hill (or, with a negative peak, a hollow) in half-unit steps, the crowd all over it.</summary>
        public LevelPlan Hill(float w, float peak, int n, int brutes = 0, bool elite = false)
        {
            int k = Mathf.Max(1, Mathf.RoundToInt(Mathf.Abs(peak) / 0.5f));
            float sign = Mathf.Sign(peak);
            var h = new float[2 * k + 3];
            for (int i = 1; i <= k; i++) h[i] = h[h.Length - 1 - i] = sign * 0.5f * i;
            h[k + 1] = peak;
            return Road(Mathf.Max(w, h.Length * 1.6f), h).Crowd(2.5f, x - s - 2.5f, n, -2f, brutes, elite);
        }

        /// <summary>Steps up to a terrace and steps down (none: a sheer drop).</summary>
        public LevelPlan Stairs(int up, float stepH, float stepW, float topW, int per, int top, int down, bool elite = false, int brutes = 0)
        {
            float w = 6 + up * stepW + topW + down * stepW + 3, a = 4;
            Road(w, 0);
            float upTop = (up + 1) * stepH;
            for (int i = 0; i < up; i++, a += stepW)
            {
                Rock(a, a + stepW, (i + 1) * stepH);
                if (per > 0) Mobs(a + 0.6f, a + stepW - 0.6f, per, floor: (i + 1) * stepH);
            }
            Rock(a, a + topW, upTop).Crowd(a + 1, a + topW - 1, top, upTop, brutes, elite);
            if (up >= 2) Chest(a + topW - 1.5f, upTop);
            a += topW;
            for (int i = 0; i < down; i++, a += stepW)
            {
                float y = upTop * (down - i) / (down + 1);
                Rock(a, a + stepW, y);
                if (per > 0) Mobs(a + 0.6f, a + stepW - 0.6f, per, floor: y);
            }
            return this;
        }

        /// <summary>
        /// A row of piers `h` tall. `bridges` has a letter per gap: '=' a slab across at the piers' height, '.' open,
        /// '-' a lower slab hung in the gap. Tall piers get a step at both ends and a slab to climb out of each gap.
        /// </summary>
        public LevelPlan Piers(string bridges, float pier, float gap, float h, int low, int high, bool elite = false, int brutes = 0)
        {
            int n = bridges.Length + 1;
            bool tall = h > 2.3f;
            float a = tall ? 8 : 4;
            Road(2 * a + n * pier + bridges.Length * gap, 0);
            if (tall) Rock(a - 4, a, h / 2f);
            for (int i = 0; i < n; i++)
            {
                Rock(a, a + pier, h);
                if (pier >= 5) Mobs(a + 1, a + pier - 1, 2, floor: h);
                a += pier;
                if (i == n - 1) break;
                char c = bridges[i];
                if (c == '=') Slab(a, a + gap, h).Crowd(a + 0.5f, a + gap - 0.5f, high, h);
                if (c == '-') Slab(a + 1.5f, a + gap - 3.8f, Mathf.Max(2.25f, h - 1.6f)).Crowd(a + 2, a + gap - 4, high, Mathf.Max(2.25f, h - 1.6f));
                if (tall) Slab(a + gap - 3.4f, a + gap - 0.4f, 2.25f);
                Crowd(a + 0.5f, a + gap - 0.5f, low, 0, i == 0 ? brutes : 0, elite && i == bridges.Length - 1);
                a += gap;
            }
            if (tall) Rock(a, a + 4, h / 2f);
            return this;
        }

        /// <summary>Three floors over one another: the ground, broken slabs at 2.3 and shorter ones at 4.6.</summary>
        public LevelPlan Storeys(int bays, float bay, int low, int mid, int high, bool elite = false)
        {
            float gap = 2.6f;
            Road(6 + bays * (bay + gap), 0);
            for (int i = 0; i < bays; i++)
            {
                float a = 4 + i * (bay + gap);
                Slab(a, a + bay, 2.3f).Crowd(a + 0.5f, a + bay - 0.5f, mid, 2.3f);
                if (i > 0 && high > 0) Slab(a - gap - bay * 0.35f, a + bay * 0.35f, 4.6f).Crowd(a - gap - bay * 0.35f + 0.4f, a + bay * 0.35f - 0.4f, high, 4.6f, 0, elite && i == bays - 1);
            }
            return Crowd(5, x - s - 3, low);
        }

        /// <summary>A ladder of slabs, left and right by turns, with a hidden chest at its top; the crowd waits at its foot.</summary>
        public LevelPlan Ladder(int rungs, int low, int per, float width = 5f)
        {
            Road(12 + 2 * width, 0);
            for (int i = 1; i <= rungs; i++)
            {
                float a = i % 2 == 1 ? 4 : 6.5f + width;
                Slab(a, a + width, 2.3f * i);
                if (i < rungs) Mobs(a + 0.5f, a + width - 0.5f, per, floor: 2.3f * i);
                else Nook(a + width / 2f, 2.3f * i);
            }
            return Crowd(3, x - s - 3, low);
        }

        /// <summary>Slabs in the air at two heights, some of them with monsters; a chest on the last one.</summary>
        public LevelPlan Islands(int n, float size, float gap, int low, int per, bool chest = true, bool elite = false)
        {
            Road(8 + n * (size + gap), 0);
            for (int i = 0; i < n; i++)
            {
                float a = 4 + i * (size + gap), y = i == 0 || i == n - 1 ? 2.3f : i % 2 == 1 ? 4.5f : 3.4f;
                Slab(a, a + size, y);
                if (chest && i == n / 2) Chest(a + size / 2f, y);
                else if (per > 0) Mobs(a + 0.4f, a + size - 0.4f, per, elite: elite && i == n - 1, floor: y);
            }
            return Crowd(4, x - s - 3, low);
        }

        /// <summary>A plateau that is hollow at its far end: from the top nothing shows, walk back into its right face.</summary>
        public LevelPlan Hollow(float w, float top, float depth, int onTop, int after, bool elite = false)
        {
            Road(w + 14, 0);
            float a = 3;
            if (top > 2.3f) { Rock(a, a + 3, top / 2f); a += 3; }
            Rock(a, a + w - depth, top).Secret(a + w - depth, a + w, top);
            return Crowd(a + 1, a + w - 1, onTop, top, 0, elite).Crowd(a + w + 0.5f, x - s - 1, after);
        }

        /// <summary>A false front: what looks like a solid bank is a cave you walk into; the rest of it is climbed as usual.</summary>
        public LevelPlan FalseBank(float cave, float w, float top, int onTop, int after)
        {
            Road(w + cave + 14, 0);
            return Secret(4, 4 + cave, top).Rock(4 + cave, 4 + cave + w, top).Crowd(5 + cave, 3 + cave + w, onTop, top).Crowd(5 + cave + w, x - s - 1, after);
        }

        /// <summary>A long false wall with guards on its top and two chests inside.</summary>
        public LevelPlan Vault(float w, int guards, int after)
        {
            Road(w + 16, 0).Slab(2.2f, 5.2f, 2.25f).Secret(5.6f, 5.6f + w, 3.6f);
            L.chests.Add(new ChestPlan { pos = new Vector2(s + 5.6f + w - 2f, 0), secret = true });
            return Mobs(6.5f, 4.6f + w, guards, floor: 3.6f).Crowd(7.5f + w, x - s - 1, after);
        }

        /// <summary>A false wall just as wide as a real one.</summary>
        public LevelPlan FakeWall(int after) => Road(12 + after, 0).Slab(1.5f, 4.5f, 2.25f).Secret(5, 9.5f, 3.6f).Crowd(10, x - s - 1, after);

        /// <summary>A real wall, hopped over a slab.</summary>
        public LevelPlan Wall(float thick, int before, int after, bool elite = false) =>
            Road(10 + before + thick + after * 1.2f, 0).Crowd(2, 2 + before * 1.3f, before).Slab(3 + before, 6 + before, 2.25f).Rock(6.4f + before, 6.4f + before + thick, 3.6f)
                .Crowd(7 + before + thick, x - s - 1, after, 0, 0, elite);

        /// <summary>A trench with a plank roof: monsters in it and on the planks.</summary>
        public LevelPlan Trench(float w, int low, int roof, int brutes = 0, bool elite = false)
        {
            var h = new float[8];
            for (int i = 0; i < 8; i++) h[i] = i == 0 || i == 7 ? -0.5f : -1f;
            Road(w, h);
            float a = w * 0.25f, b = w * 0.75f;
            return Slab(a, b, 1.4f).Crowd(a + 0.5f, b - 0.5f, roof, 1.4f, 0, elite).Crowd(2, w - 2, low, -1f, brutes);
        }

        /// <summary>A low plateau with slabs over it.</summary>
        public LevelPlan Mesa(float w, float h, int ground, int slabs, int per, bool elite = false, int brutes = 0)
        {
            Road(w + 8, 0).Rock(4, 4 + w, h).Crowd(5, 3 + w, ground, h, brutes, elite);
            float step = w / slabs, size = step - 2.2f;
            for (int i = 0; i < slabs; i++)
            {
                float a = 4 + step * i + 1.1f, y = h + (i % 2 == 0 ? 2.3f : 2.3f + 1.6f * (slabs > 2 ? 1 : 0));
                Slab(a, a + size, y).Crowd(a + 0.3f, a + size - 0.3f, per, y);
                if (i == slabs - 1) Chest(a + size / 2f, y);
            }
            return this;
        }

        /// <summary>A locked fight on its own relief.</summary>
        public LevelPlan Arena(float w, int waves, int perWave, params float[] relief) => Road(w, relief.Length > 0 ? relief : new[] { 0f }).Ambush(waves, perWave);

        /// <summary>The gate, or the boss arena.</summary>
        public LocationLayout End()
        {
            if (L.hasBoss)
            {
                L.bossArenaStart = x + 2f;
                L.bossArenaEnd = L.bossArenaStart + screenW * 2f;
                L.sections.Add(new Section { kind = SectionKind.BossArena, x0 = L.bossArenaStart, x1 = L.bossArenaEnd });
                L.ground.Add((x, L.bossArenaEnd + 40f, 0f));
                L.length = L.bossArenaEnd;
            }
            else
            {
                Road(12, 0);
                L.exitX = x - 2f;
                L.length = x;
                L.ground.Add((x, x + 40f, 0f));
            }
            return L;
        }
    }
}
