using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Enemies
{
    public enum EnemyKind { Grunt, Brute, Boss }

    /// <summary>
    /// Side-view melee enemy: walks to the player, winds up (turns yellow), then hits if still in reach.
    /// Drawn with a sprite from Resources/Art/Mobs (they face left and are flipped toward the player).
    /// </summary>
    [RequireComponent(typeof(Rigidbody2D), typeof(Health))]
    public class Enemy : MonoBehaviour
    {
        public float speed = Balance.GruntSpeed;
        public float damage = Balance.GruntDamage;
        public float reach = Balance.GruntReach;
        public float windup = Balance.GruntWindup;
        public float attackCooldown = Balance.MobCooldown;
        /// <summary>Bosses and brutes resist knockback.</summary>
        public float poise = 1f;
        /// <summary>Enemies stand idle along the level until the player comes this close (or hits them).</summary>
        public float aggroRange = Balance.AggroRange;

        bool aggro;

        public Health Health { get; private set; }
        public EnemyKind Kind { get; private set; }
        /// <summary>Who it fights.</summary>
        public Health Target => target;
        /// <summary>Stronger version with a golden tint: triple health, harder hits, more gold.</summary>
        public bool Elite { get; private set; }
        /// <summary>Driven by its own boss script (KingBoss): the generic walk-and-hit AI stays off.</summary>
        public bool Scripted { get; set; }

        SpriteRenderer bodySr;
        Color baseColor;
        bool flying;
        float hoverY;   // flyers drift back to this height after a hit sends them up or down
        float shotTimer = 1.5f;   // flyers: time to the next volley of fireballs (FlyerShot)
        Color shotColor = Color.clear;
        float bodyY;
        float beamLeft;   // seconds its gaze beam still sweeps (MobBeam)
        Transform shadow;
        SpriteRenderer shadowSr;
        Vector3 shadowScale;
        Rigidbody2D rb;
        Health target;

        float stunTimer;
        float windupTimer = -1f;
        float cooldownTimer;
        float knockX;
        float hitFlash;   // seconds left of the red flash after a hit
        const float HitFlashTime = 0.1f;

        // Attack frames (Resources/Art/Mobs/Attacks, see MobAttackFrames): windup is held while winding up,
        // then strike, impact and recover play out after the hit.
        string look;
        BossAnimator anim;         // zone bosses with drawn frames (BossAnimator); they skip the attack frames above
        Sprite idleSprite;
        Sprite[] attackFrames;
        float frameDrop;           // units the current frame hangs below the feet
        float attackDrop;
        float attackAnim = -1f;    // seconds since the hit, while strike/impact/recover play
        static readonly float[] AfterHit = { 0.09f, 0.27f, 0.49f };   // strike until, impact until, recover until
        static readonly Color HitColor = new(1f, 0.3f, 0.3f);
        static readonly Color WindupColor = new(1f, 0.9f, 0.3f);

        // The redrawn mobs' own attacks (MobMoves): a second attack, the swing's extra hits.
        MobMoves.Move[] moves;
        MobMoves.Move curMove;        // the one winding up or in the air
        float moveTimer = 1.5f;    // until the second attack may come
        float airLeft = -1f, leapVx, leapVy; // Leap, Dive, Swoop
        float driftLeft, driftDir;           // the Echo gliding back out of its echo after a claw
        bool swoopHit;             // a swoop bites once, on the way through: seconds left in the air, sideways speed
        float[] extraHits;
        float shove;               // the plain swing shoves the hero back (the Moth's Wing Gust)
        float hitClock = -1f;      // seconds since the swing's first hit, while extra hits are due

        /// <summary>The monsters of each kind whose turn it is to attack from a distance (Balance.RangedFrom, Casters).</summary>
        static readonly Dictionary<string, List<Enemy>> casters = new();

        /// <summary>It has a turn, or one is free: those of the dead and of the ones left behind are given up.</summary>
        bool MayCast
        {
            get
            {
                if (!casters.TryGetValue(look, out var list)) return true;
                list.RemoveAll(c => c == null || c.Health.IsDead || Mathf.Abs(c.transform.position.x - target.transform.position.x) > Balance.AggroRange);
                return list.Contains(this) || list.Count < Balance.Casters;
            }
        }

        void TakeTurn()
        {
            if (!casters.TryGetValue(look, out var list)) casters[look] = list = new List<Enemy>();
            if (!list.Contains(this)) list.Add(this);
        }

        /// <summary>A plain swing (or leap) is winding up or still landing its hits; boss moves wait for it.</summary>
        public bool Swinging => windupTimer >= 0 || airLeft >= 0 || hitClock >= 0;
        int nextExtra;

        /// <summary>How much bigger an elite is (MakeElite).</summary>
        public const float EliteScale = 1.2f;

        /// <summary>
        /// The collider of a monster. The outline and the empty top of a sprite should not block hits: the collider is a
        /// bit smaller. The Echo Wyrm is mostly a tail lying on the floor: only its raised part, over the pivot, blocks
        /// and takes hits.
        /// </summary>
        public static Vector2 BodySize(string look)
        {
            var art = ArtKit.Sprite("Mobs/" + look);
            Vector2 px = art != null ? art.rect.size : new Vector2(16, 24);
            if (look == "king_aurelian") px = new Vector2(68, 90);   // his fight is tuned for this body, the picture is larger
            return new Vector2(px.x * (look == "echo_wyrm" ? 0.35f : 0.6f), px.y * 0.8f) / ArtKit.PPU;
        }

        /// <param name="look">Sprite name in Resources/Art/Mobs. Its size sets the collider.</param>
        /// <param name="flying">Hovers at its spawn height instead of falling to the ground.</param>
        public static Enemy Create(EnemyKind kind, Vector2 pos, Health target, string look, bool flying = false)
        {
            var go = new GameObject(kind + " " + look);
            go.layer = Arena.CharacterLayer;
            go.transform.position = pos;

            var art = ArtKit.Sprite("Mobs/" + look);
            var size = BodySize(look);

            var body = new GameObject("Body");
            body.transform.SetParent(go.transform, false);
            body.transform.localPosition = new Vector3(0, -size.y / 2f, 0);   // sprite pivot is at the feet
            var sr = SpriteFactory.AddRenderer(body, art, Color.white, 5);
            MobLights.Attach(go.transform, look, size);   // burning, glowing and staring monsters carry real light

            // Same soft ellipse as the hero's, sized to the mob. The Sovereign floats in its own light: no shadow.
            Transform shadow = null;
            if (look != "eyeless_sovereign")
            {
                var sh = new GameObject("Shadow");
                sh.transform.SetParent(go.transform, false);
                sh.transform.localPosition = new Vector3(0, -size.y / 2f, 0);
                float w = Mathf.Max(size.x * 1.15f, 0.7f);
                sh.transform.localScale = new Vector3(w, w * 0.25f, 1);
                SpriteFactory.AddRenderer(sh, SpriteFactory.Circle, new Color(0, 0, 0, 0.35f), 1);
                shadow = sh.transform;
            }

            var rb = go.AddComponent<Rigidbody2D>();
            rb.gravityScale = flying ? 0f : 3f;
            rb.freezeRotation = true;
            rb.mass = kind == EnemyKind.Grunt ? 1f : 4f;
            var col = go.AddComponent<BoxCollider2D>();
            col.sharedMaterial = LevelKit.Slippery;
            col.size = size;

            var hp = go.AddComponent<Health>();
            hp.SetMax(kind switch { EnemyKind.Brute => Balance.BruteHealth, EnemyKind.Boss => Balance.BossHealth, _ => Balance.GruntHealth });
            hp.body = sr;

            var e = go.AddComponent<Enemy>();
            e.Kind = kind;
            e.look = look;
            e.target = target;
            e.flying = flying;
            e.hoverY = pos.y;
            e.shadow = shadow;
            e.bodyY = body.transform.localPosition.y;
            if (look == "eyeless_sovereign")
                go.AddComponent<OrbitingEyes>().center = new Vector2(0, e.bodyY + 2.75f);
            if (look == "king_aurelian")
            {
                e.Scripted = true;
                go.AddComponent<KingBoss>();
            }
            else if (kind == EnemyKind.Boss)
            {
                e.anim = BossAnimator.Attach(go, look);
                go.AddComponent<BossMoves>().kit = BossMoves.For(look);
            }
            else e.anim = BossAnimator.Attach(go, look);   // mobs redrawn by Tools/ArtGen/mob_art.py
            if (kind == EnemyKind.Brute)
            {
                e.speed = Balance.BruteSpeed; e.damage = Balance.BruteDamage; e.reach = Balance.BruteReach; e.windup = Balance.BruteWindup; e.poise = 0.4f;
            }
            else if (kind == EnemyKind.Boss)
            {
                e.speed = Balance.BossSpeed; e.damage = Balance.BossDamage; e.reach = 2.6f; e.windup = Balance.BossWindup; e.attackCooldown = Balance.BossCooldown; e.poise = 0.15f;
            }
            return e;
        }

        /// <summary>Enemy level: health and damage grow with the location's tier power tier (WorldMapData.PowerTier).</summary>
        public int Tier { get; private set; }

        public void ApplyTier(int tier)
        {
            Tier = tier;
            // The hero's power grows with level, item level and quality, forging, enchanting and gems, which multiply,
            // so monsters grow faster than linearly with the tier. Numbers: Core/Balance.cs, checked by Tools/balance_sim.py.
            // The difficulty keeps the level and multiplies health and damage (Balance.DifficultyHealth, DifficultyDamage).
            float t = tier, lp = Balance.MobLevelPower(Items.LootTable.MonsterLevel(tier));
            Health.SetMax(Health.max * lp * (1f + Balance.MobHealthA * t + Balance.MobHealthB * t * t) * Balance.Toughness * Balance.MobHealthBoost
                           * (Kind == EnemyKind.Boss ? Balance.BossBoost(Items.LootTable.MonsterLevel(tier)) : Balance.MobHealthShare(Items.LootTable.MonsterLevel(tier))));
            damage *= lp * (1f + Balance.MobDamageA * t + Balance.MobDamageB * t * t) * Balance.Strength * Balance.MobDamageBoost
                      * Balance.HighDamageMult(Items.LootTable.MonsterLevel(tier), Kind == EnemyKind.Boss);
        }

        /// <summary>Affixes of an empowered monster (empty for ordinary ones). See EliteAffixes.</summary>
        public readonly List<EliteAffix> Affixes = new();
        public bool Has(EliteAffix a) => Affixes.Contains(a);

        /// <summary>
        /// Empowered: triple health, harder hits, more loot, and 1-3 affixes that change how it fights.
        /// It keeps its sprite, repainted in the first affix's palette, with that affix's effects around it.
        /// </summary>
        public void MakeElite(System.Random rng = null)
        {
            Elite = true;
            Health.SetMax(Health.max * Balance.EliteHealthMult);
            damage *= Balance.EliteDamageMult;
            poise *= 0.5f;
            transform.localScale = Vector3.one * EliteScale;
            Affixes.AddRange(EliteAffixes.Roll(Tier, rng ?? new System.Random()));
            if (Has(EliteAffix.Swift)) { speed *= 1.6f; attackCooldown *= 0.6f; windup *= 0.75f; }
            if (Has(EliteAffix.Shielded)) Health.incoming = (_, amount) => amount * 0.55f;
            var fx = gameObject.AddComponent<EliteFx>();
            fx.affixes = Affixes;
            fx.height = GetComponent<BoxCollider2D>().size.y;
        }

        /// <summary>What an empowered monster's hit does to the hero besides damage.</summary>
        void OnHitTarget(float dealt)
        {
            if (Affixes.Count == 0 || target == null) return;
            var st = target.GetComponent<Player.HeroStatus>();
            if (st != null)
            {
                if (Has(EliteAffix.Burning)) st.Burn(damage * 0.3f, 3f);
                if (Has(EliteAffix.Venomous)) st.Poison(damage * 0.2f, 5f);
                if (Has(EliteAffix.Frozen)) st.Slow(0.55f, 2f);
            }
            if (Has(EliteAffix.Vampiric)) Health.Heal(Mathf.Max(dealt, damage) * 0.35f, silent: true);
        }

        void Awake()
        {
            rb = GetComponent<Rigidbody2D>();
            Health = GetComponent<Health>();
        }

        void Start()
        {
            bodySr = transform.Find("Body").GetComponent<SpriteRenderer>();
            baseColor = bodySr.color;
            idleSprite = bodySr.sprite;
            LoadAttackFrames();
            if (anim != null && Kind != EnemyKind.Boss)
            {
                moves = MobMoves.For(look);
                extraHits = MobMoves.ExtraHits(look);
                if (MobMoves.ReachOf(look) is float r) reach = r;
                shove = MobMoves.ShoveOf(look);
            }
            if (Affixes.Count > 0)
            {
                if (anim != null) { var affix = Affixes[0]; anim.Recolor = s => EliteAffixes.Recolor(s, affix); }
                // Same drawing, the affix's palette.
                idleSprite = EliteAffixes.Recolor(idleSprite, Affixes[0]);
                bodySr.sprite = idleSprite;
                if (attackFrames != null)
                    for (int i = 0; i < attackFrames.Length; i++) attackFrames[i] = EliteAffixes.Recolor(attackFrames[i], Affixes[0]);
                if (Has(EliteAffix.Thorns))
                    Health.Damaged += amount => { if (target != null && !target.IsDead) target.TakeDamage(amount * 0.15f, by: Sign("Thorns")); };
            }
            if (shadow != null) { shadowSr = shadow.GetComponent<SpriteRenderer>(); shadowScale = shadow.localScale; }
            Health.Died += OnDied;
            Health.Damaged += _ => { aggro = true; hitFlash = HitFlashTime; if (Kind != EnemyKind.Boss) anim?.Hit(); };
            if (Kind != EnemyKind.Boss) gameObject.AddComponent<MobBar>();   // bosses have the HUD bar
        }

        public void Knockback(Vector2 force, float stun = 0.15f)
        {
            // A boss with drawn frames is not pushed during its attacks: the push moved her over the floor without
            // a step (and pushes taken during a move all came out at once when it ended).
            if (anim != null && (anim.Busy || Scripted)) force.x = 0;
            knockX += force.x * poise;
            if (force.y != 0) rb.linearVelocity = new Vector2(rb.linearVelocity.x, force.y * Mathf.Max(poise, 0.3f) * Arena.LaunchScale);
            stunTimer = Mathf.Max(stunTimer, stun * poise);
            // A push with no stun (the hero's auto-attack) does not break the swing it is winding up.
            if (stun > 0 && poise >= 0.5f) CancelWindup();
        }

        /// <summary>Stunned in place (skill stages); bosses shake it off three times faster.</summary>
        public void Stun(float seconds)
        {
            stunTimer = Mathf.Max(stunTimer, Kind == EnemyKind.Boss ? seconds * 0.3f : seconds);
            CancelWindup();
        }

        /// <summary>Until this time the monster takes VulnerableMult more damage from the hero (War Cry, Lord of War).</summary>
        public float VulnerableUntil;
        public const float VulnerableMult = 1.25f;
        public bool Vulnerable => Time.time < VulnerableUntil;

        /// <summary>Kills give nothing (Dev/MobTestRoom).</summary>
        public static bool NoRewards;

        /// <summary>Bleeding (Sword Chain, Rending Blows): `total` damage over `seconds`, in half-second ticks.</summary>
        public void Bleed(float total, float seconds)
        {
            if (!Health.IsDead) StartCoroutine(BleedTicks(total, seconds));
        }

        System.Collections.IEnumerator BleedTicks(float total, float seconds)
        {
            int ticks = Mathf.Max(1, Mathf.RoundToInt(seconds / 0.5f));
            for (int i = 0; i < ticks && !Health.IsDead; i++)
            {
                yield return new WaitForSeconds(0.5f);
                Health.TakeDamage(total / ticks);
                FadeAndDie.Spawn(SpriteFactory.Circle, new Color(0.8f, 0.05f, 0.05f, 0.7f), transform.position + (Vector3)Random.insideUnitCircle * 0.4f, 0, 0.35f, 0.3f, 0.6f);
            }
        }

        /// <summary>Launch into the air; helpless until it lands. Bosses only stagger.</summary>
        public void KnockUp(float upSpeed, float stun)
        {
            if (Kind == EnemyKind.Boss) { stunTimer = Mathf.Max(stunTimer, 0.3f); return; }
            rb.linearVelocity = new Vector2(rb.linearVelocity.x, upSpeed * (Kind == EnemyKind.Brute ? 0.7f : 1f) * Arena.LaunchScale);
            stunTimer = Mathf.Max(stunTimer, stun);
            CancelWindup();
        }

        void CancelWindup()
        {
            if (windupTimer >= 0 || airLeft >= 0) anim?.Stop();
            windupTimer = -1f;
            airLeft = -1f;
            curMove = null;
            hitClock = -1f;
            if (attackAnim < 0) ShowIdle();
        }

        void LoadAttackFrames()
        {
            // shortcut: bosses were redrawn (Tools/ArtGen/boss_sprites.py) and their old attack frames no longer match; those with drawn frames play them (BossAnimator), the rest wind up with the tint only until theirs land
            if (Scripted || Kind == EnemyKind.Boss || anim != null || look == null || !MobAttackFrames.BelowFeet.TryGetValue(look, out int below)) return;
            var frames = new Sprite[4];
            for (int i = 0; i < 4; i++)
            {
                frames[i] = ArtKit.Sprite($"Mobs/Attacks/{look}/{look}_attack{i + 1}", warnIfMissing: false);
                if (frames[i] == null) return;
            }
            attackFrames = frames;
            attackDrop = below / ArtKit.PPU;
        }

        /// <summary>0 windup, 1 strike, 2 impact, 3 recover.</summary>
        void ShowFrame(int i)
        {
            if (attackFrames == null) return;
            bodySr.sprite = attackFrames[i];
            frameDrop = attackDrop;
            if (!flying) bodySr.transform.localPosition = new Vector3(0, bodyY - frameDrop, 0);
        }

        void ShowIdle()
        {
            if (attackFrames == null || bodySr == null) return;
            bodySr.sprite = idleSprite;
            frameDrop = 0;
            if (!flying) bodySr.transform.localPosition = new Vector3(0, bodyY, 0);
        }

        void AnimateAfterHit()
        {
            if (attackAnim < 0) return;
            attackAnim += Time.deltaTime;
            int i = 0;
            while (i < AfterHit.Length && attackAnim >= AfterHit[i]) i++;
            if (i >= AfterHit.Length) { attackAnim = -1f; ShowIdle(); }
            else ShowFrame(i + 1);
        }

        /// <summary>
        /// Body tint: yellow while winding up, a short red flash on a hit on top of it.
        /// The shadow stays on the ground; it shrinks and fades as the mob rises (flyers, knock-ups).
        /// </summary>
        void LateUpdate()
        {
            AnimateAfterHit();
            var c = windupTimer >= 0 ? Color.Lerp(baseColor, WindupColor, windupTimer / windup) : baseColor;
            if (hitFlash > 0)
            {
                hitFlash -= Time.deltaTime;
                c = Color.Lerp(c, HitColor, Mathf.Clamp01(hitFlash / HitFlashTime));
            }
            bodySr.color = c;

            if (shadow == null) return;
            // The floor under the mob: ground, a ledge or a platform.
            float feet = transform.position.y + bodyY * transform.localScale.y;
            var hit = Physics2D.Raycast(transform.position, Vector2.down, 30f, 1 << 0);
            float floor = hit.collider != null ? hit.point.y : Arena.GroundY;
            float height = Mathf.Max(0, feet - floor);
            float k = Mathf.Clamp01(1f - height / 4f);
            shadow.position = new Vector3(transform.position.x, Mathf.Min(feet, floor), 0);
            shadow.localScale = shadowScale * Mathf.Lerp(0.5f, 1f, k);
            shadowSr.color = new Color(0, 0, 0, Mathf.Lerp(0.12f, 0.35f, k));
            shadowSr.enabled = bodySr.enabled;   // no shadow left on the floor while the body is hidden (Burrow)
        }

        Blow Sign(string move) => new(look, Tier, move);

        void Update()
        {
            // whatever it does this frame, and whatever it throws, is signed with its name (the death screen)
            Blow.Acting = Sign(curMove?.name ?? MobMoves.SwingOf(look));
            try { Act(); }
            finally { Blow.Acting = default; }
        }

        void Act()
        {
            if (Health.IsDead || Scripted) return;

            cooldownTimer -= Time.deltaTime;
            moveTimer -= Time.deltaTime;
            if (stunTimer > 0) { stunTimer -= Time.deltaTime; return; }
            if (target == null || target.IsDead) return;

            Vector2 to = target.transform.position - transform.position;
            // Sprites face left. The side is taken when a wind-up starts and kept until the swing is over (below): every blow and
            // throw goes that way, so the hero can step behind the mob. Rings, waves both ways and what comes from above do not care.
            void Face() { if (Mathf.Abs(to.x) > 0.1f) bodySr.flipX = to.x > 0; }
            float Side() => bodySr.flipX ? 1f : -1f;
            bool Ahead() => (target.transform.position.x - transform.position.x) * Side() > -0.2f;
            bool Close() { var d = target.transform.position - transform.position; return Mathf.Abs(d.x) <= reach + 0.4f && Mathf.Abs(d.y) < 2f; }
            bool Near() => Close() && Ahead();
            // where a throw is aimed: at the hero, or as far ahead of the mob if he has got behind it
            Vector2 Aim() => Ahead() ? (Vector2)target.transform.position : new Vector2(transform.position.x + Side() * Mathf.Max(Mathf.Abs(to.x), 1f), target.transform.position.y);
            void Strike()
            {
                float before = target.Current;
                target.TakeDamage(damage);
                OnHitTarget(before - target.Current);
                if (shove > 0 && before > target.Current) HeroShove.Apply(target, Mathf.Sign(target.transform.position.x - transform.position.x) * shove);
            }
            if (airLeft >= 0)
            {
                // A leap: it lands on the hero and hits as it comes down.
                airLeft -= Time.deltaTime;
                bool swoop = curMove?.kind is MobMoves.Kind.Swoop or MobMoves.Kind.Charge;
                // a floor dive only catches him on the ground
                bool low = curMove?.kind != MobMoves.Kind.Charge || Mathf.Abs(target.transform.position.y - transform.position.y) < 0.7f;
                if (swoop && !swoopHit && Near() && low)
                {
                    float had = target.Current;
                    Strike();
                    swoopHit = true;
                    if (curMove.burn > 0 && had > target.Current) target.GetComponent<Player.HeroStatus>()?.Burn(damage * 0.2f, curMove.burn);
                }
                if (airLeft < 0) { if (!swoop && Near()) Strike(); curMove = null; cooldownTimer = attackCooldown; }
                return;
            }
            if (hitClock >= 0)
            {
                hitClock += Time.deltaTime;
                if (hitClock >= extraHits[nextExtra]) { if (Near()) Strike(); if (++nextExtra >= extraHits.Length) hitClock = -1f; }
            }
            bool swinging = windupTimer >= 0 || hitClock >= 0 || anim?.Busy == true;
            if (beamLeft > 0) { beamLeft -= Time.deltaTime; swinging = true; }   // nor does it turn round while its beam sweeps
            if (!swinging) Face();
            if (flying)
                bodySr.transform.localPosition = new Vector3(0, bodyY - frameDrop + Mathf.Sin(Time.time * 3f + transform.position.x) * 0.15f, 0);
            if (!aggro && Mathf.Abs(to.x) < aggroRange) aggro = true;
            if (!aggro) return;
            bool inReach = Mathf.Abs(to.x) <= reach && Mathf.Abs(to.y) < 2f;
            if (anim != null) anim.Linger = inReach;   // a chained swing waits in its recovery for the next one

            // Flyers spit a volley of fireballs in their own colour from a distance; near the hero they only bite.
            if (flying && Kind != EnemyKind.Boss && !MobMoves.NoPlainVolley(look) && windupTimer < 0 && (shotTimer -= Time.deltaTime) <= 0f)
            {
                float d = to.magnitude;
                if (d > Balance.FlyerShootFrom && d < 11f && MayCast && !FalseWall.Between(transform.position, target.transform.position))
                {
                    TakeTurn();
                    Face();
                    if (shotColor == Color.clear) shotColor = MobLights.ColorOf(look ?? "", bodySr != null ? bodySr.sprite : null);
                    Blow.Acting = Sign("Volley");
                    FlyerShot.Volley(transform.position, target, shotColor, damage * Balance.FlyerShotDamage);
                    Blow.Acting = Sign(MobMoves.SwingOf(look));
                    if (anim != null && anim.Has("volley") && !anim.Busy) anim.Play("volley");
                    if (attackFrames != null) { attackAnim = 0f; ShowFrame(1); }
                    shotTimer = Random.Range(Balance.FlyerShotMin, Balance.FlyerShotMax);
                }
                else shotTimer = 0.4f;
            }

            if (windupTimer >= 0)
            {
                windupTimer += Time.deltaTime;
                if (curMove != null && curMove.kind is MobMoves.Kind.Reach or MobMoves.Kind.Quake or MobMoves.Kind.Shot or MobMoves.Kind.Cloud or MobMoves.Kind.WavyShot or MobMoves.Kind.Scream or MobMoves.Kind.Lasso or MobMoves.Kind.Lob or MobMoves.Kind.Coals or MobMoves.Kind.CageDrop or MobMoves.Kind.Roll or MobMoves.Kind.Gaze or MobMoves.Kind.Splash or MobMoves.Kind.Beam or MobMoves.Kind.Puff or MobMoves.Kind.Roots && windupTimer >= curMove.windup)
                {
                    // a long strike from where it stands; a quake hits what is next to it and sends its waves; a shot flies
                    if (curMove.kind == MobMoves.Kind.Quake) { if (Close()) Strike(); QuakeWaves(); }
                    else if (curMove.kind == MobMoves.Kind.Shot) HeadShot(Side());
                    else if (curMove.kind == MobMoves.Kind.WavyShot)
                        FlyerShot.WavyVolley(transform.position, Aim(), target, new Color(0.55f, 0.9f, 0.95f), damage * Balance.FlyerShotDamage);
                    else if (curMove.kind == MobMoves.Kind.CageDrop) MobCageDrop.Spawn(look, target, damage * 0.6f);
                    else if (curMove.kind == MobMoves.Kind.Roll) MobRoll.Spawn(look, bodySr.transform, Side(), target, damage * 0.6f);
                    else if (curMove.kind == MobMoves.Kind.Beam)
                    {
                        MobBeam.Spawn(look, bodySr.transform, Health, Side(), curMove.max, curMove.air, target, damage * 0.8f);
                        beamLeft = curMove.air;
                    }
                    else if (curMove.kind == MobMoves.Kind.Splash)
                        MobPuddle.Spawn(look, (Vector2)bodySr.transform.position + new Vector2(Side() * 1f, 0.9f), Aim(), target, damage * 0.5f);
                    else if (curMove.kind == MobMoves.Kind.Gaze)
                        MobGaze.Spawn(look, (Vector2)bodySr.transform.position + new Vector2(Side() * 0.3f, 0.7f), Aim(), target, damage * 0.5f);
                    else if (curMove.kind == MobMoves.Kind.Coals)
                        MobCoals.Spawn(look, (Vector2)bodySr.transform.position + new Vector2(Side() * 0.4f, 0.3f), Aim(), target, damage * 0.3f);
                    else if (curMove.kind == MobMoves.Kind.Lob) MobLob.Spawn(look, bodySr.transform, Side(), Aim(), target, damage * 0.7f, curMove.fireTrail ? damage * 0.3f : 0f);
                    else if (curMove.kind == MobMoves.Kind.Lasso) MobLasso.Spawn(look, bodySr.transform, Side(), Ahead() ? null : Aim(), target, damage * 0.4f);
                    else if (curMove.kind == MobMoves.Kind.Roots) MobRoots.Spawn(look, target, damage * 0.8f);
                    else if (curMove.kind == MobMoves.Kind.Puff) MobCloud.Puff(look, bodySr.transform.position, Side(), target, damage * 0.35f);
                    else if (curMove.kind == MobMoves.Kind.Cloud) MobCloud.Spawn(look, target.transform.position.x, target, damage * 0.35f);
                    else if (curMove.kind == MobMoves.Kind.Scream)
                    {
                        var mouth = (Vector2)transform.position + new Vector2(Side() * 0.5f, 0.3f);
                        MobRing.Spawn(look, mouth, curMove.max);
                        if (to.magnitude <= curMove.max + 0.3f)
                        {
                            float before = target.Current;
                            target.TakeDamage(damage * 0.5f);
                            var status = before > target.Current ? target.GetComponent<Player.HeroStatus>() : null;
                            if (before > target.Current && curMove.push > 0) HeroShove.Apply(target, Mathf.Sign(to.x) * curMove.push);
                            else if (status != null) { if (curMove.slow) status.Slow(0.5f, 1.5f); else status.Root(0.6f); }
                        }
                    }
                    else if (Ahead() && Mathf.Abs(to.x) <= curMove.max + 0.3f && Mathf.Abs(to.y) < 2f)
                    {
                        float before = target.Current;
                        Strike();
                        // the Brander's brand: the hero burns for a while (Balance-free: a fifth of the blow a second)
                        if (curMove.burn > 0 && before > target.Current)
                            target.GetComponent<Player.HeroStatus>()?.Burn(damage * 0.2f, curMove.burn);
                    }
                    windupTimer = -1f;
                    moveTimer = curMove.cooldown;
                    cooldownTimer = attackCooldown + Mathf.Max(0f, beamLeft);
                    curMove = null;
                    anim?.Release();
                }
                else if (curMove != null && windupTimer >= curMove.windup)
                {
                    // the spring: a hop toward the hero, landing a little short of him
                    windupTimer = -1f;
                    moveTimer = curMove.cooldown;
                    anim?.Release();
                    airLeft = curMove.air;
                    bool flyer = curMove.kind is MobMoves.Kind.Dive or MobMoves.Kind.Swoop;
                    float vmax = flyer ? 20f : 12f;   // a dive covers up to 6 units in 0.3 s
                    // a swoop aims 2.5 units past the hero and flies through him; a leap or dive stops short of him
                    float dx = Aim().x - transform.position.x;
                    float aimX = curMove.kind == MobMoves.Kind.Swoop ? dx + Side() * 2.5f
                        : curMove.kind == MobMoves.Kind.Charge ? dx + Side() * (curMove.fireTrail ? 3f : 1.5f)   // the burning wolf runs on clear of him
                        : dx - Side() * reach * 0.75f;
                    if (curMove.kind == MobMoves.Kind.Charge) vmax = curMove.fireTrail ? 20f : 16f;
                    leapVx = Mathf.Clamp(aimX / curMove.air, -vmax, vmax);
                    leapVy = flyer ? Mathf.Clamp((to.y + 0.3f) / curMove.air, -vmax, vmax) : curMove.kind == MobMoves.Kind.Charge ? 0f : 5f;
                    swoopHit = false;
                    rb.linearVelocity = new Vector2(leapVx, leapVy);
                    if (curMove.kind == MobMoves.Kind.Swoop && curMove.burn > 0) MobSparks.Spawn(look, bodySr.transform, curMove.air, target, damage * 0.2f);
                    if (curMove.fireTrail) MobFireTrail.Spawn(look, bodySr.transform, curMove.air, target, damage * 0.3f);
                }
                else if (curMove == null && windupTimer >= windup)
                {
                    if (Near()) Strike();
                    if (extraHits != null) { hitClock = 0f; nextExtra = 0; }
                    if (look == "living_cage")
                    {
                        // the cage banged down on the floor ahead of him: the ground shakes, dust rolls out from under it
                        GameFeel.Shake(0.18f, 0.2f);
                        float side = Side();
                        MobDust.Spawn(look, new Vector2(transform.position.x + side * 2.1f, bodySr.transform.position.y), 1, 4);
                    }
                    if (look == "eye_hoarder")
                    {
                        // his whole mass drops with the palm: the ground shakes, dust from under him
                        GameFeel.Shake(0.15f, 0.18f);
                        MobDust.Spawn(look, new Vector2(transform.position.x + Side() * 0.7f, bodySr.transform.position.y), 4, 4);
                    }
                    if (MobMoves.EchoOf(look) is { } echo)
                    {
                        // it glides back out of its echo, which strikes again where it stood
                        MobEcho.Spawn(look, echo, bodySr, target, damage * 0.6f, reach);
                        driftLeft = 0.35f;
                        driftDir = -Side();
                    }
                    windupTimer = -1f;
                    cooldownTimer = attackCooldown;
                    anim?.Release();
                    if (attackFrames != null) { attackAnim = 0f; ShowFrame(1); }
                }
            }
            else if (moves != null && moveTimer <= 0 && cooldownTimer <= 0 && (flying || Mathf.Abs(to.y) < 1.5f)
                     && !FalseWall.Between(transform.position, target.transform.position) && Pick(Mathf.Abs(to.x)) is { } m)   // not through a secret room's wall
            {
                Face();   // a chained swing may start while the last one still holds its side
                curMove = m;
                if (m.max > Balance.RangedFrom) TakeTurn();
                windupTimer = 0f;
                anim?.Play(m.anim);
            }
            else if (inReach && cooldownTimer <= 0)
            {
                Face();
                windupTimer = 0f;
                ShowFrame(0);
                anim?.Play(anim.Chain(anim.Strike));
            }
        }

        /// <summary>The Quake's two waves of stone along the floor, one each way from the fists (fx frames of the mob):
        /// they follow the ground and break off at the end of the ledge or slab it stands on.</summary>
        void QuakeWaves()
        {
            var frames = new Sprite[3];
            for (int k = 0; k < 3; k++) frames[k] = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_{k}", warnIfMissing: false);
            if (frames[0] == null || !Grounding.Floor(transform.position, 0.8f - bodyY * transform.localScale.y, out var under)) return;
            foreach (int dir in new[] { -1, 1 })
            {
                var start = under;
                if (!Grounding.Along(ref start, dir * 1.2f)) continue;   // no floor for it on this side
                var go = new GameObject("Quake Wave");
                go.transform.position = start;
                var sr = SpriteFactory.AddRenderer(go, frames[0], Color.white, 17);
                sr.flipX = dir > 0;   // drawn running left
                var w = go.AddComponent<BossWave>();
                w.target = target;
                w.velocity = dir * 6f;
                w.damage = damage;
                w.color = look == "drowned_mourner" ? new Color(0.55f, 0.9f, 0.95f) : new Color(0.7f, 0.4f, 1f);
                w.frames = frames;
                w.half = 0.6f;
                w.top = 0.55f;   // low: jumped over
                w.along = true;
                w.floorY = start.y;
            }
        }

        /// <summary>A missile (the mob's fx frames) flying level at the hero's head height: dodged by a roll.</summary>
        void HeadShot(float dir)
        {
            var frames = new Sprite[3];
            for (int k = 0; k < 3; k++) frames[k] = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_{k}", warnIfMissing: false);
            if (frames[0] == null) return;
            float feet = transform.position.y + bodyY * transform.localScale.y;
            var go = new GameObject("Mob Shot");
            // its sprite stands on its bottom row: the middle of a 7 px tear at 1.5 units, the hero's head
            go.transform.position = new Vector3(transform.position.x + dir * 0.8f, feet + 1.5f - 3.5f / ArtKit.PPU, 0);
            var sr = SpriteFactory.AddRenderer(go, frames[0], Color.white, 17);
            sr.flipX = dir > 0;   // drawn flying left
            var w = go.AddComponent<BossWave>();
            w.target = target;
            w.velocity = dir * 7f;
            w.damage = damage;
            w.color = new Color(0.55f, 0.9f, 0.95f);
            w.frames = frames;
            w.half = 0.5f;
            w.top = 3f;   // at head height: not jumped
            w.floorY = feet;
            w.bottom = 1.3f;   // over the head of a hero standing lower
        }

        MobMoves.Move Pick(float dist)
        {
            // a dive, a cloud or a wavy volley is a flyer's, the rest a walker's; of those in range one at random
            MobMoves.Move pick = null;
            int n = 0;
            bool mayCast = MayCast;
            foreach (var m in moves)
                if (dist >= m.min && dist <= m.max && (mayCast || m.max <= Balance.RangedFrom)
                    && (m.kind == MobMoves.Kind.Scream || (m.kind is MobMoves.Kind.Dive or MobMoves.Kind.Cloud or MobMoves.Kind.WavyShot or MobMoves.Kind.Swoop or MobMoves.Kind.Coals or MobMoves.Kind.Gaze) == flying)
                    && Random.Range(0, ++n) == 0) pick = m;
            return pick;
        }

        void FixedUpdate()
        {
            // In a move the boss's script owns the body; a boss with frames still never slides while they play
            // (the charge's run is a loop, not Busy, so its speed is kept).
            if (!Health.IsDead && Scripted && anim?.Busy == true) rb.linearVelocity = new Vector2(0, rb.linearVelocity.y);
            if (Health.IsDead || Scripted) return;
            float move = 0;
            // A boss with drawn frames waits for its swing or move to finish: walking during it made her slide.
            if (aggro && stunTimer <= 0 && windupTimer < 0 && anim?.Busy != true && target != null && !target.IsDead)
            {
                float dx = target.transform.position.x - transform.position.x;
                float away = moveTimer > 0 ? MobMoves.KeepAway(look) : 0f;
                if (away > 0)
                {
                    // hit and run: out of reach until its next move is ready
                    if (Mathf.Abs(dx) < away - 0.3f) move = -Mathf.Sign(dx) * speed;
                    else if (Mathf.Abs(dx) > away + 0.3f) move = Mathf.Sign(dx) * speed;
                }
                else if (Mathf.Abs(dx) > reach * 0.75f) move = Mathf.Sign(dx) * speed;
                if (!flying && Kind != EnemyKind.Boss) move = Navigate(move);
            }
            if (droppedThrough != null && (dropTimer -= Time.fixedDeltaTime) <= 0)
            {
                Physics2D.IgnoreCollision(OwnCollider, droppedThrough, false);
                droppedThrough = null;
            }
            float vy = rb.linearVelocity.y;
            // No gravity pulls a flyer back after a launch, so steer it back to its hover height.
            // Only when it is close to the hero does it come down to his head height (from 5 units away, fully
            // by 2.5); further off it keeps its own hover height, so a flock does not bob with every jump of his.
            if (flying)
            {
                float want = hoverY;
                if (aggro && target != null && !target.IsDead)
                {
                    float near = Mathf.InverseLerp(5f, 2.5f, Mathf.Abs(target.transform.position.x - rb.position.x));
                    want = Mathf.Lerp(hoverY, target.transform.position.y + 0.7f, near);
                }
                // Down slowly and evenly (it dived on the hero before); back up as quick as ever.
                float wantVy = Mathf.Max((want - rb.position.y) * 4f, -Balance.FlyerSinkSpeed);
                vy = Mathf.Lerp(vy, wantVy, 6f * Time.fixedDeltaTime);
            }
            if (airLeft >= 0) move = leapVx;       // in the air on a leap or a dive
            if (airLeft >= 0 && flying) vy = leapVy;
            if (anim?.Busy == true) knockX = 0;   // stands still while a swing or move is on screen
            if (driftLeft > 0 && !Health.IsDead) { driftLeft -= Time.fixedDeltaTime; move = driftDir * 3.5f; }
            rb.linearVelocity = new Vector2(move + knockX, vy);
            knockX = Mathf.Lerp(knockX, 0, 8f * Time.fixedDeltaTime);

            // Kept inside a locked fight (ambush, boss arena); mobs elsewhere in the level are left alone.
            var p = rb.position;
            if (p.x < Arena.MinX - 1.5f || p.x > Arena.MaxX + 1.5f) return;
            float cx = Arena.ClampX(p.x);
            if (cx == p.x) return;
            // The edge of a locked fight can lie inside a wall next to it: a mob is not put in there.
            var rock = Physics2D.OverlapPoint(new Vector2(cx, p.y), Grounding.ShotMask);
            if (rock == null || rock.isTrigger || rock.usedByEffector) { rb.position = new Vector2(cx, p.y); knockX = 0; }
        }

        // ---------------------------------------------------------------- finding the way to the hero (ground mobs)

        /// <summary>
        /// How high a ground monster jumps at most: no higher than the hero (~2.85). A higher spot is reached by the
        /// lower platform / step first, the way the hero does it; with no such way up it does not jump at all.
        /// </summary>
        const float MaxJump = 2.6f;
        const int Solid = 1 << 0;   // level geometry: ground, ledges, walls, one-way platforms
        float jumpCooldown, routeTimer, routeX = float.NaN, routeTop, heroFloor;
        Collider2D ownCollider, droppedThrough;
        float dropTimer;
        float airVx = float.NaN;   // horizontal speed for the jump in progress, so it lands where it aimed
        Collider2D OwnCollider => ownCollider ??= GetComponent<Collider2D>();

        /// <summary>
        /// Ground monsters always find their way to the hero: they jump onto a ledge or over a wall in the way,
        /// climb toward a hero standing higher (by the reachable surface nearest to him), jump a gap to a higher
        /// platform, and drop through a one-way platform to a hero below. Returns the horizontal speed to walk at.
        /// </summary>
        float Navigate(float move)
        {
            jumpCooldown -= Time.fixedDeltaTime;
            routeTimer -= Time.fixedDeltaTime;
            float x = rb.position.x;
            float feet = rb.position.y + bodyY * transform.localScale.y;
            float halfW = OwnCollider.bounds.extents.x;
            var under = Physics2D.OverlapBox(new Vector2(x, feet - 0.06f), new Vector2(halfW * 1.6f, 0.12f), 0f, Solid);
            bool grounded = under != null && rb.linearVelocity.y <= 0.1f && under != droppedThrough;
            if (grounded) airVx = float.NaN;
            else if (!float.IsNaN(airVx)) return airVx;   // mid-jump: keep the speed that reaches the landing spot

            // Where the hero stands, and the best surface to climb toward him (re-planned a few times a second).
            if (routeTimer <= 0)
            {
                routeTimer = 0.3f;
                var down = Physics2D.Raycast(target.transform.position, Vector2.down, 30f, Solid);
                heroFloor = down.collider != null ? down.point.y : Arena.GroundY;
                routeX = heroFloor - feet > 1f ? FindClimb(x, feet, target.transform.position.x, out routeTop) : float.NaN;
            }
            float rise = heroFloor - feet;

            if (rise > 1f && !float.IsNaN(routeX))
            {
                // The hero is higher: walk under / up to the surface that leads up to him, then jump onto it.
                float to = routeX - x;
                move = Mathf.Abs(to) > 0.4f ? Mathf.Sign(to) * speed : 0f;
                if (grounded && Mathf.Abs(to) <= 0.6f && Jump(routeTop - feet, routeX)) return airVx;
            }
            else if (rise < -1f && grounded && under.usedByEffector && Mathf.Abs(target.transform.position.x - x) < 4f)
            {
                // The hero is below and this is a one-way platform: drop through it.
                droppedThrough = under;
                Physics2D.IgnoreCollision(OwnCollider, under, true);
                dropTimer = 0.45f;
                return move;
            }

            if (move == 0 || !grounded) return move;
            float dir = Mathf.Sign(move);

            // A ledge or a wall in the way: jump onto / over it if it is not too tall.
            var wall = Physics2D.Raycast(new Vector2(x, feet + 0.3f), new Vector2(dir, 0), halfW + 0.35f, Solid);
            if (wall.collider != null && !wall.collider.usedByEffector)
            {
                if (SurfaceTop(wall.point.x + dir * 0.3f, feet, 0.3f, out float top) && Jump(top - feet, wall.point.x + dir * 0.8f))
                    return airVx;
                return move;
            }

            // The floor ends ahead and the hero is not below: jump the gap if there is a surface to land on.
            float ahead = x + dir * (halfW + 0.3f);
            // (from above the feet: the ground is a thin edge now, a ray starting under a rising ramp would miss it)
            if (rise > -0.5f && !Physics2D.Raycast(new Vector2(ahead, feet + 0.6f), Vector2.down, 1.2f, Solid))
                for (float d = 1f; d <= 2.6f; d += 0.4f)
                    if (SurfaceTop(x + dir * (halfW + d), feet, -0.6f, out float top))
                    {
                        if (Jump(top - feet, x + dir * (halfW + d + 0.6f))) return airVx;
                        break;
                    }
            return move;
        }

        /// <summary>The top of the level geometry at x, if it lies between feet + minRise and feet + MaxJump.</summary>
        bool SurfaceTop(float x, float feet, float minRise, out float top)
        {
            top = 0;
            float from = feet + MaxJump + 0.3f;
            var hit = Physics2D.Raycast(new Vector2(x, from), Vector2.down, from - (feet + minRise), Solid);
            // distance 0: the ray started inside something (a ceiling), not a surface to stand on
            if (hit.collider == null || hit.distance < 0.01f || hit.normal.y < 0.7f) return false;
            top = hit.point.y;
            return top <= feet + MaxJump && top >= feet + minRise;
        }

        /// <summary>
        /// The x of the reachable surface above the feet (within 6 units) closest to the hero, or NaN if there is none.
        /// Only points with the same surface half a unit to each side: never its very edge, which a jump would miss.
        /// </summary>
        float FindClimb(float x, float feet, float heroX, out float top)
        {
            float best = float.NaN, bestScore = float.MaxValue;
            top = 0;
            for (float sx = x - 6f; sx <= x + 6f; sx += 0.5f)
            {
                if (!SurfaceTop(sx, feet, 0.6f, out float t)) continue;
                if (!SurfaceTop(sx - 0.5f, feet, 0.6f, out float l) || !SurfaceTop(sx + 0.5f, feet, 0.6f, out float r)
                    || Mathf.Abs(l - t) > 0.15f || Mathf.Abs(r - t) > 0.15f) continue;
                float score = Mathf.Abs(sx - heroX) + 0.3f * Mathf.Abs(sx - x);
                if (score < bestScore) { bestScore = score; best = sx; top = t; }
            }
            return best;
        }

        /// <summary>
        /// Jumps `height` up (plus a little to clear the edge) and sets the sideways speed that lands it at landX,
        /// at most a dash's worth. False while the last jump is still cooling down.
        /// </summary>
        bool Jump(float height, float landX)
        {
            if (jumpCooldown > 0) return false;
            jumpCooldown = 0.5f;
            height = Mathf.Clamp(height, 0f, MaxJump);
            float g = -Physics2D.gravity.y * rb.gravityScale;
            // 0.45 to spare: the feet must clear a one-way platform's top, or the mob sinks back through it
            float vy = Mathf.Sqrt(2f * g * (height + 0.45f));
            float air = (vy + Mathf.Sqrt(Mathf.Max(0f, vy * vy - 2f * g * height))) / g;   // until it is back down at the top
            airVx = Mathf.Clamp((landX - rb.position.x) / air, -6f, 6f);
            rb.linearVelocity = new Vector2(airVx, vy);
            return true;
        }

        void OnDied()
        {
            // First: Destroy waits for the end of the frame anyway, and a throw below must not leave a corpse that an ambush counts.
            Destroy(gameObject);
            // (a boss that plays its own death, BossAnimator or KingBoss, is not hidden under the burst)
            if (!Scripted && (anim == null || !anim.HasDeath))   // KingBoss leaves its own death frames too
                FadeAndDie.Spawn(SpriteFactory.Circle, new Color(1f, 0.5f, 0.3f, 0.8f), transform.position, 0, 1f, 0.3f, Kind == EnemyKind.Boss ? 5f : 2.2f);
            if (Kind == EnemyKind.Boss) { GameFeel.Shake(0.4f, 0.5f); GameFeel.HitStop(0.2f); }
            if (MobMoves.Bursts(look))
            {
                var was = Blow.Acting;
                Blow.Acting = Sign("Spore Burst");
                MobBurst.Spawn(look, bodySr.transform.position, target, damage * 1.3f);
                Blow.Acting = was;
            }
            if (NoRewards) return;   // the test room (Dev/MobTestRoom): no XP, gold or loot, the save stays as it was
            // The final boss drops Aurelian's Crown (once per save) and nothing else: no gold, crystals, keys, gear or materials.
            bool king = Kind == EnemyKind.Boss && GameState.CurrentStageId == Items.ItemCatalog.CrownZone;
            if (king)
            {
                Player.HeroProgress.AddXp(Mathf.RoundToInt(Balance.BossXp * (1f + Tier * Balance.XpPerTier) * Balance.MonsterXp(Items.LootTable.MonsterLevel(Tier), Player.HeroProgress.Level) * (1f + Player.HeroStats.Current.xpBonus) * Balance.Reward));
                Items.ItemDrop.SpawnCrown(transform.position);
                Story.Quests.OnKill(GameState.CurrentStageId, Elite);
                return;
            }
            // Coins: more of them than before, and each worth 1 + tier / 6 (rewards keep up with the prices of level-150 gear).
            int gold = Mathf.RoundToInt(Kind switch { EnemyKind.Boss => 40, EnemyKind.Brute => 4, _ => 2 } * (Elite ? 5 : 1) * Balance.Reward);
            Coin.Burst(transform.position, gold, value: 1 + Tier / 6);
            if (Random.value < Balance.KeyMonster * Balance.Reward) Items.ItemDrop.SpawnResource(GameState.KeyId, transform.position);
            if (Has(EliteAffix.Explosive))
            {
                var was = Blow.Acting;
                Blow.Acting = Sign("Death Blast");
                EliteBlast.Spawn(transform.position, target, damage * 1.5f);
                Blow.Acting = was;
            }
            int crystals = Balance.Crystals(Kind == EnemyKind.Boss ? 5 + Random.Range(0, 4) : Elite ? 1 + Random.Range(0, 2) : 0, Tier);
            if (crystals > 0) Coin.Burst(transform.position, crystals, crystals: true);
            // Experience and loot (see LootTable for the chances).
            float xp = Kind switch { EnemyKind.Boss => Balance.BossXp, EnemyKind.Brute => Balance.BruteXp, _ => Balance.GruntXp } * (Elite ? Balance.EliteXpMult : 1f);
            Player.HeroProgress.AddXp(Mathf.RoundToInt(xp * (1f + Tier * Balance.XpPerTier) * Balance.MonsterXp(Items.LootTable.MonsterLevel(Tier), Player.HeroProgress.Level) * (1f + Player.HeroStats.Current.xpBonus) * Balance.Reward));
            var source = Kind == EnemyKind.Boss ? Items.DropSource.Boss : Elite ? Items.DropSource.Elite
                       : Kind == EnemyKind.Brute ? Items.DropSource.Brute : Items.DropSource.Monster;
            Items.ItemDrop.Spawn(source, transform.position);
            Items.ItemDrop.MaybeGem(Kind, Elite, transform.position);
            Items.Crafting.MaybeDrop(Kind, Elite, transform.position);
            Player.PotionBelt.MaybeDrop(Kind, Elite, transform.position);
            Story.Quests.OnKill(GameState.CurrentStageId, Elite);
        }
    }
}
