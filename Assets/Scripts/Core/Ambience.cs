using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Uncrowned.Core
{
    /// <summary>
    /// Atmosphere around the camera: fireflies, dust motes in the light, drips from the ceiling, embers rising,
    /// ash falling and slow banks of fog. One component per scene keeps a few dozen soft sprites alive and
    /// recycles them around the view, so it costs the same however long the level is.
    /// Towns and every zone pick their mix in <see cref="ForTown"/> / <see cref="ForZone"/>.
    /// </summary>
    public class Ambience : MonoBehaviour
    {
        public enum Kind { Fireflies, Motes, Drips, Embers, Ash, Fog }

        class Layer
        {
            public Kind kind;
            public Color color;
            public readonly List<P> ps = new();
        }

        class P
        {
            public SpriteRenderer sr;
            public Vector2 pos, vel;
            public float age, life, phase, size, floor;
        }

        readonly List<Layer> layers = new();
        Camera cam;
        float groundY = 0f;

        public static Ambience Create(float groundY = 0f)
        {
            var a = new GameObject("Ambience").AddComponent<Ambience>();
            a.groundY = groundY;
            return a;
        }

        /// <summary>Adds `count` particles of a kind in a colour.</summary>
        public Ambience Add(Kind kind, Color color, int count)
        {
            var l = new Layer { kind = kind, color = color };
            for (int i = 0; i < count; i++)
            {
                var go = new GameObject(kind.ToString());
                go.transform.SetParent(transform, false);
                var sr = go.AddComponent<SpriteRenderer>();
                sr.sprite = kind == Kind.Drips || kind == Kind.Ash ? SpriteFactory.Square : Items.ItemDrop.SoftGlow;
                sr.sortingOrder = kind == Kind.Fog ? 25 : kind == Kind.Drips ? -8 : 22;
                var p = new P { sr = sr };
                l.ps.Add(p);
            }
            layers.Add(l);
            return this;
        }

        void Start()
        {
            cam = Camera.main;
            foreach (var l in layers) foreach (var p in l.ps) Spawn(l, p, true);
        }

        (float x0, float x1, float y0, float y1) View()
        {
            float h = cam.orthographicSize, w = h * cam.aspect;
            var c = cam.transform.position;
            return (c.x - w - 2f, c.x + w + 2f, c.y - h, c.y + h);
        }

        void Spawn(Layer l, P p, bool anywhere)
        {
            var (x0, x1, y0, y1) = View();
            float R(float a, float b) => Random.Range(a, b);
            p.age = 0f;
            p.phase = R(0f, 10f);
            switch (l.kind)
            {
                case Kind.Fireflies:
                    p.pos = new Vector2(R(x0, x1), R(groundY + 0.4f, groundY + 4f));
                    p.life = R(5f, 10f); p.size = R(0.16f, 0.26f); p.vel = new Vector2(R(-0.3f, 0.3f), R(-0.1f, 0.15f));
                    break;
                case Kind.Motes:
                    p.pos = new Vector2(R(x0, x1), R(groundY + 0.5f, y1 - 0.5f));
                    p.life = R(6f, 12f); p.size = R(0.07f, 0.12f); p.vel = new Vector2(R(-0.15f, 0.15f), R(-0.05f, 0.12f));
                    break;
                case Kind.Drips:
                    p.pos = new Vector2(R(x0, x1), anywhere ? R(groundY + 1f, y1) : y1 + 0.2f);
                    p.life = 99f; p.size = 0.07f; p.vel = new Vector2(0, -R(0f, 2f));
                    var hit = Physics2D.Raycast(new Vector2(p.pos.x, y1 + 1f), Vector2.down, 40f, 1 << 0);   // the floor under it: ground, ledge, platform
                    p.floor = hit.collider != null ? hit.point.y : groundY;
                    break;
                case Kind.Embers:
                    p.pos = new Vector2(R(x0, x1), anywhere ? R(groundY, y1) : groundY + R(0f, 0.5f));
                    p.life = R(3f, 6f); p.size = R(0.08f, 0.16f); p.vel = new Vector2(R(-0.3f, 0.3f), R(0.6f, 1.4f));
                    break;
                case Kind.Ash:
                    p.pos = new Vector2(R(x0, x1), anywhere ? R(groundY, y1) : y1 + 0.3f);
                    p.life = R(8f, 14f); p.size = R(0.05f, 0.09f); p.vel = new Vector2(R(0.1f, 0.5f), -R(0.3f, 0.7f));
                    break;
                case Kind.Fog:
                    p.pos = new Vector2(R(x0, x1), groundY + R(0.2f, 2.2f));
                    p.life = R(14f, 24f); p.size = R(5f, 9f); p.vel = new Vector2(R(0.15f, 0.4f) * (Random.value < 0.5f ? -1 : 1), 0);
                    break;
            }
            if (anywhere && l.kind != Kind.Drips) p.age = R(0f, p.life * 0.8f);
        }

        void Update()
        {
            if (cam == null) { cam = Camera.main; if (cam == null) return; }
            float dt = Time.deltaTime;
            var (x0, x1, _, y1) = View();
            foreach (var l in layers)
                foreach (var p in l.ps)
                {
                    p.age += dt;
                    float a = 1f;
                    switch (l.kind)
                    {
                        case Kind.Fireflies:
                            p.vel += new Vector2(Mathf.Sin(Time.time * 0.7f + p.phase), Mathf.Cos(Time.time * 0.9f + p.phase * 1.3f)) * 0.25f * dt;
                            p.vel = Vector2.ClampMagnitude(p.vel, 0.45f);
                            a = (0.35f + 0.65f * Mathf.Abs(Mathf.Sin(Time.time * 1.6f + p.phase))) * Edge(p);
                            break;
                        case Kind.Motes:
                            a = 0.6f * Edge(p);
                            p.vel.x += Mathf.Sin(Time.time * 0.5f + p.phase) * 0.02f * dt;
                            break;
                        case Kind.Drips:
                            p.vel.y -= 14f * dt;
                            if (p.pos.y <= p.floor + 0.05f)
                            {
                                FadeAndDie.Spawn(SpriteFactory.Ring, new Color(l.color.r, l.color.g, l.color.b, 0.6f), new Vector2(p.pos.x, p.floor + 0.05f), 0f, 0.12f, 0.35f, 2.5f, -7);
                                Spawn(l, p, false);
                                p.pos.y = y1 + Random.Range(0.2f, 6f);   // the next drop a moment later
                                continue;
                            }
                            break;
                        case Kind.Embers:
                            p.vel.x += Mathf.Sin(Time.time * 3f + p.phase) * 0.8f * dt;
                            a = Edge(p) * (0.6f + 0.4f * Mathf.Sin(Time.time * 9f + p.phase));
                            break;
                        case Kind.Ash:
                            p.vel.x = 0.3f + Mathf.Sin(Time.time * 0.8f + p.phase) * 0.35f;
                            a = 0.7f * Edge(p);
                            if (p.pos.y < groundY) p.age = p.life;
                            break;
                        case Kind.Fog:
                            a = Edge(p);
                            break;
                    }
                    p.pos += p.vel * dt;
                    if (p.age >= p.life || p.pos.x < x0 - 6f || p.pos.x > x1 + 6f) { Spawn(l, p, false); continue; }
                    p.sr.transform.position = p.pos;
                    p.sr.transform.localScale = l.kind == Kind.Fog ? new Vector3(p.size, p.size * 0.3f, 1)
                        : l.kind == Kind.Drips ? new Vector3(p.size, p.size * 2.5f, 1) : Vector3.one * p.size * (l.kind == Kind.Ash ? 1f : 4f);
                    if (l.kind == Kind.Ash) p.sr.transform.rotation = Quaternion.Euler(0, 0, Time.time * 90f + p.phase * 40f);
                    p.sr.color = new Color(l.color.r, l.color.g, l.color.b, l.color.a * a);
                }
        }

        /// <summary>Fades in over the first and out over the last fifth of a life.</summary>
        static float Edge(P p) => Mathf.Clamp01(Mathf.Min(p.age, p.life - p.age) / (p.life * 0.2f));

        // ---------------------------------------------------------------- the mixes

        public static Ambience ForTown(string town)
        {
            var a = Create();
            switch (town)
            {
                case "town2":   // Gallows Rest: lantern-lit fog on the ropes
                    a.Add(Kind.Fog, new Color(0.65f, 0.7f, 0.8f, 0.10f), 6).Add(Kind.Fireflies, new Color(1f, 0.85f, 0.45f, 0.9f), 14).Add(Kind.Motes, new Color(0.85f, 0.85f, 1f, 0.5f), 18);
                    break;
                case "town3":   // Cinderwatch: the watchfire's embers and ash
                    a.Add(Kind.Embers, new Color(1f, 0.55f, 0.2f, 1f), 26).Add(Kind.Ash, new Color(0.55f, 0.52f, 0.5f, 0.8f), 30).Add(Kind.Fog, new Color(0.45f, 0.35f, 0.3f, 0.08f), 4);
                    break;
                case "town4":   // Lowgate: damp fog under the walls, drips from the gutters, moths
                    a.Add(Kind.Fog, new Color(0.6f, 0.62f, 0.7f, 0.12f), 7).Add(Kind.Drips, new Color(0.6f, 0.7f, 0.85f, 0.7f), 10).Add(Kind.Fireflies, new Color(0.95f, 0.9f, 0.7f, 0.7f), 8);
                    break;
                default:        // Lastlight: violet motes in the cave, drips, fireflies by the fire
                    a.Add(Kind.Fireflies, new Color(0.75f, 0.55f, 1f, 0.9f), 16).Add(Kind.Drips, new Color(0.6f, 0.75f, 1f, 0.7f), 8).Add(Kind.Motes, new Color(0.8f, 0.7f, 1f, 0.5f), 16);
                    break;
            }
            return a;
        }

        public static Ambience ForZone(string zone)
        {
            var a = Create();
            switch (zone)
            {
                case "1-1": a.Add(Kind.Motes, new Color(0.75f, 0.55f, 1f, 0.7f), 22).Add(Kind.Drips, new Color(0.65f, 0.6f, 0.9f, 0.6f), 6); break;
                case "1-2": a.Add(Kind.Drips, new Color(0.55f, 0.85f, 0.9f, 0.75f), 16).Add(Kind.Fog, new Color(0.45f, 0.7f, 0.75f, 0.09f), 6).Add(Kind.Fireflies, new Color(0.5f, 1f, 0.9f, 0.8f), 8); break;
                case "1-3": a.Add(Kind.Fog, new Color(0.55f, 0.5f, 0.7f, 0.10f), 7).Add(Kind.Motes, new Color(0.8f, 0.8f, 1f, 0.45f), 18); break;
                case "1-4": a.Add(Kind.Embers, new Color(1f, 0.5f, 0.2f, 0.9f), 14).Add(Kind.Drips, new Color(0.6f, 0.6f, 0.7f, 0.6f), 8); break;
                case "1-5": a.Add(Kind.Motes, new Color(0.95f, 0.4f, 0.6f, 0.6f), 20).Add(Kind.Fog, new Color(0.5f, 0.25f, 0.45f, 0.09f), 6); break;
                case "2-1": a.Add(Kind.Embers, new Color(1f, 0.55f, 0.15f, 1f), 30).Add(Kind.Ash, new Color(0.5f, 0.48f, 0.46f, 0.8f), 34); break;
                case "2-2": a.Add(Kind.Fog, new Color(0.6f, 0.62f, 0.68f, 0.11f), 8).Add(Kind.Ash, new Color(0.7f, 0.7f, 0.72f, 0.6f), 18); break;
                case "3-1": a.Add(Kind.Motes, new Color(1f, 0.9f, 0.6f, 0.6f), 26).Add(Kind.Fog, new Color(1f, 0.85f, 0.7f, 0.06f), 4); break;
                case "3-2": a.Add(Kind.Motes, new Color(1f, 0.92f, 0.7f, 0.7f), 34); break;
                default: a.Add(Kind.Motes, new Color(1f, 0.85f, 0.55f, 0.6f), 24).Add(Kind.Embers, new Color(1f, 0.7f, 0.3f, 0.6f), 8); break;
            }
            return a;
        }

        // ---------------------------------------------------------------- moving props

        /// <summary>A prop hanging from (x, top) that swings slowly around its hook (cages, ropes, banners).</summary>
        public static Transform Hang(Transform parent, string path, float x, float top, int order, float degrees = 4f, float speed = 0.8f)
        {
            var hook = new GameObject("Hook " + System.IO.Path.GetFileName(path)).transform;
            hook.SetParent(parent, false);
            hook.position = new Vector3(x, top, 0);
            var s = ArtKit.Sprite(path);
            var sr = ArtKit.Place(hook, path, Vector2.zero, order);
            if (s != null) sr.transform.localPosition = new Vector3(0, -s.rect.height / ArtKit.PPU, 0);   // feet pivot: hang below the hook
            var sw = hook.gameObject.AddComponent<Sway>();
            sw.degrees = degrees;
            sw.speed = speed;
            return hook;
        }

        /// <summary>A flame light that flickers (braziers, lamps, the campfire).</summary>
        public static void FireLight(Transform parent, Vector2 pos, Color color, float radius, float intensity)
        {
            var go = new GameObject("Fire Light");
            go.transform.SetParent(parent, false);
            go.transform.position = pos;
            var l = go.AddComponent<Light2D>();
            l.lightType = Light2D.LightType.Point;
            l.color = color;
            l.intensity = intensity;
            l.pointLightOuterRadius = radius;
            l.pointLightInnerRadius = 0f;
            l.falloffIntensity = 0.8f;
            go.AddComponent<Flicker>().baseIntensity = intensity;
        }

        /// <summary>Smoke curling up from a chimney or a fire.</summary>
        public static void Smoke(Transform parent, Vector2 pos, Color color) =>
            new GameObject("Smoke").AddComponent<SmokeColumn>().Init(parent, pos, color);
    }

    public class Sway : MonoBehaviour
    {
        public float degrees = 4f, speed = 0.8f;
        float phase;
        void Start() => phase = Random.Range(0f, 6f);
        void Update() => transform.localRotation = Quaternion.Euler(0, 0, Mathf.Sin(Time.time * speed + phase) * degrees);
    }

    public class Flicker : MonoBehaviour
    {
        public float baseIntensity = 1f;
        Light2D l;
        float phase;
        void Start() { l = GetComponent<Light2D>(); phase = Random.Range(0f, 10f); }
        void Update() => l.intensity = baseIntensity * (0.82f + 0.12f * Mathf.Sin(Time.time * 7f + phase) + 0.08f * Mathf.Sin(Time.time * 17.3f + phase * 2f));
    }

    public class SmokeColumn : MonoBehaviour
    {
        Color color;
        float t;
        public SmokeColumn Init(Transform parent, Vector2 pos, Color c)
        {
            transform.SetParent(parent, false);
            transform.position = pos;
            color = c;
            return this;
        }
        void Update()
        {
            if ((t -= Time.deltaTime) > 0) return;
            t = 0.35f;
            var go = new GameObject("Puff");
            go.transform.position = transform.position + new Vector3(Random.Range(-0.1f, 0.1f), 0, 0);
            var sr = SpriteFactory.AddRenderer(go, Items.ItemDrop.SoftGlow, color, -29);
            go.AddComponent<Puff>().color = color;
        }
    }

    public class Puff : MonoBehaviour
    {
        public Color color;
        float age;
        SpriteRenderer sr;
        float drift;
        void Start() { sr = GetComponent<SpriteRenderer>(); drift = Random.Range(0.15f, 0.35f); }
        void Update()
        {
            age += Time.deltaTime;
            transform.position += new Vector3(drift * Time.deltaTime, 0.55f * Time.deltaTime, 0);
            transform.localScale = Vector3.one * (0.5f + age * 0.55f);
            sr.color = new Color(color.r, color.g, color.b, color.a * Mathf.Clamp01(1f - age / 3.5f) * Mathf.Clamp01(age * 3f));
            if (age > 3.5f) Destroy(gameObject);
        }
    }
}
