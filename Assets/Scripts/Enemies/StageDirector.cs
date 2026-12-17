using System.Collections;
using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using Uncrowned.UI;
using UnityEngine;

namespace Uncrowned.Enemies
{
    /// <summary>
    /// Runs one location (see LocationBuilder, Docs/Darkrise.md): enemy groups stand along the sections,
    /// portals open behind the hero, ambush sections lock until their waves are dead.
    /// Locations 1-9 of a zone end at a gate that leads to the next location; location 10 ends in the boss
    /// arena, which locks once entered and clears the whole zone when the boss falls.
    /// </summary>
    public class StageDirector : MonoBehaviour
    {
        public enum State { Road, Ambush, BossFight, Cleared }

        public Health player;
        public string stageId = "1-1";
        public int locationIndex = 1;
        /// <summary>Who lives on this stage; set before Init (defaults to the stage id's theme).</summary>
        [System.NonSerialized] public StageTheme theme;
        public string bossName => theme.bossName;

        public LocationLayout Layout { get; private set; }
        public int Tier { get; private set; }
        public bool HasBoss => Layout.hasBoss;
        public float ScreenWidth { get; private set; }
        public float BossArenaStart => Layout.bossArenaStart;
        public float BossArenaEnd => Layout.bossArenaEnd;
        /// <summary>Where the road ends: the boss arena, or the exit gate.</summary>
        public float RoadEnd => Layout == null ? 0f : HasBoss ? Layout.bossArenaStart : Layout.exitX;
        /// <summary>The hero came in at the far end (Travel): portals and ambushes wait until he walks back to them.</summary>
        public bool FromExit;
        public State Current { get; private set; } = State.Road;
        public Enemy Boss { get; private set; }
        public string LocationLabel { get; private set; }

        public float Progress => player == null || RoadEnd <= 0 ? 0 : Mathf.Clamp01(player.transform.position.x / RoadEnd);

        /// <summary>Plans the layout. Call before building the level so its length is known.</summary>
        public void Init()
        {
            theme ??= StageTheme.For(stageId);
            var cam = Camera.main;
            ScreenWidth = cam.orthographicSize * 2f * cam.aspect;
            Tier = WorldMapData.PowerTier(stageId, locationIndex);   // monsters: difficulty included
            Layout = LocationBuilder.Plan(WorldMapData.Tier(stageId, locationIndex), WorldMapData.IsBossLocation(locationIndex), ScreenWidth);
            var zone = WorldMapData.Get(stageId);
            LocationLabel = zone != null ? WorldMapData.LocationName(zone, locationIndex) : stageId;

            Arena.MinX = 0f;
            Arena.MaxX = Layout.length;
        }

        void Start()
        {
            if (Layout == null) Init();
            var rng = new System.Random(Tier * 31 + 7);
            bool calm = !FromExit && stageId.StartsWith("1-");   // Act I
            foreach (var g in Layout.spawns)
            {
                if (FromExit && g.x1 > player.transform.position.x - 16f) continue;   // no fight on top of him as he steps out
                int n = g.grunts + g.brutes;
                float step = n > 1 ? Mathf.Min(1.4f, (g.x1 - g.x0) / (n - 1)) : 0;
                float x = n > 1 ? (g.x0 + g.x1) / 2f - step * (n - 1) / 2f : (g.x0 + g.x1) / 2f;
                // Harder difficulties empower more groups.
                bool eliteDone = !(g.elite || rng.NextDouble() < 0.15 * GameState.Difficulty);
                for (int i = 0; i < n; i++, x += step)
                {
                    var e = SpawnOne(i >= g.grunts, calm ? Mathf.Max(x, Balance.CalmFrom + 0.6f * i) : x, g.floor, rng);
                    if (calm && e.transform.position.x < Balance.CalmUntil) e.aggroRange = Balance.CalmAggro;
                    if (!eliteDone) { e.MakeElite(rng); eliteDone = true; }
                }
            }
        }

        Enemy SpawnOne(bool brute, float x, float floor, System.Random rng)
        {
            string look = brute ? theme.brute : theme.grunts[rng.Next(theme.grunts.Length)];
            bool flies = !brute && StageTheme.Flies(look);
            floor = Layout.Stand(ref x, floor, Enemy.BodySize(look).x / 2f * Enemy.EliteScale);
            var e = Enemy.Create(brute ? EnemyKind.Brute : EnemyKind.Grunt, new Vector2(x, floor + (brute ? 2f : flies ? 2.4f : 1.5f)), player, look, flies);
            e.ApplyTier(Tier);
            return e;
        }

        void Update()
        {
            if (player == null || player.IsDead || Layout == null) return;
            float px = player.transform.position.x;

            switch (Current)
            {
                case State.Road:
                    foreach (var p in Layout.portals)
                        if (!p.done && px > p.triggerX && (!FromExit || px < p.triggerX + 14f)) { p.done = true; StartCoroutine(PortalSpawn(p.spawnX, p.floor, p.count, null)); }

                    foreach (var a in Layout.ambushes)
                        if (!a.done && px > a.trigger && (!FromExit || px < a.x1 - 1f)) { a.done = true; StartCoroutine(Ambush(a)); return; }

                    if (HasBoss && px > BossArenaStart + 2f)
                    {
                        Current = State.BossFight;
                        Arena.MinX = BossArenaStart; // the gate closes behind the player
                        Boss = Enemy.Create(EnemyKind.Boss, new Vector2(BossArenaEnd - 4f, 3f), player, theme.boss);
                        Boss.ApplyTier(Tier);
                        Boss.aggroRange = 999f;
                        if (Boss.TryGetComponent<BossMoves>(out var moves)) moves.minionPool = theme.grunts;
                        GameFeel.Shake(0.25f, 0.4f);
                        PlayLog.Add("boss");
                    }
                    else if (!HasBoss && px > Layout.exitX - 1f)
                    {
                        Clear();
                    }
                    break;

                case State.BossFight:
                    if (Boss == null)
                    {
                        Arena.MinX = 0f;
                        GameState.MarkCleared(stageId);   // the zone: opens the next one on the map
                        Clear();
                    }
                    break;
            }
        }

        void Clear()
        {
            Current = State.Cleared;
            string id = WorldMapData.LocationId(stageId, locationIndex);
            bool first = !GameState.IsCleared(id);
            GameState.MarkCleared(id);
            if (first && WorldMapData.TownAfter(id) is { } town) Hud.Toast(town.title + " is open");
            Tries.Cleared(id);
            PlayLog.Add("clear");
        }

        const float PortalHalf = 0.9f;   // half the portal's width, with a little room

        /// <summary>A portal opens on the floor at x (or on top of the rock there) and lets out `count` enemies that already know where the hero is.</summary>
        IEnumerator PortalSpawn(float x, float floor, int count, List<Enemy> into)
        {
            var rng = new System.Random((int)(x * 13) + Tier);
            floor = Layout.Stand(ref x, floor, PortalHalf);
            PortalFx.Open(new Vector2(x, floor), 0.6f + count * 0.45f);
            yield return new WaitForSeconds(0.5f);
            for (int i = 0; i < count; i++)
            {
                var e = SpawnOne(i == count - 1 && count >= 4 && rng.NextDouble() < 0.5, x + (i % 2 == 0 ? -0.4f : 0.4f), floor, rng);
                e.aggroRange = 999f;
                into?.Add(e);
                yield return new WaitForSeconds(0.45f);
            }
        }

        IEnumerator Ambush(AmbushPlan a)
        {
            Current = State.Ambush;
            // No walls of light: the camera stops on the fight and the screen edges are the bounds
            // (the ambush stretch is narrower than the screen, so the bounds widen to the view around its middle).
            float mid = (a.x0 + a.x1) / 2f, half = Mathf.Max((a.x1 - a.x0) / 2f, ScreenWidth / 2f);
            Arena.MinX = Mathf.Max(0f, mid - half);
            Arena.MaxX = Mathf.Min(Layout.length, mid + half);
            Hud.Toast("Ambush!");
            GameFeel.Shake(0.2f, 0.3f);

            var alive = new List<Enemy>();
            for (int w = 0; w < a.waves; w++)
            {
                while (player.IsDead) yield return null;   // no new wave over a body
                int left = a.perWave / 2, right = a.perWave - left;
                StartCoroutine(PortalSpawn(a.x0 + 3f, Layout.FloorAt(a.x0 + 3f), left, alive));
                yield return PortalSpawn(a.x1 - 3f, Layout.FloorAt(a.x1 - 3f), right, alive);
                float sinceKill = 0f;
                int lastCount = alive.Count;
                while (true)
                {
                    // Dead counts as gone even if its object was not destroyed (a throw in the death handler left it).
                    alive.RemoveAll(e => e == null || e.Health == null || e.Health.IsDead);
                    if (alive.Count == 0) break;
                    // The hero fell: the fight waits for a revive (DeathScreen revives in place) instead of ending
                    // with the camera still locked; without a revive the scene is left anyway.
                    if (player.IsDead) { sinceKill = 0f; yield return null; continue; }
                    if (alive.Count != lastCount) { lastCount = alive.Count; sinceKill = 0f; }
                    sinceKill += Time.deltaTime;
                    // Never a soft-lock. A mob that left the arena (fell through the ground, knocked past a barrier)
                    // comes back at once; any other straggler after 12 s without a kill.
                    foreach (var e in alive)
                    {
                        var p = e.transform.position;
                        bool lost = p.x < Arena.MinX - 0.5f || p.x > Arena.MaxX + 0.5f || p.y < Layout.FloorAt(Arena.ClampX(p.x)) - 2f || p.y > 30f;
                        if (lost || sinceKill > 12f) Rescue(e, a);
                    }
                    if (sinceKill > 12f) sinceKill = 6f;   // and again every 6 s
                    yield return null;
                }
                yield return new WaitForSeconds(0.6f);
            }

            Arena.MinX = 0f;
            Arena.MaxX = Layout.length;
            Current = State.Road;
            Hud.Toast("The way is open");
        }

        /// <summary>Puts a straggler back on the ground beside the hero, inside the locked fight.</summary>
        void Rescue(Enemy e, AmbushPlan a)
        {
            float x = Mathf.Clamp(player.transform.position.x + 3f, a.x0 + 1f, a.x1 - 1f);
            float floor = Layout.Stand(ref x, Layout.FloorAt(x), PortalHalf);
            var pos = new Vector2(x, floor + (e.Kind == EnemyKind.Brute ? 2f : 1.5f));
            e.transform.position = pos;
            if (e.TryGetComponent<Rigidbody2D>(out var rb)) { rb.position = pos; rb.linearVelocity = Vector2.zero; }
            e.aggroRange = 999f;
        }
    }
}
