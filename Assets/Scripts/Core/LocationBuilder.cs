using System.Collections.Generic;
using UnityEngine;

namespace Uncrowned.Core
{
    /// <summary>What one stretch of a location is (see Docs/Darkrise.md, "Устройство локации").</summary>
    public enum SectionKind
    {
        Start,    // flat lead-in where the hero appears
        Open,     // wide flat ground: a big group, room to dodge
        Steps,    // raised ledges, enemies stand on top
        Basin,    // two plateaus with a low pit between them: a small arena you have to jump out of
        Heights,  // floating platforms above a lower path: an upper route with a chest or flyers
        Wall,     // a wall too tall to jump: hop over it from a ledge in front
        Narrow,   // low ceiling: no jumping over enemies, close fighting
        Ambush,   // empty ground; portals open and the way closes until the waves are dead
        Secret,   // looks like a Wall, but the wall is fake: walk into it to find a hidden chest
        Exit,     // last flat stretch with the gate to the next location
        BossArena,
    }

    public enum BlockKind { Solid, Platform, Ceiling, FalseWall }

    public struct Section { public SectionKind kind; public float x0, x1; }

    /// <summary>Level geometry in world units. Solid/FalseWall: x0..x1 from the ground up to `y`. Platform: a one-way slab whose top is `y`. Ceiling: from `y` up.</summary>
    public struct Block { public BlockKind kind; public float x0, x1, y; }

    /// <summary>A group of enemies standing in x0..x1 on a floor at height `floor`.</summary>
    public class Spawn { public float x0, x1, floor; public int grunts, brutes; public bool elite; }

    /// <summary>Lock x0..x1 and send `waves` waves of `perWave` enemies through portals once the hero passes `trigger`.</summary>
    public class AmbushPlan { public float x0, x1, trigger; public int waves, perWave; public bool done; }

    /// <summary>A portal that opens at `spawnX` (usually behind the hero) once the hero passes `triggerX`.</summary>
    public class PortalPlan { public float triggerX, spawnX, floor; public int count; public bool done; }

    public class ChestPlan { public Vector2 pos; public bool secret, done; }

    public class LocationLayout
    {
        public readonly List<Section> sections = new();
        public readonly List<Block> blocks = new();
        public readonly List<Spawn> spawns = new();
        public readonly List<AmbushPlan> ambushes = new();
        public readonly List<PortalPlan> portals = new();
        public readonly List<ChestPlan> chests = new();
        /// <summary>The ground's relief: stretches of floor at a height, left to right, covering the whole location.</summary>
        public readonly List<(float x0, float x1, float y)> ground = new();
        public bool hasBoss;
        public float exitX;
        public float bossArenaStart, bossArenaEnd;
        public float length;

        /// <summary>Height of the ground (not ledges or platforms) at x.</summary>
        public float FloorAt(float x)
        {
            foreach (var g in ground) if (x >= g.x0 && x < g.x1) return g.y;
            return 0f;
        }

        /// <summary>
        /// Where something `half` wide each way can appear near x at height `floor` or above, never inside the rock:
        /// a spot inside a ledge, a wall or a secret room moves up onto its top, and x moves away from higher rock
        /// beside it. Returns the height to stand at.
        /// </summary>
        public float Stand(ref float x, float floor, float half)
        {
            const float Eps = 0.05f;
            floor = Mathf.Max(floor, FloorAt(x));
            float at = x, lo = float.MinValue, hi = float.MaxValue;
            foreach (var b in blocks)
                if ((b.kind is BlockKind.Solid or BlockKind.FalseWall) && at > b.x0 && at < b.x1 && b.y > floor + Eps)
                {
                    floor = b.y;
                    lo = b.x0; hi = b.x1;   // and not half over the edge of that top
                }
            foreach (var b in blocks)
            {
                if (b.kind is not (BlockKind.Solid or BlockKind.FalseWall) || b.y <= floor + Eps) continue;
                if (b.x1 <= at) lo = Mathf.Max(lo, b.x1);
                else if (b.x0 >= at) hi = Mathf.Min(hi, b.x0);
            }
            x = hi - lo < 2f * half ? (lo + hi) / 2f : Mathf.Clamp(at, lo + half, hi - half);
            return Mathf.Max(floor, FloorAt(x));
        }

        /// <summary>True where nothing stands on the ground (props go only there).</summary>
        public bool FlatGround(float x, float margin = 1f)
        {
            foreach (var b in blocks)
                if ((b.kind is BlockKind.Solid or BlockKind.FalseWall or BlockKind.Ceiling) && x > b.x0 - margin && x < b.x1 + margin) return false;
            return true;
        }

        public bool UnderCeiling(float x)
        {
            foreach (var b in blocks)
                if (b.kind == BlockKind.Ceiling && x > b.x0 - 2f && x < b.x1 + 2f) return true;
            return false;
        }
    }

    /// <summary>
    /// Plans and builds a location: a string of sections with height changes, platforms, obstacles,
    /// narrow passages, ambushes and secrets. Bigger and harder the further into the world (tier 0..99).
    /// The same location always gets the same layout (seeded by its tier), so farming it is predictable.
    /// </summary>
    public static class LocationBuilder
    {
        // Hero jumps ~2.85 units: anything up to 2.3 is one jump, 3.6 needs a ledge in front.
        const float LowLedge = 1.5f, HighLedge = 2.2f, TallWall = 3.6f, StepY = 2.25f, CeilingY = 3.1f;   // step: room to walk under it (hero 1.8), one jump to the wall

        public static LocationLayout Plan(int tier, bool hasBoss, float screenW)
        {
            // All of the world is drawn by hand (Core/Levels); the generator below is only for tiers past it.
            if (tier < 100) return Levels.HandDrawn.Plan(tier, screenW);

            var L = new LocationLayout { hasBoss = hasBoss };
            var rng = new System.Random(1000 + tier * 7919);
            float R(float a, float b) => a + (float)rng.NextDouble() * (b - a);
            bool Chance(float p) => rng.NextDouble() < p;

            int Group(int min) => Mathf.Min(8, min + rng.Next(0, 3 + tier / 25));
            int Brutes(int size) => Mathf.Min(size - 1, Chance(0.15f + tier * 0.006f) ? 1 + rng.Next(0, 1 + tier / 40) : 0);
            float eliteChance = 0.08f + tier * 0.0035f;

            void AddSpawn(float x0, float x1, float floor, int size)
            {
                int b = Brutes(size);
                L.spawns.Add(new Spawn { x0 = x0, x1 = x1, floor = floor, grunts = size - b, brutes = b, elite = Chance(eliteChance) });
            }
            void Solid(float x0, float x1, float top) => L.blocks.Add(new Block { kind = BlockKind.Solid, x0 = x0, x1 = x1, y = top });
            void Platform(float x0, float x1, float y) => L.blocks.Add(new Block { kind = BlockKind.Platform, x0 = x0, x1 = x1, y = y });

            float x = 0;
            void Add(SectionKind k, float w)
            {
                L.sections.Add(new Section { kind = k, x0 = x, x1 = x + w });
                x += w;
            }

            Add(SectionKind.Start, 9f);

            // Which sections appear: simple ones from the start, the rest as the world goes on.
            var pool = new List<SectionKind> { SectionKind.Open, SectionKind.Steps, SectionKind.Heights };
            if (tier >= 2) pool.Add(SectionKind.Wall);
            if (tier >= 3) pool.Add(SectionKind.Basin);
            if (tier >= 5) pool.Add(SectionKind.Narrow);
            if (tier >= 1 && !hasBoss) pool.Add(SectionKind.Ambush);

            // Darkrise-long runs: 9 stretches at the start of the world, up to 20 at its end (balance_sim.enemies_in).
            int count = hasBoss ? 4 : Mathf.Min(20, 9 + tier / 8);
            int secretAt = hasBoss ? -1 : rng.Next(2, count);
            int ambushes = 0;
            var prev = SectionKind.Start;
            for (int i = 0; i < count; i++)
            {
                SectionKind k;
                if (i == 0) k = SectionKind.Open;
                else if (i == secretAt) k = SectionKind.Secret;
                else
                {
                    do k = pool[rng.Next(pool.Count)];
                    while (k == prev || k == SectionKind.Ambush && ambushes >= 1 + tier / 30);
                }
                if (k == SectionKind.Ambush) ambushes++;
                prev = k;

                float s = x;
                switch (k)
                {
                    case SectionKind.Open:
                    {
                        float w = R(16f, 22f);
                        AddSpawn(s + w * 0.35f, s + w * 0.8f, 0, Group(4));
                        if (Chance(0.25f)) L.chests.Add(new ChestPlan { pos = new Vector2(s + w - 2f, 0) });
                        // A cleared stretch turns into a fight again: a portal opens behind the hero as he leaves.
                        if (tier >= 1 && Chance(0.3f))
                            L.portals.Add(new PortalPlan { triggerX = s + w - 1f, spawnX = s + w * 0.4f, floor = 0, count = 2 + tier / 30 });
                        Add(k, w);
                        break;
                    }
                    case SectionKind.Steps:
                    {
                        float w = R(18f, 24f), h = R(LowLedge, HighLedge);
                        Solid(s + 5f, s + w - 4f, h);
                        AddSpawn(s + 6.5f, s + w - 5.5f, h, Group(2));
                        // Sometimes a second step on top of the first.
                        if (Chance(0.4f) && w > 20f) Solid(s + 9f, s + w - 8f, h + LowLedge);
                        Add(k, w);
                        break;
                    }
                    case SectionKind.Basin:
                    {
                        float pit = R(10f, 13f);
                        Solid(s, s + 6f, HighLedge);
                        Solid(s + 6f + pit, s + 12f + pit, HighLedge);
                        AddSpawn(s + 7.5f, s + 4.5f + pit, 0, Group(4));
                        Add(k, 12f + pit);
                        break;
                    }
                    case SectionKind.Heights:
                    {
                        Platform(s + 3f, s + 8f, 2.3f);
                        Platform(s + 9.5f, s + 15.5f, 4.5f);
                        Platform(s + 17f, s + 22f, 2.5f);
                        AddSpawn(s + 6f, s + 18f, 0, Group(2));
                        if (Chance(0.5f)) L.chests.Add(new ChestPlan { pos = new Vector2(s + 12.5f, 4.5f) });
                        else AddSpawn(s + 11f, s + 14f, 4.5f, 2);
                        Add(k, 24f);
                        break;
                    }
                    case SectionKind.Wall:
                    case SectionKind.Secret:
                    {
                        Platform(s + 3f, s + 6f, StepY);
                        L.blocks.Add(new Block { kind = k == SectionKind.Secret ? BlockKind.FalseWall : BlockKind.Solid, x0 = s + 6.5f, x1 = s + 11.5f, y = TallWall });
                        if (k == SectionKind.Secret) L.chests.Add(new ChestPlan { pos = new Vector2(s + 9f, 0), secret = true });
                        AddSpawn(s + 12.5f, s + 16f, 0, Group(2));
                        Add(k, 17f);
                        break;
                    }
                    case SectionKind.Narrow:
                    {
                        float w = R(12f, 16f);
                        L.blocks.Add(new Block { kind = BlockKind.Ceiling, x0 = s + 1f, x1 = s + w - 1f, y = CeilingY });
                        int size = Group(2);
                        L.spawns.Add(new Spawn { x0 = s + 4f, x1 = s + w - 3f, floor = 0, grunts = Mathf.Max(1, size - 1), brutes = Chance(0.6f) ? 1 : 0, elite = Chance(eliteChance) });
                        Add(k, w);
                        break;
                    }
                    case SectionKind.Ambush:
                    {
                        float w = R(18f, 22f);
                        L.ambushes.Add(new AmbushPlan { x0 = s, x1 = s + w, trigger = s + w * 0.4f, waves = tier > 50 ? 3 : 2, perWave = 3 + tier / 30 });
                        Add(k, w);
                        break;
                    }
                }
            }

            // Relief: open stretches get low hills, dips and small steps; anything with ledges, walls or a
            // ceiling stays flat so its heights still work. Every stretch starts and ends at height 0.
            float maxUp = 0.75f + tier / 100f;
            foreach (var sec in L.sections)
            {
                bool rough = sec.kind is SectionKind.Start or SectionKind.Open or SectionKind.Ambush or SectionKind.Exit;   // not under platforms: headroom
                if (!rough) { L.ground.Add((sec.x0, sec.x1, 0f)); continue; }
                float gx = sec.x0, gy = 0f;
                if (sec.kind == SectionKind.Start) { L.ground.Add((gx, gx + 5f, 0f)); gx += 5f; }   // where the hero appears
                while (gx < sec.x1 - 0.01f)
                {
                    float w = R(2.5f, 5.5f);
                    bool last = gx + w >= sec.x1 - 3f;
                    if (last) { w = sec.x1 - gx; gy = 0f; }
                    L.ground.Add((gx, gx + w, gy));
                    gx += w;
                    float[] steps = { -0.5f, -0.25f, 0f, 0.25f, 0.25f, 0.5f, 0.75f };
                    gy = Mathf.Clamp(gy + steps[rng.Next(steps.Length)], -0.5f, maxUp);
                }
            }
            // Merge neighbours at the same height.
            for (int i = L.ground.Count - 1; i > 0; i--)
                if (Mathf.Approximately(L.ground[i].y, L.ground[i - 1].y))
                {
                    L.ground[i - 1] = (L.ground[i - 1].x0, L.ground[i].x1, L.ground[i].y);
                    L.ground.RemoveAt(i);
                }
            foreach (var c in L.chests) if (!c.secret) c.pos.y = Mathf.Max(c.pos.y, L.FloorAt(c.pos.x));
            foreach (var p in L.portals) p.floor = Mathf.Max(p.floor, L.FloorAt(p.spawnX));

            if (hasBoss)
            {
                L.bossArenaStart = x + 2f;
                L.bossArenaEnd = L.bossArenaStart + screenW * 2f;
                L.sections.Add(new Section { kind = SectionKind.BossArena, x0 = L.bossArenaStart, x1 = L.bossArenaEnd });
                L.ground.Add((x, L.bossArenaEnd + 40f, 0f));
                L.length = L.bossArenaEnd;
            }
            else
            {
                if (Chance(0.45f)) L.chests.Add(new ChestPlan { pos = new Vector2(x + 4f, 0) });
                float exitStart = x;
                Add(SectionKind.Exit, 12f);
                L.exitX = x - 2f;
                L.length = x;
                // From the exit stretch's start: it is added after the relief, and without it the floor art had a
                // 12-unit hole under the gate.
                L.ground.Add((exitStart, x + 40f, 0f));
            }
            return L;
        }

        // ---------------------------------------------------------------- can the hero get through?

        /// <summary>How high the hero gets his feet with one jump, with a safety margin.</summary>
        public const float SafeJump = 2.4f;
        const float HeroHeight = 1.8f;

        /// <summary>
        /// Checks a planned location can be walked from start to finish: every rise along the way is one jump
        /// (from the ground, a ledge or a platform in front of it), low ceilings leave room to stand, nothing
        /// is cut off, the exit or arena lies inside the walkable limits. Returns what is wrong (empty = fine).
        /// </summary>
        public static List<string> Validate(LocationLayout L)
        {
            var bad = new List<string>();
            // The surface the hero walks on at x, ignoring one-way platforms and false walls (he can pass under).
            float Surface(float x)
            {
                float y = L.FloorAt(x);
                foreach (var b in L.blocks)
                    if (b.kind == BlockKind.Solid && x >= b.x0 && x < b.x1) y = Mathf.Max(y, b.y);
                return y;
            }
            // Something to stand on just before x that is higher than the ground (a step platform).
            float Helper(float x)
            {
                float best = float.MinValue;
                foreach (var b in L.blocks)
                    if (b.kind == BlockKind.Platform && b.x1 <= x + 0.01f && b.x1 > x - 3f) best = Mathf.Max(best, b.y);
                return best;
            }

            float end = L.hasBoss ? L.bossArenaEnd - 1f : L.exitX;
            float prev = Surface(0.5f);
            for (float x = 0.5f; x < end; x += 0.25f)
            {
                float y = Surface(x);
                float rise = y - prev;
                if (rise > SafeJump)
                {
                    float from = Mathf.Max(prev, Helper(x));
                    if (y - from > SafeJump) bad.Add($"rise of {rise:0.##} at x={x:0.#} with nothing to jump from");
                }
                prev = y;
            }
            foreach (var b in L.blocks)
            {
                if (b.kind == BlockKind.Ceiling)
                    for (float x = b.x0; x < b.x1; x += 0.5f)
                        if (b.y - Surface(x) < HeroHeight + 0.2f) { bad.Add($"ceiling too low at x={x:0.#}"); break; }
                if (b.kind == BlockKind.Platform)
                    for (float x = b.x0; x < b.x1; x += 0.5f)
                    {
                        float gap = b.y - 0.3f - Surface(x);
                        if (gap > 0.05f && gap < HeroHeight + 0.1f) { bad.Add($"platform at {b.y} squeezes the floor under it at x={x:0.#}"); break; }
                    }
            }
            if (!L.hasBoss && (L.exitX <= 0 || L.exitX > L.length)) bad.Add("exit outside the location");
            if (L.hasBoss && L.bossArenaEnd > L.length + 0.01f) bad.Add("boss arena outside the location");
            foreach (var a in L.ambushes)
                if (a.x1 - a.x0 < 10f) bad.Add($"ambush at {a.x0:0} too narrow");
            foreach (var c in L.chests)
                if (!c.secret && c.pos.y > 0.1f && c.pos.y - Surface(c.pos.x) > SafeJump + 2.2f) bad.Add($"chest at x={c.pos.x:0} out of reach");
            return bad;
        }

        /// <summary>Colliders and art for the planned blocks, in the zone's palette (Backgrounds/&lt;zone&gt;/ledge, platform, ceiling).</summary>
        public static void Build(Transform level, LocationLayout L, string folder)
        {
            var mass = joinedMass;
            joinedMass = null;
            foreach (var b in L.blocks)
            {
                float w = b.x1 - b.x0, cx = (b.x0 + b.x1) / 2f;
                switch (b.kind)
                {
                    case BlockKind.Solid:
                        Collider(level, "Ledge", new Vector2(cx, (b.y - 2f) / 2f), new Vector2(w, b.y + 2f));
                        if (mass == null) Ledge(level, folder, b);   // else it is part of the terrain mass
                        break;
                    case BlockKind.FalseWall:
                    {
                        // Looks exactly like a wall, but only its top is solid: walking into it from the side goes through.
                        // The roof is a plain solid, not a one-way slab: dropping down (S) through it fell into the room.
                        var root = new GameObject("False Wall").transform;
                        root.SetParent(level, false);
                        if (mass != null) mass.FalseWallArt(root, folder, b);
                        else Ledge(root, folder, b);
                        Collider(root, "False Wall Roof", new Vector2(cx, b.y - 0.25f), new Vector2(w, 0.5f));
                        // Solid for monsters (they walked through it and gave the secret away), not for the hero
                        // (FalseWall ignores his collider). On Ignore Raycast so no ground check takes it for a floor.
                        var body = new GameObject("False Wall Body");
                        body.transform.SetParent(root, false);
                        body.layer = 2;
                        body.transform.position = new Vector2(cx, (b.y - 0.3f - 2f) / 2f);
                        var block = body.AddComponent<BoxCollider2D>();
                        block.size = new Vector2(w, b.y - 0.3f + 2f);
                        var fw = root.gameObject.AddComponent<FalseWall>();
                        fw.area = new Rect(b.x0, 0, w, b.y);
                        fw.body = block;
                        break;
                    }
                    case BlockKind.Platform:
                    {
                        OneWay(level, cx, b.y, w);
                        if (mass != null && mass.Slab(level, b)) break;   // cut from the same stone as the rock
                        var sr = ArtKit.Place(level, folder + "/platform", new Vector2(cx, b.y - 10f / ArtKit.PPU), -12);
                        sr.drawMode = SpriteDrawMode.Tiled;
                        sr.size = new Vector2(w, 10f / ArtKit.PPU);
                        break;
                    }
                    case BlockKind.Ceiling:
                    {
                        Collider(level, "Ceiling", new Vector2(cx, b.y + 4f), new Vector2(w, 8f));
                        // The rim piece (6 units), and above it plain rock far past any camera height: a slab that ended
                        // anywhere in view hung in the air like a floating block.
                        var sr = ArtKit.Place(level, folder + "/ceiling", new Vector2(cx, b.y), -12);
                        sr.drawMode = SpriteDrawMode.Tiled;
                        sr.size = new Vector2(w, 6f);
                        var rock = CeilingRock(sr.sprite);
                        if (rock != null)
                        {
                            var up = new GameObject("ceiling rock").AddComponent<SpriteRenderer>();
                            up.transform.SetParent(level, false);
                            up.transform.position = new Vector2(cx, b.y + 6f);
                            up.sprite = rock;
                            up.sortingOrder = -12;
                            up.drawMode = SpriteDrawMode.Tiled;
                            up.size = new Vector2(w, 40f);
                        }
                        break;
                    }
                }
            }

            foreach (var c in L.chests) Chest.Create(level, c.pos, c.secret).plan = c;
        }

        /// <summary>
        /// The ground: one edge chain following the relief, with short ramps at every step so feet glide
        /// up and down, and the art of the zone drawn per stretch (ground strip at height 0, rock below raised or
        /// sunken stretches, a dark rim on the higher side of each step).
        /// </summary>
        public static void BuildTerrain(Transform level, LocationLayout L, string folder, float artEnd, bool joined = false)
        {
            joinedMass = null;
            var pts = new List<Vector2> { new(-20f, 0f) };
            float prev = 0f;
            foreach (var g in L.ground)
            {
                if (!Mathf.Approximately(g.y, prev))
                {
                    float ramp = Mathf.Max(0.6f, Mathf.Abs(g.y - prev) * 2.4f) / 2f;
                    pts.Add(new Vector2(g.x0 - ramp, prev));
                    pts.Add(new Vector2(g.x0 + ramp, g.y));
                }
                prev = g.y;
            }
            float end = L.ground.Count > 0 ? L.ground[L.ground.Count - 1].x1 : L.length + 40f;
            pts.Add(new Vector2(end, prev));
            pts.Add(new Vector2(end, -6f));
            pts.Insert(0, new Vector2(-20f, -6f));
            // The surface as one edge chain, not a filled polygon: Unity splits a long concave polygon into pieces
            // whose flat tops came out ~0.1 below the drawn line, so everything stood sunk and mobs caught the foot
            // of every ramp like a wall. A chain is exact, and bodies slide over its joints without snagging.
            var go = new GameObject("Terrain");
            go.transform.SetParent(level, false);
            go.AddComponent<EdgeCollider2D>().points = pts.ToArray();

            // Art.
            if (joined)
            {
                joinedMass = TerrainMass.Make(L, folder, -20f, Mathf.Min(artEnd, end));
                if (joinedMass != null) { joinedMass.Build(level, folder); return; }
            }
            ArtKit.GroundStrip(level, folder + "/ground_tile", -20f, L.ground.Count > 0 ? L.ground[0].x0 : 0f);
            float last = 0f;
            float half = 1.5f / ArtKit.PPU;
            foreach (var g in L.ground)
            {
                if (g.x0 >= artEnd) break;
                float x1 = Mathf.Min(g.x1, artEnd);
                if (Mathf.Approximately(g.y, 0f)) ArtKit.GroundStrip(level, folder + "/ground_tile", g.x0, x1);
                else
                {
                    var sr = ArtKit.Place(level, folder + "/ledge", new Vector2((g.x0 + x1) / 2f, g.y - 6f), -11);
                    sr.drawMode = SpriteDrawMode.Tiled;
                    sr.size = new Vector2(x1 - g.x0, 6f);
                    ArtKit.RoadTop(level, folder, g.x0, x1, g.y);   // the top of the road, up here too
                }
                if (!Mathf.Approximately(g.y, last))
                {
                    bool upHere = g.y > last;
                    var e = ArtKit.Place(level, folder + "/ledge_edge", new Vector2(g.x0 + (upHere ? half : -half), Mathf.Max(g.y, last) - 6f), -10);
                    e.flipX = !upHere;
                }
                last = g.y;
            }
        }

        /// <summary>The terrain mass BuildTerrain made, for Build to leave the solid blocks to it and draw the false walls from it.</summary>
        static TerrainMass joinedMass;

        /// <summary>Locations whose ground and rock blocks are drawn as one mass (TerrainMass) rather than a sprite per block: all of them.</summary>
        public static bool Joined(string zone, int location) => true;

        static void Ledge(Transform parent, string folder, Block b)
        {
            float w = b.x1 - b.x0;
            var sr = ArtKit.Place(parent, folder + "/ledge", new Vector2((b.x0 + b.x1) / 2f, b.y - 6f), -13);
            sr.drawMode = SpriteDrawMode.Tiled;
            sr.size = new Vector2(w, 6f);
            float half = 1.5f / ArtKit.PPU;
            ArtKit.Place(parent, folder + "/ledge_edge", new Vector2(b.x0 + half, b.y - 6f), -12);
            ArtKit.Place(parent, folder + "/ledge_edge", new Vector2(b.x1 - half, b.y - 6f), -12).flipX = true;
            ArtKit.RoadTop(parent, folder, b.x0, b.x1, b.y);
        }

        static void Collider(Transform parent, string name, Vector2 center, Vector2 size)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.position = center;
            go.AddComponent<BoxCollider2D>().size = size;
        }

        static readonly Dictionary<Sprite, Sprite> Rock = new();

        /// <summary>
        /// The plain masonry of a ceiling sprite without its rim: its top 48 px (four courses of 12 px), so it tiles
        /// upward with no seam. Pivot at its bottom centre.
        /// </summary>
        static Sprite CeilingRock(Sprite ceiling)
        {
            if (ceiling == null) return null;
            if (!Rock.TryGetValue(ceiling, out var s) || s == null)
            {
                var r = ceiling.rect;
                float h = Mathf.Min(48f, r.height);
                s = Sprite.Create(ceiling.texture, new Rect(r.x, r.yMax - h, r.width, h), new Vector2(0.5f, 0f), ceiling.pixelsPerUnit, 0, SpriteMeshType.FullRect);
                s.hideFlags = HideFlags.HideAndDontSave;
                Rock[ceiling] = s;
            }
            return s;
        }

        /// <summary>Slab you can jump up through and stand on (S drops back down, see PlayerController).</summary>
        static void OneWay(Transform parent, float cx, float top, float w)
        {
            var go = new GameObject("One-way Platform");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector2(cx, top - 0.15f);
            var col = go.AddComponent<BoxCollider2D>();
            col.size = new Vector2(w, 0.3f);
            col.usedByEffector = true;
            var eff = go.AddComponent<PlatformEffector2D>();
            eff.useOneWay = true;
            eff.surfaceArc = 160f;
        }
    }
}
