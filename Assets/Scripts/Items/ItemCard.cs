using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.Player;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.Items
{
    /// <summary>
    /// How an item looks in every window: its cell (icon on its quality's colour, level, enchantment) and its card, a big
    /// cell with the name beside it and one row per stat: sign, name, number. What the colours and signs say is not
    /// written out; the cell's tip has it in words.
    /// </summary>
    public static class ItemCard
    {
        static readonly Color Empty = new(0.3f, 0.38f, 0.42f);
        static readonly Vector2 Top = new(0.5f, 1);
        const string Rolled = "#8fb4ff", Prefixed = "#ffb45a", Worse = "#ff7a7a", Better = "#8ef58e";

        /// <summary>"Legendary Amulet, level 60".</summary>
        static string Kind(Item it) => $"<color={Item.Hex(it.rarity)}>{Item.RarityName(it.rarity)}</color> {Item.SlotName(it.slot)}, level {it.level}" +
            (HeroProgress.Level < it.RequiredLevel ? $"\n<color={UiKit.Short}>Your level is too low to wear it</color>" : "");

        public static string SlotIcon(Slot s) => $"Items/{s.ToString().ToLowerInvariant()}_0_1";

        /// <summary>An item cell, or an empty one; for an empty slot of the hero `slot` draws what goes there as a shadow.</summary>
        public static Image Cell(Transform parent, Vector2 anchor, Vector2 pos, float size, Item it, bool lit = false, Slot? slot = null)
        {
            var frame = UiKit.Sliced(UiKit.Image(parent, "Cell", it == null ? Empty : lit ? Color.white : it.Color, anchor, pos, new Vector2(size, size)), "slot_9s4");
            if (it == null)
            {
                if (slot is { } s)
                {
                    UiKit.Icon(frame.transform, ArtKit.Sprite(SlotIcon(s)), new Vector2(0.5f, 0.5f), Vector2.zero, size - 28).color = new Color(0.4f, 0.55f, 0.6f, 0.3f);
                    Tip.On(frame.gameObject, Item.SlotName(s));
                }
                return frame;
            }
            UiKit.CellFill(frame.transform, it.Color, size);
            var icon = UiKit.Icon(frame.transform, ArtKit.Sprite(it.IconPath), new Vector2(0.5f, 0.5f), Vector2.zero, size - 16);
            if (HeroProgress.Level < it.RequiredLevel) icon.color = new Color(1f, 0.45f, 0.45f);
            UiKit.ItemBadges(frame.transform, it, size);
            if (it.rarity == Rarity.Legendary) MythicTint.On(frame.gameObject, !lit);   // Mythic: the rainbow moves
            Tip.On(frame.gameObject, $"<color={Item.Hex(it.rarity)}>{it.DisplayName}</color>");
            return frame;
        }

        /// <summary>Makes a cell a button that lights up under the cursor.</summary>
        public static void Clickable(Image frame, System.Action click)
        {
            var glow = UiKit.Image(frame.transform, "Hover", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, frame.rectTransform.sizeDelta - new Vector2(8, 8));
            glow.raycastTarget = false;
            // clear from its very first frame: a tint fades in from what the renderer holds, and that starts white
            glow.canvasRenderer.SetColor(Color.clear);
            var b = frame.gameObject.AddComponent<Button>();
            b.transition = Selectable.Transition.None;
            var c = ColorBlock.defaultColorBlock;
            c.normalColor = c.selectedColor = c.disabledColor = Color.clear;
            c.highlightedColor = new Color(1, 1, 1, 0.16f);
            c.pressedColor = new Color(1, 1, 1, 0.3f);
            c.fadeDuration = 0.05f;
            b.targetGraphic = glow;
            b.colors = c;
            b.transition = Selectable.Transition.ColorTint;
            b.onClick.AddListener(() => click());
        }

        static Text Fit(Text t, int max = 32)
        {
            t.resizeTextForBestFit = true;
            t.resizeTextMaxSize = max;
            t.resizeTextMinSize = 16;
            return t;
        }

        /// <summary>The card's head from the top of a panel, `width` wide: the big cell, the name and its sockets (not where the window has
        /// them large below: the Artisan). 186 tall.</summary>
        public static void Header(Transform t, Item it, float width, bool sockets = true)
        {
            sockets &= it.sockets > 0;
            float left = -width / 2f, w = width - 150;
            Tip.On(Cell(t, Top, new Vector2(left + 64, -100), 128, it).gameObject, Kind(it));
            var name = Fit(UiKit.Text(t, $"<color={Item.Hex(it.rarity)}>{it.DisplayName}</color>", 32, Top, new Vector2(left + 150 + w / 2f, sockets ? -78 : -100),
                new Vector2(w, 84), TextAnchor.MiddleLeft));
            name.horizontalOverflow = HorizontalWrapMode.Wrap;
            for (int i = 0; sockets && i < it.sockets; i++)
            {
                bool set = i < it.gems.Count;
                var s = UiKit.Sliced(UiKit.Image(t, "Socket", set ? Gems.Color(it.gems[i]) : Empty, Top, new Vector2(left + 170 + i * 48, -144), new Vector2(40, 40)), "slot_9s4");
                if (set) UiKit.Icon(s.transform, ArtKit.Sprite(Gems.Icon(it.gems[i])), new Vector2(0.5f, 0.5f), Vector2.zero, 28);
                Tip.On(s.gameObject, set ? $"<color={Gems.Hex(it.gems[i])}>{Gems.Name(it.gems[i])}</color>" : "Empty socket");
            }
            UiKit.Divider(t, Top, new Vector2(0, -186), width);
        }

        struct Row { public Sprite icon; public string label, value, then, color; }

        /// <summary>
        /// One row per stat from y `top` down, closed up to stay within `height`: the main stat white, rolled ones blue, a relic's own power gold, the
        /// prefix orange, gems in their colour. `next` is the same item as it would be: its better numbers stand beside
        /// the present ones. Returns the y under the last row.
        /// </summary>
        public static float Rows(Transform t, Item it, float width, float top, float height, Item next = null)
        {
            var rows = new List<Row>();
            void Add(Sprite icon, Stat stat, float value, float? then, string color)
            {
                var (label, v) = Item.StatRow(stat, value);
                string after = then is { } n ? Item.StatRow(stat, n).value : null;
                rows.Add(new Row { icon = icon, label = label, value = v, then = after == v ? null : after, color = color });
            }
            for (int i = 0; i < it.stats.Count; i++)
            {
                var s = it.stats[i];
                Add(UiKit.Skin(Item.StatIcon(s.stat)), s.stat, s.value * it.UpgradeMult, next == null ? null : next.stats[i].value * next.UpgradeMult, i == 0 ? "#ffffff" : ItemGen.IsExclusive(s.stat) ? "#ffd66b" : Rolled);
            }
            var after = next == null ? null : new List<StatRoll>(ItemPrefixes.Stats(next));
            int k = 0;
            foreach (var p in ItemPrefixes.Stats(it))
                Add(UiKit.Skin(Item.StatIcon(p.stat)), p.stat, p.value, after?[k++].value, p.value < 0 ? Worse : Prefixed);
            foreach (var g in it.gems)
                Add(ArtKit.Sprite(Gems.Icon(g)), Gems.Info(g.kind).stat, Gems.Value(g), null, Gems.Hex(g));

            bool lore = !string.IsNullOrEmpty(it.unique);
            if (lore) height -= 64;
            float step = Mathf.Min(46f, height / Mathf.Max(1, rows.Count)), y = top - step / 2f, left = -width / 2f;
            foreach (var r in rows)
            {
                float box = r.then != null ? 250 : r.value.Length == 0 ? 0 : 120, w = width - box - 44;
                UiKit.Icon(t, r.icon, Top, new Vector2(left + 18, y), 28);
                // one size for every row; only a whole sentence (the relics' powers) is fitted
                var label = UiKit.Text(t, r.label.Length > 22 ? r.label : $"<color={r.color}>{r.label}</color>", 32, Top, new Vector2(left + 44 + w / 2f, y), new Vector2(w, step), TextAnchor.MiddleLeft,
                    ColorUtility.TryParseHtmlString(r.color, out var ink) ? ink : Color.white);
                if (r.label.Length > 22) Fit(label);
                else label.horizontalOverflow = HorizontalWrapMode.Overflow;
                if (box > 0)
                    UiKit.Text(t, $"<color={r.color}>{r.value}</color>" + (r.then != null ? $"  <color={Better}>{r.then}</color>" : ""), 32, Top,
                        new Vector2(left + width - box / 2f, y), new Vector2(box, step), TextAnchor.MiddleRight).horizontalOverflow = HorizontalWrapMode.Overflow;
                y -= step;
            }
            y += step / 2f;
            if (!lore) return y;
            UiKit.Text(t, $"<color=#7fe8c0>{it.unique}</color>", 24, Top, new Vector2(0, y - 36), new Vector2(width, 56), TextAnchor.UpperLeft).horizontalOverflow = HorizontalWrapMode.Wrap;
            return y - 64;
        }
    }
}
