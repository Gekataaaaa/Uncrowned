using System.Collections;
using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Enemies
{
    /// <summary>
    /// Signature moves of the zone bosses (all but King Aurelian, who has KingBoss). Between its plain swings a
    /// boss stops every few seconds (Balance.BossMove*, more often below half health) and uses one of its 2-3 moves. Every move is telegraphed:
    /// the boss glows in its colour, the floor shows where it will land, and the name of the move appears.
    ///   Slam      - a ring of the floor around the boss erupts: step out of it or jump.
    ///   Charge    - a line on the floor, then the boss rushes along it to the wall.
    ///   Rain      - three to five marks near the hero, then strikes from above on each.
    ///   Wave      - a wave runs along the floor away from the boss: jump it.
    ///   Summon    - two of the zone's monsters (at most two alive).
    /// Damage is the boss's swing times 1.2-1.6; dodged moves are the skill check, so the 30-45 s fight of the
    /// balance model stays (Tools/balance_sim.py) while a careless hero takes about twice the damage.
    /// </summary>
    [DefaultExecutionOrder(100)]   // after Enemy, whose LateUpdate paints the body
    public class BossMoves : MonoBehaviour
    {
        public enum Move { Slam, Charge, Rain, Wave, Summon }

        public struct Kit
        {
            public Move[] moves;
            public string[] names;
            public Color color;
            public string minion;
        }

        /// <summary>Each boss's moves and their names (look = Resources/Art/Mobs sprite).</summary>
        public static Kit For(string look) => look switch
        {
            "grave_gnawer" => K(new Color(0.75f, 0.9f, 0.45f), "hollow_crawler", (Move.Slam, "Grave Quake"), (Move.Charge, "Gnawing Rush")),
            "mother_of_murmurs" => K(new Color(0.45f, 0.85f, 1f), "despair_wisp", (Move.Rain, "Weeping Rain"), (Move.Summon, "Call the Lost"), (Move.Wave, "Lament")),
            "echo_wyrm" => K(new Color(0.7f, 0.6f, 1f), null, (Move.Wave, "Echoing Roar"), (Move.Charge, "Coil Strike"), (Move.Slam, "Cave-in")),
            "the_jailer" => K(new Color(1f, 0.55f, 0.3f), "chainbound_ghoul", (Move.Charge, "Chain Rush"), (Move.Slam, "Shackle Quake"), (Move.Summon, "Release the Prisoners")),
            "eyeless_sovereign" => K(new Color(0.85f, 0.35f, 1f), "lidless_eye", (Move.Rain, "Gaze of the Blind"), (Move.Wave, "Crown of Whispers"), (Move.Summon, "Open Eyes")),
            "ashen_stag" => K(new Color(1f, 0.5f, 0.2f), null, (Move.Charge, "Antler Charge"), (Move.Rain, "Falling Embers"), (Move.Slam, "Ash Stomp")),
            "iron_marshal" => K(new Color(0.8f, 0.85f, 0.95f), null, (Move.Slam, "Hammerfall"), (Move.Summon, "Form Ranks"), (Move.Charge, "Cavalry Charge")),
            "ser_halvard" => K(new Color(1f, 0.85f, 0.4f), null, (Move.Charge, "Oathbound Lunge"), (Move.Wave, "Kingsguard Sweep"), (Move.Slam, "Shield Breaker")),
            "high_seer" => K(new Color(0.5f, 0.95f, 0.85f), null, (Move.Rain, "Stained Glass Storm"), (Move.Wave, "Prophecy"), (Move.Summon, "Visions")),
            _ => K(new Color(1f, 0.45f, 0.35f), null, (Move.Slam, "Quake"), (Move.Charge, "Rush"), (Move.Rain, "Downpour")),
        };

        static Kit K(Color c, string minion, params (Move m, string n)[] moves)
        {
            var k = new Kit { color = c, minion = minion, moves = new Move[moves.Length], names = new string[moves.Length] };
            for (int i = 0; i < moves.Length; i++) { k.moves[i] = moves[i].m; k.names[i] = moves[i].n; }
            return k;
        }

        /// <summary>Stretches every telegraph (tests and screenshots); 1 in the game.</summary>
        public static float TelegraphScale = 1f;

        public Kit kit;
        public string[] minionPool;
        Enemy enemy;
        Health hp;
        Rigidbody2D rb;
        SpriteRenderer body;
        float next;
        int last = -1;
        readonly List<Enemy> minions = new();

        /// <summary>The move in progress (null between moves); for tests.</summary>
        public string Current { get; private set; }

        void Start()
        {
            enemy = GetComponent<Enemy>();
            hp = enemy.Health;
            rb = GetComponent<Rigidbody2D>();
            body = transform.Find("Body").GetComponent<SpriteRenderer>();
            next = Time.time + 2f;
            hp.Died += () => { foreach (var m in minions) if (m != null) m.Health.TakeDamage(m.Health.max * 100f); };
        }

        Health Target => enemy.Target;
        bool TargetAlive => Target != null && !Target.IsDead;
        float Dmg => enemy.damage;
        float Dir => Mathf.Sign(Target.transform.position.x - transform.position.x);
        bool Grounded => enemy.Flying == false;

        void Update()
        {
            if (hp.IsDead || Current != null || !TargetAlive || Time.time < next) return;
            int i;
            do i = Random.Range(0, kit.moves.Length); while (kit.moves.Length > 1 && i == last);
            minions.RemoveAll(m => m == null);
            if (kit.moves[i] == Move.Summon && minions.Count > 0) i = (i + 1) % kit.moves.Length;
            if (kit.moves[i] == Move.Slam && !Grounded) i = (i + 1) % kit.moves.Length;
            last = i;
            StartCoroutine(Run(i));
        }

        /// <summary>Uses move i now (tests and the timer).</summary>
        public void Use(int i) { if (Current == null && !hp.IsDead) StartCoroutine(Run(i)); }

        IEnumerator Run(int i)
        {
            Current = kit.names[i];
            enemy.Scripted = true;
            rb.linearVelocity = new Vector2(0, rb.linearVelocity.y);
            UI.Hud.Toast($"<color=#{ColorUtility.ToHtmlStringRGB(kit.color)}>{kit.names[i]}</color>");
            IEnumerator move = kit.moves[i] switch
            {
                Move.Slam => Slam(),
                Move.Charge => Charge(),
                Move.Rain => Rain(),
                Move.Wave => Wave(),
                _ => Summon(),
            };
            yield return move;
            glow = null;
            enemy.Scripted = false;
            Current = null;
            bool enraged = hp.Current < hp.max * 0.5f;
            next = Time.time + (enraged ? Random.Range(Balance.BossMoveRageMin, Balance.BossMoveRageMax) : Random.Range(Balance.BossMoveMin, Balance.BossMoveMax));
        }

        /// <summary>The boss glows in its colour for `time` seconds (the telegraph).</summary>
        IEnumerator Glow(float time)
        {
            time *= TelegraphScale * Balance.BossTelegraph;
            for (float t = 0; t < time; t += Time.deltaTime)
            {
                if (hp.IsDead) yield break;
                float k = 0.5f + 0.5f * Mathf.Sin(t * 18f);
                glow = Color.Lerp(Color.white, kit.color, 0.35f + 0.45f * k);
                rb.linearVelocity = new Vector2(0, rb.linearVelocity.y);
                yield return null;
            }
            glow = null;
        }

        Color? glow;
        // Enemy.LateUpdate paints the body (hit flash, wind-up) every frame; the telegraph tint goes on after it.
        void LateUpdate() { if (glow.HasValue && !hp.IsDead) body.color = glow.Value; }

        /// <summary>A flat marker on the floor from x0 to x1 that pulses until destroyed.</summary>
        SpriteRenderer FloorMark(float x0, float x1, float height = 0.5f)
        {
            // A glowing band on the floor with a bright rim on top; drawn over the floor art, under the characters.
            var go = new GameObject("Telegraph");
            go.transform.position = new Vector3((x0 + x1) / 2f, Arena.GroundY + height / 2f, 0);
            go.transform.localScale = new Vector3(Mathf.Abs(x1 - x0), height, 1);
            var sr = SpriteFactory.AddRenderer(go, SpriteFactory.Square, new Color(kit.color.r, kit.color.g, kit.color.b, 0.45f), 8);
            go.AddComponent<Pulse>().baseColor = sr.color;
            var rim = new GameObject("Rim");
            rim.transform.SetParent(go.transform, false);
            rim.transform.localPosition = new Vector3(0, 0.5f, 0);
            rim.transform.localScale = new Vector3(1, 0.12f / height, 1);
            var rs = SpriteFactory.AddRenderer(rim, SpriteFactory.Square, Color.Lerp(kit.color, Color.white, 0.5f), 9);
            rim.AddComponent<Pulse>().baseColor = rs.color;
            return sr;
        }

        void Burst(Vector2 p, float size, int count = 6)
        {
            for (int k = 0; k < count; k++)
                FadeAndDie.Spawn(SpriteFactory.Square, new Color(kit.color.r, kit.color.g, kit.color.b, 0.9f),
                    p + new Vector2(Random.Range(-size, size), Random.Range(0f, size)), 45f, 0.18f, 0.5f, 0.2f, 18);
            FadeAndDie.Spawn(SpriteFactory.Ring, new Color(kit.color.r, kit.color.g, kit.color.b, 0.8f), p, 0, size * 0.6f, 0.35f, 2f, 18);
        }

        bool HeroOnFloor => TargetAlive && Target.transform.position.y - 0.9f - Arena.GroundY < 1.2f;

        // ------------------------------------------------------------------ the moves

        IEnumerator Slam()
        {
            const float radius = 3.6f;
            float x = transform.position.x;
            var mark = FloorMark(x - radius, x + radius);
            yield return Glow(1.0f);
            Destroy(mark.gameObject);
            if (hp.IsDead) yield break;
            GameFeel.Shake(0.35f, 0.35f);
            for (float d = -radius; d <= radius; d += 1.2f) Burst(new Vector2(x + d, Arena.GroundY + 0.2f), 0.6f, 3);
            if (TargetAlive && Mathf.Abs(Target.transform.position.x - x) < radius && HeroOnFloor) Target.TakeDamage(Dmg * 1.5f, true);
            yield return new WaitForSeconds(0.5f);
        }

        IEnumerator Charge()
        {
            float dir = Dir;
            float x0 = transform.position.x;
            float x1 = dir > 0 ? Arena.MaxX - 1.2f : Arena.MinX + 1.2f;
            var mark = FloorMark(x0, x1, 0.3f);
            yield return Glow(0.8f);
            Destroy(mark.gameObject);
            bool hit = false;
            float t = 0;
            while (!hp.IsDead && t < 2f && (x1 - transform.position.x) * dir > 0.3f)
            {
                t += Time.fixedDeltaTime;
                rb.linearVelocity = new Vector2(dir * 13f, rb.linearVelocity.y);
                if ((int)(t * 30) % 3 == 0) FadeAndDie.Spawn(SpriteFactory.Circle, new Color(kit.color.r, kit.color.g, kit.color.b, 0.5f), (Vector2)transform.position + Vector2.down * 0.5f, 0, 0.5f, 0.3f, 0.2f, 4);
                if (!hit && TargetAlive && Mathf.Abs(Target.transform.position.x - transform.position.x) < 1.5f
                    && Mathf.Abs(Target.transform.position.y - transform.position.y) < 2.2f)
                {
                    hit = true;
                    Target.TakeDamage(Dmg * 1.3f, true);
                    GameFeel.Shake(0.25f, 0.25f);
                }
                yield return new WaitForFixedUpdate();
            }
            rb.linearVelocity = new Vector2(0, rb.linearVelocity.y);
            GameFeel.Shake(0.2f, 0.2f);
            yield return new WaitForSeconds(0.6f);   // winded: the opening to punish
        }

        IEnumerator Rain()
        {
            int n = hp.Current < hp.max * 0.5f ? 5 : 3;
            var xs = new List<float>();
            float hx = Target.transform.position.x;
            for (int k = 0; k < n; k++) xs.Add(Arena.ClampX(hx + (k - (n - 1) / 2f) * 2.4f + Random.Range(-0.4f, 0.4f), 1f));
            var marks = new List<SpriteRenderer>();
            foreach (var x in xs) marks.Add(FloorMark(x - 0.9f, x + 0.9f));
            yield return Glow(1.1f);
            foreach (var m in marks) Destroy(m.gameObject);
            if (hp.IsDead) yield break;
            foreach (var x in xs)
            {
                var beam = new GameObject("Strike");
                beam.transform.position = new Vector3(x, Arena.GroundY + 5f, 0);
                beam.transform.localScale = new Vector3(1.4f, 10f, 1);
                SpriteFactory.AddRenderer(beam, SpriteFactory.Square, new Color(kit.color.r, kit.color.g, kit.color.b, 0.55f), 19);
                beam.AddComponent<FadeOut>().life = 0.35f;
                Burst(new Vector2(x, Arena.GroundY + 0.2f), 0.7f, 4);
                if (TargetAlive && Mathf.Abs(Target.transform.position.x - x) < 0.95f) Target.TakeDamage(Dmg * 1.2f, true);
            }
            GameFeel.Shake(0.2f, 0.25f);
            yield return new WaitForSeconds(0.4f);
        }

        IEnumerator Wave()
        {
            float dir = Dir;
            yield return Glow(0.7f);
            if (hp.IsDead) yield break;
            var go = new GameObject("Boss Wave");
            go.transform.position = new Vector3(transform.position.x + dir * 1.2f, Arena.GroundY + 0.6f, 0);
            go.transform.localScale = new Vector3(0.8f, 1.2f, 1);
            SpriteFactory.AddRenderer(go, SpriteFactory.Circle, new Color(kit.color.r, kit.color.g, kit.color.b, 0.85f), 18);
            var w = go.AddComponent<BossWave>();
            w.target = Target;
            w.velocity = dir * 8.5f;
            w.damage = Dmg * 1.2f;
            w.color = kit.color;
            yield return new WaitForSeconds(0.4f);
        }

        IEnumerator Summon()
        {
            yield return Glow(0.9f);
            if (hp.IsDead) yield break;
            string look = kit.minion ?? (minionPool != null && minionPool.Length > 0 ? minionPool[Random.Range(0, minionPool.Length)] : null);
            if (look == null) yield break;
            foreach (float side in new[] { -2.5f, 2.5f })
            {
                float x = Arena.ClampX(transform.position.x + side, 1f);
                Burst(new Vector2(x, Arena.GroundY + 0.5f), 0.8f);
                bool fly = StageTheme.Flies(look);
                var m = Enemy.Create(EnemyKind.Grunt, new Vector2(x, Arena.GroundY + (fly ? 3f : 1.5f)), Target, look, fly);
                m.ApplyTier(enemy.Tier);
                m.aggroRange = 999f;
                minions.Add(m);
            }
            yield return new WaitForSeconds(0.4f);
        }
    }

    /// <summary>A telegraph mark breathing in its colour.</summary>
    public class Pulse : MonoBehaviour
    {
        public Color baseColor;
        SpriteRenderer sr;
        float t;
        void Start() => sr = GetComponent<SpriteRenderer>();
        void Update()
        {
            t += Time.deltaTime;
            sr.color = new Color(baseColor.r, baseColor.g, baseColor.b, baseColor.a * (0.6f + 0.6f * Mathf.Abs(Mathf.Sin(t * 9f))));
        }
    }

    /// <summary>Fades a sprite out over `life` seconds, then removes it.</summary>
    public class FadeOut : MonoBehaviour
    {
        public float life = 0.3f;
        SpriteRenderer sr;
        float t;
        Color c;
        void Start() { sr = GetComponent<SpriteRenderer>(); c = sr.color; }
        void Update()
        {
            t += Time.deltaTime;
            sr.color = new Color(c.r, c.g, c.b, c.a * (1f - t / life));
            if (t >= life) Destroy(gameObject);
        }
    }

    /// <summary>A boss's wave along the floor: hurts once unless jumped over, gone at the arena edge.</summary>
    public class BossWave : MonoBehaviour
    {
        public Health target;
        public float velocity, damage;
        public Color color;
        float life = 3f, fx;
        bool hit;

        void Update()
        {
            transform.position += new Vector3(velocity * Time.deltaTime, 0, 0);
            life -= Time.deltaTime;
            float x = transform.position.x;
            if (life <= 0 || x < Arena.MinX - 0.5f || x > Arena.MaxX + 0.5f) { Destroy(gameObject); return; }
            if ((fx -= Time.deltaTime) <= 0)
            {
                fx = 0.05f;
                FadeAndDie.Spawn(SpriteFactory.Square, new Color(color.r, color.g, color.b, 0.6f), (Vector2)transform.position + new Vector2(Random.Range(-0.3f, 0.3f), Random.Range(-0.5f, 0.5f)), 45f, 0.15f, 0.4f, 0.1f, 17);
            }
            if (hit || target == null || target.IsDead) return;
            var p = target.transform.position;
            if (Mathf.Abs(p.x - x) < 0.7f && p.y - 0.9f - Arena.GroundY < 1.3f)
            {
                hit = true;
                target.TakeDamage(damage, true);
            }
        }
    }
}
