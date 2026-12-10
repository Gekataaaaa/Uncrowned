using System.Collections;
using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Enemies
{
    /// <summary>
    /// King Aurelian, the final boss (stage 3-3). Rides on an <see cref="Enemy"/> (health, hits, HUD bar) but runs
    /// his own fight. Frames: Resources/Art/Bosses/KingAurelian (Tools/ArtGen/boss_anims.py, art in king_art.py), 232x150,
    /// feet on the bottom row, frame times in its timings.txt.
    ///
    /// Phase 1, the old king in his mantle, barely moves:
    ///   Sceptre Smash (close), Edict of the Eye (a crimson eye opens under the hero, then a pillar of light),
    ///   Call the Guard (two halberdiers, at most two alive).
    /// At half health: Off with the Mantle (invulnerable), then phase 2, the old soldier, faster:
    ///   Sceptre Smash, Royal Charge (dash across the arena), Crimson Sweep (swing + a wave along the floor: jump it).
    ///   In his armour he takes Balance.KingArmourTaken of every hit (20% less).
    /// Between moves he plays idle / walk (idle_p2 / walk_p2 in phase 2); on death his own death frames stay behind.
    /// </summary>
    [RequireComponent(typeof(Enemy))]
    public class KingBoss : MonoBehaviour
    {
        const string Root = "Bosses/KingAurelian/";
        const float Px = 1f / ArtKit.PPU;

        /// <summary>Frame times in ms, from Art/Bosses/KingAurelian/timings.txt (written by Tools/ArtGen/boss_anims.py).</summary>
        static Dictionary<string, int[]> times;
        static Dictionary<string, int[]> Times => times ??= LoadTimes();

        static Dictionary<string, int[]> LoadTimes()
        {
            var t = new Dictionary<string, int[]>();
            var txt = Resources.Load<TextAsset>("Art/" + Root + "timings");
            if (txt == null) return t;
            foreach (var line in txt.text.Split('\n'))
            {
                int c = line.IndexOf(':');
                if (c <= 0) continue;
                var ms = line.Substring(c + 1).Split(new[] { ' ' }, System.StringSplitOptions.RemoveEmptyEntries);
                var a = new int[ms.Length];
                for (int i = 0; i < ms.Length; i++) a[i] = int.Parse(ms[i]);
                t[line.Substring(0, c).Trim()] = a;
            }
            return t;
        }

        public float maxHealth = 1400f;

        Enemy enemy;
        /// <summary>The king's own blows grow like any boss's hit (Enemy.ApplyTier on its 420 base damage).</summary>
        float DamageScale => enemy != null ? enemy.damage / 420f : 1f;
        Health hp;
        Health target;
        Rigidbody2D rb;
        SpriteRenderer body;
        string loopAnim;          // idle or walk (with _p2 in phase 2) between moves
        int loopFrame;
        float loopLeft;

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
            body.sprite = ArtKit.Sprite($"{Root}idle/idle_0");
            hp.Died += () => { foreach (var g in guards) if (g != null) g.Health.TakeDamage(g.Health.max * 100f); };
            hp.Died += LeaveDeath;
            nextAttack = Time.time + 1.2f;
            nextGuard = Time.time + 4f;
        }

        bool TargetAlive => target != null && !target.IsDead;
        float ToTarget => target.transform.position.x - transform.position.x;

        void Update()
        {
            if (!hp.IsDead && !busy) Loop();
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

        /// <summary>Idle or walk by speed between moves, looping.</summary>
        void Loop()
        {
            string want = (Mathf.Abs(rb.linearVelocity.x) > 0.1f ? "walk" : "idle") + (phase == 2 ? "_p2" : "");
            if (!Times.TryGetValue(want, out var t)) return;
            if (want != loopAnim) { loopAnim = want; loopFrame = 0; loopLeft = t[0] / 1000f; Show(); return; }
            loopLeft -= Time.deltaTime;
            if (loopLeft > 0) return;
            loopFrame = (loopFrame + 1) % t.Length;
            loopLeft += t[loopFrame] / 1000f;
            Show();
        }

        void Show() => body.sprite = ArtKit.Sprite($"{Root}{loopAnim}/{loopAnim}_{loopFrame}");

        /// <summary>The death frames play where the king fell (the burnt-out armour, the bouncing crown), then go.</summary>
        void LeaveDeath()
        {
            if (!Times.TryGetValue("death", out var t)) return;
            var go = new GameObject("King Aurelian death");
            go.transform.position = body.transform.position;
            go.transform.localScale = transform.localScale;
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sortingOrder = body.sortingOrder;
            sr.sortingLayerID = body.sortingLayerID;
            sr.sharedMaterial = body.sharedMaterial;
            sr.flipX = body.flipX;
            var d = go.AddComponent<BossDeath>();
            d.frames = new Sprite[t.Length];
            d.times = new float[t.Length];
            for (int i = 0; i < t.Length; i++) { d.frames[i] = ArtKit.Sprite($"{Root}death/death_{i}"); d.times[i] = t[i] / 1000f; }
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
            loopAnim = null;          // back to idle / walk from its first frame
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
            yield return Play(phase == 1 ? "smash" : "smash_p2", i =>
            {
                if (i == 2)
                {
                    HitFront(0.5f, 4.4f * Balance.BossAoe, (phase == 1 ? 240f : 300f) * DamageScale);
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
                if (i == 2) eye = Effect("fx/floor_eye_0", x, 6.5f, 2);
                if (i == 3) eye.sprite = ArtKit.Sprite(Root + "fx/floor_eye_1");
                if (i >= 4)
                {
                    beam ??= Effect("fx/pillar_0", x, 1.5f, 20);
                    beam.sprite = ArtKit.Sprite($"{Root}fx/pillar_{i - 4}");
                }
                if (i == 5)
                {
                    GameFeel.Shake(0.2f, 0.25f);
                    if (TargetAlive && Mathf.Abs(target.transform.position.x - x) < 0.9f * Balance.BossAoe) target.TakeDamage(300f * DamageScale, true);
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
                    var before = hp.incoming;   // the old armour: every hit lands 20% weaker
                    hp.incoming = (h, a) => (before != null ? before(h, a) : a) * Balance.KingArmourTaken;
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
                if (i == 1) HitFront(0.3f, 3.6f * Balance.BossAoe, 220f * DamageScale);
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
