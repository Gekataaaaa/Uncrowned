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
    ///   Sceptre Smash, Royal Charge (dash across the arena), Crimson Sweep (swing + a wave at head height: roll through it).
    ///   In his armour he takes Balance.KingArmourTaken of every hit (20% less).
    ///   Mirror Dome (phase 1, 20 s after the last one ended): he stands still holding up the sceptre under a gold glass dome for 5 s;
    ///   he takes no damage and each blow on him costs the hero 5% of his max health (Balance.KingReflect*).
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
        float nextReflect;
        float lastReflected;
        SpriteRenderer dome;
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
            nextReflect = Time.time + Balance.KingReflectFirst;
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
            if (phase == 1 && Time.time >= nextReflect) { Run(Reflect(), "Mirror Dome"); return; }

            float dist = Mathf.Abs(ToTarget);
            if (phase == 1)
            {
                guards.RemoveAll(g => g == null);
                if (dist < 3f) Run(Smash(), "Sceptre Smash");
                else if (guards.Count == 0 && Time.time >= nextGuard) Run(Guard());
                else Run(Edict(), "Royal Edict");
            }
            else
            {
                if (dist < 3f)
                {
                    if (Random.value < 0.5f) Run(Smash(), "Sceptre Smash");
                    else Run(Sweep(), "Crimson Sweep");
                }
                else if (dist > 5f) Run(Charge(), "Charge");
                else Run(Sweep(), "Crimson Sweep");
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

        /// <summary>The attack he used last, as the death screen names it.</summary>
        public string LastMove { get; private set; }

        void Run(IEnumerator attack, string name = null)
        {
            LastMove = name ?? LastMove;
            StartCoroutine(Attack(attack));
        }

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
                    // the shock runs from where the sceptre lands, 32 px ahead of the body (fx drawn facing right)
                    var shock = Effect("fx/smash_0", transform.position.x + dir * 32f * Px, 0, 6);
                    shock.flipX = dir < 0;
                    StartCoroutine(Flip(shock, "fx/smash_", 5, 0.09f, true));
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
                if (i == 2) eye = Effect("fx/floor_eye_0", x, 7f, 2);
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

        /// <summary>Mirror Dome: lift the sceptre, the dome rises on frame 2 and stands exactly Balance.KingReflectTime s
        /// (every blow is thrown back at the hero) while reflect_hold loops frame by frame (its last frame is cut short
        /// to end on time), the dome fades, the sceptre comes down; the next one waits KingReflectCooldown s from here.</summary>
        IEnumerator Reflect()
        {
            nextReflect = float.MaxValue;
            var before = hp.incoming;
            float end = 0;
            yield return Play("reflect", i =>
            {
                if (i != 2) return;
                end = Time.time + Balance.KingReflectTime;
                dome = Effect("fx/dome_open_0", transform.position.x + dir * 20f * Px, 0, body.sortingOrder + 1);
                StartCoroutine(Dome());
                hp.incoming = (h, a) => { Reflected(); return 0f; };
            });
            var hold = Times["reflect_hold"];
            for (int k = 0; !hp.IsDead && Time.time < end; k++)
            {
                body.sprite = ArtKit.Sprite($"{Root}reflect_hold/reflect_hold_{k % hold.Length}");
                yield return new WaitForSeconds(Mathf.Min(hold[k % hold.Length] / 1000f, end - Time.time));
            }
            hp.incoming = before;
            if (dome != null) StartCoroutine(Flip(dome, "fx/dome_end_", 3, 0.08f, true));
            dome = null;
            yield return Play("reflect_end");
            nextReflect = Time.time + Balance.KingReflectCooldown;
        }

        /// <summary>The dome's own frames: rising, then the sheen going round until Reflect lets it go.</summary>
        IEnumerator Dome()
        {
            var sr = dome;
            for (int k = 0; k < 3 && sr == dome; k++) { sr.sprite = ArtKit.Sprite($"{Root}fx/dome_open_{k}"); yield return new WaitForSeconds(0.06f); }
            for (int k = 0; sr == dome && sr != null; k++)
            {
                if (Time.time - lastReflected > 0.16f) sr.sprite = ArtKit.Sprite($"{Root}fx/dome_loop_{k % 4}");
                yield return new WaitForSeconds(0.12f);
            }
        }

        /// <summary>A blow on the dome: the hero loses Balance.KingReflectCost of his max health (no armor), the dome
        /// flares and lightning from the orb strikes him.</summary>
        void Reflected()
        {
            if (Time.time - lastReflected < 0.1f || !TargetAlive) return;   // one blow, not each of its sub-hits
            lastReflected = Time.time;
            target.TakeDamage(target.max * Balance.KingReflectCost, true, false, true);
            if (dome != null) StartCoroutine(DomeFlare(dome));
            StartCoroutine(Ray());
        }

        IEnumerator DomeFlare(SpriteRenderer sr)
        {
            for (int k = 0; k < 2 && sr != null && sr == dome; k++) { sr.sprite = ArtKit.Sprite($"{Root}fx/dome_hit_{k}"); yield return new WaitForSeconds(0.07f); }
        }

        /// <summary>Lightning from the sceptre's orb into the hero (fx/bolt_0..2, flickering between them): the sprite's
        /// ends sit on its middle row, so it is stretched along x and turned until its end is on the hero. A star on him.</summary>
        IEnumerator Ray()
        {
            const float boltW = 96f, boltH = 25f;
            var bolt = Effect("fx/bolt_0", 0, 0, body.sortingOrder + 2);
            var star = Effect("fx/reflect_spark_0", 0, 0, body.sortingOrder + 3);
            int v = Random.Range(0, 3);
            for (float t = 0; t < 0.24f && bolt != null; t += Time.deltaTime)
            {
                if (!TargetAlive) break;
                // the orb: reflect_hold holds the sceptre upright at arm's length, its gem 46 px ahead, 112 px up
                Vector2 from = new Vector2(transform.position.x + dir * 46f * Px, Arena.GroundY + 112f * Px);
                Vector2 to = target.transform.position;
                Vector2 d = to - from;
                var rot = Quaternion.FromToRotation(Vector3.right, d);
                bolt.transform.rotation = rot;
                bolt.transform.localScale = new Vector3(d.magnitude / (boltW * Px), 1, 1);
                // the importer pivots this folder at the bottom centre: shift down by half the height, across the bolt
                bolt.transform.position = (Vector3)((from + to) / 2f) - rot * Vector3.up * (boltH / 2f * Px);
                star.transform.position = to - Vector2.up * 6f * Px;
                int k = (int)(t / 0.06f);
                bolt.sprite = ArtKit.Sprite($"{Root}fx/bolt_{(v + k) % 3}");
                bolt.color = new Color(1, 1, 1, t < 0.16f ? 1f : 1f - (t - 0.16f) / 0.08f);
                star.sprite = ArtKit.Sprite(Root + (t < 0.1f ? "fx/reflect_spark_0" : "fx/reflect_spark_1"));
                yield return null;
            }
            if (bolt != null) Destroy(bolt.gameObject);
            if (star != null) Destroy(star.gameObject);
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
                    // flies at the hero's head height (its bottom 10 px above the floor, its middle at the head): roll through it
                    var w = Effect("fx/wave_0", transform.position.x + dir * 2.5f, -10f, 6);
                    w.flipX = dir > 0;
                    StartCoroutine(Flip(w, "fx/wave_", 2, 0.08f, false));
                    var wave = w.gameObject.AddComponent<KingWave>();
                    wave.target = target;
                    wave.velocity = dir * 11.7f;   // 9 * 1.3 (2026-12-11)
                    wave.damage = 180f * DamageScale;
                }
            });
        }

        /// <summary>Plays an effect's frames `path`0..n-1, looping until it is gone, or once and then removes it.</summary>
        IEnumerator Flip(SpriteRenderer sr, string path, int n, float each, bool once)
        {
            var frames = new Sprite[n];
            for (int k = 0; k < n; k++) frames[k] = ArtKit.Sprite($"{Root}{path}{k}");
            for (int k = 0; sr != null; k++)
            {
                if (once && k == n) { Destroy(sr.gameObject); yield break; }
                sr.sprite = frames[k % n];
                yield return new WaitForSeconds(each);
            }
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

    /// <summary>Crimson Sweep's wave: flies at head height, hurts once if it meets the hero's body (roll through it),
    /// fades at the arena edge.</summary>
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
            float feet = p.y - 0.9f, head = p.y + 0.9f;   // PlayerFactory.HalfHeight
            float bottom = transform.position.y, top = bottom + 30f / ArtKit.PPU;   // the wave's sprite, 30 px tall
            if (Mathf.Abs(p.x - x) < 0.7f && head > bottom + 0.2f && feet < top - 0.2f)
            {
                hit = true;
                target.TakeDamage(damage, true);
            }
        }
    }
}
