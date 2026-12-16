using UnityEngine;
using UnityEngine.Rendering.Universal;
using Uncrowned.Combat;
using Uncrowned.Core;

namespace Uncrowned.Enemies
{
    /// <summary>
    /// A ball of flame a flying monster spits at the hero, in a volley, in the colour of its own glow
    /// (MobLights.ColorOf). Flies straight, lights what it passes, bursts on the hero or on a wall or the floor.
    /// </summary>
    public class FlyerShot : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        public const float Speed = 7f;
        const float Life = 3.5f, HitRadius = 0.55f;

        Vector2 vel;
        Vector2 origin;            // a wavy shot: the straight path it weaves about
        float waveAmp, wavePhase;  // 0: straight
        Color color;
        float damage, age, sparkT;
        Health target;
        SpriteRenderer glow, core;
        Light2D light;

        /// <summary>`count` balls from `from` at the hero, fanned `spread` degrees apart, each dealing `damage`.</summary>
        public static void Volley(Vector2 from, Health target, Color color, float damage, int count = 3, float spread = 13f)
        {
            if (target == null) return;
            Vector2 aim = ((Vector2)target.transform.position - from).normalized;
            float baseAngle = Mathf.Atan2(aim.y, aim.x) * Mathf.Rad2Deg;
            for (int i = 0; i < count; i++)
            {
                float a = (baseAngle + (i - (count - 1) / 2f) * spread) * Mathf.Deg2Rad;
                Spawn(from, new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * Speed, target, color, damage);
            }
        }

        /// <summary>`count` balls flying straight at the hero but weaving up and down about the line, out of step
        /// (the Murmur Moth's Wavy Volley): harder to jump than a straight volley.</summary>
        public static void WavyVolley(Vector2 from, Health target, Color color, float damage, int count = 3)
        {
            if (target == null) return;
            Vector2 aim = ((Vector2)target.transform.position - from).normalized;
            for (int i = 0; i < count; i++)
            {
                var s = Spawn(from - aim * i * 0.5f, aim * Speed, target, color, damage);
                s.waveAmp = 0.55f;
                s.wavePhase = i * 2.1f;
            }
        }

        static FlyerShot Spawn(Vector2 pos, Vector2 vel, Health target, Color color, float damage)
        {
            var go = new GameObject("Flyer Shot");
            go.transform.position = pos;
            var s = go.AddComponent<FlyerShot>();
            s.vel = vel; s.target = target; s.color = color; s.damage = damage; s.origin = pos;
            s.glow = SpriteFactory.AddRenderer(go, Items.ItemDrop.SoftGlow, new Color(color.r, color.g, color.b, 0.85f), 30);
            go.transform.localScale = Vector3.one * 0.7f;
            var c = new GameObject("Core");
            c.transform.SetParent(go.transform, false);
            c.transform.localScale = Vector3.one * 0.45f;
            s.core = SpriteFactory.AddRenderer(c, Items.ItemDrop.SoftGlow, Color.Lerp(color, Color.white, 0.7f), 31);
            var lg = new GameObject("Light");
            lg.transform.SetParent(go.transform, false);
            s.light = lg.AddComponent<Light2D>();
            s.light.lightType = Light2D.LightType.Point;
            s.light.color = color;
            s.light.intensity = 0.9f;
            s.light.pointLightOuterRadius = 1.6f;
            s.light.falloffIntensity = 0.7f;
            return s;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            age += dt;
            Vector2 p = (Vector2)transform.position + vel * dt;
            if (waveAmp > 0)
            {
                origin += vel * dt;
                Vector2 across = new Vector2(-vel.y, vel.x).normalized;
                p = origin + across * Mathf.Sin(age * 9f + wavePhase) * waveAmp;
            }
            transform.position = p;
            float flick = 1f + Mathf.Sin(age * 30f) * 0.12f;
            transform.localScale = Vector3.one * 0.7f * flick;
            light.intensity = 0.9f * flick;

            // A trail of embers.
            if ((sparkT -= dt) <= 0f)
            {
                sparkT = 0.04f;
                Spark.Emit(p, -vel * 0.08f + Random.insideUnitCircle * 0.5f, color, Random.Range(0.18f, 0.3f), 0f);
            }

            if (target != null && !target.IsDead && Vector2.Distance(p, target.transform.position) < HitRadius + 0.35f)
            {
                target.TakeDamage(damage, by: by);
                Burst(p);
                return;
            }
            // The step's path, not a point: the ground is an edge chain, which no point is ever inside. Triggers
            // and one-way platforms let it through.
            var hit = Physics2D.Linecast(p - vel * dt, p, Grounding.ShotMask);
            if (age > Life || hit.collider != null && !hit.collider.isTrigger && !hit.collider.usedByEffector) Burst(p);
        }

        void Burst(Vector2 p)
        {
            for (int i = 0; i < 8; i++)
                Spark.Emit(p, Random.insideUnitCircle.normalized * Random.Range(1.5f, 3.5f), color, Random.Range(0.2f, 0.35f), 6f);
            Destroy(gameObject);
        }
    }
}
