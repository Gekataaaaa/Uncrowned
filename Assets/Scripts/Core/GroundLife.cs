using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using Random = UnityEngine.Random;

namespace Uncrowned.Core
{
    /// <summary>
    /// One wind for the whole scene: a light breeze and, every so often, a gust that rolls across from the left.
    /// Grass, hanging things, smoke and the air's particles all lean on it together.
    /// </summary>
    public static class Wind
    {
        /// <summary>Wind at x, blowing right: ~0.1..0.35 breeze, up to ~1.4 in a gust.</summary>
        public static float At(float x)
        {
            float t = Time.time;
            float breeze = 0.22f + 0.12f * Mathf.Sin(t * 0.37f + x * 0.05f);
            float n = Mathf.PerlinNoise((t - x * 0.12f) * 0.22f, 3.7f);   // the gust travels right at ~8 units/s
            return breeze + Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.58f, 0.82f, n)) * 1.1f;
        }
    }

    /// <summary>
    /// Life on the ground of a level or a town, from the art of Tools/ArtGen/ground_life.py in the zone's folder:
    /// pebbles, bricks, shards and bones on the ground line, tufts of grass that the wind and the hero bend,
    /// cracks over the ground strip, and dark silhouettes along the bottom of the screen in front of everything.
    /// </summary>
    public static class GroundLife
    {
        /// <summary>Puddles (x0, x1) the hero splashes through; registered by whoever places a puddle.</summary>
        public static readonly List<(float x0, float x1)> Puddles = new();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Hook() => UnityEngine.SceneManagement.SceneManager.sceneUnloaded += _ => Puddles.Clear();

        public static bool InPuddle(float x)
        {
            foreach (var p in Puddles) if (x > p.x0 && x < p.x1) return true;
            return false;
        }

        static List<string> Paths(string folder, string prefix, int max)
        {
            var l = new List<string>();
            for (int i = 0; i < max; i++)
                if (ArtKit.Sprite(folder + "/" + prefix + i, false) != null) l.Add(folder + "/" + prefix + i);
            return l;
        }

        /// <param name="floorAt">ground height at x</param>
        /// <param name="open">whether the ground at x is free (not under a wall or a ledge)</param>
        public static void Build(Transform level, string folder, float x0, float x1, Func<float, float> floorAt, Func<float, bool> open, int seed)
        {
            var rnd = new System.Random(seed);
            float R(float a, float b) => a + (float)rnd.NextDouble() * (b - a);
            var edges = Paths(folder, "edge_", 6);
            var tufts = Paths(folder, "tuft_", 3);
            var cracks = Paths(folder, "crack_", 3);
            var fgs = Paths(folder, "fg_", 5);
            var root = new GameObject("Ground Life").transform;
            root.SetParent(level, false);

            bool Flat(float x)
            {
                float y = floorAt(x);
                return open(x) && Mathf.Approximately(floorAt(x - 0.6f), y) && Mathf.Approximately(floorAt(x + 0.6f), y);
            }

            // On the ground line: a thing every metre or two, grass in little clumps.
            if (edges.Count > 0)
                for (float x = x0 + R(0.2f, 1.2f); x < x1; x += R(0.5f, 1.9f))
                {
                    if (!Flat(x)) continue;
                    float y = floorAt(x);
                    if (tufts.Count > 0 && rnd.NextDouble() < 0.55)
                    {
                        int n = rnd.Next(1, 4);
                        for (int k = 0; k < n; k++)
                        {
                            float tx = x + k * R(0.2f, 0.4f);
                            bool front = rnd.NextDouble() < 0.3;   // some blades stand in front of the feet
                            var sr = ArtKit.Place(root, tufts[rnd.Next(tufts.Count)], new Vector2(tx, y - 0.02f), front ? 12 : -8);
                            sr.flipX = rnd.NextDouble() < 0.5;
                            Depth.Push(sr, Depth.Near);
                            sr.gameObject.AddComponent<GrassTuft>();
                        }
                    }
                    else
                    {
                        var sr = ArtKit.Place(root, edges[rnd.Next(edges.Count)], new Vector2(x, y - 1f / ArtKit.PPU), -8);
                        sr.flipX = rnd.NextDouble() < 0.5;
                        Depth.Push(sr, Depth.Near);
                    }
                }

            // The far edge of the road: fewer, behind the townsfolk and props that stand there.
            if (edges.Count > 0)
                for (float x = x0 + R(0.5f, 2f); x < x1; x += R(1.2f, 3.5f))
                {
                    if (!Flat(x)) continue;
                    float y = floorAt(x) + ArtKit.FarEdge;
                    bool grass = tufts.Count > 0 && rnd.NextDouble() < 0.5;
                    var sr = ArtKit.Place(root, grass ? tufts[rnd.Next(tufts.Count)] : edges[rnd.Next(edges.Count)], new Vector2(x, y - 1f / ArtKit.PPU), -34);
                    sr.flipX = rnd.NextDouble() < 0.5;
                    Depth.Push(sr, Depth.Rubble);   // a step further from the light
                    if (grass) sr.gameObject.AddComponent<GrassTuft>();
                }

            // Cracks and stains on the face of the ground.
            if (cracks.Count > 0)
                for (float x = x0 + R(1f, 3f); x < x1; x += R(2.5f, 6f))
                {
                    if (!Flat(x)) continue;
                    var sr = ArtKit.Place(root, cracks[rnd.Next(cracks.Count)], new Vector2(x, floorAt(x) - R(0.95f, 1.6f)), -8);
                    sr.flipX = rnd.NextDouble() < 0.5;
                    sr.color = new Color(1, 1, 1, R(0.6f, 0.9f));
                }

            // Near the lens: dark shapes along the bottom of the screen, sliding past faster than the ground.
            if (fgs.Count > 0)
                for (float x = x0 + R(2f, 6f); x < x1 + 10f; x += R(5f, 12f))
                {
                    var sr = ArtKit.Place(root, fgs[rnd.Next(fgs.Count)], new Vector2(x, 0), 45);
                    sr.flipX = rnd.NextDouble() < 0.5;
                    Foreground.Deepen(sr);
                    var f = sr.gameObject.AddComponent<Foreground>();
                    f.baseX = x;
                    f.sink = R(0.05f, 0.45f);
                }
        }
    }

    /// <summary>A tuft of grass: leans with the wind and bends away from the hero walking through it.</summary>
    public class GrassTuft : MonoBehaviour
    {
        float phase, push, angle;
        void Start() => phase = Random.Range(0f, 6f);
        void Update()
        {
            var p = transform.position;
            if (!Ambience.NearView(p)) return;
            float target = 0f;
            var hero = LevelHero.Body;
            if (hero != null)
            {
                float dx = p.x - hero.position.x, dy = p.y - (hero.position.y - 0.9f);
                if (Mathf.Abs(dx) < 0.55f && Mathf.Abs(dy) < 0.4f) target = Mathf.Sign(dx) * (1f - Mathf.Abs(dx) / 0.55f);
            }
            push = Mathf.MoveTowards(push, target, Time.deltaTime * (Mathf.Abs(target) > Mathf.Abs(push) ? 8f : 2.5f));
            float w = Wind.At(p.x);
            float goal = -(w * 16f + Mathf.Sin(Time.time * (1.4f + w) + phase) * (3f + w * 5f)) - push * 35f;
            angle = Mathf.Lerp(angle, goal, 1f - Mathf.Exp(-10f * Time.deltaTime));
            transform.localRotation = Quaternion.Euler(0, 0, angle);
        }
    }

    /// <summary>
    /// A shape near the camera: sits on the bottom edge of the screen and slides past faster than the world
    /// (<see cref="speed"/> more), which is what makes the ground read as a surface with depth.
    /// </summary>
    public class Foreground : MonoBehaviour
    {
        public float baseX, sink, speed = 0.4f;
        Camera cam;
        static readonly Dictionary<Sprite, Sprite> Feet = new();

        /// <summary>Carries the silhouette on down, its slopes widening: the camera sinks up to MaxDip after the hero into
        /// a dip (and shakes), and the cut bottom of the sprite showed.</summary>
        public static void Deepen(SpriteRenderer sr)
        {
            var src = sr.sprite;
            if (src == null) return;
            if (!Feet.TryGetValue(src, out var foot) || foot == null) Feet[src] = foot = Foot(src);
            var down = new GameObject("below").AddComponent<SpriteRenderer>();
            down.transform.SetParent(sr.transform, false);
            // over the sprite's bottom row itself, so there is no seam
            down.transform.localPosition = new Vector3(0, (1 - src.pivot.y) / src.pixelsPerUnit, 0);
            down.sprite = foot;
            down.flipX = sr.flipX;
            down.color = sr.color;
            down.sharedMaterial = sr.sharedMaterial;
            down.sortingOrder = sr.sortingOrder;
        }

        /// <summary>The sprite's bottom row of pixels, read through a render texture: these are not imported readable.</summary>
        static Color[] BottomRow(Sprite src)
        {
            var r = src.rect;
            var rt = RenderTexture.GetTemporary(src.texture.width, src.texture.height, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var was = RenderTexture.active;
            Graphics.Blit(src.texture, rt);
            RenderTexture.active = rt;
            var read = new Texture2D((int)r.width, 1, TextureFormat.RGBA32, false);
            // ReadPixels counts rows from the bottom on every platform
            read.ReadPixels(new Rect(r.x, r.y, r.width, 1), 0, 0);
            RenderTexture.active = was;
            RenderTexture.ReleaseTemporary(rt);
            var px = read.GetPixels();
            UnityEngine.Object.Destroy(read);
            return px;
        }

        /// <summary>What lies under the sprite's bottom row: its colours going on down, a pixel wider on each side every
        /// row or two, the new slope with the same dim rim on top. Pivot at its top, under the sprite's own.</summary>
        static Sprite Foot(Sprite src)
        {
            var r = src.rect;
            int w = (int)r.width, h = Mathf.CeilToInt((ArtKit.MaxDip + 0.75f) * src.pixelsPerUnit) + 1, pad = h;
            var row = BottomRow(src);
            int x0 = System.Array.FindIndex(row, c => c.a > 0.5f), x1 = System.Array.FindLastIndex(row, c => c.a > 0.5f);
            var t = new Texture2D(w + 2 * pad, h, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            t.SetPixels(new Color[(w + 2 * pad) * h]);
            if (x0 >= 0)
            {
                Color rim = row[x0], body = rim;   // the darkest is the body, the rim and the blades of grass are lighter
                foreach (var c in row) if (c.a > 0.5f && c.maxColorComponent < body.maxColorComponent) body = c;
                int l = x0, rt = x1;
                for (int y = 0; y < h; y++)
                {
                    int wasL = l, wasR = rt;
                    if (y > 0) { l -= 1 + (y * 7 % 5 == 0 ? 1 : 0); rt += 1 + (y * 11 % 4 == 0 ? 1 : 0); }
                    for (int x = l; x <= rt; x++)
                    {
                        bool mine = x >= 0 && x < w && row[x].a > 0.5f && row[x].maxColorComponent < body.maxColorComponent * 1.35f;
                        t.SetPixel(pad + x, h - 1 - y, y > 0 && (x < wasL || x > wasR) ? rim : mine ? row[x] : body);
                    }
                }
            }
            t.Apply();
            return Sprite.Create(t, new Rect(0, 0, w + 2 * pad, h), new Vector2((pad + src.pivot.x) / (w + 2 * pad), 1f), src.pixelsPerUnit, 0, SpriteMeshType.FullRect);
        }

        float y;
        void LateUpdate()
        {
            if (cam == null)
            {
                cam = Camera.main; if (cam == null) return;
                // Fixed in height: the bottom of the view with the hero on the road. Climb onto a ledge and they stay below.
                var follow = cam.GetComponent<CameraFollow>();
                y = (follow != null ? follow.baseY : cam.transform.position.y) - cam.orthographicSize - sink;
            }
            var c = cam.transform.position;
            transform.position = new Vector3(c.x + (baseX - c.x) * (1f + speed), y, 0);
        }
    }

    /// <summary>
    /// A soft shadow cast straight down onto whatever is under its owner's feet: it stays on the ground during a
    /// jump or a flight, shrinking and fading with height. Put it on a child at the feet.
    /// </summary>
    public class GroundShadow : MonoBehaviour
    {
        public float alpha = 0.35f;
        /// <summary>False for whoever stands still on the far edge of the road (townsfolk): the shadow stays at the feet.</summary>
        public bool project = true;
        Vector3 feet, baseWorld;
        SpriteRenderer sr;
        Transform owner;

        /// <summary>The same ellipse the mobs have (Enemy.cs keeps its own copy of this logic).</summary>
        public static GroundShadow Add(Transform owner, Vector2 feetLocal, float width, int order = 1, float alpha = 0.35f)
        {
            var go = new GameObject("Shadow");
            go.transform.SetParent(owner, false);
            go.transform.localPosition = feetLocal;
            go.transform.localScale = new Vector3(width, width * 0.25f, 1);
            SpriteFactory.AddRenderer(go, SpriteFactory.Circle, new Color(0, 0, 0, alpha), order);
            var s = go.AddComponent<GroundShadow>();
            s.alpha = alpha;
            return s;
        }

        void Start()
        {
            sr = GetComponent<SpriteRenderer>();
            owner = transform.parent;
            feet = transform.localPosition;
            var ls = transform.lossyScale;
            baseWorld = new Vector3(Mathf.Abs(ls.x), Mathf.Abs(ls.y), 1);
        }

        void LateUpdate()
        {
            if (owner == null || !project) return;
            Vector2 from = owner.TransformPoint(feet) + Vector3.up * 0.1f;
            var hit = Physics2D.Raycast(from, Vector2.down, 8f, 1 << 0);
            if (hit.collider == null) { sr.enabled = false; return; }
            sr.enabled = true;
            float h = Mathf.Clamp01((from.y - 0.1f - hit.point.y) / 4f);
            transform.position = new Vector3(from.x, hit.point.y + 0.02f, 0);
            var ps = owner.lossyScale;   // keep the shadow's size in the world whatever the owner's scale or flip
            float k = 1f - h * 0.55f;
            transform.localScale = new Vector3(baseWorld.x * k / Mathf.Max(0.01f, Mathf.Abs(ps.x)), baseWorld.y * k / Mathf.Max(0.01f, Mathf.Abs(ps.y)), 1);
            sr.color = new Color(0, 0, 0, alpha * (1f - h * 0.65f));
        }
    }

    /// <summary>Now and then a drop lands in a puddle: a ring spreads.</summary>
    public class Ripples : MonoBehaviour
    {
        public float x0, x1, y;
        float t;
        void Update()
        {
            if ((t -= Time.deltaTime) > 0) return;
            t = Random.Range(0.8f, 2.5f);
            if (!Ambience.NearView(new Vector2(x0, y))) return;
            Ring(new Vector2(Random.Range(x0, x1), y), 0.35f);
        }

        public static void Ring(Vector2 at, float alpha) =>
            FadeAndDie.Spawn(SpriteFactory.Ring, new Color(0.8f, 0.9f, 1f, alpha), at, 0f, 0.1f, 0.6f, 4f, -7);
    }

    /// <summary>
    /// Life on the far backdrop: now and then a flock of birds (or bats in the caves) crosses the sky,
    /// slower than the world as everything far away does, flapping, rising and falling, scattering a little.
    /// </summary>
    public class BackgroundLife : MonoBehaviour
    {
        string kind;
        float next;
        Camera cam;

        public static void Create(string folder)
        {
            bool cave = folder == "Town" || folder.Contains("Lastlight") || folder.Contains("/1-");
            var b = new GameObject("Background Life").AddComponent<BackgroundLife>();
            b.kind = cave ? "bat" : "bird";
            b.next = Time.time + Random.Range(2f, 6f);
        }

        void Update()
        {
            if (Time.time < next) return;
            next = Time.time + Random.Range(9f, 20f);
            if (cam == null) cam = Camera.main;
            if (cam == null) return;
            var flock = new GameObject("Flock").transform;
            var c = cam.transform.position;
            flock.position = new Vector3(c.x, 0, 0);
            var px = flock.gameObject.AddComponent<ParallaxLayer>();
            px.factor = 0.75f;
            float halfW = cam.orthographicSize * cam.aspect;
            int dir = Random.value < 0.5f ? 1 : -1;
            int n = kind == "bat" ? Random.Range(3, 9) : Random.Range(3, 7);
            float y = c.y + Random.Range(0.5f + ArtKit.CameraDrop, cam.orthographicSize - 1f);   // over the hills, not among them
            for (int i = 0; i < n; i++)
            {
                var go = new GameObject(kind);
                go.transform.SetParent(flock, false);
                var f = go.AddComponent<Flier>();
                f.kind = kind;
                f.dir = dir;
                f.pos = new Vector2(-dir * (halfW + 1.5f + i * Random.Range(0.4f, 0.9f)), y - c.y + (i % 2) * 0.3f + Random.Range(-0.4f, 0.4f) + c.y);
                f.speed = kind == "bat" ? Random.Range(3.2f, 4.2f) : Random.Range(2.2f, 2.8f);
                f.endX = dir * (halfW + 3f);
            }
            Destroy(flock.gameObject, 30f);
        }
    }

    public class Flier : MonoBehaviour
    {
        public string kind;
        public int dir;
        public Vector2 pos;
        public float speed, endX;
        SpriteRenderer sr;
        Sprite[] frames;
        float phase;

        void Start()
        {
            frames = new[] { ArtKit.Sprite("Backgrounds/Props/" + kind + "_0"), ArtKit.Sprite("Backgrounds/Props/" + kind + "_1") };
            sr = gameObject.AddComponent<SpriteRenderer>();
            sr.sortingOrder = -85;   // between the far (-90) and middle (-80) backdrop layers
            sr.color = new Color(1, 1, 1, 0.85f);
            phase = Random.Range(0f, 6f);
        }

        void Update()
        {
            float t = Time.time + phase;
            pos.x += dir * speed * Time.deltaTime;
            float wobble = kind == "bat" ? Mathf.Sin(t * 7f) * 0.25f + Mathf.Sin(t * 2.3f) * 0.35f : Mathf.Sin(t * 1.6f) * 0.25f;
            transform.localPosition = new Vector3(pos.x, pos.y + wobble, 0);
            sr.sprite = frames[(int)(t * (kind == "bat" ? 12f : 6f)) % 2];
            sr.flipX = dir < 0;
            if (dir * pos.x > endX) Destroy(gameObject);
        }
    }

    /// <summary>A faint light around the hero, stronger where the backdrop is so dark that he gets lost in it.</summary>
    public static class HeroLight
    {
        const float DarkBelow = 0.085f;

        public static void Add(string folder, Transform hero)
        {
            float sum = 0; int n = 0;
            foreach (var layer in new[] { "/0_sky", "/2_mid" })
            {
                var s = ArtKit.Sprite(folder + layer, false);
                if (s == null) continue;
                sum += ArtKit.Luminance(s);
                n++;
            }
            bool dark = n > 0 && sum / n < DarkBelow;
            var go = new GameObject("Hero Light");
            go.transform.SetParent(hero, false);
            go.transform.localPosition = new Vector3(0, 0.2f, 0);
            var l = go.AddComponent<Light2D>();
            l.lightType = Light2D.LightType.Point;
            l.color = new Color(0.8f, 0.82f, 1f);
            l.intensity = dark ? 0.45f : 0.22f;
            l.pointLightOuterRadius = 2.8f;
            l.pointLightInnerRadius = 0.3f;
            l.falloffIntensity = 0.7f;
        }
    }
}
