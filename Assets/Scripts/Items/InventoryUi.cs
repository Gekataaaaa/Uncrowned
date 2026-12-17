using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.Player;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Uncrowned.Items
{
    /// <summary>
    /// Inventory screen (I): worn gear and hero stats on the left; in the middle three tabs: the bag with its sort buttons,
    /// gems and materials, and what is picked up by itself (the master switch, a quality slider for every equipment slot,
    /// a tier slider for gems, switches for materials, tomes and potions); on the right the picked item's card and what the
    /// hero's own numbers would become if he wore it (ItemCompare).
    /// Everything in it can be dragged: bag items onto the hero (wear) or another cell (swap), worn gear into the bag,
    /// and anything onto the empty screen around the windows, which throws it on the floor by the hero.
    /// Built in code, over everything; the stage pauses while it is open.
    /// </summary>
    public class InventoryUi : MonoBehaviour
    {
        static InventoryUi open;
        public static bool IsOpen => open != null;

        public static void Toggle() { if (open != null) Close(); else Open(); }

        public static void Open()
        {
            if (open != null) return;
            SkillTreeUi.Close();
            SkillsUi.Close();
            open = new GameObject("Inventory UI").AddComponent<InventoryUi>();
        }

        public static void Close()
        {
            if (open != null) Destroy(open.gameObject);
            open = null;
        }

        // Paper doll: armour pieces down the left side of the hero, jewellery and the blade on the right.
        internal static readonly (Slot slot, Vector2 pos)[] EquipLayout =
        {
            (Slot.Helmet, new(-185, 165)), (Slot.Armor, new(-185, 55)), (Slot.Gloves, new(-185, -55)), (Slot.Boots, new(-185, -165)),
            (Slot.Amulet, new(185, 165)), (Slot.Ring, new(185, 55)), (Slot.Weapon, new(185, -110)),
        };
        static readonly string[] FilterNames = { "All", "Rare+", "Epic+", "Legendary+", "Mythic+", "Unique", "Never" };
        static readonly string[] GemNames = { "", "All", "Flawed+", "Gem+", "Flawless+", "Perfect", "Never" };

        Transform root, bagRoot, equipRoot, bagTab, matTab, autoTab, tabs, card;
        Text level, bagCount, purse, points, notice;
        Image xp;
        enum Tab { Bag, Materials, Auto }
        static Tab tab;   // the tab stays where it was left
        Transform statRows;
        GameObject xpStrip;
        Transform emptyField, heroPanel, bagPanel;   // where a dragged thing can be let go
        (GemStone? gem, string res)? mat;   // the picked gem stack or material
        Item selected;
        bool selectedWorn;

        void Start()
        {
            root = UiKit.Canvas("Inventory Canvas", 500);
            root.SetParent(transform, false);
            var dim = UiKit.Fill(root, "Dim", new Color(0.007f, 0.026f, 0.032f));
            dim.raycastTarget = true;
            emptyField = dim.transform;

            UiKit.Banner(root, "INVENTORY", new Vector2(0.5f, 1), new Vector2(0, -52), 520);
            UiKit.CloseButton(root, new Vector2(1, 1), new Vector2(-60, -50), Close);
            purse = UiKit.Purse(root);
            points = UiKit.Badge(UiKit.RoundButton(root, UiKit.Skin("icon_tree"), "K", "Passive skills", new Vector2(1, 1), new Vector2(-156, -50), () => SkillTreeUi.Open()));

            // Left: worn gear and stats.
            var left = UiKit.Frame(root, "Hero", new Vector2(0.5f, 0.5f), new Vector2(-650, -30), new Vector2(560, 920)).transform;
            heroPanel = left;
            // The hero himself between his gear, idling on a lit pedestal.
            var doll = UiKit.Rect(left, "Hero Preview", new Vector2(0.5f, 0.5f), new Vector2(0, 190), new Vector2(500, 440));
            var light = UiKit.Image(doll, "Pedestal Light", new Color(0.7f, 0.5f, 1f, 0.35f), new Vector2(0.5f, 0.5f), new Vector2(0, -150), new Vector2(300, 90), ItemDrop.SoftGlow);
            light.raycastTarget = false;
            UiKit.Image(doll, "Halo", new Color(0.5f, 0.9f, 0.92f, 0.12f), new Vector2(0.5f, 0.5f), new Vector2(0, 10), new Vector2(330, 330), ItemDrop.SoftGlow).raycastTarget = false;
            var hero = UiKit.Rect(doll, "Hero", new Vector2(0.5f, 0.5f), new Vector2(0, 0), new Vector2(300, 220)).gameObject.AddComponent<RawImage>();
            hero.raycastTarget = false;
            hero.gameObject.AddComponent<HeroPreview>().image = hero;
            equipRoot = UiKit.Rect(left, "Worn", new Vector2(0.5f, 0.5f), new Vector2(0, 190), new Vector2(500, 440));
            // The level on its badge at the head of the experience bar.
            var strip = Hud.Bar(left, "XP", new Vector2(0.5f, 0), new Vector2(30, 396), new Vector2(440, 28), Hud.XpColor, out xp);
            strip.raycastTarget = true;
            xpStrip = strip.gameObject;
            var badge = UiKit.Image(left, "Level", Color.white, new Vector2(0.5f, 0), new Vector2(-206, 396), new Vector2(72, 72), UiKit.Skin("round_button"));
            badge.raycastTarget = false;
            level = UiKit.Text(badge.transform, "", 32, new Vector2(0.5f, 0.5f), new Vector2(0, 2), new Vector2(72, 44), color: UiKit.Teal);
            // Every stat, scrollable (mouse wheel or drag): offence, defence, utility.
            var view = UiKit.Inset(left, "Stats View", new Vector2(0.5f, 0), new Vector2(0, 180), new Vector2(510, 330));
            view.gameObject.AddComponent<RectMask2D>();
            var content = UiKit.Rect(view.transform, "Stat Rows", new Vector2(0.5f, 1), Vector2.zero, new Vector2(500, 300));
            content.pivot = new Vector2(0.5f, 1);
            var scroll = view.gameObject.AddComponent<ScrollRect>();
            scroll.content = content;
            scroll.horizontal = false;
            scroll.movementType = ScrollRect.MovementType.Clamped;
            scroll.scrollSensitivity = 30f;
            statRows = content;

            // Middle: three tabs, the bag, gems and materials, and the auto-collect settings.
            var mid = UiKit.Frame(root, "Bag", new Vector2(0.5f, 0.5f), new Vector2(0, -30), new Vector2(680, 920)).transform;
            bagPanel = mid;
            tabs = UiKit.Rect(mid, "Tabs", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(680, 920));
            bagTab = UiKit.Rect(mid, "Bag Tab", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(680, 920));
            matTab = UiKit.Rect(mid, "Materials Tab", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(680, 920));
            autoTab = UiKit.Rect(mid, "Auto Tab", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(680, 920));

            var top = new Vector2(0.5f, 1);
            bagCount = UiKit.Text(bagTab, "", 32, top, new Vector2(-220, -122), new Vector2(200, 44), TextAnchor.MiddleLeft, UiKit.Muted);
            UiKit.Icon(bagTab, UiKit.Skin("i_sort"), top, new Vector2(-24, -122), 42);
            var modes = new[]
            {
                (Inventory.SortMode.Type, UiKit.Skin("i_damage"), "By kind"), (Inventory.SortMode.Quality, ArtKit.Sprite("Gems/ruby_4"), "By quality"),
                (Inventory.SortMode.Level, UiKit.Skin("i_up"), "By level"), (Inventory.SortMode.Newest, UiKit.Skin("i_cooldown"), "Newest first"),
            };
            for (int i = 0; i < modes.Length; i++)
            {
                var (mode, sign, what) = modes[i];
                UiKit.IconButton(bagTab, sign, what, top, new Vector2(70 + i * 74, -124), new Vector2(64, 64), () => Inventory.Sort(mode, false));
            }
            UiKit.Inset(bagTab, "Bag Inset", top, new Vector2(0, -532), new Vector2(652, 720));
            bagRoot = UiKit.Rect(bagTab, "Cells", top, new Vector2(0, -532), new Vector2(640, 700));
            notice = UiKit.Text(root, "", 32, new Vector2(0.5f, 0), new Vector2(0, 28), new Vector2(1500, 44), color: UiKit.Accent);

            // Right: the picked item, and what it would change. It opens on his weapon.
            selected = Inventory.Equipped(Slot.Weapon);
            selectedWorn = selected != null;
            card = UiKit.Frame(root, "Item", new Vector2(0.5f, 0.5f), new Vector2(650, -30), new Vector2(560, 920)).transform;

            Inventory.Changed += Rebuild;
            HeroProgress.Changed += Rebuild;
            Rebuild();
        }

        void OnDestroy()
        {
            Inventory.Changed -= Rebuild;
            HeroProgress.Changed -= Rebuild;
            if (open == this) open = null;
        }

        void Rebuild()
        {
            if (root == null) return;
            int lvl = HeroProgress.Level;
            foreach (Transform c in bagRoot) Destroy(c.gameObject);
            foreach (Transform c in equipRoot) Destroy(c.gameObject);
            bagTab.gameObject.SetActive(tab == Tab.Bag);
            matTab.gameObject.SetActive(tab == Tab.Materials);
            autoTab.gameObject.SetActive(tab == Tab.Auto);
            foreach (Transform c in tabs) Destroy(c.gameObject);
            UiKit.Tab(tabs, UiKit.Skin("icon_bag"), "Gear", new Vector2(-218, -52), 210, tab == Tab.Bag, () => Show(Tab.Bag));
            UiKit.Tab(tabs, ArtKit.Sprite("Gems/ruby_5"), "Gems and materials", new Vector2(0, -52), 210, tab == Tab.Materials, () => Show(Tab.Materials));
            UiKit.Tab(tabs, UiKit.Skin("i_magnet"), "What is picked up by itself", new Vector2(218, -52), 210, tab == Tab.Auto, () => Show(Tab.Auto));

            foreach (var (slot, pos) in EquipLayout)
            {
                var it = Inventory.Equipped(slot);
                Cell(equipRoot, pos, 96, it, () => Pick(it, true), slot, -1);
            }

            var bag = Inventory.Bag;
            for (int i = 0; i < Inventory.BagSize; i++)
            {
                var it = i < bag.Count ? bag[i] : null;
                var pos = new Vector2(-270 + i % 7 * 90, 282 - i / 7 * 96);
                Cell(bagRoot, pos, 84, it, it != null ? () => Pick(it, false) : null, null, i);
            }
            bagCount.text = $"{bag.Count} / {Inventory.BagSize}";
            bagCount.color = Inventory.BagFull ? new Color(1f, 0.48f, 0.48f) : UiKit.Muted;
            purse.text = UiKit.PurseText(scrap: tab == Tab.Materials);

            var st = HeroStats.Current;
            level.text = lvl.ToString();
            xp.fillAmount = HeroProgress.XpToNext > 0 ? HeroProgress.Xp / (float)HeroProgress.XpToNext : 1f;
            Tip.On(xpStrip, $"Experience {UiKit.Num(HeroProgress.Xp)} / {UiKit.Num(HeroProgress.XpToNext)}");
            UiKit.SetBadge(points, HeroProgress.FreePoints);
            foreach (Transform c in statRows) Destroy(c.gameObject);
            var rows = st.Rows();
            ((RectTransform)statRows).sizeDelta = new Vector2(500, rows.Length * 36 + 12);
            for (int i = 0; i < rows.Length; i++)
            {
                var (icon, label, value) = rows[i];
                float y = -22 - i * 36;
                if (icon.Length == 0)
                {
                    // Section header.
                    var h = UiKit.Text(statRows, label, 24, new Vector2(0.5f, 1), new Vector2(0, y), new Vector2(480, 34), TextAnchor.MiddleLeft, UiKit.Accent);
                    h.font = UiKit.TitleFont;
                    continue;
                }
                UiKit.Image(statRows, "Icon", Color.white, new Vector2(0.5f, 1), new Vector2(-228, y), new Vector2(28, 28), UiKit.Skin(icon)).raycastTarget = false;
                UiKit.Text(statRows, label, 24, new Vector2(0.5f, 1), new Vector2(-41, y), new Vector2(330, 34), TextAnchor.MiddleLeft, UiKit.Muted).horizontalOverflow = HorizontalWrapMode.Overflow;
                UiKit.Text(statRows, value, 24, new Vector2(0.5f, 1), new Vector2(124, y), new Vector2(230, 34), TextAnchor.MiddleRight).horizontalOverflow = HorizontalWrapMode.Overflow;
            }

            if (tab == Tab.Auto) AutoTab();
            if (tab == Tab.Materials) MaterialsTab();

            // Keep the selection if it still exists where it was.
            if (selected != null && !(selectedWorn ? Inventory.Equipped(selected.slot) == selected : ContainsRef(bag, selected))) selected = null;
            ShowSelected();
        }

        static bool ContainsRef(IReadOnlyList<Item> list, Item it)
        {
            foreach (var x in list) if (x == it) return true;
            return false;
        }

        void Show(Tab t) { tab = t; mat = null; Rebuild(); }

        void Cell(Transform parent, Vector2 pos, float size, Item it, System.Action onClick, Slot? slot, int bagCell)
        {
            var frame = ItemCard.Cell(parent, new Vector2(0.5f, 0.5f), pos, size, it, it != null && it == selected, slot);
            if (bagCell >= 0) frame.gameObject.AddComponent<BagCell>().index = bagCell;
            if (it == null) return;
            ItemCard.Clickable(frame, onClick);
            Drag.On(frame.gameObject, root, it.IconPath, size - 16, over => DropItem(it, bagCell < 0, over));
        }

        // ---------------------------------------------------------------- drag and throw away

        /// <summary>An item was let go over `over`.</summary>
        void DropItem(Item it, bool worn, Transform over)
        {
            if (over == emptyField) ThrowItem(it);
            else if (over.IsChildOf(heroPanel))
            {
                if (worn) return;
                if (Inventory.Equip(it, HeroProgress.Level)) Pick(it, true);
                else Notice($"Level {it.RequiredLevel} needed");
            }
            else if (over.IsChildOf(bagPanel))
            {
                if (worn && !Inventory.Unequip(it.slot)) { Notice("The bag is full"); return; }
                var cell = over.GetComponentInParent<BagCell>();
                if (cell != null) Inventory.MoveInBag(it, cell.index);
                Pick(it, false);
            }
        }

        void ThrowItem(Item it)
        {
            if (!Inventory.CanThrow(it)) { Notice($"{it.DisplayName} cannot be thrown away"); return; }
            if (!FloorHere() || !Inventory.Remove(it)) return;
            ItemDrop.Throw(it);
            Thrown(it.DisplayName);
        }

        void ThrowGem(GemStone g)
        {
            int n = Inventory.GemCount(g);
            if (n == 0 || !FloorHere()) return;
            mat = null;
            if (!Inventory.TakeGem(g, n)) return;
            ItemDrop.Throw(g, n);
            Thrown($"{Gems.Name(g)} x{n}");
        }

        void ThrowRes(string id)
        {
            int n = Inventory.ResCount(id);
            if (n == 0 || !FloorHere()) return;
            mat = null;
            if (!Inventory.TakeRes(id, n)) return;
            ItemDrop.Throw(id, n);
            Thrown($"{Crafting.Name(id)} x{n}");
        }

        void ThrowPicked()
        {
            if (selected != null) ThrowItem(selected);
            else if (mat is { gem: { } g }) ThrowGem(g);
            else if (mat is { } m) ThrowRes(m.res);
        }

        bool FloorHere()
        {
            if (ItemDrop.CanThrowHere) return true;
            Notice("Things can be thrown away only in a location or a town");
            return false;
        }

        void Thrown(string what) => Notice("On the floor: " + what);
        void Notice(string s) => notice.text = s;

        /// <summary>A cell of the bag grid, so a drop knows where it landed.</summary>
        class BagCell : MonoBehaviour { public int index; }

        /// <summary>A cell that can be dragged: a copy of its icon follows the pointer, then `drop` gets what lies under it.</summary>
        class Drag : MonoBehaviour, IBeginDragHandler, IDragHandler, IEndDragHandler
        {
            Transform layer;
            string icon;
            float size;
            System.Action<Transform> drop;
            Image ghost;

            public static void On(GameObject cell, Transform layer, string icon, float size, System.Action<Transform> drop)
            {
                var d = cell.AddComponent<Drag>();
                d.layer = layer; d.icon = icon; d.size = size; d.drop = drop;
            }

            public void OnBeginDrag(PointerEventData e)
            {
                if (e.button != PointerEventData.InputButton.Left) return;
                ghost = UiKit.Image(layer, "Dragged", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(size, size), ArtKit.Sprite(icon));
                ghost.raycastTarget = false;
                OnDrag(e);
            }

            public void OnDrag(PointerEventData e)
            {
                if (ghost != null) ghost.transform.position = e.position;   // screen-space overlay canvas: screen = world
            }

            public void OnEndDrag(PointerEventData e)
            {
                if (ghost == null) return;
                Destroy(ghost.gameObject);
                ghost = null;
                var over = e.pointerCurrentRaycast.gameObject;   // null outside the game window: nothing happens
                if (over != null) drop(over.transform);
            }

            void OnDestroy() { if (ghost != null) Destroy(ghost.gameObject); }
        }

        /// <summary>
        /// What is picked up by itself: the master switch, the lowest quality per equipment slot (the last step: never),
        /// the lowest tier of gems, and switches for materials, tomes and potions. Built anew on every change.
        /// </summary>
        void AutoTab()
        {
            foreach (Transform c in autoTab) Destroy(c.gameObject);
            bool auto = Inventory.AutoCollect;
            var top = new Vector2(0.5f, 1);
            var master = UiKit.Button(autoTab, auto ? "<color=#7fe87f>On</color>" : "<color=#ff7a7a>Off</color>", top, new Vector2(0, -130), new Vector2(240, 68), () => Inventory.AutoCollect = !Inventory.AutoCollect, 32);
            UiKit.Icon(master.transform, UiKit.Skin("i_magnet"), new Vector2(0, 0.5f), new Vector2(46, 2), 42);
            Tip.On(master.gameObject, "Pick up by walking over it. The rest waits for E");

            void Line(Sprite sign, string what, float y, int from, int to, int v, Color color, string name, System.Action<int> set)
            {
                Tip.On(UiKit.Icon(autoTab, sign, top, new Vector2(-280, y), 56).gameObject, what);
                var bar = Slider(autoTab, new Vector2(-70, y), 330, from, to, v, v >= to ? new Color(0.28f, 0.35f, 0.39f) : color, auto, set);
                if (to == Inventory.PickupOff && v == (int)Rarity.Legendary) MythicTint.Follow(bar.fillRect.GetComponent<Image>());   // moves like the name beside it
                UiKit.Text(autoTab, name, 32, top, new Vector2(215, y), new Vector2(210, 44), TextAnchor.MiddleLeft);
            }
            var slots = (Slot[])System.Enum.GetValues(typeof(Slot));
            for (int i = 0; i < slots.Length; i++)
            {
                var sl = slots[i];
                int v = Inventory.SlotMin(sl);
                bool never = v >= Inventory.PickupOff;
                Line(ArtKit.Sprite(ItemCard.SlotIcon(sl)), Item.SlotName(sl), -222 - i * 66, 0, Inventory.PickupOff, v, never ? default : Item.RarityColor((Rarity)v),
                    $"<color={(never ? "#7f9199" : Item.Hex((Rarity)v))}>{FilterNames[v]}</color>", x => Inventory.SetSlotMin(sl, x));
            }
            int g = Inventory.GemMinTier;
            Line(ArtKit.Sprite("Gems/ruby_5"), "Gems", -222 - slots.Length * 66, 1, Inventory.GemOff, g, new Color(0.82f, 0.6f, 1f), $"<color={(g >= Inventory.GemOff ? "#7f9199" : "#d9b3ff")}>{GemNames[g]}</color>", x => Inventory.GemMinTier = x);

            void Switch(float x, Sprite sign, string what, bool on, System.Action flip)
            {
                var b = UiKit.IconButton(autoTab, sign, what, top, new Vector2(x, -810), new Vector2(180, 84), flip);
                if (!on) { b.GetComponent<Image>().color = new Color(0.42f, 0.52f, 0.56f); b.transform.Find("Icon").GetComponent<Image>().color = new Color(1, 1, 1, 0.3f); }
                else UiKit.Icon(b.transform, UiKit.Skin("i_check"), new Vector2(1, 0), new Vector2(-24, 24), 28);
            }
            Switch(-200, ArtKit.Sprite("Craft/mat_1-3"), "Materials", auto && Inventory.CollectResources, () => Inventory.CollectResources = !Inventory.CollectResources);
            Switch(0, ArtKit.Sprite("Craft/tome_2"), "Tomes", auto && Inventory.CollectTomes, () => Inventory.CollectTomes = !Inventory.CollectTomes);
            Switch(200, UiKit.Skin("p_heal"), "Potions", auto && Inventory.CollectPotions, () => Inventory.CollectPotions = !Inventory.CollectPotions);
        }

        /// <summary>
        /// Gems (one cell per kind and tier, with the count), then everything else the hero carries for crafting and learning:
        /// zone materials, boss relics, tomes. They are spent in town and on the skill screen; here they are shown.
        /// </summary>
        void MaterialsTab()
        {
            foreach (Transform c in matTab) Destroy(c.gameObject);
            const float size = 84, step = 90;
            float y = -110;
            int n = 0;
            Vector2 Next() { var at = new Vector2(-270 + n % 7 * step, y - size / 2 - n / 7 * step); n++; return at; }
            foreach (var c in Inventory.GemPouch)
            {
                var g = new GemStone(c.kind, c.tier);
                MatCell(Next(), size, Gems.Icon(g), c.count, g, null, Gems.Color(g), Gems.Name(g));
            }
            if (n > 0)
            {
                y -= (n + 6) / 7 * step + 16;
                UiKit.Divider(matTab, new Vector2(0.5f, 1), new Vector2(0, y), 620);
                y -= 22;
                n = 0;
            }
            foreach (var r in Inventory.Resources)
                if (r.count > 0) MatCell(Next(), size, Crafting.Icon(r.id), r.count, null, r.id, MatColor(r.id), Crafting.Name(r.id));
        }

        static Color MatColor(string id) => id.StartsWith("relic_") ? Item.RarityColor(Rarity.Unique) : id.StartsWith("tome_") ? Item.RarityColor(Rarity.Rare) : new Color(0.6f, 0.56f, 0.66f);

        void MatCell(Vector2 pos, float size, string icon, int count, GemStone? gem, string res, Color border, string name)
        {
            bool sel = mat is { } m && m.res == res && m.gem?.kind == gem?.kind && m.gem?.tier == gem?.tier;
            var frame = UiKit.Sliced(UiKit.Image(matTab, "Cell", sel ? Color.white : border, new Vector2(0.5f, 1), pos, new Vector2(size, size)), "slot_9s4");
            UiKit.CellFill(frame.transform, border, size);
            UiKit.Icon(frame.transform, ArtKit.Sprite(icon), new Vector2(0.5f, 0.5f), new Vector2(0, 3), 56);
            UiKit.Text(frame.transform, count.ToString(), 16, new Vector2(1, 0), new Vector2(-32, 16), new Vector2(50, 20), TextAnchor.MiddleRight);
            Tip.On(frame.gameObject, name);
            ItemCard.Clickable(frame, () => { selected = null; mat = (gem, res); Rebuild(); });
            Drag.On(frame.gameObject, root, icon, size - 20, over => { if (over != emptyField) return; if (gem.HasValue) ThrowGem(gem.Value); else ThrowRes(res); });
        }

        void Pick(Item it, bool worn)
        {
            if (it == null) return;
            mat = null;
            selected = it;
            selectedWorn = worn;
            Rebuild();
        }

        void ShowSelected()
        {
            foreach (Transform c in card) Destroy(c.gameObject);
            const float w = 500;
            var low = new Vector2(0.5f, 0);
            if (selected == null)
            {
                if (mat is { } m) ShowMaterial(m.gem, m.res);
                return;
            }
            ItemCard.Header(card, selected, w);
            float y = ItemCard.Rows(card, selected, w, -200, 340);
            if (!selectedWorn) ItemCompare.Build(card, selected, w, y - 6, 920 + y - 6 - 172);
            // what it is worth in town: the Merchant's gold, the altar's scrap
            var worth = UiKit.Text(card, $"<color=#ffd159>{selected.SellPrice:N0} {UiKit.Coin}</color>    {TownServices.SalvageScrap(selected)} {UiKit.Scrap}", 24, low, new Vector2(0, 138), new Vector2(w, 36), color: UiKit.Muted);
            Tip.On(worth.gameObject, "Sold to the Merchant, or broken at the Altar");
            var act = UiKit.Button(card, selectedWorn ? "Take off" : "Wear", low, new Vector2(-48, 70), new Vector2(404, 76), DoAction, 32);
            act.interactable = selectedWorn ? !Inventory.BagFull : HeroProgress.Level >= selected.RequiredLevel;
            if (!act.interactable) act.GetComponentInChildren<Text>().color = UiKit.Dim;
            ThrowButton(Inventory.CanThrow(selected), 206);
        }

        void ThrowButton(bool can, float x)
        {
            var b = UiKit.IconButton(card, UiKit.Skin("i_drop"), "Throw it on the floor. E takes it back until you leave", new Vector2(0.5f, 0), new Vector2(x, 70), new Vector2(76, 76), ThrowPicked);
            b.interactable = can && ItemDrop.CanThrowHere;
            if (!b.interactable) b.transform.Find("Icon").GetComponent<Image>().color = new Color(1, 1, 1, 0.3f);
        }

        /// <summary>The picked gem or material: its picture, name, count, what it gives or where it is spent.</summary>
        void ShowMaterial(GemStone? g, string res)
        {
            var top = new Vector2(0.5f, 1);
            var color = g is { } c ? Gems.Color(c) : MatColor(res);
            var cell = UiKit.Sliced(UiKit.Image(card, "Cell", color, top, new Vector2(0, -150), new Vector2(160, 160)), "slot_9s4");
            UiKit.CellFill(cell.transform, color, 160);
            UiKit.Icon(cell.transform, ArtKit.Sprite(g is { } i ? Gems.Icon(i) : Crafting.Icon(res)), new Vector2(0.5f, 0.5f), Vector2.zero, 112);
            string name = g is { } n ? $"<color={Gems.Hex(n)}>{Gems.Name(n)}</color>" : $"<color=#{ColorUtility.ToHtmlStringRGB(color)}>{Crafting.Name(res)}</color>";
            UiKit.Text(card, name, 32, top, new Vector2(0, -266), new Vector2(500, 44));
            UiKit.Text(card, (g is { } q ? Inventory.GemCount(q) : Inventory.ResCount(res)).ToString("N0"), 32, top, new Vector2(0, -310), new Vector2(300, 44), color: UiKit.Muted);
            UiKit.Divider(card, top, new Vector2(0, -350), 500);
            if (g is { } gem)
            {
                UiKit.Text(card, Gems.Bonus(gem), 32, top, new Vector2(0, -396), new Vector2(500, 44));
                var slots = new List<Slot>();
                foreach (Slot s in System.Enum.GetValues(typeof(Slot))) if (Gems.Fits(gem.kind, s)) slots.Add(s);
                for (int k = 0; k < slots.Count; k++)
                    Tip.On(UiKit.Icon(card, ArtKit.Sprite(ItemCard.SlotIcon(slots[k])), top, new Vector2((k - (slots.Count - 1) / 2f) * 64, -460), 56).gameObject, Item.SlotName(slots[k]));
            }
            else UiKit.Text(card, Crafting.Use(res), 32, top, new Vector2(0, -420), new Vector2(480, 90), color: UiKit.Muted).horizontalOverflow = HorizontalWrapMode.Wrap;
            ThrowButton(true, 0);
        }

        void DoAction()
        {
            if (selected == null) return;
            if (selectedWorn) { Inventory.Unequip(selected.slot); selectedWorn = false; }
            else if (Inventory.Equip(selected, HeroProgress.Level)) selectedWorn = true;
            HeroStats.RefreshLiveHero();
        }

        /// <summary>A stepped slider (min..max) with its fill in `fill` colour; dead while `on` is false.</summary>
        internal static Slider Slider(Transform parent, Vector2 pos, float width, int min, int max, int value, Color fillColor, bool on, System.Action<int> set, Vector2? anchor = null)
        {
            var back = UiKit.Sliced(UiKit.Image(parent, "Slider", Color.white, anchor ?? new Vector2(0.5f, 1), pos, new Vector2(width, 26)), "bar_back_9s3");
            var area = UiKit.Rect(back.transform, "Fill Area", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(width - 16, 14));
            var fill = UiKit.Image(area, "Fill", fillColor, new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero, UiKit.Skin("bar_fill"));
            fill.raycastTarget = false;
            fill.rectTransform.anchorMin = Vector2.zero;
            fill.rectTransform.anchorMax = new Vector2(0, 1);
            fill.rectTransform.sizeDelta = Vector2.zero;
            var handleArea = UiKit.Rect(back.transform, "Handle Area", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(width - 16, 26));
            var handle = UiKit.Image(handleArea, "Handle", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(30, 30), UiKit.Skin("gem"));
            handle.rectTransform.anchorMin = new Vector2(0, 0.5f);
            handle.rectTransform.anchorMax = new Vector2(0, 0.5f);
            var s = back.gameObject.AddComponent<UnityEngine.UI.Slider>();
            s.fillRect = fill.rectTransform;
            s.handleRect = handle.rectTransform;
            s.targetGraphic = handle;
            s.minValue = min;
            s.maxValue = max;
            s.wholeNumbers = true;
            s.SetValueWithoutNotify(value);
            s.interactable = on;
            s.onValueChanged.AddListener(v => set((int)v));
            return s;
        }
    }

    /// <summary>The knight's idle loop, cropped around him, playing in the inventory even while the game is paused.</summary>
    public class HeroPreview : MonoBehaviour
    {
        public RawImage image;
        float t;
        int frame = -1;

        void Update()
        {
            t += Time.unscaledDeltaTime;
            int f = (int)(t / 0.18f) % 4;
            if (f == frame) return;
            frame = f;
            var s = ArtKit.Sprite("Hero/knight_idle" + f, warnIfMissing: false);
            if (s == null) return;
            image.texture = s.texture;
            // Frames are 112x64 with the knight around x 24..84, y 0..44 from the bottom.
            image.uvRect = new Rect(24f / 112f, 0f, 60f / 112f, 44f / 64f);
        }
    }
}
