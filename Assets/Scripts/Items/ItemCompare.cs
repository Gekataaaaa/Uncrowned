using System;
using System.Collections.Generic;
using Uncrowned.Player;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.Items
{
    /// <summary>
    /// "If you wear it": what the hero's own numbers would become with an item on (or with a worn one taken off),
    /// against what he has now. Two summary lines (Power, Toughness) and every stat that changes, green for gains
    /// and red for losses, so it is plain what is better and what would be lost. Used by the inventory and the
    /// Merchant.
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

        /// <summary>The changes as rich-text lines: [0] the two summary lines, then one line per changed stat.</summary>
        public static List<string> Changes(HeroStats now, HeroStats then, out string summary)
        {
            float pw = then.PowerIndex / Mathf.Max(1e-4f, now.PowerIndex) - 1f;
            float tg = then.Toughness / Mathf.Max(1e-4f, now.Toughness) - 1f;
            string P(float v) => Mathf.Abs(v) < 0.0005f ? "<color=#c6c0da>no change</color>"
                : $"<color={(v > 0 ? Up : Down)}><b>{(v > 0 ? "+" : "-")}{Mathf.Abs(v) * 100:0.#}%</b></color>";
            summary = $"<color=#c6c0da>Power</color>  {P(pw)}      <color=#c6c0da>Toughness</color>  {P(tg)}";
            var list = new List<string>();
            foreach (var (label, get, kind, lowerBetter) in Lines)
            {
                float d = get(then) - get(now);
                if (Tiny(d, kind)) continue;
                bool better = lowerBetter ? d < 0 : d > 0;
                list.Add($"<color=#c6c0da>{label}</color> <color={(better ? Up : Down)}>{Delta(d, kind)}</color>");
            }
            return list;
        }

        /// <summary>The comparison as one block of rich text (header, summary, one changed stat per line), for narrow panels.</summary>
        public static string Inline(Item candidate)
        {
            if (candidate == null) return "";
            var old = Inventory.Equipped(candidate.slot);
            if (old == candidate) return "";
            var lines = Changes(HeroStats.Current, HeroStats.Compute(wear: candidate), out string summary);
            string head = old == null ? "<color=#eed878>IF YOU WEAR IT</color>  <color=#c6c0da>(slot empty)</color>"
                : $"<color=#eed878>IF YOU WEAR IT</color> <color=#c6c0da>instead of</color> <color={Item.Hex(old.rarity)}>{old.DisplayName}</color>";
            return head + "\n" + summary + "\n" + (lines.Count == 0 ? "<color=#c6c0da>Nothing about you would change.</color>" : string.Join("\n", lines));
        }

        /// <summary>A dark outline under the text so small coloured numbers stay readable over the panel.</summary>
        static Text Ink(Text t)
        {
            var o = t.gameObject.AddComponent<Outline>();
            o.effectColor = new Color(0.02f, 0.01f, 0.04f, 0.9f);
            o.effectDistance = new Vector2(1.5f, -1.5f);
            return t;
        }

        /// <summary>
        /// Fills `root` (cleared first) with the comparison for `candidate`: worn = it is on now (the comparison is
        /// taking it off). Two columns of changed stats under a header and the summary.
        /// </summary>
        public static void Build(Transform root, Item candidate, bool worn, float width, float height)
        {
            foreach (Transform c in root) UnityEngine.Object.Destroy(c.gameObject);
            if (candidate == null) return;
            var now = HeroStats.Current;
            var then = worn ? HeroStats.Compute(takeOff: candidate.slot) : HeroStats.Compute(wear: candidate);
            var old = worn ? null : Inventory.Equipped(candidate.slot);
            string head = worn ? "IF YOU TAKE IT OFF"
                : old == null ? $"IF YOU WEAR IT  <color=#c6c0da>(the {Item.SlotName(candidate.slot).ToLowerInvariant()} slot is empty)</color>"
                : $"IF YOU WEAR IT  <color=#c6c0da>instead of</color> <color={Item.Hex(old.rarity)}>{old.DisplayName}</color> <color=#c6c0da>lv {old.level}{(old.upgrade > 0 ? " +" + old.upgrade : "")}</color>";
            // Two lines of room: a long name ("Keen Worn Wraps of the Bear lv 3") wraps instead of being cut off.
            var h = UiKit.Text(root, head, 20, new Vector2(0.5f, 1), new Vector2(0, -28), new Vector2(width, 52), TextAnchor.LowerLeft, UiKit.Gold);
            Ink(h).supportRichText = true;
            h.horizontalOverflow = HorizontalWrapMode.Wrap;
            var lines = Changes(now, then, out string summary);
            Ink(UiKit.Text(root, summary, 24, new Vector2(0.5f, 1), new Vector2(0, -74), new Vector2(width, 34), TextAnchor.MiddleLeft)).supportRichText = true;
            if (lines.Count == 0)
            {
                UiKit.Text(root, "<color=#c6c0da>Nothing about you would change.</color>", 18, new Vector2(0.5f, 1), new Vector2(0, -100), new Vector2(width, 28), TextAnchor.MiddleLeft);
                return;
            }
            int perCol = Mathf.CeilToInt(lines.Count / 2f);
            for (int c = 0; c < 2; c++)
            {
                var sb = new System.Text.StringBuilder();
                for (int i = c * perCol; i < Mathf.Min(lines.Count, (c + 1) * perCol); i++) sb.Append(lines[i]).Append('\n');
                var t = UiKit.Text(root, sb.ToString(), 20, new Vector2(0.5f, 1), new Vector2(-width / 4f + c * width / 2f, -106 - (height - 106) / 2f),
                    new Vector2(width / 2f - 6, height - 106), TextAnchor.UpperLeft);
                Ink(t).supportRichText = true;
                t.lineSpacing = 1.05f;
                t.resizeTextForBestFit = true;
                t.resizeTextMinSize = 14;
                t.resizeTextMaxSize = 20;
            }
        }
    }
}
