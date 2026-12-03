using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Uncrowned.Core
{
    /// <summary>
    /// The way out of a town or a location (Tools/ArtGen/waygates.py): a stone arch whose veil turns, with motes
    /// drawn into it and dust rising from its foot. As the hero comes near, its runes light up, the veil brightens
    /// and the motes hurry. It opens with a burst when it first comes into view (after a boss: when it appears).
    /// </summary>
    public class Waygate : MonoBehaviour
    {
        static readonly Vector2 Foot = new(48, 99);   // in the 96x100 pictures
        const float Near = 2.5f, Far = 9f;

        Color color;
        SpriteRenderer veil, runes;
        Light2D glow;
        float open, near, moteT, dustT;

        Vector2 Heart => (Vector2)transform.position + new Vector2(0, 34f / ArtKit.PPU);

        /// <summary>The gate of a zone's locations: its act's stone, its own light.</summary>
        public static Waygate ForStage(Transform parent, string zone, Vector2 foot)
        {
            string look = zone.StartsWith("1-") ? "abyss" : zone.StartsWith("2-") ? "ash" : "kingdom";
            return Create(parent, look, foot, zone switch
            {
                "1-2" => new Color(0.35f, 0.9f, 0.9f),
                "1-3" => new Color(0.55f, 0.7f, 1f),
                "1-4" => new Color(1f, 0.5f, 0.25f),
                "1-5" => new Color(1f, 0.3f, 0.5f),
                "2-1" => new Color(1f, 0.55f, 0.2f),
                "2-2" => new Color(0.95f, 0.4f, 0.35f),
                "3-1" or "3-2" => new Color(0.5f, 0.72f, 1f),
                "etheraion" => new Color(1f, 0.82f, 0.4f),
                _ => new Color(0.72f, 0.45f, 1f),
            });
        }

        /// <summary>The gate by a town's road out, with a lantern on each bracket.</summary>
        public static Waygate ForTown(Transform parent, string town, Vector2 foot)
        {
            var (look, c) = town switch
            {
                "town2" => ("gallows", new Color(0.42f, 0.92f, 0.85f)),
                "town3" => ("cinder", new Color(1f, 0.5f, 0.2f)),
                "town4" => ("lowgate", new Color(0.5f, 0.72f, 1f)),
                _ => ("lastlight", new Color(1f, 0.72f, 0.36f)),
            };
            var g = Create(parent, look, foot, c);
            foreach (float x in new[] { 9f, 87f })
                Ambience.FireLight(g.transform, foot + new Vector2(x - Foot.x, Foot.y - 66f) / ArtKit.PPU, new Color(1f, 0.78f, 0.45f), 2.2f, 0.55f);
            return g;
        }

        static Waygate Create(Transform parent, string look, Vector2 foot, Color color)
        {
            var go = new GameObject("Waygate");
            go.transform.SetParent(parent, false);
            go.transform.position = foot;
            var g = go.AddComponent<Waygate>();
            g.color = color;
            // The veil behind the arch, the runes over it.
            g.veil = ArtKit.Place(go.transform, "Transitions/waygate_veil_0", foot, -52, Foot);
            SpriteFrames.Play(g.veil, "Transitions/waygate_veil_", 6, 7f);
            ArtKit.Place(go.transform, "Transitions/waygate_" + look, foot, -51, Foot);
            g.runes = ArtKit.Place(go.transform, "Transitions/waygate_runes", foot, -50, Foot);
            var lg = new GameObject("Gate Light");
            lg.transform.SetParent(go.transform, false);
            lg.transform.position = g.Heart;
            g.glow = lg.AddComponent<Light2D>();
            g.glow.lightType = Light2D.LightType.Point;
            g.glow.color = color;
            g.glow.pointLightInnerRadius = 0f;
            g.glow.falloffIntensity = 0.75f;
            g.Apply();
            return g;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            bool seen = Ambience.NearView(transform.position);
            if (seen && open == 0f) Burst(26);
            if (seen) open = Mathf.Min(1f, open + dt * 0.9f);

            var hero = LevelHero.Body;
            float d = hero != null ? Mathf.Abs(hero.position.x - transform.position.x) : 99f;
            near = Mathf.MoveTowards(near, Mathf.InverseLerp(Far, Near, d), dt * 1.5f);
            Apply();
            if (!seen || open < 0.4f) return;

            if ((moteT -= dt) <= 0f)
            {
                moteT = Mathf.Lerp(0.07f, 0.022f, near);
                float a = Random.Range(0f, Mathf.PI * 2f);
                var from = Heart + new Vector2(Mathf.Cos(a) * 1.9f, Mathf.Sin(a) * 2.9f) * Random.Range(0.8f, 1.35f);
                if (from.y > transform.position.y - 0.1f) GateMote.Emit(from, Heart, color, Random.Range(0.9f, 1.5f) - near * 0.3f);
            }
            if ((dustT -= dt) <= 0f)
            {
                dustT = Random.Range(0.06f, 0.16f);
                Spark.Emit((Vector2)transform.position + new Vector2(Random.Range(-1.1f, 1.1f), 0.05f),
                    new Vector2(Random.Range(-0.15f, 0.15f), Random.Range(0.5f, 1.1f)), Color.Lerp(color, Color.white, Random.Range(0f, 0.5f)), Random.Range(0.9f, 1.8f), -0.1f);
            }
        }

        void Apply()
        {
            float breath = 0.5f + 0.5f * Mathf.Sin(Time.time * 1.7f);
            var bright = Color.Lerp(color, Color.white, 0.12f + 0.18f * near);
            veil.color = new Color(bright.r, bright.g, bright.b, open * (0.8f + 0.2f * near));
            runes.color = new Color(bright.r, bright.g, bright.b, Mathf.Clamp01(open * (0.22f + 0.13f * breath + 0.6f * near)));
            glow.intensity = open * (0.8f + 0.25f * breath + 0.5f * near);
            glow.pointLightOuterRadius = 3.6f + 0.2f * breath + 0.8f * near;
        }

        void Burst(int n)
        {
            for (int i = 0; i < n; i++)
            {
                float a = Random.Range(0f, Mathf.PI * 2f);
                Spark.Emit(Heart, new Vector2(Mathf.Cos(a), Mathf.Sin(a) * 1.4f) * Random.Range(1f, 3f), color, Random.Range(0.6f, 1.2f), 0f);
            }
        }
    }

    /// <summary>A mote that circles into a gate's heart, shrinking as it goes in.</summary>
    public class GateMote : MonoBehaviour
    {
        Vector2 heart, off;
        float age, life, turn, size;
        Color color;
        SpriteRenderer sr;

        public static void Emit(Vector2 from, Vector2 heart, Color color, float life)
        {
            var go = new GameObject("Gate Mote");
            go.transform.position = from;
            var m = go.AddComponent<GateMote>();
            m.heart = heart; m.off = from - heart; m.life = life;
            m.turn = Random.Range(1.1f, 2f);
            m.size = Random.Range(0.22f, 0.44f);
            m.color = Color.Lerp(color, Color.white, Random.Range(0.1f, 0.55f));
            m.sr = SpriteFactory.AddRenderer(go, Items.ItemDrop.SoftGlow, new Color(0, 0, 0, 0), -49);
            go.transform.localScale = Vector3.one * m.size;
        }

        void Update()
        {
            age += Time.deltaTime;
            float k = age / life;
            if (k >= 1f) { Destroy(gameObject); return; }
            float a = turn * k * k, c = Mathf.Cos(a), s = Mathf.Sin(a), r = 1f - k * k;
            transform.position = heart + new Vector2(off.x * c - off.y * s, off.x * s + off.y * c) * r;
            transform.localScale = Vector3.one * size * (1f - 0.6f * k);
            sr.color = new Color(color.r, color.g, color.b, Mathf.Clamp01(k * 5f) * Mathf.Clamp01((1f - k) * 4f));
        }
    }
}
