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
            var hero = LevelHero.Body;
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
                    // The wind carries the light things; the hero brushes the air aside as he passes.
                    float windK = l.kind switch { Kind.Ash => 0.9f, Kind.Motes => 0.5f, Kind.Embers => 0.6f, Kind.Fog => 0.35f, Kind.Fireflies => 0.2f, _ => 0f };
                    p.pos.x += Wind.At(p.pos.x) * windK * dt;
                    if (hero != null && l.kind is Kind.Motes or Kind.Fireflies or Kind.Ash or Kind.Embers)
                    {
                        var d = p.pos - (Vector2)hero.position;
                        float m = d.sqrMagnitude;
                        if (m < 1.4f && m > 0.0001f) p.vel += d.normalized * (1.4f - m) * 3f * dt;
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
            Depth.PushProp(sr, path, Depth.Wall);
            if (s != null) sr.transform.localPosition = new Vector3(0, -(s.rect.height - s.pivot.y) / ArtKit.PPU, 0);   // hang below the hook by its top
            MoreChain(parent, sr);
            var sw = hook.gameObject.AddComponent<Sway>();
            bool heavy = path.EndsWith("_cage");
            sw.degrees = heavy ? Mathf.Min(degrees, 1.4f) : degrees;
            sw.speed = heavy ? Mathf.Min(speed, 0.5f) : speed;
            sw.windFactor = heavy ? 0.35f : 1f;
            return hook;
        }

        /// <summary>A flame light that flickers (braziers, lamps, the campfire).</summary>
        public static Light2D FireLight(Transform parent, Vector2 pos, Color color, float radius, float intensity)
        {
            var l = PointLight(parent, "Fire Light", pos, color, radius, intensity);
            l.gameObject.AddComponent<Flicker>().baseIntensity = intensity;
            return l;
        }

        static Light2D PointLight(Transform parent, string name, Vector2 pos, Color color, float radius, float intensity)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.position = pos;
            var l = go.AddComponent<Light2D>();
            l.lightType = Light2D.LightType.Point;
            l.color = color;
            l.intensity = intensity;
            l.pointLightOuterRadius = radius;
            l.pointLightInnerRadius = 0f;
            l.falloffIntensity = 0.8f;
            return l;
        }

        /// <summary>A lit window: a small light that breathes like a candle and now and then dims, as if someone walked past inside.</summary>
        public static void Window(Transform parent, Vector2 pos, Color color, float intensity = 0.4f) =>
            PointLight(parent, "Window Light", pos, color, 1.4f, intensity).gameObject.AddComponent<Candle>().baseIntensity = intensity;

        /// <summary>A light that swells and fades slowly (crystals, the altar, eyes in the walls).</summary>
        public static void Pulse(Transform parent, Vector2 pos, Color color, float radius, float intensity, float speed = 1.2f)
        {
            var l = PointLight(parent, "Pulse Light", pos, color, radius, intensity);
            var p = l.gameObject.AddComponent<Pulse>();
            p.baseIntensity = intensity;
            p.speed = speed;
        }

        /// <summary>Smoke curling up from a chimney or a fire.</summary>
        public static void Smoke(Transform parent, Vector2 pos, Color color) =>
            new GameObject("Smoke").AddComponent<SmokeColumn>().Init(parent, pos, color);

        /// <summary>Sparks rising from a fire now and then (campfire, braziers, the forge, ember piles).</summary>
        public static Sparks SparksAt(Transform parent, Vector2 pos, Color color, float rate = 2.5f)
        {
            var go = new GameObject("Sparks");
            go.transform.SetParent(parent, false);
            go.transform.position = pos;
            var s = go.AddComponent<Sparks>();
            s.color = color;
            s.rate = rate;
            return s;
        }

        /// <summary>Whether a point is near enough to the view to spend effects on it.</summary>
        public static bool NearView(Vector2 p)
        {
            var c = Camera.main;
            if (c == null) return false;
            return Mathf.Abs(p.x - c.transform.position.x) < c.orthographicSize * c.aspect + 4f;
        }

        // ---------------------------------------------------------------- level props come alive

        /// <summary>
        /// Gives a placed level prop its motion and light by what it is: fires flicker, smoke and spark,
        /// crystals and eyes glow slowly. Hanging props are made with <see cref="HangProp"/> instead.
        /// </summary>
        public static void Animate(Transform parent, SpriteRenderer sr, string path)
        {
            if (sr == null || sr.sprite == null) return;
            var b = sr.bounds;
            var top = new Vector2(b.center.x, b.max.y);
            var fire = new Color(1f, 0.6f, 0.28f);
            switch (System.IO.Path.GetFileName(path))
            {
                case "iron_brazier":
                    FireLight(parent, top - new Vector2(0, 0.2f), fire, 3.2f, 0.55f);
                    Smoke(parent, top, new Color(0.3f, 0.28f, 0.3f, 0.28f));
                    SparksAt(parent, top - new Vector2(0, 0.15f), new Color(1f, 0.65f, 0.25f));
                    break;
                case "echo_stone":
                    Pulse(parent, (Vector2)b.center, new Color(0.45f, 0.95f, 0.9f), 2.2f, 0.4f, 0.9f);
                    break;
                case "royal_portrait":   // the little lamp under the frame
                    FireLight(parent, new Vector2(b.min.x + 21f / ArtKit.PPU, b.max.y - 78f / ArtKit.PPU), new Color(1f, 0.75f, 0.45f), 2.2f, 0.4f);
                    break;
                case "candelabra":
                case "candle_skulls":
                    FireLight(parent, top - new Vector2(0, 0.15f), new Color(1f, 0.75f, 0.45f), 2.2f, 0.45f);
                    break;
                case "lamp_post":
                    FireLight(parent, top - new Vector2(0, 0.35f), new Color(1f, 0.78f, 0.45f), 3f, 0.5f);
                    break;
                case "ember_pile":
                    FireLight(parent, (Vector2)b.center, fire, 2f, 0.4f);
                    SparksAt(parent, (Vector2)b.center, new Color(1f, 0.5f, 0.2f), 1.5f);
                    break;
                case "burning_tree":
                    FireLight(parent, (Vector2)b.center, fire, 4f, 0.5f);
                    SparksAt(parent, (Vector2)b.center + new Vector2(0, 0.5f), new Color(1f, 0.55f, 0.2f), 3f);
                    Smoke(parent, top, new Color(0.28f, 0.26f, 0.28f, 0.25f));
                    break;
                case "crystal_violet_small":
                case "crystal_violet_large":
                    Pulse(parent, (Vector2)b.center, new Color(0.7f, 0.45f, 1f), b.size.y + 1.2f, 0.45f * Depth.PropLight);
                    break;
                case "crystal_teal_small":
                case "crystal_teal_large":
                    Pulse(parent, (Vector2)b.center, new Color(0.35f, 0.95f, 0.9f), b.size.y + 1.2f, 0.45f * Depth.PropLight);
                    break;
                case "puddle":
                    Puddle(parent, sr);
                    break;
                case "eye_wall":
                case "weeping_face":
                    Pulse(parent, (Vector2)b.center, new Color(0.85f, 0.35f, 0.5f), 2.5f, 0.3f, 0.6f);
                    break;
            }
        }

        /// <summary>A puddle the hero splashes through, with a ring now and then from a drop.</summary>
        public static void Puddle(Transform parent, SpriteRenderer sr)
        {
            var b = sr.bounds;
            GroundLife.Puddles.Add((b.min.x + 0.1f, b.max.x - 0.1f));
            var r = new GameObject("Ripples").AddComponent<Ripples>();
            r.transform.SetParent(parent, false);
            r.x0 = b.min.x + 0.2f; r.x1 = b.max.x - 0.2f; r.y = b.min.y + b.size.y * 0.5f;
        }

        /// <summary>
        /// The chain, rope or pole of a hanging prop goes on up past anything the camera can see: the sprite's top
        /// 8 rows (a whole link of every chain and rope) repeated. It stays still while the prop swings on it.
        /// </summary>
        static void MoreChain(Transform parent, SpriteRenderer prop)
        {
            if (prop.sprite == null) return;
            const int rows = 8;
            var r = prop.sprite.rect;
            var b = prop.bounds;
            var up = new GameObject("Chain").AddComponent<SpriteRenderer>();
            up.transform.SetParent(parent, false);
            up.transform.position = new Vector3(b.center.x, b.max.y, 0);
            up.sprite = Sprite.Create(prop.sprite.texture, new Rect(r.x, r.yMax - rows, r.width, rows), new Vector2(0.5f, 0f), prop.sprite.pixelsPerUnit, 0, SpriteMeshType.FullRect);
            up.sortingOrder = prop.sortingOrder;
            up.color = prop.color;
            up.drawMode = SpriteDrawMode.Tiled;
            up.size = new Vector2(r.width / ArtKit.PPU, 12f);
        }

        /// <summary>A ceiling prop hung from (x, top) by its pivot that swings on its hook; censers smoke, chandeliers burn.</summary>
        public static void HangProp(Transform parent, string path, Vector2 pivotPx, float x, float top, int order)
        {
            var hook = new GameObject("Hook " + System.IO.Path.GetFileName(path)).transform;
            hook.SetParent(parent, false);
            hook.position = new Vector3(x, top, 0);
            var sr = ArtKit.Place(hook, path, new Vector2(x, top), order, pivotPx);
            Depth.PushProp(sr, path, Depth.Wall);
            MoreChain(parent, sr);
            var sw = hook.gameObject.AddComponent<Sway>();
            bool heavy = path.EndsWith("_cage") || path.EndsWith("_chandelier");   // long and heavy: its bottom swept a whole metre
            sw.degrees = heavy ? Random.Range(0.8f, 1.4f) : Random.Range(2f, 4f);
            sw.speed = heavy ? Random.Range(0.35f, 0.5f) : Random.Range(0.5f, 0.9f);
            sw.windFactor = heavy ? 0.35f : 1f;
            if (sr.sprite == null) return;
            var b = sr.bounds;
            switch (System.IO.Path.GetFileName(path))
            {
                case "hanging_censer":
                    Smoke(sr.transform, new Vector2(b.center.x, b.min.y + 0.2f), new Color(0.6f, 0.55f, 0.7f, 0.22f));
                    FireLight(sr.transform, new Vector2(b.center.x, b.min.y + 0.2f), new Color(1f, 0.7f, 0.4f), 1.8f, 0.35f);
                    break;
                case "eye_chandelier":
                    FireLight(sr.transform, new Vector2(b.center.x, b.min.y + 0.3f), new Color(1f, 0.75f, 0.45f), 3.5f, 0.5f);
                    break;
            }
        }
    }

    /// <summary>A candle-lit window: breathes slowly and now and then dims for a moment.</summary>
    public class Candle : MonoBehaviour
    {
        public float baseIntensity = 0.4f;
        Light2D l;
        float phase, dimAt;
        void Start() { l = GetComponent<Light2D>(); phase = Random.Range(0f, 10f); dimAt = Time.time + Random.Range(3f, 15f); }
        void Update()
        {
            float k = 0.88f + 0.08f * Mathf.Sin(Time.time * 2.1f + phase) + 0.04f * Mathf.Sin(Time.time * 9.7f + phase * 3f);
            float t = Time.time - dimAt;
            if (t > 1.4f) dimAt = Time.time + Random.Range(7f, 20f);
            else if (t > 0f) k *= 1f - 0.65f * Mathf.Sin(t / 1.4f * Mathf.PI);
            l.intensity = baseIntensity * k;
        }
    }

    public class Pulse : MonoBehaviour
    {
        public float baseIntensity = 0.4f, speed = 1.2f;
        Light2D l;
        float phase;
        void Start() { l = GetComponent<Light2D>(); phase = Random.Range(0f, 10f); }
        void Update() => l.intensity = baseIntensity * (0.65f + 0.35f * Mathf.Sin(Time.time * speed + phase));
    }

    /// <summary>Throws a spark up now and then while it is near the view.</summary>
    public class Sparks : MonoBehaviour
    {
        public Color color = new(1f, 0.65f, 0.25f);
        public float rate = 2.5f, speed = 1.4f, spread = 0.2f;
        float t;
        void Update()
        {
            if ((t -= Time.deltaTime) > 0f) return;
            t = Random.Range(0.4f, 1.6f) / rate;
            if (!Ambience.NearView(transform.position)) return;
            Spark.Emit((Vector2)transform.position + new Vector2(Random.Range(-spread, spread), 0),
                new Vector2(Random.Range(-0.35f, 0.35f), Random.Range(0.7f, 1.3f)) * speed, color, Random.Range(0.8f, 1.6f), 0.25f);
        }

        /// <summary>A burst at once (the smith's hammer).</summary>
        public static void Burst(Vector2 pos, Color color, int n)
        {
            for (int i = 0; i < n; i++)
            {
                float a = Random.Range(20f, 160f) * Mathf.Deg2Rad;
                Spark.Emit(pos, new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * Random.Range(1.5f, 3.2f), color, Random.Range(0.3f, 0.6f), 6f);
            }
        }
    }

    public class Spark : MonoBehaviour
    {
        Vector2 vel;
        float life, age, gravity, phase, size;
        SpriteRenderer sr;
        Color color;

        public static void Emit(Vector2 pos, Vector2 vel, Color color, float life, float gravity)
        {
            var go = new GameObject("Spark");
            go.transform.position = pos;
            var s = go.AddComponent<Spark>();
            s.sr = SpriteFactory.AddRenderer(go, Items.ItemDrop.SoftGlow, color, 21);
            s.vel = vel; s.color = color; s.life = life; s.gravity = gravity;
            s.phase = Random.Range(0f, 6f);
            s.size = Random.Range(0.22f, 0.38f);
            go.transform.localScale = Vector3.one * s.size;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            age += dt;
            vel.y -= gravity * dt;
            vel.x += (Mathf.Sin(age * 7f + phase) * 0.8f + Wind.At(transform.position.x) * 0.6f) * dt;
            transform.position += (Vector3)(vel * dt);
            float k = 1f - age / life;
            transform.localScale = Vector3.one * size * (0.4f + 0.6f * k);
            sr.color = new Color(color.r, color.g, color.b, color.a * k * (0.7f + 0.3f * Mathf.Sin(age * 25f + phase)));
            if (age >= life) Destroy(gameObject);
        }
    }

    /// <summary>
    /// A townsperson standing about: breathes, looks around now and then, turns to the hero when he comes close.
    /// A smith (<see cref="hammer"/>) strikes sparks at his work instead of looking around.
    /// Town sprites face left unless flipped (Tools/ArtGen).
    /// </summary>
    public class Townsfolk : MonoBehaviour
    {
        public bool hammer, turns = true;
        public Color sparkColor = new(1f, 0.75f, 0.35f);
        SpriteRenderer sr;
        Vector3 baseScale;
        bool baseFlip;
        float phase, glanceAt, glanceEnd, strikeAt, strikeT = 9f;

        void Start()
        {
            sr = GetComponent<SpriteRenderer>();
            baseScale = transform.localScale;
            baseFlip = sr.flipX;
            phase = Random.Range(0f, 6f);
            glanceAt = Time.time + Random.Range(4f, 10f);
            if (sr.sprite != null) GroundShadow.Add(transform, Vector2.zero, sr.sprite.rect.width / ArtKit.PPU * 0.9f).project = false;   // they stand on the far edge, above the colliders
            strikeAt = Time.time + Random.Range(0.5f, 1.5f);
        }

        void Update()
        {
            float s = Mathf.Sin(Time.time * 2f + phase);
            float sy = 1f + s * 0.02f, sx = 1f - s * 0.008f;
            var Hero = LevelHero.Body;
            bool heroNear = turns && Hero != null && Mathf.Abs(Hero.position.x - transform.position.x) < 2.6f;

            if (heroNear) sr.flipX = Hero.position.x > transform.position.x;
            else if (hammer)
            {
                sr.flipX = baseFlip;
                if (Time.time > strikeAt)
                {
                    strikeAt = Time.time + Random.Range(1.1f, 1.6f);
                    strikeT = 0f;
                    var b = sr.bounds;
                    Sparks.Burst(new Vector2(b.center.x + (sr.flipX ? 0.55f : -0.55f), b.min.y + b.size.y * 0.35f), sparkColor, Random.Range(5, 9));
                }
                strikeT += Time.deltaTime;
                if (strikeT < 0.2f) { float k = Mathf.Sin(strikeT / 0.2f * Mathf.PI); sy -= 0.07f * k; sx += 0.04f * k; }   // the blow
            }
            else if (turns)
            {
                if (glanceEnd > 0f && Time.time > glanceEnd) { glanceEnd = 0f; glanceAt = Time.time + Random.Range(6f, 14f); }
                else if (glanceEnd == 0f && Time.time > glanceAt) glanceEnd = Time.time + Random.Range(1.2f, 2.4f);
                sr.flipX = glanceEnd > 0f ? !baseFlip : baseFlip;
            }
            transform.localScale = new Vector3(baseScale.x * sx, baseScale.y * sy, baseScale.z);
        }
    }

    public class Sway : MonoBehaviour
    {
        public float degrees = 4f, speed = 0.8f;
        /// <summary>How much the wind moves it: 1 for ropes and banners, less for heavy iron (cages, chandeliers).</summary>
        public float windFactor = 1f;
        float phase, wind;
        void Start() { phase = Random.Range(0f, 6f); wind = Wind.At(transform.position.x); }
        void Update()
        {
            // Gusts push it over and make it swing harder, eased in so it never jerks. The phase is accumulated:
            // Time.time * (1 + wind) jumped by a whole swing whenever the wind changed, and worse the longer the level ran.
            wind = Mathf.Lerp(wind, Wind.At(transform.position.x) * windFactor, 1f - Mathf.Exp(-1.5f * Time.deltaTime));
            phase += Time.deltaTime * speed * (1f + wind * 0.4f);
            transform.localRotation = Quaternion.Euler(0, 0, Mathf.Sin(phase) * degrees * (1f + wind * 0.6f) - wind * degrees * 0.8f);
        }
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
            if (!Ambience.NearView(transform.position)) return;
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
            transform.position += new Vector3((drift + Wind.At(transform.position.x) * 0.5f * Mathf.Min(1f, age)) * Time.deltaTime, 0.55f * Time.deltaTime, 0);
            transform.localScale = Vector3.one * (0.5f + age * 0.55f);
            sr.color = new Color(color.r, color.g, color.b, color.a * Mathf.Clamp01(1f - age / 3.5f) * Mathf.Clamp01(age * 3f));
            if (age > 3.5f) Destroy(gameObject);
        }
    }
}
