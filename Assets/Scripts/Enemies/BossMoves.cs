using System.Collections;
using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using Uncrowned.Player;
using UnityEngine;

namespace Uncrowned.Enemies
{
    /// <summary>
    /// Signature moves of the zone bosses (all but King Aurelian, who has KingBoss); the list is Docs/BossAttacks.md.
    /// Between its plain swings a boss stops every few seconds (Balance.BossMove*, more often below half health) and uses
    /// a move that fits the distance: melee moves while the hero is close (Balance.BossNear), ranged ones while he is far
    /// (Balance.BossFar), any in between; a hero who keeps away for Balance.BossKiteTime gets a ranged move at once.
    /// Every move is telegraphed: the boss glows in its colour, the floor shows where it will land, the name appears.
    /// Damage is the boss's swing times Balance.BossHit*; dodged moves are the skill check, so the 30-45 s fight of the
    /// balance model stays (Tools/balance_sim.py) while a careless hero takes about twice the damage.
    /// </summary>
    [DefaultExecutionOrder(100)]   // after Enemy, whose LateUpdate paints the body
    public class BossMoves : MonoBehaviour
    {
        public enum Move
        {
            Slam, Charge, Rain, Wave, Summon,
            BoneSpit, Burrow, Maw, Snare, Flurry, Embrace, SoundLance, CaveIn, Coil, Shriek, Hook, Grates, Flail, Shackle,
            StolenGaze, Grasp, Crown, FireCharge, Toss, Volley, Lunge, Standard, HalfLunge, Arc, Guard, Prophecy, Halo, Blink,
        }

        /// <summary>When a move can be used: hero close, hero far, or any time.</summary>
        public enum Reach { Near, Far, Any }

        public struct Kit
        {
            public Move[] moves;
            public string[] names;
            public Reach[] reach;
            public Color color;
            public string minion;
            /// <summary>Said once at half health.</summary>
            public string halfLine;
            /// <summary>Below half health: no more summons and no guard (the Marshal and Halvard recognise the prince).</summary>
            public bool softAtHalf;
            /// <summary>Below half health ash falls and dims the view (the Ashen Stag).</summary>
            public bool ashAtHalf;
        }

        const Reach N = Reach.Near, F = Reach.Far, A = Reach.Any;

        /// <summary>Each boss's moves and their names (look = Resources/Art/Mobs sprite).</summary>
        public static Kit For(string look) => look switch
        {
            "grave_gnawer" => K(new Color(0.75f, 0.9f, 0.45f), "hollow_crawler",
                (Move.BoneSpit, "Bone Spit", F), (Move.Burrow, "Burrow", F), (Move.Maw, "Gnawing Maw", N), (Move.Slam, "Grave Quake", N)),
            "mother_of_murmurs" => K(new Color(0.45f, 0.85f, 1f), "despair_wisp",
                (Move.Rain, "Weeping Rain", F), (Move.Snare, "Silk Snare", F), (Move.Flurry, "Leg Flurry", N), (Move.Embrace, "Embrace of Sorrow", N), (Move.Summon, "Call the Lost", A)),
            "echo_wyrm" => K(new Color(0.7f, 0.6f, 1f), null,
                (Move.SoundLance, "Sound Lance", F), (Move.CaveIn, "Cave-in", F), (Move.Coil, "Coil Strike", N), (Move.Shriek, "Deafening Shriek", N)),
            "the_jailer" => K(new Color(1f, 0.55f, 0.3f), "chainbound_ghoul",
                (Move.Hook, "Hook and Chain", F), (Move.Grates, "Falling Grates", F), (Move.Flail, "Hook Flail", N), (Move.Shackle, "Shackle Quake", N), (Move.Summon, "Release the Prisoners", A)),
            "eyeless_sovereign" => K(new Color(0.85f, 0.35f, 1f), "lidless_eye",
                (Move.StolenGaze, "Stolen Gaze", F), (Move.Rain, "Gaze of the Blind", F), (Move.Grasp, "Grasp of the Blind", N), (Move.Crown, "Crown of Whispers", N), (Move.Summon, "Open Eyes", A)),
            "ashen_stag" => Half(K(new Color(1f, 0.5f, 0.2f), null,
                (Move.FireCharge, "Antler Charge", F), (Move.Rain, "Falling Embers", F), (Move.Toss, "Antler Toss", N), (Move.Slam, "Ash Stomp", N)), null, false, true),
            "iron_marshal" => Half(K(new Color(0.8f, 0.85f, 0.95f), "hollow_legionnaire",
                (Move.Volley, "Garrison Volley", F), (Move.Charge, "Cavalry Charge", F), (Move.Lunge, "Banner Lunge", N), (Move.Standard, "Planted Standard", N), (Move.Summon, "Form Ranks", A)),
                "Your Highness... you came back?", true, false),
            "ser_halvard" => Half(K(new Color(1f, 0.85f, 0.4f), null,
                (Move.HalfLunge, "Oathbound Lunge", F), (Move.Wave, "Kingsguard Sweep", F), (Move.Arc, "Executioner's Arc", N), (Move.Guard, "Guard Stance", N)),
                "Do you not know me, my prince?", true, false),
            "high_seer" => K(new Color(0.5f, 0.95f, 0.85f), "watcher_sigil",
                (Move.Rain, "Stained Glass Storm", F), (Move.Prophecy, "Prophecy", F), (Move.Halo, "Radiant Halo", N), (Move.Blink, "Blink", N), (Move.Summon, "Visions", A)),
            _ => K(new Color(1f, 0.45f, 0.35f), null, (Move.Slam, "Quake", N), (Move.Charge, "Rush", F), (Move.Rain, "Downpour", F)),
        };

        static Kit K(Color c, string minion, params (Move m, string n, Reach r)[] moves)
        {
            var k = new Kit { color = c, minion = minion, moves = new Move[moves.Length], names = new string[moves.Length], reach = new Reach[moves.Length] };
            for (int i = 0; i < moves.Length; i++) { k.moves[i] = moves[i].m; k.names[i] = moves[i].n; k.reach[i] = moves[i].r; }
            return k;
        }

        static Kit Half(Kit k, string line, bool soft, bool ash) { k.halfLine = line; k.softAtHalf = soft; k.ashAtHalf = ash; return k; }

        /// <summary>Stretches every telegraph (tests and screenshots); 1 in the game.</summary>
        public static float TelegraphScale = 1f;

        public Kit kit;
        public string[] minionPool;
        Enemy enemy;
        BossAnimator anim;   // null for a boss without drawn frames
        Health hp;
        Rigidbody2D rb;
        SpriteRenderer body, veil;
        float next, farFor, stepT;
        float[] ready;
        int last = -1;
        bool halved;
        readonly List<Enemy> minions = new();
        readonly List<int> pool = new();
        readonly List<float> steps = new();   // where the hero last stood on the floor (Cave-in)

        /// <summary>The move in progress (null between moves); for tests.</summary>
        public string Current { get; private set; }

        void Start()
        {
            enemy = GetComponent<Enemy>();
            anim = GetComponent<BossAnimator>();
            hp = enemy.Health;
            rb = GetComponent<Rigidbody2D>();
            body = transform.Find("Body").GetComponent<SpriteRenderer>();
            ready = new float[kit.moves.Length];
            next = Time.time + 2f;
            hp.Died += () =>
            {
                foreach (var m in minions) if (m != null) m.Health.TakeDamage(m.Health.max * 100f);
                if (veil != null) Destroy(veil.gameObject);
            };
        }

        void OnDestroy()
        {
            if (veil != null) Destroy(veil.gameObject);
            foreach (var g in leftovers) if (g != null) Destroy(g);
        }

        Health Target => enemy.Target;
        bool TargetAlive => Target != null && !Target.IsDead;
        float Dmg => enemy.damage;
        float X => transform.position.x;
        float Hx => Target.transform.position.x;
        float Dir => Mathf.Sign(Hx - X);
        bool Below50 => hp.Current < hp.max * 0.5f;
        HeroStatus Status => Target.GetComponent<HeroStatus>();
        PlayerController Pc => Target.GetComponent<PlayerController>();

        void Update()
        {
            if (hp.IsDead || !TargetAlive) return;
            if (Below50 && !halved)
            {
                halved = true;
                if (kit.halfLine != null) UI.Hud.Toast($"<color=#{ColorUtility.ToHtmlStringRGB(kit.color)}>{kit.halfLine}</color>");
                if (kit.ashAtHalf) veil = HeroStatus.Veil(new Color(0.5f, 0.46f, 0.44f, 0.3f));
            }
            if ((stepT -= Time.deltaTime) <= 0 && HeroOnFloor)
            {
                stepT = 0.4f;
                steps.Add(Hx);
                if (steps.Count > 4) steps.RemoveAt(0);
            }
            if (Current != null) return;

            float dist = Mathf.Abs(Hx - X);
            farFor = dist >= Balance.BossFar ? farFor + Time.deltaTime : 0f;
            bool kite = farFor >= Balance.BossKiteTime;
            if (Time.time < next && !kite) return;
            int i = Pick(dist, kite);
            if (i < 0) return;
            farFor = 0;
            StartCoroutine(Run(i));
        }

        /// <summary>A move that fits the distance and is off cooldown, not the last one if there is a choice; -1 if none.</summary>
        int Pick(float dist, bool farOnly)
        {
            minions.RemoveAll(m => m == null);
            pool.Clear();
            for (int k = 0; k < kit.moves.Length; k++)
            {
                var r = kit.reach[k];
                var m = kit.moves[k];
                if (Time.time < ready[k]) continue;
                if (farOnly ? r != Reach.Far : r == Reach.Near && dist >= Balance.BossFar || r == Reach.Far && dist <= Balance.BossNear) continue;
                if (m == Move.Summon && (minions.Count > 0 || kit.softAtHalf && Below50)) continue;
                if (m == Move.Guard && kit.softAtHalf && Below50) continue;
                pool.Add(k);
            }
            if (pool.Count > 1) pool.Remove(last);
            return pool.Count == 0 ? -1 : pool[Random.Range(0, pool.Count)];
        }

        /// <summary>Uses move i now (tests and the timer).</summary>
        public void Use(int i) { if (Current == null && !hp.IsDead) StartCoroutine(Run(i)); }

        IEnumerator Run(int i)
        {
            enemy.Scripted = true;
            rb.linearVelocity = new Vector2(0, rb.linearVelocity.y);
            yield return Do(i);
            anim?.Release();   // a move that ended without its glow running out still finishes its frames
            glow = null;
            body.enabled = true;
            enemy.Scripted = false;
            Current = null;
            next = Time.time + (Below50 ? Random.Range(Balance.BossMoveRageMin, Balance.BossMoveRageMax) : Random.Range(Balance.BossMoveMin, Balance.BossMoveMax));
        }

        IEnumerator Do(int i)
        {
            Current = kit.names[i];
            last = i;
            ready[i] = Time.time + Balance.BossMoveCooldown;
            UI.Hud.Toast($"<color=#{ColorUtility.ToHtmlStringRGB(kit.color)}>{kit.names[i]}</color>");
            anim?.PlayMove(kit.moves[i]);   // wind-up frames, held through the glow below
            float L = Balance.BossHitLight, M = Balance.BossHitMid, H = Balance.BossHitHeavy;
            return kit.moves[i] switch
            {
                Move.Slam => Ring(3.6f, H, 1f, true),
                Move.Charge => Dash(Wall, M, 0.8f, false),
                Move.FireCharge => Dash(Wall, M, 0.8f, true),
                Move.HalfLunge => Dash(Arena.ClampX(X + Dir * (Arena.MaxX - Arena.MinX) / 2f, 1.2f), M, 0.7f, false),
                Move.Rain => Strikes(Around(Below50 ? 5 : 3, 2.4f), 0.9f, L, 1.1f),
                Move.Wave or Move.SoundLance => Shot(8.5f, L, 0.7f),
                Move.Summon => Summon(),
                Move.BoneSpit => Bones(Around(3, 1.8f), 0.9f, L, 1f),
                Move.Burrow => Burrow(),
                Move.Maw => Maw(),
                Move.Snare => Shot(9f, L, 0.7f, () => Status?.Root(Balance.BossRootTime)),
                Move.Flurry => Twice(() => Front(0.5f, 3.2f, L, 0.6f, false)),
                Move.Embrace => Front(0.3f, 2.8f, M, 0.8f, true, () => hp.Heal(hp.max * Balance.BossEmbraceHeal)),
                Move.CaveIn => Strikes(CaveSpots(), 0.8f, M, 1f),
                Move.Coil => Coil(),
                Move.Shriek => Ring(4f, L, 0.9f, true, () => Status?.Root(Balance.BossStunTime)),
                Move.Hook => Shot(16f, L, 0.8f, Drag, line: true),
                Move.Grates => Strikes(Grates(), 0.5f, M, 1.1f),
                Move.Flail => Flail(),
                Move.Shackle => Ring(3.6f, H, 1f, true, () => Status?.Slow(Balance.BossSlow, Balance.BossSlowTime)),
                Move.StolenGaze => Strikes(new List<float> { Hx, Arena.ClampX(Hx + Random.Range(2.5f, 4f), 1f), Arena.ClampX(Hx - Random.Range(2.5f, 4f), 1f) }, 0.6f, M, 1f),
                Move.Grasp => Front(0.5f, 3.5f, M, 0.9f, true, () => Status?.Blind(Balance.BossBlindTime)),
                Move.Crown => Ring(3.6f, L, 0.9f, false, () => Shove(new Vector2(Mathf.Sign(Hx - X) * 12f, 4f), 0.25f)),
                Move.Toss => Front(0.3f, 3f, M, 0.8f, false, () => Shove(new Vector2(Dir * 2f, 15f), 0.15f)),
                Move.Volley => Strikes(Scatter(Below50 ? 6 : 4, 5f), 0.8f, L, 1.1f),
                Move.Lunge => Front(0.5f, 5f, H, 0.9f, true),
                Move.Standard => Ring(4f, M, 1f, true),
                Move.Arc => Front(0f, 4.2f, H, 1.2f, false),
                Move.Guard => Guard(),
                Move.Prophecy => Strikes(new List<float> { Arena.ClampX(Hx + Target.GetComponent<Rigidbody2D>().linearVelocity.x, 1f) }, 1.3f, H, 1f),
                Move.Halo => Ring(3.6f, M, 0.9f, false),
                _ => Blink(),
            };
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
            anim?.Release();   // the strike frames play as the move lands
        }

        Color? glow;
        // Enemy.LateUpdate paints the body (hit flash, wind-up) every frame; the telegraph tint goes on after it.
        void LateUpdate() { if (glow.HasValue && !hp.IsDead) body.color = glow.Value; }

        /// <summary>A flat marker on the floor from x0 to x1 that pulses until destroyed.</summary>
        SpriteRenderer FloorMark(float x0, float x1, float height = 0.5f) => Mine(FloorMark(x0, x1, height, kit.color));

        // Telegraphs and mounds of the move in progress. A dead boss is destroyed at once, which stops its coroutines
        // before they clean up, so OnDestroy removes whatever is left.
        readonly List<GameObject> leftovers = new();
        SpriteRenderer Mine(SpriteRenderer sr) { leftovers.RemoveAll(g => g == null); leftovers.Add(sr.gameObject); return sr; }

        static SpriteRenderer FloorMark(float x0, float x1, float height, Color color)
        {
            // A glowing band on the floor with a bright rim on top; drawn over the floor art, under the characters.
            var go = new GameObject("Telegraph");
            go.transform.position = new Vector3((x0 + x1) / 2f, Arena.GroundY + height / 2f, 0);
            go.transform.localScale = new Vector3(Mathf.Abs(x1 - x0), height, 1);
            var sr = SpriteFactory.AddRenderer(go, SpriteFactory.Square, new Color(color.r, color.g, color.b, 0.45f), 8);
            go.AddComponent<Pulse>().baseColor = sr.color;
            var rim = new GameObject("Rim");
            rim.transform.SetParent(go.transform, false);
            rim.transform.localPosition = new Vector3(0, 0.5f, 0);
            rim.transform.localScale = new Vector3(1, 0.12f / height, 1);
            var rs = SpriteFactory.AddRenderer(rim, SpriteFactory.Square, Color.Lerp(color, Color.white, 0.5f), 9);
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
        float Wall => Dir > 0 ? Arena.MaxX - 1.2f : Arena.MinX + 1.2f;

        /// <summary>Hurts the hero if he stands between x0 and x1 (and on the floor, if a jump clears it); bursts along the span.</summary>
        void Hit(float x0, float x1, float mult, bool jumpable, System.Action onHit = null)
        {
            if (x0 > x1) (x0, x1) = (x1, x0);
            GameFeel.Shake(0.3f, 0.3f);
            for (float x = x0; x <= x1 + 0.01f; x += 1.2f) Burst(new Vector2(x, Arena.GroundY + 0.2f), 0.6f, 3);
            if (!TargetAlive) return;
            float hx = Hx, feet = Target.transform.position.y - 0.9f - Arena.GroundY;
            if (hx < x0 - 0.3f || hx > x1 + 0.3f || feet > (jumpable ? 1.2f : 3.5f)) return;
            Target.TakeDamage(Dmg * mult, true);
            onHit?.Invoke();
        }

        /// <summary>Marks x0..x1 on the floor, glows, then hits it.</summary>
        IEnumerator Area(float x0, float x1, float mult, float telegraph, bool jumpable, System.Action onHit = null)
        {
            var mark = FloorMark(x0, x1);
            yield return Glow(telegraph);
            Destroy(mark.gameObject);
            if (hp.IsDead) yield break;
            Hit(x0, x1, mult, jumpable, onHit);
            yield return new WaitForSeconds(0.45f);
        }

        IEnumerator Ring(float r, float mult, float telegraph, bool jumpable, System.Action onHit = null) => Area(X - r, X + r, mult, telegraph, jumpable, onHit);

        IEnumerator Front(float from, float to, float mult, float telegraph, bool jumpable, System.Action onHit = null)
        {
            float d = Dir;
            return Area(X + d * from, X + d * to, mult, telegraph, jumpable, onHit);
        }

        IEnumerator Twice(System.Func<IEnumerator> move) { yield return move(); yield return move(); }

        /// <summary>Marks on the floor, then a strike from above on each (one hit at most).</summary>
        IEnumerator Strikes(List<float> xs, float half, float mult, float telegraph)
        {
            var marks = new List<SpriteRenderer>();
            foreach (var x in xs) marks.Add(FloorMark(x - half, x + half));
            yield return Glow(telegraph);
            foreach (var m in marks) Destroy(m.gameObject);
            if (hp.IsDead) yield break;
            bool hit = false;
            foreach (var x in xs)
            {
                var beam = new GameObject("Strike");
                beam.transform.position = new Vector3(x, Arena.GroundY + 5f, 0);
                beam.transform.localScale = new Vector3(half * 1.6f, 10f, 1);
                SpriteFactory.AddRenderer(beam, SpriteFactory.Square, new Color(kit.color.r, kit.color.g, kit.color.b, 0.55f), 19);
                beam.AddComponent<FadeOut>().life = 0.35f;
                Burst(new Vector2(x, Arena.GroundY + 0.2f), 0.7f, 4);
                if (!hit && TargetAlive && Mathf.Abs(Hx - x) < half + 0.05f) { hit = true; Target.TakeDamage(Dmg * mult, true); }
            }
            GameFeel.Shake(0.2f, 0.25f);
            yield return new WaitForSeconds(0.4f);
        }

        /// <summary>Grave Gnawer's Bone Spit: marks on the floor, then she retches bones up that fly in an arc from her
        /// maw, each to its mark; each bone hurts where it lands (three on him are three hits), and its mark goes with it.</summary>
        IEnumerator Bones(List<float> xs, float half, float mult, float telegraph)
        {
            var marks = new List<SpriteRenderer>();
            foreach (var x in xs) marks.Add(FloorMark(x - half, x + half));
            yield return Glow(telegraph);
            if (hp.IsDead) yield break;
            var art = ArtKit.Sprite("Bosses/GraveGnawer/fx/bone");
            float face = body.flipX ? 1f : -1f;                       // sprites face left
            var mouth = new Vector2(X + face * 2.2f, Arena.GroundY + 2.2f);
            const float Flight = 0.75f, Gap = 0.12f, Arc = 3.5f;
            var bones = new List<Transform>();
            for (int k = 0; k < xs.Count; k++)
            {
                var go = new GameObject("Bone");
                leftovers.Add(go);
                go.transform.position = mouth;
                var pic = new GameObject("Picture");                  // the sprite pivots at its bottom: centre it to spin
                pic.transform.SetParent(go.transform, false);
                pic.transform.localPosition = new Vector3(0, -5.5f / ArtKit.PPU, 0);
                SpriteFactory.AddRenderer(pic, art, Color.white, 19);
                bones.Add(go.transform);
            }
            int left = xs.Count;
            for (float t = 0; left > 0; t += Time.deltaTime)
            {
                if (hp.IsDead)   // she died with bones in the air: they are gone, and hurt no one
                {
                    foreach (var b in bones) if (b != null) Destroy(b.gameObject);
                    foreach (var m in marks) if (m != null) Destroy(m.gameObject);
                    yield break;
                }
                for (int k = 0; k < xs.Count; k++)
                {
                    if (bones[k] == null) continue;
                    float u = Mathf.Clamp01((t - k * Gap) / Flight);
                    if (u <= 0) continue;
                    var to = new Vector2(xs[k], Arena.GroundY + 0.15f);
                    var p = Vector2.Lerp(mouth, to, u) + Vector2.up * (Arc * 4f * u * (1 - u));
                    bones[k].position = p;
                    bones[k].rotation = Quaternion.Euler(0, 0, -face * 540f * u);
                    if (u < 1) continue;
                    Destroy(bones[k].gameObject);
                    bones[k] = null;
                    left--;
                    if (marks[k] != null) Destroy(marks[k].gameObject);
                    Burst(to + Vector2.up * 0.05f, 0.5f, 3);
                    GameFeel.Shake(0.08f, 0.1f);
                    if (TargetAlive && Mathf.Abs(Hx - xs[k]) < half + 0.05f) Target.TakeDamage(Dmg * mult, true);   // every bone that lands on him hurts
                }
                yield return null;
            }
            yield return new WaitForSeconds(0.3f);
        }

        List<float> Around(int n, float gap)
        {
            var xs = new List<float>();
            float hx = Hx;
            for (int k = 0; k < n; k++) xs.Add(Arena.ClampX(hx + (k - (n - 1) / 2f) * gap + Random.Range(-0.4f, 0.4f), 1f));
            return xs;
        }

        List<float> Scatter(int n, float spread)
        {
            var xs = new List<float>();
            for (int k = 0; k < n; k++) xs.Add(Arena.ClampX(Hx + Random.Range(-spread, spread), 1f));
            return xs;
        }

        List<float> CaveSpots()
        {
            var xs = new List<float>(steps) { Hx };
            xs.Sort();
            for (int k = xs.Count - 1; k > 0; k--) if (xs[k] - xs[k - 1] < 1.6f) xs.RemoveAt(k);
            return xs;
        }

        /// <summary>A row of bars around the hero, 1 wide, with gaps of 1.2 to stand in.</summary>
        List<float> Grates()
        {
            var xs = new List<float>();
            float x0 = Hx - 6.6f + Random.Range(0f, 2.2f);
            for (float x = x0; x < Hx + 6.6f; x += 2.2f) if (x > Arena.MinX + 0.5f && x < Arena.MaxX - 0.5f) xs.Add(x);
            return xs;
        }

        /// <summary>Something along the floor at the hero (a wave, a web, a hook): jump it.</summary>
        IEnumerator Shot(float speed, float mult, float telegraph, System.Action onHit = null, bool line = false)
        {
            float dir = Dir;
            var mark = line ? FloorMark(X, Hx, 0.2f) : null;
            yield return Glow(telegraph);
            if (mark != null) Destroy(mark.gameObject);
            if (hp.IsDead) yield break;
            var go = new GameObject("Boss Wave");
            go.transform.position = new Vector3(X + dir * 1.2f, Arena.GroundY + 0.6f, 0);
            go.transform.localScale = new Vector3(0.8f, 1.2f, 1);
            SpriteFactory.AddRenderer(go, SpriteFactory.Circle, new Color(kit.color.r, kit.color.g, kit.color.b, 0.85f), 18);
            var w = go.AddComponent<BossWave>();
            w.target = Target;
            w.velocity = dir * speed;
            w.damage = Dmg * mult;
            w.color = kit.color;
            w.onHit = onHit;
            yield return new WaitForSeconds(0.4f);
        }

        /// <summary>Rushes from here to x1 along a marked line; a burning strip stays behind if `fire`.</summary>
        IEnumerator Dash(float x1, float mult, float telegraph, bool fire)
        {
            float x0 = X, dir = Mathf.Sign(x1 - x0);
            var mark = FloorMark(x0, x1, 0.3f);
            yield return Glow(telegraph);
            Destroy(mark.gameObject);
            anim?.Loop("charge_loop");
            bool hit = false;
            float t = 0;
            while (!hp.IsDead && t < 2f && (x1 - X) * dir > 0.3f)
            {
                t += Time.fixedDeltaTime;
                rb.linearVelocity = new Vector2(dir * 13f, rb.linearVelocity.y);
                if ((int)(t * 30) % 3 == 0) FadeAndDie.Spawn(SpriteFactory.Circle, new Color(kit.color.r, kit.color.g, kit.color.b, 0.5f), (Vector2)transform.position + Vector2.down * 0.5f, 0, 0.5f, 0.3f, 0.2f, 4);
                if (!hit && TargetAlive && Mathf.Abs(Hx - X) < 1.5f && Mathf.Abs(Target.transform.position.y - transform.position.y) < 2.2f)
                {
                    hit = true;
                    Target.TakeDamage(Dmg * mult, true);
                    GameFeel.Shake(0.25f, 0.25f);
                }
                yield return new WaitForFixedUpdate();
            }
            rb.linearVelocity = new Vector2(0, rb.linearVelocity.y);
            GameFeel.Shake(0.2f, 0.2f);
            anim?.Play("charge_stop");
            if (fire && !hp.IsDead)
            {
                var strip = FloorMark(x0, X, 0.3f, new Color(1f, 0.45f, 0.1f)).gameObject.AddComponent<FireStrip>();
                strip.x0 = Mathf.Min(x0, X); strip.x1 = Mathf.Max(x0, X); strip.target = Target; strip.dps = Dmg * Balance.BossFireDps;
            }
            yield return new WaitForSeconds(0.6f);   // winded: the opening to punish
        }

        IEnumerator Summon()
        {
            yield return Glow(0.9f);
            if (hp.IsDead) yield break;
            string look = kit.minion ?? (minionPool != null && minionPool.Length > 0 ? minionPool[Random.Range(0, minionPool.Length)] : null);
            if (look == null) yield break;
            foreach (float side in new[] { -2.5f, 2.5f })
            {
                float x = Arena.ClampX(X + side, 1f);
                Burst(new Vector2(x, Arena.GroundY + 0.5f), 0.8f);
                bool fly = StageTheme.Flies(look);
                var m = Enemy.Create(EnemyKind.Grunt, new Vector2(x, Arena.GroundY + (fly ? 3f : 1.5f)), Target, look, fly);
                m.ApplyTier(enemy.Tier);
                m.aggroRange = 999f;
                minions.Add(m);
            }
            yield return new WaitForSeconds(0.4f);
        }

        // ------------------------------------------------------------------ one-boss moves

        /// <summary>Grave Gnawer: under the floor (untouchable), a mound crawls to the hero, stops, then he bursts out there.</summary>
        IEnumerator Burrow()
        {
            yield return Glow(0.5f);
            if (hp.IsDead) yield break;
            // A boss with frames dives into the floor first (the rest of its 'burrow' frames), then goes under.
            for (float t = 0; anim != null && anim.Busy && t < 0.6f && !hp.IsDead; t += Time.deltaTime) yield return null;
            if (hp.IsDead) yield break;
            hp.Invulnerable = true;
            body.enabled = false;
            Burst(new Vector2(X, Arena.GroundY + 0.2f), 1f);
            var mound = new GameObject("Mound");
            leftovers.Add(mound);
            mound.transform.position = new Vector3(X, Arena.GroundY + 0.15f, 0);
            mound.transform.localScale = new Vector3(1.6f, 0.5f, 1);
            SpriteFactory.AddRenderer(mound, SpriteFactory.Circle, new Color(0.35f, 0.3f, 0.28f), 9);
            for (float t = 0; t < 1.6f && TargetAlive && Mathf.Abs(Hx - mound.transform.position.x) > 0.2f; t += Time.deltaTime)
            {
                mound.transform.position += new Vector3(Mathf.Sign(Hx - mound.transform.position.x) * 7f * Time.deltaTime, 0, 0);
                if (Random.value < 0.3f) FadeAndDie.Spawn(SpriteFactory.Square, new Color(0.45f, 0.38f, 0.32f, 0.9f), (Vector2)mound.transform.position + Vector2.up * 0.2f, 45f, 0.12f, 0.4f, 0.3f, 10);
                yield return null;
            }
            float x = Arena.ClampX(mound.transform.position.x, 1.2f);
            var mark = FloorMark(x - 1.2f, x + 1.2f);
            yield return new WaitForSeconds(0.6f * TelegraphScale * Balance.BossTelegraph);
            Destroy(mark.gameObject);
            Destroy(mound);
            rb.position = new Vector2(x, rb.position.y);
            transform.position = new Vector3(x, transform.position.y, transform.position.z);
            body.enabled = true;
            anim?.Play("emerge");   // bursts up through the floor
            hp.Invulnerable = false;
            Hit(x - 1.2f, x + 1.2f, Balance.BossHitHeavy, true);
            yield return new WaitForSeconds(0.5f);
        }

        /// <summary>Grave Gnawer: the maw sucks the hero in for a second (walk against it), then bites.</summary>
        IEnumerator Maw()
        {
            yield return Glow(0.6f);
            if (hp.IsDead || !TargetAlive) yield break;
            var pc = Pc;
            float pull = Mathf.Sign(X - Hx) * Balance.BossPullSpeed;
            if (pc != null) pc.StartCoroutine(PushFor(pc, pull, 1f));   // on the hero: ends even if the boss dies
            for (float t = 0; t < 1f && !hp.IsDead; t += Time.deltaTime)
            {
                if (Random.value < 0.5f)
                {
                    var p = new Vector2(X - Mathf.Sign(pull) * Random.Range(1.5f, 4.5f), Arena.GroundY + Random.Range(0.2f, 1.6f));
                    FadeAndDie.Spawn(SpriteFactory.Square, new Color(0.7f, 0.65f, 0.55f, 0.8f), p, 45f, 0.1f, 0.3f, 0.2f, 17);
                }
                glow = kit.color;
                yield return null;
            }
            glow = null;
            if (hp.IsDead) yield break;
            float d = Dir;
            Hit(X, X + d * 2.8f, Balance.BossHitHeavy, false);
            yield return new WaitForSeconds(0.5f);
        }

        /// <summary>Echo Wyrm: a strike in front, and its echo strikes the same span a second later.</summary>
        IEnumerator Coil()
        {
            float d = Dir, x0 = X + d * 0.5f, x1 = X + d * 3.5f;
            yield return Area(x0, x1, Balance.BossHitMid, 0.8f, false);
            if (hp.IsDead) yield break;
            yield return new WaitForSeconds(Mathf.Max(0f, Balance.BossEchoDelay - 0.8f));
            var mark = FloorMark(x0, x1, 0.25f);
            yield return new WaitForSeconds(0.35f);
            Destroy(mark.gameObject);
            if (!hp.IsDead) Hit(x0, x1, Balance.BossHitMid, false);
        }

        /// <summary>The Jailer: two turns of the hook on its chain all around him.</summary>
        IEnumerator Flail()
        {
            const float r = 3.2f;
            var mark = FloorMark(X - r, X + r);
            yield return Glow(0.9f);
            for (int k = 0; k < 2 && !hp.IsDead; k++)
            {
                Hit(X - r, X + r, Balance.BossHitLight, false);
                yield return new WaitForSeconds(0.45f);
            }
            Destroy(mark.gameObject);
        }

        /// <summary>Hook and Chain: the hero is dragged to the boss.</summary>
        void Drag()
        {
            var pc = Pc;
            if (pc == null) return;
            float gap = Mathf.Abs(Hx - X) - 2f;
            if (gap > 0) pc.StartCoroutine(Force(pc, new Vector2(Mathf.Sign(X - Hx) * 14f, 0), Mathf.Min(gap / 14f, 0.6f)));
        }

        void Shove(Vector2 v, float seconds) { var pc = Pc; if (pc != null) pc.StartCoroutine(Force(pc, v, seconds)); }

        static IEnumerator Force(PlayerController pc, Vector2 v, float seconds)
        {
            pc.ForcedVelocity = v;
            yield return new WaitForSeconds(seconds);
            pc.ForcedVelocity = null;
        }

        static IEnumerator PushFor(PlayerController pc, float v, float seconds)
        {
            pc.Push = v;
            yield return new WaitForSeconds(seconds);
            pc.Push = 0;
        }

        /// <summary>Ser Halvard: guards his front; a blow into the guard is mostly stopped and answered at once.</summary>
        IEnumerator Guard()
        {
            float d = Dir;
            bool struck = false;
            var before = hp.incoming;
            hp.incoming = (h, a) =>
            {
                if (before != null) a = before(h, a);
                if (!TargetAlive || Mathf.Sign(Hx - X) != d) return a;
                struck = true;
                return a * Balance.BossGuardBlock;
            };
            for (float t = 0; t < Balance.BossGuardTime && !hp.IsDead && !struck; t += Time.deltaTime)
            {
                glow = Color.Lerp(Color.white, kit.color, 0.7f);
                rb.linearVelocity = new Vector2(0, rb.linearVelocity.y);
                yield return null;
            }
            hp.incoming = before;
            glow = null;
            if (!struck || hp.IsDead) yield break;
            var mark = FloorMark(X, X + d * 3.5f, 0.3f);
            yield return new WaitForSeconds(0.15f);
            Destroy(mark.gameObject);
            Hit(X, X + d * 3.5f, Balance.BossHitHeavy, false);
            yield return new WaitForSeconds(0.4f);
        }

        /// <summary>High Seer: vanishes to the wall farther from the hero and casts a ranged move from there.</summary>
        IEnumerator Blink()
        {
            yield return Glow(0.4f);
            if (hp.IsDead) yield break;
            Burst(transform.position, 1f);
            body.enabled = false;
            hp.Invulnerable = true;
            yield return new WaitForSeconds(0.3f);
            float x = Hx - Arena.MinX > Arena.MaxX - Hx ? Arena.MinX + 2f : Arena.MaxX - 2f;
            rb.position = new Vector2(x, rb.position.y);
            transform.position = new Vector3(x, transform.position.y, transform.position.z);
            Burst(transform.position, 1f);
            body.enabled = true;
            hp.Invulnerable = false;
            int j = Pick(Mathf.Abs(Hx - X), true);
            if (j >= 0) yield return Do(j);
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

    /// <summary>Burning floor behind the Ashen Stag's charge: sets the hero on fire while he stands on it.</summary>
    public class FireStrip : MonoBehaviour
    {
        public float x0, x1, dps, life = Balance.BossFireTime;
        public Health target;

        void Update()
        {
            if ((life -= Time.deltaTime) <= 0) { Destroy(gameObject); return; }
            if (Random.value < 0.25f)
                FadeAndDie.Spawn(SpriteFactory.Square, new Color(1f, 0.6f, 0.2f, 0.9f), new Vector2(Random.Range(x0, x1), Arena.GroundY + 0.3f), 45f, 0.1f, 0.5f, 0.3f, 12);
            if (target == null || target.IsDead) return;
            var p = target.transform.position;
            if (p.x > x0 && p.x < x1 && p.y - 0.9f - Arena.GroundY < 0.6f) target.GetComponent<HeroStatus>()?.Burn(dps, 1f);
        }
    }

    /// <summary>A boss's shot along the floor: hurts once unless jumped over, gone at the arena edge.</summary>
    public class BossWave : MonoBehaviour
    {
        public Health target;
        public float velocity, damage;
        public Color color;
        public System.Action onHit;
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
                onHit?.Invoke();
            }
        }
    }
}
