using System.Collections;
using Uncrowned.Combat;
using Uncrowned.Core;
using Uncrowned.Enemies;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Uncrowned.Player
{
    public enum Ability { Combo, Dash, WideSwing, WarCry, Ultimate }

    /// <summary>
    /// Greatsword warrior kit. Skills cost mana; basic attacks are free and restore a little mana on hit.
    /// The ultimate "Crown's Judgement" launches nearby enemies, then slams them down for fixed damage.
    /// Numbers are first-pass placeholders for tuning.
    /// </summary>
    [RequireComponent(typeof(PlayerController), typeof(Mana), typeof(Health))]
    public class WarriorCombat : MonoBehaviour, IStatusSource
    {
        public void CollectStatus(System.Collections.Generic.List<StatusEntry> into)
        {
            if (WarCryActive) into.Add(new StatusEntry { icon = "s_warcry", name = "War Cry", left = warCryTimer, total = warCryDuration });
            if (shield > 0 && WarCryActive) into.Add(new StatusEntry { icon = "s_stoneskin", name = "Iron Will", left = warCryTimer, total = warCryDuration });
        }

        /// <summary>The hero in the running location (for HeroStats' incoming-damage hook).</summary>
        public static WarriorCombat Live { get; private set; }

        // Skill stages (SkillBooks.Stages): [ability, stage] from the skill levels.
        readonly bool[,] stage = new bool[5, 2];
        bool Stage(Ability a, int i) => stage[(int)a, i];
        float shield;
        bool tempest;

        /// <summary>Iron Will: the War Cry shield soaks damage first; returns what gets through.</summary>
        public float Absorb(float amount)
        {
            if (shield <= 0 || !WarCryActive) return amount;
            float soak = Mathf.Min(shield, amount);
            shield -= soak;
            return amount - soak;
        }

        [Header("Movement while attacking")]
        [Tooltip("Walk speed multiplier while a swing is in progress.")]
        public float attackMoveSpeed = 0.675f;

        [Header("Combo (LMB) — free")]
        public float[] comboDamage = { 10f, 10f, 16f };
        public float comboRange = 2.55f;
        public float comboArc = 110f;
        public float comboFinisherArc = 170f;
        public float comboStep = 0.28f;
        public float comboWindow = 0.8f;
        public float manaPerHit = 3f;

        [Header("Dash (Shift)")]
        public float dashDamage = 12f;
        public float dashDistance = 6.75f;
        public float dashTime = 0.2f;
        public float dashCooldown = 4f;
        public float dashHitRadius = 1.35f;
        public float dashMana = 19f;

        [Header("Roll (Ctrl)")]
        [Tooltip("Distance of one roll on flat ground, in units.")]
        public float rollDistance = 4.8f;
        [Tooltip("Length of the roll; the frames are spread over it.")]
        public float rollTime = 0.36f;   // the hero takes no damage for the whole roll
        public float rollCooldown = 4f;

        [Header("Wide Swing (RMB)")]
        [Tooltip("Base damage of each cut; the swing cuts wideCuts times.")]
        public float wideDamage = 7f;
        public int wideCuts = 4;
        public float wideRange = 3.45f;
        public float wideCooldown = 5f;
        public float wideMana = 25f;

        [Header("War Cry (Q)")]
        public float warCryDuration = 6f;
        public float warCryAttackSpeed = 1.2f;
        public float warCryDamage = 1.2f;
        public float warCryCooldown = 15f;
        public float warCryMana = 38f;

        [Header("Crown's Judgement (R)")]
        public float ultLaunchDamage = 15f;
        public float ultLaunchRadius = 4.5f;
        public float ultSlamDamage = 75f;
        public float ultSlamRadius = 4.95f;
        [Tooltip("Time from the launching sweep to the vertical cleave (matches the salto animation).")]
        public float ultDelay = 0.74f;
        public float ultCooldown = 20f;
        public float ultMana = 63f;

        public Mana Mana { get; private set; }
        public bool WarCryActive => warCryTimer > 0;

        PlayerController controller;
        Health health;
        Rigidbody2D rb;
        PlayerAppearance look;

        // Animation frames from the knight pack (see PlayerAppearance). "~" = mirrored frame.
        static readonly string[] SlashA = { "atkA0", "atkA1", "atkA2", "atkA3", "atkA4" };
        static readonly string[] SlashB = { "atkB0", "atkB1", "atkB2", "atkB3" };
        // Spin: a full 360 of the blade around the waist (hand-drawn spin0..7).
        static readonly string[] Spin = { "spin0", "spin1", "spin2", "spin3", "spin4", "spin5", "spin6", "spin7" };
        static readonly string[] DashPose = { "dash0", "dash1", "dash0", "dash1" };
        // Roll (Tools/ArtGen/hero_roll.py), in 30 ms ticks: crouch, push-off face down, ball upside down, ball on
        // its back, rising. Stretched over rollTime.
        static readonly string[] RollFrames = Ticks(("roll0", 3), ("roll1", 2), ("roll2", 2), ("roll3", 2), ("roll4", 3));
        static readonly string[] Shout = { "cry0", "cry1", "cry2", "cry1", "cry2" };
        static readonly Color BerserkDark = new(1f, 0.32f, 0.3f);
        static readonly Color BerserkBright = new(1f, 0.55f, 0.45f);
        // Ult (hand-drawn ult0..12), in 30 ms ticks: launching horizontal sweep, quick salto, then a heavy vertical cleave.
        const float UltTick = 0.03f;
        static readonly string[] UltWindup = Ticks(
            ("ult0", 3), ("ult1", 5), ("ult2", 5), ("ult3", 2),               // crouch + horizontal sweep that throws enemies up
            ("ult4", 2), ("ult5", 2), ("ult6", 2), ("ult7", 2),               // salto
            ("ult8", 4), ("ult9", 1));                                       // unfold at the top, start of the downward arc
        static readonly string[] UltSlam = Ticks(("ult10", 11), ("ult11", 5), ("ult12", 8)); // impact, shockwave, settle
        const float UltLaunchAt = 0.1f; // the sweep connects on ult1

        static string[] Ticks(params (string frame, int ticks)[] parts)
        {
            var list = new System.Collections.Generic.List<string>();
            foreach (var (frame, ticks) in parts)
                for (int i = 0; i < ticks; i++) list.Add(frame);
            return list.ToArray();
        }

        readonly float[] cooldown = new float[5];
        readonly float[] cooldownMax = new float[5];
        readonly float[] manaCost = new float[5];
        float busy;
        float actionLock; // no other skill or attack until the current one's animation has finished
        int comboIndex;
        float comboTimer;
        /// <summary>Blows of the sword chain already struck (0..2): the next is the heavy one at 2.</summary>
        public int ComboStep => comboTimer > 0 ? comboIndex : 0;
        float warCryTimer;
        bool ulting;
        bool spinning, dashing, rolling;   // Sweeping Arc and Dash cannot be cut by a roll; a roll cannot start a roll
        float rollReady;
        float rollFreeAt, rollLock;   // the HUD's roll slot: when the next roll can start, and the wait it sweeps over

        /// <summary>For the HUD: 0 = a roll can start, 1 = one just started (the roll itself, then its cooldown).</summary>
        public float RollCooldownFraction => rollLock > 0 ? Mathf.Clamp01((rollFreeAt - Time.time) / rollLock) : 0f;
        /// <summary>False while rooted, stunned, mid-dash or mid-spin: the HUD dims the roll slot.</summary>
        public bool RollAllowed => !spinning && !dashing && controller.SpeedMultiplier > 0 && controller.StatusSlow > 0 && !controller.ForcedVelocity.HasValue;

        static HeroStats Stats => HeroStats.Current;
        float AttackSpeed => (WarCryActive ? warCryAttackSpeed : 1f) * Stats.attackSpeed;
        float DamageMult => (WarCryActive ? warCryDamage : 1f) * Stats.SkillMult
                            * (Stats.unbroken && health != null && health.Current < health.max * 0.35f ? 1.2f : 1f);

        void OnEnable() => Live = this;
        void OnDisable() { if (Live == this) Live = null; }

        void Awake()
        {
            controller = GetComponent<PlayerController>();
            Mana = GetComponent<Mana>();
            health = GetComponent<Health>();
            rb = GetComponent<Rigidbody2D>();
            look = GetComponent<PlayerAppearance>();

            // Skill levels from tomes (SkillBooks): each level above 1 adds to its skill.
            float L(Ability a) => HeroProgress.AbilityLevel(a) - 1;
            for (int i = 0; i < comboDamage.Length; i++) comboDamage[i] *= 1f + 0.08f * L(Ability.Combo);
            dashDamage *= 1f + 0.08f * L(Ability.Dash);
            dashCooldown *= 1f - 0.03f * L(Ability.Dash);
            wideDamage *= 1f + 0.08f * L(Ability.WideSwing);
            wideCuts += (int)L(Ability.WideSwing) / 4;
            warCryDuration += 0.5f * L(Ability.WarCry);
            warCryDamage += 0.02f * L(Ability.WarCry);
            ultLaunchDamage *= 1f + 0.1f * L(Ability.Ultimate);
            ultSlamDamage *= 1f + 0.1f * L(Ability.Ultimate);
            ultCooldown *= 1f - 0.03f * L(Ability.Ultimate);
            for (int a = 0; a < 5; a++)
                for (int i = 0; i < 2; i++) stage[a, i] = SkillBooks.Has((Ability)a, i);
            if (Stage(Ability.WideSwing, 1)) wideCuts *= 2;   // Tempest

            // Gear and skill-tree passives (HeroStats).
            var st = Stats;
            dashCooldown *= st.cooldownMult;
            wideCooldown *= st.cooldownMult;
            warCryCooldown *= st.cooldownMult;
            ultCooldown *= st.cooldownMult * st.ultCooldownMult;
            wideCuts += st.extraCuts;
            warCryDuration += st.warCryBonus;
            ultSlamDamage *= st.ultDamageMult;
            dashCooldown *= st.dashCooldownMult;   // Wind Walker
            dashDamage *= st.dashDamageMult;
            // Item stats: skill / basic damage, reach, mana cost.
            for (int i = 0; i < comboDamage.Length; i++) comboDamage[i] *= 1f + st.basicDamage;
            dashDamage *= 1f + st.skillDamage;
            wideDamage *= 1f + st.skillDamage;
            ultLaunchDamage *= 1f + st.skillDamage;
            ultSlamDamage *= 1f + st.skillDamage;
            comboRange *= 1f + st.area * 0.5f;
            wideRange *= 1f + st.area;
            ultLaunchRadius *= 1f + st.area;
            ultSlamRadius *= 1f + st.area;
            dashMana *= 1f - st.manaCost;
            wideMana *= 1f - st.manaCost;
            warCryMana *= 1f - st.manaCost;
            ultMana *= 1f - st.manaCost;

            cooldownMax[(int)Ability.Dash] = dashCooldown;
            cooldownMax[(int)Ability.WideSwing] = wideCooldown;
            cooldownMax[(int)Ability.WarCry] = warCryCooldown;
            cooldownMax[(int)Ability.Ultimate] = ultCooldown;

            manaCost[(int)Ability.Dash] = dashMana;
            manaCost[(int)Ability.WideSwing] = wideMana;
            manaCost[(int)Ability.WarCry] = warCryMana;
            manaCost[(int)Ability.Ultimate] = ultMana;
        }

        /// <summary>0 = ready, 1 = just used.</summary>
        public float CooldownFraction(Ability a)
        {
            float max = cooldownMax[(int)a];
            return max <= 0 ? 0 : Mathf.Clamp01(cooldown[(int)a] / max);
        }

        public float CooldownRemaining(Ability a) => Mathf.Max(0, cooldown[(int)a]);
        public bool CanAfford(Ability a) => Mana.Has(manaCost[(int)a]);

        void Update()
        {
            for (int i = 0; i < cooldown.Length; i++) cooldown[i] -= Time.deltaTime;
            busy -= Time.deltaTime;
            actionLock -= Time.deltaTime;
            comboTimer -= Time.deltaTime;
            if (comboTimer <= 0) comboIndex = 0;
            if (warCryTimer > 0) warCryTimer -= Time.deltaTime;
            // Berserk: the hero glows pulsing red for as long as War Cry lasts.
            if (look != null)
                look.Tint = WarCryActive && !health.IsDead
                    ? Color.Lerp(BerserkDark, BerserkBright, 0.5f + 0.5f * Mathf.Sin(Time.time * 9f))
                    : null;

            controller.FacingLocked = (actionLock > 0 && !tempest) || ulting;
            if (!ulting) controller.SpeedMultiplier = busy > 0 && !tempest ? attackMoveSpeed : 1f;
            if (health.IsDead || ulting) return;
            if (UI.GameMenus.AnyOpen || UI.SceneTransition.Busy) return;   // towns do not pause under their windows

            var kb = Keyboard.current;
            var mouse = Mouse.current;
            if (kb == null || mouse == null) return;

            // The roll cuts the sword chain and War Cry's shout; not the ult, the Sweeping Arc or a dash.
            if ((kb.leftCtrlKey.wasPressedThisFrame || kb.rightCtrlKey.wasPressedThisFrame) && CanRoll()) { StartCoroutine(Roll()); return; }
            if (actionLock > 0) return;

            if (kb.rKey.wasPressedThisFrame && Use(Ability.Ultimate)) { StartCoroutine(Ultimate()); return; }
            if ((kb.leftShiftKey.wasPressedThisFrame || kb.rightShiftKey.wasPressedThisFrame) && Use(Ability.Dash)) { StartCoroutine(Dash()); return; }
            if (kb.qKey.wasPressedThisFrame && Use(Ability.WarCry)) WarCry();
            if (busy > 0) return;
            if (mouse.rightButton.wasPressedThisFrame && Use(Ability.WideSwing)) { StartCoroutine(WideSwing()); return; }
            if (mouse.leftButton.isPressed) ComboHit();
        }

        /// <summary>Checks cooldown and mana; on success spends the mana and starts the cooldown.</summary>
        bool Use(Ability a)
        {
            if (cooldown[(int)a] > 0 || !Mana.TrySpend(manaCost[(int)a])) return false;
            cooldown[(int)a] = cooldownMax[(int)a];
            return true;
        }

        // ---------- Abilities ----------

        void ComboHit()
        {
            // Sword Chain turns on the spot: every hit faces the cursor, nothing waits for the last swing to end.
            controller.FaceAim();
            bool finisher = comboIndex == 2;
            float arc = finisher ? comboFinisherArc : comboArc;
            float range = finisher ? comboRange * 1.15f : comboRange;
            float hitDamage = comboDamage[comboIndex] * (finisher ? Stats.finisherMult : 1f);
            // Rending Blows: the heavy third hit makes them bleed.
            System.Action<Enemy, float> bleed = finisher && Stage(Ability.Combo, 0) ? (e, dealt) => e.Bleed(dealt * 0.4f, 3f) : null;
            // Light push and no stun: a grunt walks 3 u/s, so the blows only slow it, they never drive it back.
            int hits = Strike(controller.Aim, range, arc, hitDamage, finisher ? 2f : 1f, finisher && Stats.finisherCrit, bleed, stun: 0f);
            if (finisher && Stage(Ability.Combo, 1)) BladeWave(hitDamage * 0.8f);
            if (hits > 0) Mana.Restore(manaPerHit);
            // Echo of the First Crown: the hit may land a second time.
            if (hits > 0 && Stats.echoStrike > 0 && Random.value < Stats.echoStrike)
                Strike(controller.Aim, range, arc, comboDamage[comboIndex] * (finisher ? Stats.finisherMult : 1f), 0.5f, stun: 0f);

            var color = finisher ? new Color(1f, 0.85f, 0.5f, 0.9f) : new Color(1f, 1f, 1f, 0.75f);
            SpawnArcFx(controller.Aim, range, color);
            if (hits > 0)
            {
                GameFeel.HitStop(finisher ? 0.06f : 0.03f);
                GameFeel.Shake(finisher ? 0.15f : 0.06f, 0.1f);
            }

            busy = comboStep / AttackSpeed;
            Animate(comboIndex == 1 ? SlashB : SlashA, busy, lockAction: false);
            comboIndex = (comboIndex + 1) % 3;
            comboTimer = comboWindow;
        }

        /// <summary>Blade Storm: a crescent that flies ahead along the ground, cutting everything in a line.</summary>
        void BladeWave(float damage)
        {
            var dir = new Vector2(controller.Facing, 0);
            const float length = 8f;
            Core.Chest.HitInArc(transform.position, dir, length, 40f);
            foreach (var e in CombatUtil.EnemiesInArc(transform.position, dir, length, 360f).ToArray())
            {
                Vector2 to = e.transform.position - transform.position;
                if (to.x * dir.x < -0.3f || Mathf.Abs(to.y) > 1.6f) continue;
                Deal(e, damage * DamageMult);
                e.Knockback(new Vector2(dir.x * 4f, 0f));
            }
            var c = new Color(1f, 0.85f, 0.45f, 0.85f);
            for (int i = 1; i <= 5; i++)
            {
                Vector2 at = (Vector2)transform.position + dir * (i * 1.5f);
                if (!CombatUtil.Clear(transform.position, at)) break;   // a wall stops it, as it stops the damage
                FadeAndDie.Spawn(SpriteFactory.Arc, new Color(c.r, c.g, c.b, c.a * (1f - i * 0.12f)), at,
                    dir.x > 0 ? 0f : 180f, 1.6f, 0.1f + i * 0.04f, 1.3f);
            }
        }

        IEnumerator WideSwing()
        {
            // Hits both sides: the crowd-control swing. Damage lands while the blade goes round,
            // in cuts spread evenly over the spin, alternating front and behind.
            bool storm = Stage(Ability.WideSwing, 1);
            float duration = (storm ? 0.8f : 0.4f) / AttackSpeed;
            busy = duration;
            tempest = storm;
            spinning = true;
            Animate(Spin, duration);
            if (Stage(Ability.WideSwing, 0)) Pull(wideRange * 1.5f);   // Vortex

            var fx = new Color(0.7f, 0.9f, 1f, 0.85f);
            float elapsed = 0f;
            for (int i = 0; i < wideCuts; i++)
            {
                float at = duration * (i + 0.5f) / wideCuts;
                if (at > elapsed) { yield return new WaitForSeconds(at - elapsed); elapsed = at; }
                if (health.IsDead) { spinning = tempest = false; yield break; }

                bool last = i == wideCuts - 1;
                var side = new Vector2(i % 2 == 1 ? -controller.Facing : controller.Facing, 0f);
                int hits = Strike(side, wideRange, 360f, wideDamage, last ? 7f : 1.5f);
                SpawnArcFx(side, wideRange, fx);
                if (hits > 0) { GameFeel.HitStop(last ? 0.05f : 0.025f); GameFeel.Shake(last ? 0.12f : 0.06f, 0.08f); }
                if (storm && i % 3 == 2 && Stage(Ability.WideSwing, 0)) Pull(wideRange * 1.5f);
            }
            tempest = false;
            spinning = false;
        }

        /// <summary>Vortex: drags enemies within `radius` toward the hero.</summary>
        void Pull(float radius)
        {
            foreach (var e in CombatUtil.EnemiesInArc(transform.position, Vector2.right, radius, 360f))
            {
                float side = Mathf.Sign(e.transform.position.x - transform.position.x);
                float dist = Mathf.Abs(e.transform.position.x - transform.position.x);
                if (dist > 1f) e.Knockback(new Vector2(-side * Mathf.Min(9f, dist * 2.2f), 0f), 0.25f);
            }
            FadeAndDie.Spawn(SpriteFactory.Ring, new Color(0.6f, 0.85f, 1f, 0.6f), transform.position, 0, radius * 0.9f, 0.3f, 0.4f);
        }

        IEnumerator Dash()
        {
            // The only horizontal-only skill: dashes toward the side the mouse is on.
            Vector2 dir = new Vector2(controller.Facing, 0);
            Vector2 start = transform.position;
            dashing = true;
            float gravity = rb.gravityScale;
            rb.gravityScale = 0f;
            health.Invulnerable = true;
            controller.ForcedVelocity = dir * (dashDistance / dashTime);
            Animate(DashPose, dashTime);

            var hitSet = new System.Collections.Generic.HashSet<Enemy>();
            bool chestHit = false;   // one blow per dash
            float t = 0;
            while (t < dashTime)
            {
                t += Time.deltaTime;
                if (!chestHit) chestHit = Core.Chest.HitInArc(transform.position, dir, dashHitRadius, 360f);
                foreach (var e in CombatUtil.EnemiesInArc(transform.position, dir, dashHitRadius, 360f))
                {
                    if (!hitSet.Add(e)) continue;
                    Deal(e, dashDamage * DamageMult);
                    e.Knockback(new Vector2(dir.x * 3f, 6f));
                    if (Stage(Ability.Dash, 0)) e.Stun(1f);   // Shoulder Charge
                }
                FadeAndDie.Spawn(SpriteFactory.Square, new Color(0.9f, 0.9f, 1f, 0.35f), transform.position, 0, 0.8f, 0.15f);
                yield return null;
            }

            controller.ForcedVelocity = null;
            rb.linearVelocity = new Vector2(dir.x * 2f, 0f);
            rb.gravityScale = gravity;
            health.Invulnerable = false;
            dashing = false;
            if (hitSet.Count > 0) GameFeel.Shake(0.08f, 0.08f);
            if (Stage(Ability.Dash, 1)) StartCoroutine(PhantomRush(start, dir));
        }

        bool CanRoll() => !rolling && !spinning && !dashing && Time.time >= rollReady
                          && controller.SpeedMultiplier > 0 && controller.StatusSlow > 0 && !controller.ForcedVelocity.HasValue;

        /// <summary>
        /// Roll toward the held A/D key (forward if none), on the ground or in the air: passes through monsters
        /// (characters never collide), no damage taken for the whole roll.
        /// </summary>
        IEnumerator Roll()
        {
            rolling = true;
            rollReady = Time.time + rollCooldown;
            rollLock = Mathf.Max(rollTime, rollCooldown);
            rollFreeAt = Time.time + rollLock;
            int side = controller.MoveInput != 0 ? (controller.MoveInput > 0 ? 1 : -1) : controller.Facing;

            // Cut whatever swing is running.
            busy = 0f;
            actionLock = 0f;
            comboIndex = 0;
            controller.FacingLocked = true;   // (so Animate does not turn him back to the cursor)
            controller.Face(side);
            Animate(RollFrames, rollTime);   // holds the facing and blocks skills for the roll

            controller.RollSpeed = side * rollDistance / rollTime;
            health.Invulnerable = true;
            float t = 0f;
            while (t < rollTime && !health.IsDead && !ulting)
            {
                t += Time.deltaTime;
                yield return null;
            }
            health.Invulnerable = false;
            controller.RollSpeed = null;
            rolling = false;
            rollFreeAt = Mathf.Max(rollReady, Time.time);   // cut short (ult, death): free as soon as the cooldown allows
        }

        /// <summary>Phantom Rush: an echo runs the dash again and cuts everyone in its path; Sword Chain goes to its third hit.</summary>
        IEnumerator PhantomRush(Vector2 from, Vector2 dir)
        {
            comboIndex = 2;
            comboTimer = comboWindow + 1f;
            yield return new WaitForSeconds(0.3f);
            if (health.IsDead) yield break;
            Vector2 to = transform.position;
            float minX = Mathf.Min(from.x, to.x) - dashHitRadius, maxX = Mathf.Max(from.x, to.x) + dashHitRadius;
            var mid = (from + to) / 2f;
            Core.Chest.HitInArc(mid, dir, Mathf.Abs(to.x - from.x) / 2f + dashHitRadius, 360f);
            foreach (var e in CombatUtil.EnemiesInArc(mid, dir, Mathf.Abs(to.x - from.x) / 2f + dashHitRadius * 2f, 360f).ToArray())
            {
                var p = e.transform.position;
                if (p.x < minX || p.x > maxX || Mathf.Abs(p.y - mid.y) > 2f) continue;
                Deal(e, dashDamage * 1.5f * DamageMult);
                e.Knockback(new Vector2(dir.x * 2f, 4f));
            }
            for (int i = 0; i <= 6; i++)
                FadeAndDie.Spawn(SpriteFactory.Square, new Color(0.7f, 0.75f, 1f, 0.45f), Vector2.Lerp(from, to, i / 6f), 0, 0.8f, 0.25f);
            GameFeel.Shake(0.1f, 0.1f);
        }

        void WarCry()
        {
            warCryTimer = warCryDuration;
            if (Stats.cryHeals) { health.Heal(health.max * 0.2f); Mana.Restore(30f); }
            if (Stage(Ability.WarCry, 0)) shield = health.max * 0.15f;   // Iron Will
            if (Stage(Ability.WarCry, 1))   // Lord of War
            {
                foreach (var e in CombatUtil.EnemiesInArc(transform.position, Vector2.right, 6f, 360f))
                {
                    e.Stun(2f);
                    e.VulnerableUntil = Time.time + warCryDuration;
                }
                FadeAndDie.Spawn(SpriteFactory.Ring, new Color(1f, 0.25f, 0.15f, 0.7f), transform.position, 0, 1f, 0.5f, 8f);
            }
            Animate(Shout, 0.5f);
            FadeAndDie.Spawn(SpriteFactory.Ring, new Color(1f, 0.4f, 0.2f, 0.8f), transform.position, 0, 0.5f, 0.35f, 4f);
            GameFeel.Shake(0.1f, 0.2f);
        }

        IEnumerator Ultimate()
        {
            ulting = true;
            health.Invulnerable = true;   // untouchable for the whole ult animation
            controller.SpeedMultiplier = 0f;
            Animate(UltWindup, UltWindup.Length * UltTick);
            yield return new WaitForSeconds(UltLaunchAt);

            // Phase 1: circular swing that launches enemies.
            Core.Chest.HitInArc(transform.position, Vector2.right, ultLaunchRadius, 360f);
            foreach (var e in CombatUtil.EnemiesInArc(transform.position, Vector2.right, ultLaunchRadius, 360f).ToArray())
            {
                if (!InUltBand(transform.position, e, ultLaunchRadius)) continue;
                Deal(e, ultLaunchDamage * DamageMult);
                e.KnockUp(12f, 0.9f);
            }
            FadeAndDie.Spawn(SpriteFactory.Ring, new Color(1f, 1f, 1f, 0.9f), transform.position, 0, ultLaunchRadius * 0.6f, 0.25f, 1.7f);
            GameFeel.Shake(0.15f, 0.15f);

            yield return new WaitForSeconds(ultDelay);
            Animate(UltSlam, UltSlam.Length * UltTick);

            // Phase 2: slam them back into the ground for fixed damage.
            int slammed = 0;
            Core.Chest.HitInArc(transform.position, Vector2.right, ultSlamRadius, 360f);
            foreach (var e in CombatUtil.EnemiesInArc(transform.position, Vector2.right, ultSlamRadius, 360f).ToArray())
            {
                if (!InUltBand(transform.position, e, ultSlamRadius)) continue;
                slammed++;
                Deal(e, ultSlamDamage * DamageMult, big: true);
                float side = Mathf.Sign(e.transform.position.x - transform.position.x);
                e.Knockback(new Vector2(side * 10f, -14f), 0.5f);
            }

            var slamColor = new Color(1f, 0.8f, 0.2f, 1f);
            FadeAndDie.Spawn(SpriteFactory.Ring, slamColor, transform.position, 0, 0.6f, 0.4f, ultSlamRadius * 1.8f);
            FadeAndDie.Spawn(SpriteFactory.Circle, new Color(slamColor.r, slamColor.g, slamColor.b, 0.5f), transform.position, 0, 1.5f, 0.3f, 3f);
            GameFeel.Shake(0.5f, 0.35f);
            GameFeel.HitStop(0.18f);
            if (Stage(Ability.Ultimate, 0) && slammed > 0) health.Heal(health.max * Mathf.Min(0.15f, 0.03f * slammed));   // Royal Decree
            if (Stage(Ability.Ultimate, 1)) StartCoroutine(Aftershocks(transform.position));

            yield return new WaitForSeconds(UltSlam.Length * UltTick); // locked until the whole cleave animation has played
            health.Invulnerable = false;
            ulting = false;
        }

        /// <summary>Sovereign's Fall: three burning aftershocks around where the slam landed.</summary>
        IEnumerator Aftershocks(Vector2 at)
        {
            for (int k = 0; k < 3; k++)
            {
                yield return new WaitForSeconds(0.5f);
                if (health.IsDead) yield break;
                Core.Chest.HitInArc(at, Vector2.right, ultSlamRadius, 360f);
                foreach (var e in CombatUtil.EnemiesInArc(at, Vector2.right, ultSlamRadius, 360f).ToArray())
                {
                    if (!InUltBand(at, e, ultSlamRadius)) continue;
                    Deal(e, ultSlamDamage * 0.4f * DamageMult);
                    e.Stun(0.8f);
                }
                FadeAndDie.Spawn(SpriteFactory.Ring, new Color(1f, 0.45f, 0.1f, 0.9f), at, 0, 0.5f, 0.35f, ultSlamRadius * 1.9f);
                FadeAndDie.Spawn(SpriteFactory.Circle, new Color(1f, 0.35f, 0.05f, 0.35f), at, 0, 1.2f, 0.3f, ultSlamRadius * 1.4f);
                GameFeel.Shake(0.2f, 0.15f);
            }
        }

        // ---------- Helpers ----------

        /// <summary>The ult hits its full radius ahead, behind and up; down only UltBelow (the floor is there).</summary>
        const float UltBelow = 1.5f;
        static bool InUltBand(Vector2 from, Enemy e, float radius)
        {
            Vector2 to = (Vector2)e.transform.position - from;
            return Mathf.Abs(to.x) <= radius && to.y <= radius && to.y >= -UltBelow;
        }

        /// <param name="lockAction">Skills hold their facing and block other actions until the animation ends;
        /// basic attacks (lockAction false) leave the hero free to turn and act.</param>
        void Animate(string[] frames, float duration, bool lockAction = true)
        {
            if (!controller.FacingLocked) controller.FaceAim();
            if (lockAction)
            {
                // Face the cursor once at the start, then hold that side until the animation ends.
                controller.FacingLocked = true;
                actionLock = Mathf.Max(actionLock, duration);
            }
            if (look != null) look.PlayAction(frames, duration);
        }

        /// <summary>
        /// Every hit goes through here: Executioner, critical hits, lifesteal and Second Wind (HeroStats).
        /// </summary>
        /// <summary>Above 0, every hit of the hero deals exactly this (Dev/MobTestRoom).</summary>
        public static float TestDamage;

        float Deal(Enemy e, float damage, bool big = false, bool forceCrit = false)
        {
            var st = Stats;
            var hp = e.Health;
            if (st.executeBonus > 0 && hp.Current < hp.max * 0.3f) damage *= 1f + st.executeBonus;
            if (e.Elite) damage *= 1f + st.eliteDamage;
            if (e.Kind == EnemyKind.Boss) damage *= 1f + st.bossDamage;
            if (!e.Elite && e.Kind != EnemyKind.Boss) damage *= st.commonDamageMult;   // Giant Slayer
            if (e.Vulnerable) damage *= Enemy.VulnerableMult;                         // Lord of War
            bool crit = forceCrit || Random.value < st.critChance;
            damage *= crit ? st.critMult : st.nonCritMult;                             // Deadeye
            if (TestDamage > 0) { damage = TestDamage; crit = false; }                 // the test room: every hit deals 1
            float before = hp.Current;
            hp.TakeDamage(damage, big || crit, crit);
            float dealt = before - hp.Current;
            if (TryGetComponent<HeroStatus>(out var status)) status.Fought();
            if (st.lifesteal > 0 && dealt > 0) health.Heal(dealt * st.lifesteal, silent: true);
            if (hp.IsDead && before > 0 && (st.killHeal > 0 || st.lifeOnKill > 0)) health.Heal(health.max * st.killHeal + st.lifeOnKill, silent: true);
            return dealt;
        }

        int Strike(Vector2 dir, float range, float arc, float damage, float knock, bool forceCrit = false, System.Action<Enemy, float> onHit = null, float stun = 0.15f)
        {
            var targets = CombatUtil.EnemiesInArc(transform.position, dir, range, arc);
            Core.Chest.HitInArc(transform.position, dir, range, arc);   // chests break under the blows
            int count = targets.Count;
            foreach (var e in targets.ToArray())
            {
                float dealt = Deal(e, damage * DamageMult, forceCrit: forceCrit);
                if (onHit != null && dealt > 0) onHit(e, dealt);
                float side = Mathf.Sign(e.transform.position.x - transform.position.x);
                e.Knockback(new Vector2(side * knock, 0f), stun);
            }
            return count;
        }

        void SpawnArcFx(Vector2 dir, float range, Color color)
        {
            float angle = Mathf.Atan2(dir.y, dir.x) * Mathf.Rad2Deg;
            FadeAndDie.Spawn(SpriteFactory.Arc, color, transform.position, angle, range, 0.12f, 1.1f);
        }
    }
}
