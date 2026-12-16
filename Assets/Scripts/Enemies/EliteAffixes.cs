using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using Uncrowned.Items;
using Uncrowned.Player;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.Enemies
{
    /// <summary>What makes an empowered (elite) monster dangerous. Each has its own palette and effects.</summary>
    public enum EliteAffix { Burning, Frozen, Venomous, Vampiric, Shielded, Swift, Thorns, Explosive }

    /// <summary>
    /// Empowered monsters: the same sprite repainted in the affix's palette (EliteAffixes.Recolor), with
    /// particles, a glow at its feet and its affixes written over its head. The effects themselves live in
    /// Enemy (on hit, on being hit, on death) and HeroStatus (burn, poison, slow on the hero).
    /// </summary>
    public static class EliteAffixes
    {
        public static readonly EliteAffix[] All = (EliteAffix[])System.Enum.GetValues(typeof(EliteAffix));

        /// <summary>(shadow, mid, light) ramp the sprite is repainted with.</summary>
        public static (Color sh, Color mid, Color hi) Palette(EliteAffix a) => a switch
        {
            EliteAffix.Burning => (Hex("#4a1408"), Hex("#d8561c"), Hex("#ffd27a")),
            EliteAffix.Frozen => (Hex("#12284a"), Hex("#4f9fd8"), Hex("#e0f6ff")),
            EliteAffix.Venomous => (Hex("#12301a"), Hex("#4fa83a"), Hex("#d4ff8a")),
            EliteAffix.Vampiric => (Hex("#2a0610"), Hex("#9a1830"), Hex("#ff8a9a")),
            EliteAffix.Shielded => (Hex("#3a2a0c"), Hex("#c9a640"), Hex("#fff3b0")),
            EliteAffix.Swift => (Hex("#0c2e34"), Hex("#3ac8c8"), Hex("#c8fff4")),
            EliteAffix.Thorns => (Hex("#22103a"), Hex("#8a46c8"), Hex("#f0dcff")),
            _ => (Hex("#3a0a08"), Hex("#e0402a"), Hex("#ffe08a")),
        };

        public static Color Accent(EliteAffix a) => Palette(a).mid;

        public static string Name(EliteAffix a) => a switch
        {
            EliteAffix.Venomous => "Venomous",
            EliteAffix.Vampiric => "Vampiric",
            EliteAffix.Shielded => "Shielded",
            _ => a.ToString(),
        };

        static Color Hex(string h) { ColorUtility.TryParseHtmlString(h, out var c); return c; }

        /// <summary>1 affix early on, up to 3 deep in the world; never the same one twice.</summary>
        public static List<EliteAffix> Roll(int tier, System.Random rng)
        {
            int n = 1 + (rng.NextDouble() < tier / 120f ? 1 : 0) + (tier > 60 && rng.NextDouble() < 0.3 ? 1 : 0);
            var pool = new List<EliteAffix>(All);
            var list = new List<EliteAffix>();
            for (int i = 0; i < n; i++)
            {
                var a = pool[rng.Next(pool.Count)];
                pool.Remove(a);
                list.Add(a);
            }
            return list;
        }

        // ---------------------------------------------------------------- palette swap

        static readonly Dictionary<(Sprite, EliteAffix), Sprite> Cache = new();

        /// <summary>
        /// The sprite repainted with the affix's ramp by brightness: dark outlines stay dark, the body takes the
        /// new colours. Needs readable textures (PixelArtImporter makes everything in Mobs readable).
        /// </summary>
        public static Sprite Recolor(Sprite src, EliteAffix a)
        {
            if (src == null) return null;
            if (Cache.TryGetValue((src, a), out var done)) return done;
            var tex = src.texture;
            if (!tex.isReadable) { Cache[(src, a)] = src; return src; }
            var r = src.rect;
            var px = tex.GetPixels((int)r.x, (int)r.y, (int)r.width, (int)r.height);
            var (sh, mid, hi) = Palette(a);
            for (int i = 0; i < px.Length; i++)
            {
                var c = px[i];
                if (c.a <= 0.01f) continue;
                float l = c.r * 0.3f + c.g * 0.55f + c.b * 0.15f;
                if (l < 0.13f) continue;   // outline
                var ramp = l < 0.45f ? Color.Lerp(sh, mid, (l - 0.13f) / 0.32f) : Color.Lerp(mid, hi, Mathf.Clamp01((l - 0.45f) / 0.45f));
                var o = Color.Lerp(c, ramp, 0.82f);
                o.a = c.a;
                px[i] = o;
            }
            var t = new Texture2D((int)r.width, (int)r.height, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            t.SetPixels(px);
            t.Apply();
            var s = Sprite.Create(t, new Rect(0, 0, r.width, r.height), src.pivot / r.size, src.pixelsPerUnit);
            Cache[(src, a)] = s;
            return s;
        }
    }

    /// <summary>The look of an empowered monster: aura at its feet, particles of its affixes, its title overhead.</summary>
    public class EliteFx : MonoBehaviour
    {
        public List<EliteAffix> affixes;
        public float height = 1.5f;
        UnityEngine.Rendering.Universal.Light2D aura;
        float t, spawn;

        void Start()
        {
            var main = EliteAffixes.Accent(affixes[0]);
            var a = new GameObject("Aura");
            a.transform.SetParent(transform, false);
            a.transform.localPosition = new Vector3(0, -height / 2f + 0.4f, 0);
            aura = a.AddComponent<UnityEngine.Rendering.Universal.Light2D>();   // lights the floor and the mob itself
            aura.lightType = UnityEngine.Rendering.Universal.Light2D.LightType.Point;
            aura.color = main;
            aura.intensity = 0.6f;
            aura.pointLightOuterRadius = 2.4f;
            aura.pointLightInnerRadius = 0f;
            aura.falloffIntensity = 0.8f;

            // Title: "Burning · Swift" over the head, in the first affix's colour.
            var label = new GameObject("Elite Title", typeof(RectTransform));
            label.transform.SetParent(transform, false);
            label.transform.localPosition = new Vector3(0, height / 2f + 0.72f, 0);   // above the health bar (MobBar)
            var canvas = label.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.WorldSpace;
            canvas.sortingOrder = 40;
            ((RectTransform)label.transform).sizeDelta = new Vector2(600, 60);
            label.transform.localScale = Vector3.one * 0.0075f;
            var text = new GameObject("Text", typeof(RectTransform)).AddComponent<Text>();
            text.transform.SetParent(label.transform, false);
            ((RectTransform)text.transform).sizeDelta = new Vector2(600, 60);
            text.font = UI.UiKit.TitleFont;
            text.fontSize = 40;
            text.alignment = TextAnchor.MiddleCenter;
            var names = new List<string>();
            foreach (var x in affixes) names.Add(EliteAffixes.Name(x));
            text.text = string.Join(" | ", names);
            text.color = Color.Lerp(main, Color.white, 0.35f);
            text.gameObject.AddComponent<Shadow>().effectDistance = new Vector2(2, -2);
            UI.TextPlate.Add(text);
        }

        void Update()
        {
            t += Time.deltaTime;
            var main = EliteAffixes.Accent(affixes[0]);
            aura.intensity = 0.55f + Mathf.Sin(t * 3f) * 0.18f;
            if ((spawn -= Time.deltaTime) > 0) return;
            spawn = 0.09f;
            var a = affixes[Random.Range(0, affixes.Count)];
            var c = EliteAffixes.Palette(a);
            Vector2 p = (Vector2)transform.position + new Vector2(Random.Range(-0.5f, 0.5f), Random.Range(-height / 2f, height / 2f));
            switch (a)
            {
                case EliteAffix.Burning:   // embers rising
                case EliteAffix.Explosive:
                    FadeAndDie.Spawn(SpriteFactory.Square, new Color(c.hi.r, c.hi.g, c.hi.b, 0.9f), p, 45f, 0.08f, 0.5f, 0.5f, 7);
                    break;
                case EliteAffix.Frozen:    // frost flakes
                    FadeAndDie.Spawn(SpriteFactory.Square, new Color(c.hi.r, c.hi.g, c.hi.b, 0.8f), p, 45f, 0.07f, 0.7f, 1f, 7);
                    break;
                case EliteAffix.Venomous:  // bubbles
                    FadeAndDie.Spawn(SpriteFactory.Ring, new Color(c.hi.r, c.hi.g, c.hi.b, 0.7f), p, 0f, 0.1f, 0.6f, 1.6f, 7);
                    break;
                case EliteAffix.Vampiric:  // blood drops
                    FadeAndDie.Spawn(SpriteFactory.Circle, new Color(c.mid.r, c.mid.g, c.mid.b, 0.85f), p, 0f, 0.08f, 0.5f, 0.6f, 7);
                    break;
                case EliteAffix.Shielded:  // a ring of light now and then
                    if (Random.value < 0.25f)
                        FadeAndDie.Spawn(SpriteFactory.Ring, new Color(c.hi.r, c.hi.g, c.hi.b, 0.5f), transform.position, 0f, height * 0.8f, 0.5f, 1.15f, 7);
                    break;
                case EliteAffix.Swift:     // streaks
                    FadeAndDie.Spawn(SpriteFactory.Square, new Color(c.hi.r, c.hi.g, c.hi.b, 0.6f), p, 0f, 0.06f, 0.3f, 1f, 7);
                    break;
                case EliteAffix.Thorns:    // spikes
                    FadeAndDie.Spawn(SpriteFactory.Square, new Color(c.hi.r, c.hi.g, c.hi.b, 0.8f), p, 45f, 0.1f, 0.35f, 0.3f, 7);
                    break;
            }
        }
    }

    /// <summary>Explosive: a red ring grows where the monster died, then bursts.</summary>
    public class EliteBlast : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        public Health target;
        public float damage;
        const float Fuse = 1f, Radius = 2.4f;
        float t;
        SpriteRenderer ring;

        public static void Spawn(Vector2 pos, Health target, float damage)
        {
            var go = new GameObject("Elite Blast");
            go.transform.position = pos;
            var b = go.AddComponent<EliteBlast>();
            b.target = target;
            b.damage = damage;
            b.ring = SpriteFactory.AddRenderer(go, SpriteFactory.Ring, new Color(1f, 0.3f, 0.2f, 0.6f), 8);
        }

        void Update()
        {
            t += Time.deltaTime;
            float k = t / Fuse;
            transform.localScale = Vector3.one * Radius * 2f * Mathf.Min(1f, k);
            ring.color = new Color(1f, 0.3f, 0.2f, 0.3f + 0.5f * Mathf.Abs(Mathf.Sin(t * 14f)));
            if (t < Fuse) return;
            FadeAndDie.Spawn(SpriteFactory.Circle, new Color(1f, 0.55f, 0.25f, 0.8f), transform.position, 0, Radius * 2f, 0.3f, 1.2f, 30);
            GameFeel.Shake(0.25f, 0.25f);
            if (target != null && !target.IsDead && Vector2.Distance(target.transform.position, transform.position) < Radius) target.TakeDamage(damage, by: by);
            Destroy(gameObject);
        }
    }
}
