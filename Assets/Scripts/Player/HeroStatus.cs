using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Player
{
    /// <summary>
    /// Status effects on the hero from empowered monsters: burning and poison hurt over time (twice a second),
    /// frost slows walking. Each shows small particles on the hero while it lasts.
    /// </summary>
    public class HeroStatus : MonoBehaviour, IStatusSource
    {
        float burnTotal, poisonTotal, slowTotal;

        public void CollectStatus(List<StatusEntry> into)
        {
            if (burnLeft > 0) into.Add(new StatusEntry { icon = "s_burn", name = "Burning", left = burnLeft, total = burnTotal, debuff = true });
            if (poisonLeft > 0) into.Add(new StatusEntry { icon = "s_poison", name = "Poisoned", left = poisonLeft, total = poisonTotal, debuff = true });
            if (slowLeft > 0) into.Add(new StatusEntry { icon = "s_slow", name = "Slowed", left = slowLeft, total = slowTotal, debuff = true });
            if (Resting) into.Add(new StatusEntry { icon = "i_regen", name = "Resting", left = (1f - hp.Current / hp.max) / Balance.RestRegen, total = 1f / Balance.RestRegen });
        }

        Health hp;
        PlayerController pc;
        float burnDps, burnLeft, poisonDps, poisonLeft, slowMult = 1f, slowLeft, tick, fx;

        Blow burnBy, poisonBy;   // who set him on fire, who poisoned him

        public bool Burning => burnLeft > 0;
        public bool Poisoned => poisonLeft > 0;
        public bool Slowed => slowLeft > 0;

        void Awake()
        {
            hp = GetComponent<Health>();
            pc = GetComponent<PlayerController>();
            hp.Damaged += _ => Fought();   // burning and poison count too
        }

        float sinceFight;
        /// <summary>A hit taken or dealt (WarriorCombat.Deal): the rest starts over.</summary>
        public void Fought() => sinceFight = 0f;
        /// <summary>Out of the fight long enough and not at full health: healing fast (Balance.RestRegen).</summary>
        public bool Resting => sinceFight >= Balance.RestDelay && !S.noRegen && !hp.IsDead && hp.Current < hp.max;

        static HeroStats S => HeroStats.Current;

        public void Burn(float dps, float seconds)
        {
            burnBy = Blow.Acting.With("Burning");
            float r = 1f - S.fireRes;   // resistance: weaker and shorter
            burnDps = Mathf.Max(burnDps, dps * r);
            burnLeft = Mathf.Max(burnLeft, seconds * r);
            burnTotal = Mathf.Max(burnLeft, seconds * r);
        }

        /// <summary>Poison stacks: each hit adds to the damage, up to three hits' worth.</summary>
        public void Poison(float dps, float seconds)
        {
            poisonBy = Blow.Acting.With("Poison");
            dps *= 1f - S.poisonRes;
            poisonDps = poisonLeft > 0 ? Mathf.Min(poisonDps + dps, dps * 3f) : dps;
            poisonLeft = Mathf.Max(poisonLeft, seconds);
            poisonTotal = poisonLeft;
        }

        public void Slow(float mult, float seconds)
        {
            float r = 1f - S.frostRes;
            slowMult = Mathf.Min(slowMult, 1f - (1f - mult) * r);
            slowLeft = Mathf.Max(slowLeft, seconds * r);
            slowTotal = slowLeft;
        }

        float rootLeft, blindLeft;
        SpriteRenderer blind;

        /// <summary>Held in place (a boss's web, a stunning shriek): no walking, no jumping.</summary>
        public void Root(float seconds) => rootLeft = Mathf.Max(rootLeft, seconds);

        /// <summary>The screen goes dark for a while.</summary>
        public void Blind(float seconds) => blindLeft = Mathf.Max(blindLeft, seconds);

        /// <summary>A flat tint over the whole view, under the HUD; the caller destroys it.</summary>
        public static SpriteRenderer Veil(Color color)
        {
            var cam = Camera.main;
            var go = new GameObject("Veil");
            go.transform.SetParent(cam.transform, false);
            go.transform.localPosition = new Vector3(0, 0, 1f);
            go.transform.localScale = new Vector3(400f, 400f, 1);
            return SpriteFactory.AddRenderer(go, SpriteFactory.Square, color, 500);
        }

        void Update()
        {
            if (hp.IsDead) { burnLeft = poisonLeft = slowLeft = rootLeft = blindLeft = 0; }
            float dt = Time.deltaTime;
            burnLeft -= dt; poisonLeft -= dt; slowLeft -= dt; rootLeft -= dt; blindLeft -= dt;
            if (slowLeft <= 0) slowMult = 1f;
            if (pc != null) pc.StatusSlow = rootLeft > 0 ? 0f : slowMult;
            if (blindLeft > 0 && blind == null) blind = Veil(Color.black);
            if (blind != null)
            {
                if (blindLeft <= 0) Destroy(blind.gameObject);
                else blind.color = new Color(0, 0, 0, 0.82f * Mathf.Clamp01(blindLeft / 0.4f));
            }
            sinceFight += dt;
            if (Resting) hp.Heal(hp.max * Balance.RestRegen * dt, silent: true);
            if (S.healthRegen > 0 && !hp.IsDead && hp.Current < hp.max) hp.Heal(S.healthRegen * dt, silent: true);

            if ((tick -= dt) <= 0)
            {
                tick = 0.5f;
                float dmg = (burnLeft > 0 ? burnDps : 0) + (poisonLeft > 0 ? poisonDps : 0);
                if (dmg > 0) hp.TakeDamage(dmg * 0.5f, by: burnLeft > 0 ? burnBy : poisonBy);
            }

            if ((fx -= dt) > 0) return;
            fx = 0.12f;
            Vector2 p = (Vector2)transform.position + new Vector2(Random.Range(-0.4f, 0.4f), Random.Range(-0.6f, 0.6f));
            if (burnLeft > 0) FadeAndDie.Spawn(SpriteFactory.Square, new Color(1f, 0.6f, 0.2f, 0.9f), p, 45f, 0.08f, 0.4f, 0.4f, 12);
            if (poisonLeft > 0) FadeAndDie.Spawn(SpriteFactory.Ring, new Color(0.6f, 1f, 0.4f, 0.7f), p, 0f, 0.1f, 0.5f, 1.5f, 12);
            if (slowLeft > 0) FadeAndDie.Spawn(SpriteFactory.Square, new Color(0.8f, 0.95f, 1f, 0.8f), p, 45f, 0.07f, 0.6f, 1f, 12);
        }
    }
}
