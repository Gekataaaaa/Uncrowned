using System;
using System.Collections;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Combat
{
    public class Health : MonoBehaviour
    {
        public float max = 100f;
        public float Current { get; private set; }
        public bool IsDead => Current <= 0f;
        public bool Invulnerable { get; set; }

        /// <summary>Visual body to flash on hit (defaults to the first SpriteRenderer found).</summary>
        public SpriteRenderer body;
        public Color numberColor = Color.white;

        /// <summary>Changes every incoming hit before it lands (the hero's armor and passives).</summary>
        public Func<Health, float, float> incoming;
        /// <summary>Asked when a hit would kill: true keeps this alive at 1 health (Undying).</summary>
        public Func<Health, bool> preventDeath;

        public event Action<float> Damaged;
        public event Action Died;
        public event Action Revived;

        /// <summary>Back from the dead (ad revive) with this share of max health.</summary>
        public void Revive(float fraction = 1f)
        {
            Current = Mathf.Max(1f, max * fraction);
            Revived?.Invoke();
        }

        Color baseColor;
        Coroutine flash;

        void Awake()
        {
            Current = max;
        }

        void Start()
        {
            // Read in Start: builders assign `body` right after AddComponent, after Awake ran.
            if (body == null) body = GetComponentInChildren<SpriteRenderer>();
            if (body != null) baseColor = body.color;
        }

        /// <summary>Use when configuring right after AddComponent (Awake has already run).</summary>
        public void SetMax(float value)
        {
            max = value;
            Current = value;
        }

        /// <summary>A new maximum, as full as before (gear put on or taken off).</summary>
        public void SetMaxKeepFraction(float value)
        {
            if (!IsDead) Current = Mathf.Clamp(value * Current / max, 1f, value);
            max = value;
        }

        /// <param name="silent">No floating number (lifesteal ticks would flood the screen).</param>
        public void Heal(float amount, bool silent = false)
        {
            if (IsDead || amount <= 0) return;
            Current = Mathf.Min(max, Current + amount);
            if (!silent) DamageNumber.Spawn(transform.position, amount, new Color(0.45f, 1f, 0.5f), false);
        }

        /// <param name="crit">A critical hit: the number is orange with a small CRIT on its left.</param>
        public void TakeDamage(float amount, bool big = false, bool crit = false)
        {
            if (IsDead || Invulnerable || amount <= 0) return;
            if (incoming != null) amount = incoming(this, amount);
            Current = Mathf.Max(0, Current - amount);
            if (Current <= 0 && preventDeath != null && preventDeath(this)) Current = 1;
            DamageNumber.Spawn(transform.position, amount, crit ? DamageNumber.CritColor : numberColor, big, crit);
            if (body != null)
            {
                if (flash != null) StopCoroutine(flash);
                flash = StartCoroutine(Flash());
            }
            Damaged?.Invoke(amount);
            if (IsDead) Died?.Invoke();
        }

        IEnumerator Flash()
        {
            body.color = new Color(1f, 0.45f, 0.45f); // red tint works on sprites and flat shapes
            yield return new WaitForSeconds(0.07f);
            body.color = baseColor;
            flash = null;
        }
    }
}
