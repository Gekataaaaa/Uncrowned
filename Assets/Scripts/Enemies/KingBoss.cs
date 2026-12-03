using System.Collections;
using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Enemies
{
    /// <summary>
    /// King Aurelian, the final boss (stage 3-3). Rides on an <see cref="Enemy"/> (health, hits, HUD bar) but runs
    /// his own fight. Frames: Resources/Art/Bosses/KingAurelian (Tools/ArtGen/king_anims.py), 164x116, feet at the bottom.
    ///
    /// Phase 1, the old king in his mantle, barely moves:
    ///   Sceptre Smash (close), Edict of the Eye (a crimson eye opens under the hero, then a pillar of light),
    ///   Call the Guard (two halberdiers, at most two alive).
    /// At half health: Off with the Mantle (invulnerable), then phase 2, the old soldier, faster:
    ///   Sceptre Smash, Royal Charge (dash across the arena), Crimson Sweep (swing + a wave along the floor: jump it).
    /// </summary>
    [RequireComponent(typeof(Enemy))]
    public class KingBoss : MonoBehaviour
    {
        const string Root = "Bosses/KingAurelian/";
        const float Px = 1f / ArtKit.PPU;

        /// <summary>Frame times in ms, as Tools/ArtGen/king_anims.py wrote them (Art/Bosses/KingAurelian/timings.txt).</summary>
        static readonly Dictionary<string, int[]> Times = new()
        {
            ["smash"] = new[] { 300, 70, 160, 160, 200 },
            ["edict"] = new[] { 160, 160, 180, 420, 70, 220, 140, 120 },
            ["guard"] = new[] { 220, 90, 140, 160, 160, 300, 600 },
            ["mantle"] = new[] { 60, 60, 60, 60, 80, 90, 90, 90, 90, 90, 250, 600 },
            ["charge"] = new[] { 260, 60, 160, 180, 300, 80 },
            ["sweep"] = new[] { 260, 70, 90, 90, 90, 90, 90 },
        };

        public float maxHealth = 1400f;

        Enemy enemy;
        /// <summary>The king's own blows grow like any boss's hit (Enemy.ApplyTier on its 420 base damage).</summary>
        float DamageScale => enemy != null ? enemy.damage / 420f : 1f;
        Health hp;
        Health target;
        Rigidbody2D rb;
        SpriteRenderer body;
        Sprite idle;

        int phase = 1;
        bool busy;
        bool dashing;
        bool dashHit;
        float moveX;
        float dir = -1f;          // +1 faces right (sprites are drawn facing left)
        float nextAttack;
        float nextGuard;
        readonly List<Enemy> guards = new();

        float Speed => phase == 1 ? 0.6f : 1.7f;

        void Start()
        {
            enemy = GetComponent<Enemy>();
            hp = GetComponent<Health>();
            rb = GetComponent<Rigidbody2D>();
            body = transform.Find("Body").GetComponent<SpriteRenderer>();
            target = enemy.Target;
            hp.SetMax(hp.max * 1.5f);   // the final boss: a boss of its tier (Enemy.ApplyTier), half again as tough
            idle = ArtKit.Sprite(Root + "idle_p1");
            body.sprite = idle;
            hp.Died += () => { foreach (var g in guards) if (g != null) g.Health.TakeDamage(g.Health.max * 100f); };
            nextAttack = Time.time + 1.2f;
            nextGuard = Time.time + 4f;
        }

        bool TargetAlive => target != null && !target.IsDead;
        float ToTarget => target.transform.position.x - transform.position.x;

        void Update()
        {
            if (hp.IsDead || busy || !TargetAlive) return;
            Face();

            if (phase == 1 && hp.Current <= hp.max * 0.5f) { Run(Mantle()); return; }
            if (Time.time < nextAttack) return;

            float dist = Mathf.Abs(ToTarget);
            if (phase == 1)
            {
                guards.RemoveAll(g => g == null);
                if (dist < 3f) Run(Smash());
                else if (guards.Count == 0 && Time.time >= nextGuard) Run(Guard());
                else Run(Edict());
            }
            else
            {
                if (dist < 3f) Run(Random.value < 0.5f ? Smash() : Sweep());
                else if (dist > 5f) Run(Charge());
                else Run(Sweep());
            }
        }

        void FixedUpdate()
        {
            if (hp.IsDead) return;
            float vx = moveX;
            if (!busy && TargetAlive && Mathf.Abs(ToTarget) > 2.4f) vx = Mathf.Sign(ToTarget) * Speed;
            else if (!busy) vx = 0;
            rb.linearVelocity = new Vector2(vx, rb.linearVelocity.y);
            var p = rb.position;
            float cx = Arena.ClampX(p.x, 1.2f);
            if (cx != p.x) { rb.position = new Vector2(cx, p.y); if (dashing) moveX = 0; }

            if (dashing && !dashHit && TargetAlive && Mathf.Abs(ToTarget) < 1.6f && Mathf.Abs(target.transform.position.y - transform.position.y) < 2.5f)
            {
                dashHit = true;
                target.TakeDamage(240f * DamageScale, true);
                GameFeel.Shake(0.25f, 0.25f);
            }
        }

        void Face()
        {
            if (Mathf.Abs(ToTarget) > 0.2f) dir = Mathf.Sign(ToTarget);
            body.flipX = dir > 0;
        }

        void Run(IEnumerator attack) => StartCoroutine(Attack(attack));

        IEnumerator Attack(IEnumerator attack)
        {
            busy = true;
            moveX = 0;
            yield return attack;
            busy = false;
            moveX = 0;
            body.sprite = idle;
            nextAttack = Time.time + (phase == 1 ? Balance.KingPause : Balance.KingPauseRage);
        }

        /// <summary>Plays Root/anim/anim_N; onFrame(i) runs as frame i shows.</summary>
        IEnumerator Play(string anim, System.Action<int> onFrame = null)
        {
            var t = Times[anim];
            for (int i = 0; i < t.Length; i++)
            {
                if (hp.IsDead) yield break;
                body.sprite = ArtKit.Sprite($"{Root}{anim}/{anim}_{i}");
                onFrame?.Invoke(i);
                yield return new WaitForSeconds(t[i] / 1000f);
            }
        }

        /// <summary>Hurts the hero if he stands `from`..`to` units in front of the king.</summary>
        void HitFront(float from, float to, float damage)
        {
            if (!TargetAlive) return;
            float local = ToTarget * dir;
            if (local >= from && local <= to && Mathf.Abs(target.transform.position.y - transform.position.y) < 2.5f)
                target.TakeDamage(damage, true);
        }

        // ------------------------------------------------------------------ attacks

        IEnumerator Smash()
        {
            yield return Play("smash", i =>
            {
                if (i == 2)
                {
                    HitFront(0.5f, 4.4f, (phase == 1 ? 240f : 300f) * DamageScale);
                    GameFeel.Shake(0.3f, 0.3f);
                }
            });
        }

        IEnumerator Edict()
        {
            float x = target.transform.position.x;
            SpriteRenderer eye = null, beam = null;
            yield return Play("edict", i =>
            {
                if (i == 2) eye = Effect("fx/floor_eye_0", x, 4.5f, 2);
                if (i == 3) eye.sprite = ArtKit.Sprite(Root + "fx/floor_eye_1");
                if (i >= 4)
                {
                    beam ??= Effect("fx/pillar_0", x, 1.5f, 20);
                    beam.sprite = ArtKit.Sprite($"{Root}fx/pillar_{i - 4}");
                }
                if (i == 5)
                {
                    GameFeel.Shake(0.2f, 0.25f);
                    if (TargetAlive && Mathf.Abs(target.transform.position.x - x) < 0.9f) target.TakeDamage(300f * DamageScale, true);
                }
            });
            if (eye != null) Destroy(eye.gameObject);
            if (beam != null) Destroy(beam.gameObject);
        }

        IEnumerator Guard()
        {
            nextGuard = Time.time + Balance.KingGuardEvery;
            var lights = new List<SpriteRenderer>();
            float[] spots = { 2.4f, 3.8f };
            yield return Play("guard", i =>
            {
                if (i == 1) GameFeel.Shake(0.15f, 0.2f);
                if (i == 2)
                    foreach (var s in spots)
                        lights.Add(Effect("fx/guard_light", Spot(s), 0, -2));
                if (i == 4)
                    foreach (var s in spots)
                    {
                        var g = Enemy.Create(EnemyKind.Grunt, new Vector2(Spot(s), Arena.GroundY + 1.5f), target, "royal_halberdier");
                        g.ApplyTier(enemy.Tier);
                        g.aggroRange = 999f;
                        guards.Add(g);
                    }
                foreach (var l in lights) l.color = new Color(1, 1, 1, i < 5 ? 1f : 0.4f);
            });
            foreach (var l in lights) Destroy(l.gameObject);
        }

        float Spot(float ahead) => Arena.ClampX(transform.position.x + dir * ahead, 1f);

        IEnumerator Mantle()
        {
            hp.Invulnerable = true;
            yield return Play("mantle", i =>
            {
                if (i == 4) { GameFeel.Shake(0.35f, 0.4f); GameFeel.HitStop(0.12f); }
                if (i == 5)
                {
                    phase = 2;
                    idle = ArtKit.Sprite(Root + "idle_p2");
                }
            });
            hp.Invulnerable = false;
        }

        IEnumerator Charge()
        {
            dashHit = false;
            yield return Play("charge", i =>
            {
                if (i == 1) { dashing = true; moveX = dir * 15f; }
                if (i == 3) { dashing = false; moveX = 0; GameFeel.Shake(0.15f, 0.2f); }
            });
            dashing = false;
        }

        IEnumerator Sweep()
        {
            yield return Play("sweep", i =>
            {
                if (i == 1) HitFront(0.3f, 3.6f, 220f * DamageScale);
                if (i == 2)
                {
                    var w = Effect("fx/wave", transform.position.x + dir * 2.5f, 0, 6);
                    w.flipX = dir > 0;
                    var wave = w.gameObject.AddComponent<KingWave>();
                    wave.target = target;
                    wave.velocity = dir * 9f;
                    wave.damage = 180f * DamageScale;
                }
            });
        }

        /// <summary>Effect sprite standing on the floor at x; `lift` px of the sprite sit below the ground line.</summary>
        SpriteRenderer Effect(string path, float x, float lift, int order)
        {
            var go = new GameObject(System.IO.Path.GetFileName(path));
            go.transform.position = new Vector3(x, Arena.GroundY - lift * Px, 0);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sprite = ArtKit.Sprite(Root + path);
            sr.sortingOrder = order;
            return sr;
        }
    }

    /// <summary>Crimson Sweep's wave: slides along the floor, hurts once unless jumped over, fades at the arena edge.</summary>
    public class KingWave : MonoBehaviour
    {
        public Health target;
        public float velocity;
        public float damage = 18f;
        float life = 2.2f;
        bool hit;

        void Update()
        {
            transform.position += new Vector3(velocity * Time.deltaTime, 0, 0);
            life -= Time.deltaTime;
            float x = transform.position.x;
            if (life <= 0 || x < Arena.MinX - 1f || x > Arena.MaxX + 1f) { Destroy(gameObject); return; }
            if (hit || target == null || target.IsDead) return;
            var p = target.transform.position;
            float feet = p.y - 0.9f;   // PlayerFactory.HalfHeight
            if (Mathf.Abs(p.x - x) < 0.7f && feet - Arena.GroundY < 1.3f)
            {
                hit = true;
                target.TakeDamage(damage, true);
            }
        }
    }
}
