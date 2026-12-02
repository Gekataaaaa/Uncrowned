using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Player
{
    /// <summary>
    /// The ground answers the hero: dust kicked up by his steps, a puff when he jumps, a burst when he lands
    /// (bigger from higher), splashes and rings in puddles (GroundLife.Puddles). Grass bending is GrassTuft's.
    /// </summary>
    public class HeroFx : MonoBehaviour
    {
        static readonly Color Dust = new(0.62f, 0.58f, 0.64f, 0.4f);
        static readonly Color Water = new(0.75f, 0.88f, 1f, 0.7f);

        PlayerController pc;
        Rigidbody2D rb;
        bool wasGrounded = true;
        float fallSpeed, stepT;

        void Start()
        {
            pc = GetComponent<PlayerController>();
            rb = GetComponent<Rigidbody2D>();
        }

        Vector2 Feet => (Vector2)transform.position + Vector2.down * PlayerFactory.HalfHeight;

        void Update()
        {
            if (pc == null || Time.timeScale == 0f) return;
            bool g = pc.Grounded;
            var v = rb.linearVelocity;
            if (!g) fallSpeed = Mathf.Min(fallSpeed, v.y);

            if (g && !wasGrounded)
            {
                float k = Mathf.InverseLerp(3f, 16f, -fallSpeed);
                if (GroundLife.InPuddle(transform.position.x)) Splash(6 + (int)(k * 8), 1f + k);
                else Puff(5 + (int)(k * 8), 0.6f + k * 1.2f, 0.45f + k * 0.3f);
                fallSpeed = 0f;
            }
            else if (!g && wasGrounded && v.y > 1f)
            {
                if (GroundLife.InPuddle(transform.position.x)) Splash(4, 0.8f);
                else Puff(3, 0.4f, 0.4f);
            }
            wasGrounded = g;

            // Steps while running: a little dust (or a splash) behind the feet.
            if (g && Mathf.Abs(v.x) > 1.5f && (stepT -= Time.deltaTime) <= 0f)
            {
                stepT = 0.26f;
                if (GroundLife.InPuddle(transform.position.x))
                {
                    Splash(2, 0.5f);
                    Ripples.Ring(Feet, 0.45f);
                }
                else Trail(-Mathf.Sign(v.x));
            }
        }

        void Puff(int n, float spread, float size)
        {
            for (int i = 0; i < n; i++)
            {
                float side = i % 2 == 0 ? 1 : -1;
                DustMote.Spawn(Feet + new Vector2(side * Random.Range(0f, 0.3f), 0.05f),
                    new Vector2(side * Random.Range(0.6f, 2.2f) * spread, Random.Range(0.1f, 0.6f)), Dust, size * Random.Range(0.7f, 1.2f), Random.Range(0.35f, 0.6f));
            }
        }

        void Trail(float back) =>
            DustMote.Spawn(Feet + new Vector2(back * 0.2f, 0.05f), new Vector2(back * Random.Range(0.4f, 0.9f), Random.Range(0.15f, 0.45f)), Dust, Random.Range(0.3f, 0.45f), 0.4f);

        void Splash(int n, float power)
        {
            for (int i = 0; i < n; i++)
            {
                float a = Random.Range(25f, 155f) * Mathf.Deg2Rad;
                Spark.Emit(Feet + Vector2.up * 0.05f, new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * Random.Range(1.5f, 3f) * power, Water, Random.Range(0.25f, 0.45f), 12f);
            }
            Ripples.Ring(Feet, 0.6f);
        }
    }

    /// <summary>A soft puff of dust: drifts, slows, grows and fades.</summary>
    public class DustMote : MonoBehaviour
    {
        Vector2 vel;
        float life, age, size;
        SpriteRenderer sr;
        Color color;

        public static void Spawn(Vector2 pos, Vector2 vel, Color color, float size, float life)
        {
            var go = new GameObject("Dust");
            go.transform.position = pos;
            var d = go.AddComponent<DustMote>();
            d.sr = SpriteFactory.AddRenderer(go, Items.ItemDrop.SoftGlow, color, 11);
            d.vel = vel; d.color = color; d.size = size; d.life = life;
            go.transform.localScale = Vector3.one * size;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            age += dt;
            vel *= Mathf.Exp(-4f * dt);
            transform.position += (Vector3)(vel * dt);
            float k = age / life;
            transform.localScale = Vector3.one * size * (1f + k * 0.8f);
            sr.color = new Color(color.r, color.g, color.b, color.a * (1f - k));
            if (age >= life) Destroy(gameObject);
        }
    }
}
