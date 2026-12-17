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
            /// <summary>The boss's look (Resources/Art/Mobs sprite): picks what its Rain drops.</summary>
            public string look;
        }

        /// <summary>What falls on the strike spots: a thing with a growing shadow under it, a spell (magic circle), or
        /// a spell that rains something into its circle (the Mother's tears: TearSpell).</summary>
        public enum Drop { Rock, Tear, Ember, Stalactite, Grate, Arrow, Magic, TearSpell }

        const Reach N = Reach.Near, F = Reach.Far, A = Reach.Any;

        /// <summary>Each boss's moves and their names (look = Resources/Art/Mobs sprite).</summary>
        public static Kit For(string look) { var k = KitOf(look); k.look = look; return k; }

        static Kit KitOf(string look) => look switch
        {
            "grave_gnawer" => K(new Color(0.75f, 0.9f, 0.45f), "hollow_crawler",
                (Move.BoneSpit, "Bone Spit", F), (Move.Burrow, "Burrow", F), (Move.Maw, "Gnawing Maw", N), (Move.Slam, "Grave Quake", N)),
            "mother_of_murmurs" => K(new Color(0.45f, 0.85f, 1f), "despair_wisp",
                (Move.Rain, "Weeping Rain", F), (Move.Snare, "Silk Snare", F), (Move.Flurry, "Leg Flurry", N), (Move.Embrace, "Embrace of Sorrow", N), (Move.Summon, "Call the Lost", A)),
            "echo_wyrm" => K(new Color(0.7f, 0.6f, 1f), null,
                (Move.SoundLance, "Sound Lance", F), (Move.CaveIn, "Cave-in", F), (Move.Coil, "Coil Strike", N), (Move.Shriek, "Deafening Shriek", N)),
            "the_jailer" => K(new Color(1f, 0.55f, 0.3f), "escaped_prisoner",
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
        /// <summary>The name of the move it used last (its waves may still be flying), null before the first.</summary>
        public string LastMove => last < 0 ? null : kit.names[last];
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
            if (Current != null || enemy.Swinging) return;   // a move never cuts off a plain swing already wound up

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
                for (int w = IsArea(m) ? Balance.BossAoeWeight : 1; w > 0; w--) pool.Add(k);
            }
            if (pool.Exists(k => k != last)) pool.RemoveAll(k => k == last);
            return pool.Count == 0 ? -1 : pool[Random.Range(0, pool.Count)];
        }

        /// <summary>Moves that cover an area (picked Balance.BossAoeWeight times as often): rings round the boss, strikes
        /// from above, spells, Bone Spit and Burrow.</summary>
        static bool IsArea(Move m) => m is Move.Slam or Move.Shackle or Move.Standard or Move.Shriek or Move.Flail or Move.Crown
            or Move.Halo or Move.Rain or Move.CaveIn or Move.Grates or Move.Volley or Move.StolenGaze or Move.Prophecy
            or Move.BoneSpit or Move.Burrow;

        /// <summary>Uses move i now (tests and the timer).</summary>
        public void Use(int i) { if (Current == null && !hp.IsDead) StartCoroutine(Run(i)); }

        IEnumerator Run(int i)
        {
            enemy.Scripted = true;
            body.flipX = Dir > 0;   // it may still face the side of its last swing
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
            float L = Balance.BossHitLight, M = Balance.BossHitMid, H = Balance.BossHitHeavy, S = Balance.BossAoe;
            return kit.moves[i] switch
            {
                // melee and closing moves: no floor band, the wind-up and the glow are the tell
                Move.Charge => Dash(Wall, M, 0.8f, false),
                Move.FireCharge => Dash(Wall, M, 0.8f, true),
                Move.HalfLunge => Dash(Arena.ClampX(X + Dir * (Arena.MaxX - Arena.MinX) / 2f, 1.2f), M, 0.7f, false),
                Move.Flurry => Twice(() => Front(0.5f, 3.2f * S, L, 0.6f, false)),
                Move.Embrace => Front(0.3f, 2.8f * S, M, 0.8f, true, () => hp.Heal(hp.max * Balance.BossEmbraceHeal)),
                Move.Grasp => Front(0.5f, 3.5f * S, M, 0.9f, true, () => Status?.Blind(Balance.BossBlindTime)),
                Move.Toss => Front(0.3f, 3f * S, M, 0.8f, false, () => Shove(new Vector2(Dir * 2f, 15f), 0.15f)),
                Move.Lunge => Front(0.5f, 5f * S, H, 0.9f, true),
                Move.Arc => Front(0f, 4.2f * S, H, 1.2f, false),
                Move.Burrow => Burrow(),
                Move.Maw => Maw(),
                Move.Coil => Coil(),
                Move.Guard => Guard(),
                // rings round the boss: a shockwave runs out over the radius as it lands (sound for the Shriek)
                Move.Slam => Ring(3.6f * S, H, 1f, true, Wave.Quake),
                Move.Shackle => Ring(3.6f * S, H, 1f, true, Wave.Quake, () => Status?.Slow(Balance.BossSlow, Balance.BossSlowTime)),
                Move.Standard => Ring(4f * S, M, 1f, true, Wave.Quake),
                Move.Shriek => Ring(4f * S, L, 0.9f, true, Wave.Sound, () => Status?.Root(Balance.BossStunTime)),
                Move.Flail => Flail(),
                // spells round the boss: a magic circle under him
                Move.Crown => Ring(3.6f * S, L, 0.9f, false, Wave.Magic, () => Shove(new Vector2(Mathf.Sign(Hx - X) * 12f, 4f), 0.25f)),
                Move.Halo => Ring(3.6f * S, M, 0.9f, false, Wave.Magic),
                // thrown: the flight is the tell
                Move.BoneSpit => Bones(Around(3, 1.8f * S), 0.9f * S, L, 1f),
                Move.Snare => Shot(Missile.Web, 9f, L, 0.7f, () => Status?.Root(Balance.BossRootTime)),
                Move.Hook => Shot(Missile.Hook, 16f, L, 0.8f, Drag),
                Move.SoundLance => Shot(Missile.Sound, 8.5f, L, 0.7f),
                Move.Wave => Shot(Missile.Blade, 8.5f, L, 0.7f),
                // from above: a shadow grows where it falls; a spell from above draws a magic circle there
                Move.Rain => Strikes(Around(Below50 ? 5 : 3, 2.4f * S), 0.9f * S, L, 1.1f, RainDrop),
                Move.CaveIn => Strikes(CaveSpots(), 0.8f * S, M, 1f, Drop.Stalactite),
                Move.Grates => Strikes(Grates(), 0.5f * S, M, 1.1f, Drop.Grate),
                Move.Volley => Strikes(Scatter(Below50 ? 6 : 4, 5f * S), 0.8f * S, L, 1.1f, Drop.Arrow),
                Move.StolenGaze => Strikes(new List<float> { Hx, Arena.ClampX(Hx + Random.Range(2.5f, 4f) * S, 1f), Arena.ClampX(Hx - Random.Range(2.5f, 4f) * S, 1f) }, 0.6f * S, M, 1f, Drop.Magic),
                Move.Prophecy => Strikes(new List<float> { Arena.ClampX(Hx + Target.GetComponent<Rigidbody2D>().linearVelocity.x, 1f) }, 1.3f * S, H, 1f, Drop.Magic),
                Move.Summon => Summon(),
                _ => Blink(),
            };
        }

        /// <summary>What this boss's Rain drops: tears, embers, a spell (the Sovereign's gaze, the Seer's glass), rocks.</summary>
        Drop RainDrop => kit.look switch
        {
            "mother_of_murmurs" => Drop.TearSpell,   // her weeping is a spell: circles, and tears fall into them
            "ashen_stag" => Drop.Ember,
            "eyeless_sovereign" or "high_seer" => Drop.Magic,
            _ => Drop.Rock,
        };

        /// <summary>Bosses whose summons are spells: a magic circle opens where each minion comes.</summary>
        bool MagicSummon => kit.look is "mother_of_murmurs" or "eyeless_sovereign" or "high_seer";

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

        // Telegraphs and mounds of the move in progress. A dead boss is destroyed at once, which stops its coroutines
        // before they clean up, so OnDestroy removes whatever is left.
        readonly List<GameObject> leftovers = new();
        SpriteRenderer Mine(SpriteRenderer sr) { leftovers.RemoveAll(g => g == null); leftovers.Add(sr.gameObject); return sr; }

        void Burst(Vector2 p, float size, int count = 6)
        {
            for (int k = 0; k < count; k++)
                FadeAndDie.Spawn(SpriteFactory.Square, new Color(kit.color.r, kit.color.g, kit.color.b, 0.9f),
                    p + new Vector2(Random.Range(-size, size), Random.Range(0f, size)), 45f, 0.18f, 0.5f, 0.2f, 18);
            FadeAndDie.Spawn(SpriteFactory.Ring, new Color(kit.color.r, kit.color.g, kit.color.b, 0.8f), p, 0, size * 0.6f, 0.35f, 2f, 18);
        }

        bool HeroOnFloor => TargetAlive && Target.transform.position.y - 0.9f - Arena.GroundY < 1.2f;
        float Wall => Dir > 0 ? Arena.MaxX - 1.2f : Arena.MinX + 1.2f;

        /// <summary>Hurts the hero if he stands between x0 and x1 (and on the floor, if a jump clears it); `bursts` puffs
        /// along the span (a quake's own shockwave does that instead). A rolling hero is untouchable and shrugs it off.</summary>
        void Hit(float x0, float x1, float mult, bool jumpable, System.Action onHit = null, bool bursts = true)
        {
            if (x0 > x1) (x0, x1) = (x1, x0);
            GameFeel.Shake(0.3f, 0.3f);
            if (bursts) for (float x = x0; x <= x1 + 0.01f; x += 1.2f) Burst(new Vector2(x, Arena.GroundY + 0.2f), 0.6f, 3);
            if (!TargetAlive || Target.Invulnerable) return;
            float hx = Hx, feet = Target.transform.position.y - 0.9f - Arena.GroundY;
            if (hx < x0 - 0.3f || hx > x1 + 0.3f || feet > (jumpable ? 1.2f : 3.5f)) return;
            Target.TakeDamage(Dmg * mult, true);
            onHit?.Invoke();
        }

        /// <summary>Glows (the wind-up), then hits x0..x1. No mark on the floor: melee is read off the boss.</summary>
        IEnumerator Area(float x0, float x1, float mult, float telegraph, bool jumpable, System.Action onHit = null)
        {
            yield return Glow(telegraph);
            if (hp.IsDead) yield break;
            Hit(x0, x1, mult, jumpable, onHit);
            yield return new WaitForSeconds(0.45f);
        }

        /// <summary>How a ring round the boss shows: dust running out along the floor, rings of sound, a magic circle.</summary>
        enum Wave { Quake, Sound, Magic }

        /// <summary>A ring of radius r round the boss. A quake or a shriek shows its reach as it lands (the shockwave runs
        /// out to r); a spell draws its magic circle under him for the whole wind-up.</summary>
        IEnumerator Ring(float r, float mult, float telegraph, bool jumpable, Wave look, System.Action onHit = null)
        {
            var circle = look == Wave.Magic ? MagicCircle(X, 2f * r) : null;
            yield return Glow(telegraph);
            if (hp.IsDead) { if (circle != null) Destroy(circle.gameObject); yield break; }
            float x = X;
            if (look == Wave.Magic) { circle.Strike(); Hit(x - r, x + r, mult, jumpable, onHit, false); }
            else
            {
                Hit(x - r, x + r, mult, jumpable, onHit, false);
                StartCoroutine(look == Wave.Sound ? SoundRings(x, r) : Shockwave(x, r));
            }
            yield return new WaitForSeconds(0.45f);
        }

        /// <summary>Dust and chips thrown up along the floor from x out to r on both sides, in 0.22 s.</summary>
        IEnumerator Shockwave(float x, float r)
        {
            var dust = new Color(0.62f, 0.56f, 0.52f, 0.9f);
            var tint = new Color(kit.color.r, kit.color.g, kit.color.b, 0.8f);
            const float Time_ = 0.22f;
            float done = 0;
            for (float t = 0; t < Time_ + 0.01f; t += Time.deltaTime)
            {
                float reach = r * Mathf.Clamp01(t / Time_);
                for (; done <= reach; done += 0.45f)
                    foreach (float side in new[] { -1f, 1f })
                    {
                        var p = new Vector2(x + side * done, Arena.GroundY + 0.1f);
                        FadeAndDie.Spawn(SpriteFactory.Square, dust, p + new Vector2(Random.Range(-0.15f, 0.15f), Random.Range(0f, 0.5f)), 45f, Random.Range(0.12f, 0.22f), 0.45f, 0.3f, 18);
                        if (Random.value < 0.5f) FadeAndDie.Spawn(SpriteFactory.Square, tint, p + Vector2.up * Random.Range(0.3f, 0.9f), 45f, 0.1f, 0.3f, 0.2f, 18);
                    }
                yield return null;
            }
        }

        /// <summary>The Shriek: rings of sound run out from the boss both ways to r and fade there.</summary>
        IEnumerator SoundRings(float x, float r)
        {
            var frames = new[] { Fx("sound_0"), Fx("sound_1") };
            var rings = new List<SpriteRenderer>();
            foreach (float side in new[] { -1f, 1f })
            {
                var sr = Prop("Shriek", frames[0], new Vector2(x, Arena.GroundY + 1f), 18);
                sr.flipX = side < 0;
                sr.color = Color.Lerp(Color.white, kit.color, 0.3f);
                rings.Add(sr);
            }
            const float Time_ = 0.3f;
            for (float t = 0; t < Time_; t += Time.deltaTime)
            {
                float k = t / Time_;
                for (int j = 0; j < 2; j++)
                {
                    if (rings[j] == null) continue;
                    rings[j].transform.position = new Vector2(x + (j == 0 ? -1 : 1) * r * k, Arena.GroundY + 1f);
                    rings[j].sprite = frames[(int)(t * 16) % 2];
                    rings[j].color = new Color(rings[j].color.r, rings[j].color.g, rings[j].color.b, 1f - k * 0.7f);
                }
                yield return null;
            }
            foreach (var sr in rings) if (sr != null) Destroy(sr.gameObject);
        }

        IEnumerator Front(float from, float to, float mult, float telegraph, bool jumpable, System.Action onHit = null)
        {
            float d = Dir;
            return Area(X + d * from, X + d * to, mult, telegraph, jumpable, onHit);
        }

        IEnumerator Twice(System.Func<IEnumerator> move) { yield return move(); yield return move(); }

        // ------------------------------------------------------------------ what falls, what flies, what is cast

        static Sprite Fx(string name) => ArtKit.Sprite("Bosses/Fx/" + name);

        /// <summary>The telegraph's real length in seconds (Glow stretches it the same way).</summary>
        static float Tele(float t) => t * TelegraphScale * Balance.BossTelegraph;

        /// <summary>A sprite of the move in progress at p; removed with the boss if he dies first.</summary>
        SpriteRenderer Prop(string name, Sprite sprite, Vector2 p, int order)
        {
            var go = new GameObject(name);
            go.transform.position = p;
            return Mine(SpriteFactory.AddRenderer(go, sprite, Color.white, order));
        }

        /// <summary>A magic circle `width` units wide lying on the floor at x, in the boss's colour: it opens, its runes
        /// turn through the wind-up, and Strike() is its attack (light bursts up out of it), after which it goes.</summary>
        RuneCircle MagicCircle(float x, float width)
        {
            int[] sizes = { 29, 43, 62, 120, 174 };   // Tools/ArtGen/boss_fx.py
            int want = Mathf.RoundToInt(width * ArtKit.PPU), w = sizes[sizes.Length - 1];
            foreach (int s in sizes) if (s >= want - 2) { w = s; break; }
            var sr = Prop("Magic Circle", Fx($"circle{w}_0"), new Vector2(x, Arena.GroundY + 0.15f), 8);
            var c = sr.gameObject.AddComponent<RuneCircle>();
            c.frames = new[] { Fx($"circle{w}_0"), Fx($"circle{w}_1"), Fx($"circle{w}_2"), Fx($"circle{w}_3") };
            c.open = new[] { Fx($"circle{w}_open0"), Fx($"circle{w}_open1") };
            c.burst = new Sprite[6];   // the attack: a soft eruption out of the circle (boss_fx.py BURST_FRAMES)
            for (int f = 0; f < c.burst.Length; f++) c.burst[f] = Fx($"circle{w}_burst{f}");
            c.radius = width / 2f;
            c.color = Color.Lerp(kit.color, Color.white, 0.15f);
            return c;
        }

        /// <summary>A shadow on the floor at x that grows to `width` units over `time` seconds (something is falling there).</summary>
        GameObject Shadow(float x, float width, float time)
        {
            var sr = Prop("Shadow", null, new Vector2(x, Arena.GroundY + 0.08f), 8);
            var g = sr.gameObject.AddComponent<GrowingShadow>();
            g.width = Mathf.RoundToInt(width * ArtKit.PPU);
            g.time = time;
            return sr.gameObject;
        }

        /// <summary>Spots on the floor, then something lands on each (one hit at most). A thing falls in the last
        /// FallTime of the wind-up while its shadow grows; a spell opens a magic circle and strikes as a beam of light.</summary>
        IEnumerator Strikes(List<float> xs, float half, float mult, float telegraph, Drop drop)
        {
            var marks = new List<GameObject>();
            float time = Tele(telegraph);
            bool spell = drop is Drop.Magic or Drop.TearSpell;
            foreach (var x in xs) marks.Add(spell ? MagicCircle(x, 2f * half).gameObject : Shadow(x, 2f * half, time));
            if (drop != Drop.Magic) foreach (var x in xs) StartCoroutine(Fall(drop == Drop.TearSpell ? Drop.Tear : drop, x, time));
            yield return Glow(telegraph);
            foreach (var m in marks)
            {
                if (m == null) continue;
                if (spell && !hp.IsDead) m.GetComponent<RuneCircle>().Strike();   // the circles attack
                else Destroy(m);
            }
            if (hp.IsDead) yield break;
            bool hit = false;
            foreach (var x in xs)
            {
                Burst(new Vector2(x, Arena.GroundY + 0.2f), 0.7f, 4);
                if (!hit && TargetAlive && !Target.Invulnerable && Mathf.Abs(Hx - x) < half + 0.05f) { hit = true; Target.TakeDamage(Dmg * mult, true); }
            }
            GameFeel.Shake(0.2f, 0.25f);
            yield return new WaitForSeconds(0.4f);
        }

        const float FallTime = 0.4f, FallFrom = 9f;

        /// <summary>One falling thing: appears FallFrom above x and lands on it as the wind-up (`time`) ends.
        /// Arrows come in slanted from behind the boss; embers flicker; rocks tumble.</summary>
        IEnumerator Fall(Drop drop, float x, float time)
        {
            yield return new WaitForSeconds(Mathf.Max(0f, time - FallTime));
            if (hp.IsDead) yield break;
            string name = drop switch { Drop.Tear => "tear", Drop.Ember => "ember_0", Drop.Stalactite => "stalactite", Drop.Grate => "grate", Drop.Arrow => "arrow", _ => "rock" };
            var to = new Vector2(x, Arena.GroundY + 0.3f);
            var from = to + new Vector2(drop == Drop.Arrow ? -Dir * 3.5f : 0f, FallFrom);
            var sr = Prop("Falling", Fx(name), from, 19);
            if (drop == Drop.Arrow) sr.transform.rotation = Quaternion.Euler(0, 0, Mathf.Atan2(to.y - from.y, to.x - from.x) * Mathf.Rad2Deg);
            for (float t = 0; t < FallTime; t += Time.deltaTime)
            {
                if (sr == null || hp.IsDead) yield break;
                float k = t / FallTime;
                sr.transform.position = Vector2.Lerp(from, to, k * k * 0.4f + k * 0.6f);   // speeding up as it falls
                if (drop == Drop.Ember) sr.sprite = Fx((int)(t * 12) % 2 == 0 ? "ember_0" : "ember_1");
                if (drop == Drop.Rock) sr.transform.rotation = Quaternion.Euler(0, 0, -t * 720f);
                yield return null;
            }
            if (sr != null) Destroy(sr.gameObject);
            var chip = drop switch { Drop.Tear => new Color(0.5f, 0.8f, 1f, 0.9f), Drop.Ember => new Color(1f, 0.6f, 0.2f, 0.9f), Drop.Arrow => new Color(0.7f, 0.8f, 0.95f, 0.8f), _ => new Color(0.55f, 0.5f, 0.6f, 0.9f) };
            for (int k = 0; k < 5; k++)
                FadeAndDie.Spawn(SpriteFactory.Square, chip, to + new Vector2(Random.Range(-0.4f, 0.4f), Random.Range(0f, 0.4f)), 45f, 0.14f, 0.35f, 0.3f, 19);
        }

        /// <summary>Grave Gnawer's Bone Spit: she retches bones up that fly in an arc from her maw, each to its spot, a
        /// shadow growing there until it lands; each bone hurts where it lands (three on him are three hits).</summary>
        IEnumerator Bones(List<float> xs, float half, float mult, float telegraph)
        {
            const float Flight = 0.75f, Gap = 0.12f, Arc = 3.5f;
            var marks = new List<GameObject>();
            for (int k = 0; k < xs.Count; k++) marks.Add(Shadow(xs[k], 2f * half, Tele(telegraph) + Flight + k * Gap));
            yield return Glow(telegraph);
            if (hp.IsDead) yield break;
            var art = ArtKit.Sprite("Bosses/GraveGnawer/fx/bone");
            float face = body.flipX ? 1f : -1f;                       // sprites face left
            var mouth = new Vector2(X + face * 2.2f, Arena.GroundY + 2.2f);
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
                    foreach (var m in marks) if (m != null) Destroy(m);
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
                    if (marks[k] != null) Destroy(marks[k]);
                    Burst(to + Vector2.up * 0.05f, 0.5f, 3);
                    GameFeel.Shake(0.08f, 0.1f);
                    if (TargetAlive && !Target.Invulnerable && Mathf.Abs(Hx - xs[k]) < half + 0.05f) Target.TakeDamage(Dmg * mult, true);   // every bone that lands on him hurts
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
            for (int k = xs.Count - 1; k > 0; k--) if (xs[k] - xs[k - 1] < 1.6f * Balance.BossAoe) xs.RemoveAt(k);
            return xs;
        }

        /// <summary>A row of bars around the hero, 1 wide, with gaps of 1.2 to stand in (all times Balance.BossAoe).</summary>
        List<float> Grates()
        {
            var xs = new List<float>();
            const float Step = 2.2f * Balance.BossAoe, Span = 6.6f * Balance.BossAoe;
            float x0 = Hx - Span + Random.Range(0f, Step);
            for (float x = x0; x < Hx + Span; x += Step) if (x > Arena.MinX + 0.5f && x < Arena.MaxX - 0.5f) xs.Add(x);
            return xs;
        }

        /// <summary>What a boss throws at the hero along the floor.</summary>
        enum Missile { Web, Hook, Sound, Blade }

        /// <summary>Something thrown at the hero, its flight the only tell after the wind-up. Rings of sound and Halvard's
        /// blade of light skim the floor: jump them. The Mother's web is as tall as she is and the Jailer's hook flies at
        /// chest height on its chain: no jumping those, roll through (the roll is untouchable).</summary>
        IEnumerator Shot(Missile what, float speed, float mult, float telegraph, System.Action onHit = null)
        {
            float dir = Dir;
            yield return Glow(telegraph);
            if (hp.IsDead) yield break;
            var (frames, y, half, top) = what switch
            {
                Missile.Web => (new[] { Fx("web_0"), Fx("web_1") }, 2.5f, 1.3f, 5f),
                Missile.Hook => (new[] { Fx("hook") }, 1.4f, 0.6f, 3.2f),
                Missile.Sound => (new[] { Fx("sound_0"), Fx("sound_1") }, 0.75f, 0.7f, 1.3f),
                _ => (new[] { Fx("blade") }, 0.85f, 0.7f, 1.3f),
            };
            var go = new GameObject("Boss " + what);
            go.transform.position = new Vector3(X + dir * 1.2f, Arena.GroundY + y, 0);
            var sr = SpriteFactory.AddRenderer(go, frames[0], Color.white, 18);
            sr.flipX = dir < 0;   // drawn flying right
            var w = go.AddComponent<BossWave>();
            w.target = Target;
            w.velocity = dir * speed;
            w.damage = Dmg * mult;
            w.color = kit.color;
            w.onHit = onHit;
            w.frames = frames;
            w.half = half;
            w.top = top;
            w.along = what is Missile.Sound or Missile.Blade;   // these two skim the floor
            if (what == Missile.Hook) { w.chainFrom = transform; w.chainY = Arena.GroundY + 1.6f; w.link = Fx("link"); }
            yield return new WaitForSeconds(0.4f);
        }

        /// <summary>Rushes from here to x1 along a marked line; a burning strip stays behind if `fire`.</summary>
        IEnumerator Dash(float x1, float mult, float telegraph, bool fire)
        {
            float x0 = X, dir = Mathf.Sign(x1 - x0);
            yield return Glow(telegraph);
            anim?.Loop("charge_loop");
            // the burning trail catches right behind him as he runs (the Ashen Stag), each bit burning out in its turn
            FireStrip strip = null;
            if (fire && !hp.IsDead)
            {
                strip = new GameObject("Fire Strip").AddComponent<FireStrip>();
                strip.Begin(x0, Target, Dmg * Balance.BossFireDps, this);
            }
            bool hit = false;
            float t = 0;
            while (!hp.IsDead && t < 2f && (x1 - X) * dir > 0.3f)
            {
                t += Time.fixedDeltaTime;
                rb.linearVelocity = new Vector2(dir * 13f, rb.linearVelocity.y);
                if (strip != null) strip.Reach(X - dir * 0.5f);
                if ((int)(t * 30) % 3 == 0) FadeAndDie.Spawn(SpriteFactory.Circle, new Color(kit.color.r, kit.color.g, kit.color.b, 0.5f), (Vector2)transform.position + Vector2.down * 0.5f, 0, 0.5f, 0.3f, 0.2f, 4);
                if (!hit && TargetAlive && !Target.Invulnerable && Mathf.Abs(Hx - X) < 1.5f && Mathf.Abs(Target.transform.position.y - transform.position.y) < 2.2f)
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
            if (strip != null) { strip.Reach(X); strip.Done(); }
            yield return new WaitForSeconds(0.6f);   // winded: the opening to punish
        }

        IEnumerator Summon()
        {
            var spots = new[] { Arena.ClampX(X - 2.5f, 1f), Arena.ClampX(X + 2.5f, 1f) };
            var circles = new List<RuneCircle>();
            if (MagicSummon) foreach (var x in spots) circles.Add(MagicCircle(x, 2.6f));   // a spell: they come out of circles
            yield return Glow(0.9f);
            foreach (var c in circles) if (c != null) { if (hp.IsDead) Destroy(c.gameObject); else c.Strike(); }
            if (hp.IsDead) yield break;
            string look = kit.minion ?? (minionPool != null && minionPool.Length > 0 ? minionPool[Random.Range(0, minionPool.Length)] : null);
            if (look == null) yield break;
            foreach (float x in spots)
            {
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
            const float R = 1.2f * Balance.BossAoe;
            // stopped: the mound heaves and spits dirt for the wind-up, then he bursts out
            var rest = mound.transform.position;
            for (float t = 0, end = Tele(0.6f); t < end && !hp.IsDead; t += Time.deltaTime)
            {
                float k = t / end;
                mound.transform.position = rest + new Vector3(Random.Range(-0.05f, 0.05f) * (1 + k * 2), 0, 0);
                mound.transform.localScale = new Vector3(1.6f + k * 0.6f, 0.5f + k * 0.35f, 1);
                if (Random.value < 0.25f + k * 0.5f)
                    FadeAndDie.Spawn(SpriteFactory.Square, new Color(0.45f, 0.38f, 0.32f, 0.9f), (Vector2)rest + new Vector2(Random.Range(-R, R) * 0.6f, 0.3f), 45f, 0.12f, 0.4f, 0.3f, 10);
                yield return null;
            }
            Destroy(mound);
            rb.position = new Vector2(x, rb.position.y);
            transform.position = new Vector3(x, transform.position.y, transform.position.z);
            body.enabled = true;
            anim?.Play("emerge");   // bursts up through the floor
            hp.Invulnerable = false;
            Hit(x - R, x + R, Balance.BossHitHeavy, true);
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
            Hit(X, X + d * 2.8f * Balance.BossAoe, Balance.BossHitHeavy, false);
            yield return new WaitForSeconds(0.5f);
        }

        /// <summary>Echo Wyrm: a strike in front, and its echo strikes the same span a second later.</summary>
        IEnumerator Coil()
        {
            float d = Dir, x0 = X + d * 0.5f, x1 = X + d * 3.5f * Balance.BossAoe;
            yield return Area(x0, x1, Balance.BossHitMid, 0.8f, false);
            if (hp.IsDead) yield break;
            yield return new WaitForSeconds(Mathf.Max(0f, Balance.BossEchoDelay - 0.8f));
            // the echo: the wyrm hums again (a short glow) and rings of sound rise from the span before it strikes
            var ring = Fx("sound_0");
            for (float x = Mathf.Min(x0, x1); x <= Mathf.Max(x0, x1); x += 1.6f)
                FadeAndDie.Spawn(ring, new Color(kit.color.r, kit.color.g, kit.color.b, 0.7f), new Vector2(x, Arena.GroundY + 0.8f), 0, 1f, 0.35f, 1.4f, 18);
            for (float t = 0; t < 0.35f && !hp.IsDead; t += Time.deltaTime) { glow = Color.Lerp(Color.white, kit.color, 0.6f); yield return null; }
            glow = null;
            if (!hp.IsDead) Hit(x0, x1, Balance.BossHitMid, false);
        }

        /// <summary>The Jailer: two turns of the hook on its chain all around him.</summary>
        IEnumerator Flail()
        {
            const float r = 3.2f * Balance.BossAoe;
            yield return Glow(0.9f);
            if (hp.IsDead) yield break;
            // the hook swings round him on its chain: seen from the side it sweeps out to r and back, in front of him
            // and behind him; a hit on each turn
            var hook = Prop("Flail Hook", Fx("hook"), transform.position, 18);
            var links = new List<SpriteRenderer>();
            for (int k = 0; k < 8; k++) links.Add(Prop("Chain", Fx("link"), transform.position, 17));
            const float Turn = 0.45f;
            int hits = 0;
            for (float t = 0; t < 2 * Turn && !hp.IsDead; t += Time.deltaTime)
            {
                if (t >= hits * Turn) { Hit(X - r, X + r, Balance.BossHitLight, false); hits++; }
                float a = t / Turn * 2f * Mathf.PI;
                var hand = new Vector2(X, Arena.GroundY + 1.8f);
                var at = new Vector2(X + r * Mathf.Cos(a), Arena.GroundY + 1.2f + 0.35f * Mathf.Sin(a));
                bool front = Mathf.Sin(a) < 0;
                hook.transform.position = at;
                hook.flipX = Mathf.Sin(a) > 0;
                hook.sortingOrder = front ? 18 : -1;
                for (int k = 0; k < links.Count; k++)
                {
                    links[k].transform.position = Vector2.Lerp(hand, at, (k + 0.5f) / links.Count);
                    links[k].sortingOrder = front ? 17 : -2;
                }
                yield return null;
            }
            Destroy(hook.gameObject);
            foreach (var l in links) Destroy(l.gameObject);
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
            float reach = 3.5f * Balance.BossAoe;
            yield return new WaitForSeconds(0.15f);
            Hit(X, X + d * reach, Balance.BossHitHeavy, false);
            yield return new WaitForSeconds(0.4f);
        }

        /// <summary>High Seer: vanishes and appears Balance.BossBlink from the hero, on the side with more room, and casts a ranged move from there.</summary>
        IEnumerator Blink()
        {
            yield return Glow(0.4f);
            if (hp.IsDead) yield break;
            Burst(transform.position, 1f);
            body.enabled = false;
            hp.Invulnerable = true;
            yield return new WaitForSeconds(0.3f);
            float side = Hx - Arena.MinX > Arena.MaxX - Hx ? -1f : 1f;
            float x = Arena.ClampX(Hx + side * Balance.BossBlink, 2f);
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

    /// <summary>Burning floor behind the Ashen Stag's charge: it catches right behind him as he runs (Reach each step),
    /// in bits of 0.4-0.7 units, each with coals, a tongue of fire (fire0 taller / fire1 short, 6 frames, out of step)
    /// and every 3 units a warm light. Each bit flares up, burns Balance.BossFireTime from when it caught, dies down and
    /// goes; standing on a burning bit sets the hero on fire. Gone when the last bit is out.</summary>
    public class FireStrip : MonoBehaviour
    {
        class Bit
        {
            public float a, b, born;
            public SpriteRenderer flame, coal;
            public int v, off;
            public UnityEngine.Rendering.Universal.Light2D light;
        }

        public float dps, life = Balance.BossFireTime;
        public Health target;
        readonly List<Bit> bits = new();
        Sprite[,] fire;
        Sprite coal;
        float from, last, t, lastCoal, lastLight;
        bool done;
        Object owner;
        const float FadeTime = 0.6f;
        const int Frames = 6;   // boss_fx.py FIRE_FRAMES

        /// <summary>Starts the trail at x (where the charge began).</summary>
        public void Begin(float x, Health hero, float burn, Object by)
        {
            from = last = lastCoal = lastLight = x;
            target = hero;
            dps = burn;
            owner = by;
            fire = new Sprite[2, Frames];
            for (int v = 0; v < 2; v++)
                for (int f = 0; f < Frames; f++) fire[v, f] = ArtKit.Sprite($"Bosses/Fx/fire{v}_{f}");
            coal = ArtKit.Sprite("Bosses/Fx/coals");
        }

        /// <summary>The trail now reaches x: the floor from the last bit to x catches fire.</summary>
        public void Reach(float x)
        {
            if (done || fire == null) return;
            float dir = Mathf.Sign(x - from);
            if (dir == 0) return;
            while ((x - last) * dir >= 0.4f)
            {
                float step = Mathf.Min(Random.Range(0.4f, 0.7f), Mathf.Abs(x - last));
                float a = last, b = last + dir * step;
                var bit = new Bit { a = Mathf.Min(a, b), b = Mathf.Max(a, b), born = t, v = Random.value < 0.6f ? 0 : 1, off = Random.Range(0, Frames) };
                bit.flame = Part("Flame", fire[bit.v, bit.off], 18);
                float hgt = bit.flame.sprite != null ? bit.flame.sprite.rect.height / ArtKit.PPU : 1f;
                bit.flame.transform.position = new Vector2((a + b) / 2f, Arena.GroundY + hgt / 2f + 0.05f);
                bit.flame.flipX = Random.value < 0.5f;
                float cw = coal != null ? coal.rect.width / ArtKit.PPU : 1f;
                if (Mathf.Abs(b - lastCoal) >= cw * 0.5f || bits.Count == 0)
                {
                    bit.coal = Part("Coals", coal, 9);
                    float ch = coal != null ? coal.rect.height / ArtKit.PPU : 0.3f;
                    bit.coal.transform.position = new Vector2(b - dir * cw / 2f, Arena.GroundY + ch / 2f - 0.06f);
                    lastCoal = b;
                }
                if (Mathf.Abs(b - lastLight) >= 3f || bits.Count == 0) { bit.light = Glow((a + b) / 2f); lastLight = b; }
                bits.Add(bit);
                last = b;
                for (int k = 0; k < 3; k++)   // it catches with a puff of sparks
                    FadeAndDie.Spawn(SpriteFactory.Square, new Color(1f, 0.65f, 0.25f, 0.9f), new Vector2(Random.Range(bit.a, bit.b), Arena.GroundY + 0.3f), 45f, 0.12f, 0.35f, 0.3f, 19);
            }
        }

        /// <summary>The charge is over: no more floor catches.</summary>
        public void Done() => done = true;

        SpriteRenderer Part(string name, Sprite sprite, int order)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            return SpriteFactory.AddRenderer(go, sprite, Color.white, order);
        }

        UnityEngine.Rendering.Universal.Light2D Glow(float x)
        {
            var go = new GameObject("Fire Light");
            go.transform.SetParent(transform, false);
            go.transform.position = new Vector2(x, Arena.GroundY + 0.6f);
            var l = go.AddComponent<UnityEngine.Rendering.Universal.Light2D>();
            l.lightType = UnityEngine.Rendering.Universal.Light2D.LightType.Point;
            l.color = new Color(1f, 0.55f, 0.2f);
            l.pointLightInnerRadius = 0f;
            l.pointLightOuterRadius = 2.6f;
            l.falloffIntensity = 0.8f;
            l.intensity = 0f;
            return l;
        }

        void Update()
        {
            t += Time.deltaTime;
            if (owner == null) done = true;   // the stag died mid-charge: what burns, burns out
            int frame = (int)(t * 12);
            Vector3 p = target != null ? target.transform.position : Vector3.zero;
            bool onFire = false;
            for (int i = bits.Count - 1; i >= 0; i--)
            {
                var bit = bits[i];
                float age = t - bit.born, left = life - age;
                if (left <= 0)
                {
                    if (bit.flame != null) Destroy(bit.flame.gameObject);
                    if (bit.coal != null) Destroy(bit.coal.gameObject);
                    if (bit.light != null) Destroy(bit.light.gameObject);
                    bits.RemoveAt(i);
                    continue;
                }
                float k = Mathf.Clamp01(left / FadeTime) * Mathf.Clamp01(age * 8f);   // flares up, dies down at the end
                if (bit.flame != null)
                {
                    bit.flame.sprite = fire[bit.v, (frame + bit.off) % Frames];
                    bit.flame.color = new Color(1, 1, 1, k);
                    bit.flame.transform.localScale = new Vector3(1, Mathf.Lerp(0.4f, 1f, k), 1);   // the tongue sinks as it goes out
                }
                if (bit.coal != null) bit.coal.color = new Color(1, 1, 1, Mathf.Clamp01(left / FadeTime + 0.3f));
                if (bit.light != null) bit.light.intensity = (0.7f + 0.15f * Mathf.Sin(t * 13f + bit.a)) * k;
                if (p.x > bit.a - 0.05f && p.x < bit.b + 0.05f) onFire = true;
                if (Random.value < 0.04f)
                    FadeAndDie.Spawn(SpriteFactory.Square, new Color(1f, 0.6f, 0.2f, 0.9f * k), new Vector2(Random.Range(bit.a, bit.b), Arena.GroundY + 0.5f), 45f, 0.1f, 0.5f, 0.3f, 19);
            }
            if (done && bits.Count == 0) { Destroy(gameObject); return; }
            if (!onFire || target == null || target.IsDead) return;
            if (p.y - 0.9f - Arena.GroundY < 0.6f) target.GetComponent<HeroStatus>()?.Burn(dps, 1f);
        }
    }

    /// <summary>A boss's missile flying level at the hero (BossMoves.Shot): hurts once if he is within `half` of it and
    /// his feet are below `top` (a low one is jumped, a tall one is not); a rolling hero passes through untouched.
    /// Gone at the arena edge and at a wall. One that runs along the floor (`along`) follows its ramps and breaks off
    /// where the floor ends. With a chain (the Jailer's hook) links run from the boss's hand to it.</summary>
    public class BossWave : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        public Health target;
        public float velocity, damage;
        public Color color;
        public System.Action onHit;
        public Sprite[] frames;
        public float half = 0.7f, top = 1.3f;
        /// <summary>Runs along the floor (Grounding.Along) instead of flying level.</summary>
        public bool along;
        /// <summary>The floor it was sent from, or runs on now; `top` and `bottom` (its lower edge) are heights over it.</summary>
        public float floorY = Arena.GroundY, bottom;
        public Transform chainFrom;
        public float chainY;
        public Sprite link;
        float life = 3f, fx, t;
        bool hit;
        SpriteRenderer sr;
        readonly List<SpriteRenderer> links = new();

        void Start() => sr = GetComponent<SpriteRenderer>();

        void Update()
        {
            float dx = velocity * Time.deltaTime;
            Vector2 was = transform.position;
            bool stopped;
            if (along)
            {
                var feet = new Vector2(was.x, floorY);
                stopped = !Grounding.Along(ref feet, dx);
                transform.position = was + new Vector2(feet.x - was.x, feet.y - floorY);
                floorY = feet.y;
            }
            else
            {
                stopped = !CombatUtil.Clear(was, was + new Vector2(dx, 0));
                if (!stopped) transform.position = was + new Vector2(dx, 0);
            }
            life -= Time.deltaTime;
            t += Time.deltaTime;
            float x = transform.position.x;
            if (stopped)   // it breaks into bits
                for (int k = 0; k < 8; k++)
                    FadeAndDie.Spawn(SpriteFactory.Square, new Color(color.r, color.g, color.b, 0.8f), (Vector2)transform.position + new Vector2(Random.Range(-0.4f, 0.4f), Random.Range(0f, 0.7f)), 45f, Random.Range(0.1f, 0.2f), 0.35f, 0.2f, 17);
            if (stopped || life <= 0 || hit && chainFrom != null || x < Arena.MinX - 0.5f || x > Arena.MaxX + 0.5f || chainFrom == null && link != null)
            {
                Destroy(gameObject);
                return;
            }
            if (frames != null && frames.Length > 1 && sr != null) sr.sprite = frames[(int)(t * 10) % frames.Length];
            if (chainFrom != null && link != null) Chain();
            if ((fx -= Time.deltaTime) <= 0)
            {
                fx = 0.06f;
                FadeAndDie.Spawn(SpriteFactory.Square, new Color(color.r, color.g, color.b, 0.5f), (Vector2)transform.position + new Vector2(-Mathf.Sign(velocity) * Random.Range(0.2f, 0.6f), Random.Range(-0.4f, 0.4f)), 45f, 0.12f, 0.35f, 0.1f, 17);
            }
            if (hit || target == null || target.IsDead || target.Invulnerable) return;
            var p = target.transform.position;
            float feetUp = p.y - 0.9f - floorY;   // the hero's feet over its floor, his head 1.8 higher
            if (Mathf.Abs(p.x - x) < half && feetUp < top && feetUp + 1.8f > bottom)
            {
                hit = true;
                target.TakeDamage(damage, true, by: by);
                onHit?.Invoke();
            }
        }

        /// <summary>Links every 0.35 units from the boss's hand to the hook.</summary>
        void Chain()
        {
            var from = new Vector2(chainFrom.position.x + Mathf.Sign(velocity) * 0.8f, chainY);
            Vector2 to = transform.position;
            int n = Mathf.Max(1, Mathf.CeilToInt(Vector2.Distance(from, to) / 0.35f));
            while (links.Count < n)
            {
                var go = new GameObject("Chain");
                links.Add(SpriteFactory.AddRenderer(go, link, Color.white, 17));
            }
            for (int k = 0; k < links.Count; k++)
            {
                links[k].enabled = k < n;
                links[k].transform.position = Vector2.Lerp(from, to, (k + 0.5f) / n);
            }
        }

        void OnDestroy() { foreach (var l in links) if (l != null) Destroy(l.gameObject); }
    }

    /// <summary>A magic circle on the floor (BossMoves.MagicCircle): it opens (2 frames), its runes turn (4 frames) and it
    /// breathes in the boss's colour; Strike() is its attack: it flares white and a soft eruption of light bursts up out
    /// of it (6 frames over a sprite of its own standing on the circle) with a real light on the floor and the boss,
    /// then it fades and goes. Removed with the boss if he dies first.</summary>
    public class RuneCircle : MonoBehaviour
    {
        public Sprite[] frames, open, burst;
        public Color color;
        public float radius = 1f;
        SpriteRenderer sr, beam;
        UnityEngine.Rendering.Universal.Light2D glow;
        float t, struck = -1f;
        const float Open = 0.12f, BurstFrame = 0.06f, FadeTime = 0.2f;

        void Start() => sr = GetComponent<SpriteRenderer>();

        public void Strike()
        {
            if (struck >= 0 || burst == null || burst[0] == null) return;
            struck = 0;
            var go = new GameObject("Burst");
            go.transform.SetParent(transform, false);
            float lift = (burst[0].rect.height - sr.sprite.rect.height) / 2f / ArtKit.PPU;   // both centred; bottoms meet
            go.transform.localPosition = new Vector3(0, lift, 0);
            beam = SpriteFactory.AddRenderer(go, burst[0], color, 19);
            var l = new GameObject("Light");
            l.transform.SetParent(transform, false);
            l.transform.localPosition = new Vector3(0, 1f, 0);
            glow = l.AddComponent<UnityEngine.Rendering.Universal.Light2D>();   // lights the floor round it and the boss
            glow.lightType = UnityEngine.Rendering.Universal.Light2D.LightType.Point;
            glow.color = color;
            glow.pointLightInnerRadius = 0f;
            glow.pointLightOuterRadius = radius + 2.5f;
            glow.falloffIntensity = 0.85f;
            glow.intensity = 0f;
        }

        void Update()
        {
            t += Time.deltaTime;
            if (struck < 0)
            {
                sr.sprite = t < Open && open != null && open[0] != null ? open[Mathf.Min(1, (int)(t / Open * 2))] : frames[(int)(t * 8) % frames.Length];
                float k = Mathf.Min(1f, t * 5f);
                sr.color = new Color(color.r, color.g, color.b, k * (0.75f + 0.25f * Mathf.Sin(t * 12f)));
                return;
            }
            struck += Time.deltaTime;
            int f = (int)(struck / BurstFrame);
            sr.sprite = frames[(int)(t * 16) % frames.Length];
            if (glow != null) glow.intensity = 1.6f * Mathf.Clamp01(1f - struck / (burst.Length * BurstFrame + FadeTime)) * Mathf.Min(1f, struck * 20f);
            if (f < burst.Length)
            {
                if (burst[f] != null) beam.sprite = burst[f];
                sr.color = Color.Lerp(Color.white, color, f / (float)burst.Length);   // the flash
                return;
            }
            float fade = 1f - (struck - burst.Length * BurstFrame) / FadeTime;
            if (fade <= 0) { Destroy(gameObject); return; }
            sr.color = new Color(color.r, color.g, color.b, fade);
            beam.color = new Color(color.r, color.g, color.b, fade * 0.6f);
        }
    }

    /// <summary>The shadow of something falling: a flat dark ellipse that grows from a third of `width` px to all of
    /// it over `time` seconds, drawn at runtime pixel by pixel so it stays crisp at every size.</summary>
    public class GrowingShadow : MonoBehaviour
    {
        public int width;
        public float time = 1f;
        SpriteRenderer sr;
        float t;
        static readonly Dictionary<int, Sprite> cache = new();

        void Start() { sr = GetComponent<SpriteRenderer>(); Update(); }

        void Update()
        {
            t += Time.deltaTime;
            float k = Mathf.Clamp01(t / Mathf.Max(time, 0.01f));
            int w = Mathf.Max(4, Mathf.RoundToInt(width * (0.35f + 0.65f * k) / 2f) * 2);
            sr.sprite = Ellipse(w);
        }

        static Sprite Ellipse(int w)
        {
            if (cache.TryGetValue(w, out var s) && s != null) return s;
            int h = Mathf.Max(3, w / 5 | 1);
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            var dark = new Color(0.04f, 0.02f, 0.07f, 0.6f);
            var rim = new Color(0.04f, 0.02f, 0.07f, 0.32f);
            float rx = w / 2f, ry = h / 2f;
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    float dx = (x + 0.5f - rx) / rx, dy = (y + 0.5f - ry) / ry, d = dx * dx + dy * dy;
                    tex.SetPixel(x, y, d > 1f ? Color.clear : d > 0.55f ? rim : dark);
                }
            tex.Apply();
            s = Sprite.Create(tex, new Rect(0, 0, w, h), new Vector2(0.5f, 0.5f), ArtKit.PPU);
            return cache[w] = s;
        }
    }
}
