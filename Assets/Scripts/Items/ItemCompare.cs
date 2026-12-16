using System;
using System.Collections.Generic;
using Uncrowned.Player;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.Items
{
    /// <summary>
    /// What the hero's own numbers would become with an item on, against what he has now: how hard he hits and how much he
    /// withstands, then every stat that changes, green for gains and red for losses. Used by the inventory and the Merchant.
    /// </summary>
    public static class ItemCompare
    {
        enum Kind { Num, Pct, Pct1, Flat, Mult }

        /// <summary>(label, value of a HeroStats, how to show it, lower is better).</summary>
        static readonly (string label, Func<HeroStats, float> get, Kind kind, bool lowerBetter)[] Lines =
        {
            ("Attack power", s => s.attack, Kind.Num, false),
            ("Damage", s => s.damageMult, Kind.Pct, false),
            ("Sword Chain damage", s => s.basicDamage, Kind.Pct, false),
            ("Skill damage", s => s.skillDamage, Kind.Pct, false),
            ("Damage to elites", s => s.eliteDamage, Kind.Pct, false),
            ("Damage to bosses", s => s.bossDamage, Kind.Pct, false),
            ("Critical chance", s => s.critChance, Kind.Pct1, false),
            ("Critical damage", s => s.critMult, Kind.Pct, false),
            ("Attack speed", s => s.attackSpeed, Kind.Pct, false),
            ("Attack reach", s => s.area, Kind.Pct, false),
            ("Lifesteal", s => s.lifesteal, Kind.Pct1, false),
            ("Health", s => s.maxHealth, Kind.Num, false),
            ("Health regen", s => s.healthRegen, Kind.Num, false),
            ("Health per kill", s => s.lifeOnKill + s.killHeal * s.maxHealth, Kind.Num, false),
            ("Armor", s => s.armor, Kind.Num, false),
            ("Damage reduction", s => s.damageReduction, Kind.Pct1, false),
            ("Dodge chance", s => s.dodge, Kind.Pct1, false),
            ("Block chance", s => s.block, Kind.Pct1, false),
            ("Fire resistance", s => s.fireRes, Kind.Pct, false),
            ("Frost resistance", s => s.frostRes, Kind.Pct, false),
            ("Poison resistance", s => s.poisonRes, Kind.Pct, false),
            ("Movement", s => s.moveSpeed, Kind.Pct, false),
            ("Cooldowns", s => s.cooldownMult, Kind.Pct, true),
            ("Maximum mana", s => s.manaMax, Kind.Num, false),
            ("Mana regen", s => s.manaRegen, Kind.Mult, false),
            ("Mana cost", s => s.manaCost, Kind.Pct, false),
            ("Experience", s => s.xpBonus, Kind.Pct, false),
            ("Gold find", s => s.goldFind, Kind.Flat, false),
            ("Magic find", s => s.magicFind, Kind.Flat, false),
            ("Pickup radius", s => s.pickup, Kind.Pct, false),
            ("Crystals found", s => s.crystalFind, Kind.Pct, false),
        };

        const string Up = "#8ef58e", Down = "#ff9585";   // light enough to read over the dark panel

        static string Delta(float d, Kind k) => k switch
        {
            Kind.Num => (d > 0 ? "+" : "-") + UiKit.Num(Mathf.Abs(d)),
            Kind.Pct => $"{(d > 0 ? "+" : "-")}{Mathf.Abs(d) * 100:0.#}%",
            Kind.Pct1 => $"{(d > 0 ? "+" : "-")}{Mathf.Abs(d) * 100:0.#}%",
            Kind.Flat => $"{(d > 0 ? "+" : "-")}{Mathf.Abs(d):0}%",
            _ => $"{(d > 0 ? "+" : "-")}{Mathf.Abs(d):0.#}/s",
        };

        static bool Tiny(float d, Kind k) => k switch
        {
            Kind.Num => Mathf.Abs(d) < 0.5f,
            Kind.Flat or Kind.Mult => Mathf.Abs(d) < 0.05f,
            _ => Mathf.Abs(d) < 0.0005f,
        };

        static string Share(float v) => Mathf.Abs(v) < 0.0005f ? "<color=#94aab4>=</color>"
            : $"<color={(v > 0 ? Up : Down)}>{(v > 0 ? "+" : "-")}{Mathf.Abs(v) * 100:0.#}%</color>";

        /// <summary>
        /// The comparison for an item that is not worn, from y `top` down: the worn one it would replace, how much harder
        /// the hero hits and how much more he withstands, then his numbers that change.
        /// </summary>
        public static void Build(Transform t, Item candidate, float width, float top, float height)
        {
            var old = Inventory.Equipped(candidate.slot);
            if (old == candidate) return;
            HeroStats now = HeroStats.Current, then = HeroStats.Compute(wear: candidate);
            var at = new Vector2(0.5f, 1);
            float left = -width / 2f;
            UiKit.Divider(t, at, new Vector2(0, top - 8), width);
            ItemCard.Cell(t, at, new Vector2(left + 34, top - 58), 68, old, slot: candidate.slot);
            UiKit.Icon(t, UiKit.Skin("i_next"), at, new Vector2(left + 96, top - 58), 28);
            void Sum(float x, string icon, string tip, float v)
            {
                Tip.On(UiKit.Icon(t, UiKit.Skin(icon), at, new Vector2(left + x, top - 58), 42).gameObject, tip);
                UiKit.Text(t, Share(v), 32, at, new Vector2(left + x + 102, top - 58), new Vector2(150, 44), TextAnchor.MiddleLeft);
            }
            Sum(156, "i_damage", "How hard you hit", then.PowerIndex / Mathf.Max(1e-4f, now.PowerIndex) - 1f);
            Sum(342, "i_armor", "How much you withstand", then.Toughness / Mathf.Max(1e-4f, now.Toughness) - 1f);

            var changed = new List<(string label, string delta)>();
            foreach (var (label, get, kind, lowerBetter) in Lines)
            {
                float d = get(then) - get(now);
                if (!Tiny(d, kind)) changed.Add((label, $"<color={((lowerBetter ? d < 0 : d > 0) ? Up : Down)}>{Delta(d, kind)}</color>"));
            }
            // as many rows in the size of the card's own as fit; the rest behind the last one, in its tip
            const float step = 34;
            int fit = Mathf.Max(1, Mathf.FloorToInt((height - 104) / step)), shown = changed.Count <= fit ? changed.Count : fit - 1;
            for (int i = 0; i < shown; i++)
            {
                var pos = new Vector2(0, top - 104 - step * (i + 0.5f));
                UiKit.Text(t, changed[i].label, 24, at, pos, new Vector2(width, step), TextAnchor.MiddleLeft, UiKit.Muted).horizontalOverflow = HorizontalWrapMode.Overflow;
                UiKit.Text(t, changed[i].delta, 24, at, pos, new Vector2(width, step), TextAnchor.MiddleRight).horizontalOverflow = HorizontalWrapMode.Overflow;
            }
            if (shown == changed.Count) return;
            var rest = new System.Text.StringBuilder();
            for (int i = shown; i < changed.Count; i++) rest.Append(i > shown ? "\n" : "").Append(changed[i].label).Append("  ").Append(changed[i].delta);
            Tip.On(UiKit.Text(t, $"{changed.Count - shown} more", 24, at, new Vector2(0, top - 104 - step * (shown + 0.5f)), new Vector2(width, step), color: UiKit.Dim).gameObject, rest.ToString());
        }
    }
}
