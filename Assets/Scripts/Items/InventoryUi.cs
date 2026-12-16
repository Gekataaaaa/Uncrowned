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
    /// Inventory screen (I): worn gear and hero stats on the left; in the middle three tabs - BAG (the bag, sort,
    /// purse), MATERIALS (the gem pouch, zone materials, relics, tomes, scrap) and AUTO-COLLECT (the master switch, a quality slider for every equipment slot, a tier slider for
    /// gems, switches for materials, tomes and potions); on the right the picked item and what the hero's own
    /// numbers would become if he wore it (ItemCompare). Every equipment cell shows its level and enchantment.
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
        static readonly string[] FilterNames = { "All", "Rare+", "Epic+", "Legendary+", "Mythic+", "Unique only", "Never" };
        static readonly string[] GemNames = { "", "All", "Flawed+", "Gem+", "Flawless+", "Perfect", "Never" };

        Transform root, bagRoot, equipRoot, bagTab, matTab, autoTab, compareRoot;
        Button autoButton, tabBag, tabMat, tabAuto;
        Text autoLabel;
        Text stats, bagTitle, tip, gold, crystals;
        enum Tab { Bag, Materials, Auto }
        static Tab tab;   // the tab stays where it was left
        static bool showAuto => tab == Tab.Auto;
        string matInfo;   // what the picked gem or material is, shown on the right
        Transform statRows;
        Button actionButton, throwButton;
        Text actionLabel, notice;
        Transform emptyField, heroPanel, bagPanel;   // where a dragged thing can be let go
        GemStone? matGem;      // the picked gem stack, or
        string matRes;         // the picked material: what Throw away takes
        Item selected;
        bool selectedWorn;

        void Start()
        {
            root = UiKit.Canvas("Inventory Canvas", 500);
            root.SetParent(transform, false);
            var dim = UiKit.Fill(root, "Dim", new Color(0.007f, 0.026f, 0.032f, 0.97f));
            dim.raycastTarget = true;
            emptyField = dim.transform;

            UiKit.Banner(root, "INVENTORY", new Vector2(0.5f, 1), new Vector2(0, -52), 520);
            UiKit.Button(root, "Passives (K)", new Vector2(1, 1), new Vector2(-230, -50), new Vector2(240, 56), () => SkillTreeUi.Open(), 22);
            UiKit.CloseButton(root, new Vector2(1, 1), new Vector2(-60, -50), Close);

            // Left: worn gear and stats.
            var left = UiKit.Frame(root, "Hero", new Vector2(0.5f, 0.5f), new Vector2(-650, -30), new Vector2(560, 920)).transform;
            heroPanel = left;
            UiKit.Text(left, "WORN", 22, new Vector2(0.5f, 1), new Vector2(0, -30), new Vector2(500, 30), color: UiKit.Muted);
            // The hero himself between his gear, idling on a lit pedestal.
            var doll = UiKit.Rect(left, "Hero Preview", new Vector2(0.5f, 0.5f), new Vector2(0, 120), new Vector2(500, 440));
            var light = UiKit.Image(doll, "Pedestal Light", new Color(0.7f, 0.5f, 1f, 0.35f), new Vector2(0.5f, 0.5f), new Vector2(0, -150), new Vector2(300, 90), ItemDrop.SoftGlow);
            light.raycastTarget = false;
            UiKit.Image(doll, "Halo", new Color(0.5f, 0.9f, 0.92f, 0.12f), new Vector2(0.5f, 0.5f), new Vector2(0, 10), new Vector2(330, 330), ItemDrop.SoftGlow).raycastTarget = false;
            var hero = UiKit.Rect(doll, "Hero", new Vector2(0.5f, 0.5f), new Vector2(0, 0), new Vector2(300, 220)).gameObject.AddComponent<RawImage>();
            hero.raycastTarget = false;
            hero.gameObject.AddComponent<HeroPreview>().image = hero;
            equipRoot = UiKit.Rect(left, "Worn", new Vector2(0.5f, 0.5f), new Vector2(0, 120), new Vector2(500, 440));
            stats = UiKit.Text(left, "", 21, new Vector2(0.5f, 0), new Vector2(0, 345), new Vector2(500, 34), TextAnchor.MiddleLeft);
            UiKit.Divider(left, new Vector2(0.5f, 0), new Vector2(0, 322), 480);
            // Every stat, scrollable (mouse wheel or drag): offence, defence, utility.
            var view = UiKit.Inset(left, "Stats View", new Vector2(0.5f, 0), new Vector2(0, 165), new Vector2(510, 300));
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
            tabBag = UiKit.Button(mid, "BAG", new Vector2(0.5f, 1), new Vector2(-210, -40), new Vector2(200, 52), () => { tab = Tab.Bag; matInfo = null; Rebuild(); }, 20);
            tabMat = UiKit.Button(mid, "MATERIALS", new Vector2(0.5f, 1), new Vector2(0, -40), new Vector2(210, 52), () => { tab = Tab.Materials; Rebuild(); }, 20);
            tabAuto = UiKit.Button(mid, "AUTO-COLLECT", new Vector2(0.5f, 1), new Vector2(210, -40), new Vector2(200, 52), () => { tab = Tab.Auto; matInfo = null; Rebuild(); }, 20);
            bagTab = UiKit.Rect(mid, "Bag Tab", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(680, 920));
            matTab = UiKit.Rect(mid, "Materials Tab", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(680, 920));
            autoTab = UiKit.Rect(mid, "Auto Tab", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(680, 920));

            bagTitle = UiKit.Text(bagTab, "", 22, new Vector2(0.5f, 1), new Vector2(-220, -98), new Vector2(200, 30), TextAnchor.MiddleLeft, UiKit.Muted);
            SortButtons(bagTab, false, -98);
            UiKit.Inset(bagTab, "Bag Inset", new Vector2(0.5f, 1), new Vector2(0, -372), new Vector2(648, 492));
            bagRoot = UiKit.Rect(bagTab, "Cells", new Vector2(0.5f, 1), new Vector2(0, -372), new Vector2(624, 468));
            UiKit.Divider(bagTab, new Vector2(0.5f, 1), new Vector2(0, -640), 600);
            // Purse: gold and abyss crystals.
            UiKit.Image(bagTab, "Gold Icon", Color.white, new Vector2(0.5f, 1), new Vector2(-250, -690), new Vector2(32, 32), UiKit.Skin("i_gold")).raycastTarget = false;
            gold = UiKit.Text(bagTab, "", 24, new Vector2(0.5f, 1), new Vector2(-140, -690), new Vector2(180, 34), TextAnchor.MiddleLeft, new Color(0.93f, 0.85f, 0.47f));
            UiKit.Image(bagTab, "Crystal Icon", Color.white, new Vector2(0.5f, 1), new Vector2(60, -690), new Vector2(32, 32), UiKit.Skin("i_crystal")).raycastTarget = false;
            crystals = UiKit.Text(bagTab, "", 24, new Vector2(0.5f, 1), new Vector2(170, -690), new Vector2(180, 34), TextAnchor.MiddleLeft, new Color(0.82f, 0.66f, 1f));
            UiKit.Text(bagTab, "Sell at the Merchant, salvage at the Altar of Salvage (in every town).", 17, new Vector2(0.5f, 1), new Vector2(0, -745), new Vector2(620, 30), color: UiKit.Muted);
            UiKit.Text(bagTab, "Each cell: level bottom-left (red - too high for you), enchantment top-right.", 17, new Vector2(0.5f, 1), new Vector2(0, -780), new Vector2(620, 30), color: UiKit.Muted);

            UiKit.Text(bagTab, "Drag an item onto the hero to wear it, out of the windows to throw it away.", 17, new Vector2(0.5f, 1), new Vector2(0, -815), new Vector2(620, 30), color: UiKit.Muted);
            notice = UiKit.Text(root, "", 22, new Vector2(0.5f, 0), new Vector2(0, 26), new Vector2(1200, 32), color: UiKit.Accent);

            // Auto-collect, as in Darkrise: the switch top-left of the screen too. Anything filtered out waits for E.
            autoButton = UiKit.Button(root, "", new Vector2(0, 1), new Vector2(160, -50), new Vector2(280, 56), () => Inventory.AutoCollect = !Inventory.AutoCollect, 22);
            autoLabel = autoButton.GetComponentInChildren<Text>();
            autoLabel.supportRichText = true;

            // Right: the picked item, and what it would replace.
            var right = UiKit.Frame(root, "Item", new Vector2(0.5f, 0.5f), new Vector2(650, -30), new Vector2(560, 920)).transform;
            tip = UiKit.Text(right, "", 20, new Vector2(0.5f, 1), new Vector2(0, -185), new Vector2(500, 320), TextAnchor.UpperLeft);
            tip.supportRichText = true;
            UiKit.Divider(right, new Vector2(0.5f, 1), new Vector2(0, -358), 480);
            compareRoot = UiKit.Rect(right, "Compare", new Vector2(0.5f, 1), new Vector2(0, -585), new Vector2(510, 440));
            actionButton = UiKit.Button(right, "", new Vector2(0.5f, 0), new Vector2(-130, 70), new Vector2(240, 60), DoAction, 24);
            actionLabel = actionButton.GetComponentInChildren<Text>();
            throwButton = UiKit.Button(right, "Throw away", new Vector2(0.5f, 0), new Vector2(130, 70), new Vector2(240, 60), ThrowPicked, 24);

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
            TabLook(tabBag, tab == Tab.Bag);
            TabLook(tabMat, tab == Tab.Materials);
            TabLook(tabAuto, tab == Tab.Auto);

            foreach (var (slot, pos) in EquipLayout)
            {
                var it = Inventory.Equipped(slot);
                Cell(equipRoot, pos, 92, it, () => Pick(it, true), it == null ? Item.SlotName(slot) : null, -1);
            }

            var bag = Inventory.Bag;
            for (int i = 0; i < Inventory.BagSize; i++)
            {
                var it = i < bag.Count ? bag[i] : null;
                var pos = new Vector2(-273 + (i % 8) * 78, 195 - (i / 8) * 78);
                Cell(bagRoot, pos, 72, it, it != null ? () => Pick(it, false) : null, null, i);
            }
            bagTitle.text = $"BAG  {bag.Count} / {Inventory.BagSize}";
            gold.text = GameState.Gold.ToString("N0");
            crystals.text = GameState.Crystals.ToString("N0");

            var st = HeroStats.Current;
            stats.text = $"<color=#eed878>Level {lvl}</color>   <color=#94aab4>XP {HeroProgress.Xp} / {HeroProgress.XpToNext}</color>" +
                         (HeroProgress.FreePoints > 0 ? $"   <color=#b46bff>+{HeroProgress.FreePoints} pts (K)</color>" : "");
            foreach (Transform c in statRows) Destroy(c.gameObject);
            var rows = st.Rows();
            ((RectTransform)statRows).sizeDelta = new Vector2(500, rows.Length * 27 + 12);
            for (int i = 0; i < rows.Length; i++)
            {
                var (icon, label, value) = rows[i];
                float y = -18 - i * 27;
                if (icon.Length == 0)
                {
                    // Section header.
                    var h = UiKit.Text(statRows, label, 18, new Vector2(0.5f, 1), new Vector2(0, y), new Vector2(480, 26), TextAnchor.MiddleLeft, UiKit.Accent);
                    h.font = UiKit.TitleFont;
                    continue;
                }
                UiKit.Image(statRows, "Icon", Color.white, new Vector2(0.5f, 1), new Vector2(-228, y), new Vector2(22, 22), UiKit.Skin(icon)).raycastTarget = false;
                UiKit.Text(statRows, label, 18, new Vector2(0.5f, 1), new Vector2(-96, y), new Vector2(230, 26), TextAnchor.MiddleLeft, UiKit.Muted);
                UiKit.Text(statRows, value, 18, new Vector2(0.5f, 1), new Vector2(124, y), new Vector2(230, 26), TextAnchor.MiddleRight);
            }

            bool auto = Inventory.AutoCollect;
            autoLabel.text = auto ? "Auto-collect: <color=#7fe87f>ON</color>" : "Auto-collect: <color=#ff7a7a>OFF</color>";
            if (showAuto) AutoTab();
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

        void Cell(Transform parent, Vector2 pos, float size, Item it, System.Action onClick, string emptyLabel, int bagCell)
        {
            // Slot frame tinted with the quality colour; the picked one shines white.
            var border = it != null ? it.Color : new Color(0.3f, 0.38f, 0.42f);
            if (it != null && it == selected) border = Color.white;
            var frame = UiKit.Sliced(UiKit.Image(parent, "Cell", border, new Vector2(0.5f, 0.5f), pos, new Vector2(size, size)), "slot_9s4");
            if (it != null) UiKit.CellFill(frame.transform, it.Color, size);
            if (it != null)
            {
                var icon = UiKit.Image(frame.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(size - 16, size - 16),
                    ArtKit.Sprite(it.IconPath));
                icon.raycastTarget = false;
                if (HeroProgress.Level < it.RequiredLevel) icon.color = new Color(1f, 0.45f, 0.45f);
                UiKit.ItemBadges(frame.transform, it, size);
                if (it.rarity == Rarity.Legendary) MythicTint.On(frame.gameObject, it != selected);   // Mythic: the rainbow moves
            }
            else if (emptyLabel != null)
                UiKit.Text(frame.transform, emptyLabel, 16, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(size - 14, size - 14), color: new Color(0.45f, 0.42f, 0.5f))
                    .horizontalOverflow = HorizontalWrapMode.Wrap;   // "Chest Armor" on two lines inside the cell
            if (onClick != null) frame.gameObject.AddComponent<Button>().onClick.AddListener(() => onClick());
            if (bagCell >= 0) frame.gameObject.AddComponent<BagCell>().index = bagCell;
            if (it != null) Drag.On(frame.gameObject, root, it.IconPath, size - 16, over => DropItem(it, bagCell < 0, over));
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
                else Notice($"You need level {it.RequiredLevel} to wear this");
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
            matInfo = null;
            if (!Inventory.TakeGem(g, n)) return;
            ItemDrop.Throw(g, n);
            Thrown($"{Gems.Name(g)} x{n}");
        }

        void ThrowRes(string id)
        {
            int n = Inventory.ResCount(id);
            if (n == 0 || !FloorHere()) return;
            matInfo = null;
            if (!Inventory.TakeRes(id, n)) return;
            ItemDrop.Throw(id, n);
            Thrown($"{Crafting.Name(id)} x{n}");
        }

        void ThrowPicked()
        {
            if (selected != null) ThrowItem(selected);
            else if (matGem.HasValue) ThrowGem(matGem.Value);
            else if (matRes != null) ThrowRes(matRes);
        }

        bool FloorHere()
        {
            if (ItemDrop.CanThrowHere) return true;
            Notice("Things can be thrown away only in a location or a town");
            return false;
        }

        void Thrown(string what) => Notice($"Thrown on the floor: {what}. Press E by it to take it back; it is lost once you leave.");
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

        /// <summary>Sort row over a grid: type, quality, level, newest.</summary>
        public static void SortButtons(Transform panel, bool stash, float y = -30)
        {
            var modes = new[] { (Inventory.SortMode.Type, "Type"), (Inventory.SortMode.Quality, "Quality"), (Inventory.SortMode.Level, "Level"), (Inventory.SortMode.Newest, "New") };
            UiKit.Text(panel, "Sort:", 18, new Vector2(0.5f, 1), new Vector2(-60, y), new Vector2(80, 30), TextAnchor.MiddleRight, UiKit.Muted);
            for (int i = 0; i < modes.Length; i++)
            {
                var (mode, label) = modes[i];
                UiKit.Button(panel, label, new Vector2(0.5f, 1), new Vector2(20 + i * 84, y), new Vector2(80, 34), () => Inventory.Sort(mode, stash), 15);
            }
        }

        static void TabLook(Button b, bool on)
        {
            b.GetComponentInChildren<Text>().color = on ? UiKit.Accent : UiKit.Dim;
            b.GetComponent<Image>().color = on ? Color.white : new Color(0.52f, 0.62f, 0.66f);
        }

        /// <summary>
        /// The AUTO-COLLECT tab: master switch, one quality slider per equipment slot (Common ... Unique, Never),
        /// a tier slider for gems, and switches for materials, tomes and potions. Built anew on every change.
        /// </summary>
        void AutoTab()
        {
            foreach (Transform c in autoTab) Destroy(c.gameObject);
            bool auto = Inventory.AutoCollect;
            var master = UiKit.Button(autoTab, auto ? "Auto-collect: <color=#7fe87f>ON</color>" : "Auto-collect: <color=#ff7a7a>OFF</color>",
                new Vector2(0.5f, 1), new Vector2(0, -108), new Vector2(380, 56), () => Inventory.AutoCollect = !Inventory.AutoCollect, 22);
            master.GetComponentInChildren<Text>().supportRichText = true;
            UiKit.Text(autoTab, "Walk over a drop to pick it up if it passes; anything else waits for E.", 17, new Vector2(0.5f, 1), new Vector2(0, -152), new Vector2(620, 26), color: UiKit.Muted);

            UiKit.Text(autoTab, "EQUIPMENT  |  lowest quality picked up", 19, new Vector2(0.5f, 1), new Vector2(0, -192), new Vector2(620, 28), color: UiKit.Accent);
            var slots = (Slot[])System.Enum.GetValues(typeof(Slot));
            for (int i = 0; i < slots.Length; i++)
            {
                var sl = slots[i];
                float y = -236 - i * 52;
                int v = Inventory.SlotMin(sl);
                UiKit.Text(autoTab, Item.SlotName(sl), 19, new Vector2(0.5f, 1), new Vector2(-225, y), new Vector2(170, 30), TextAnchor.MiddleLeft, auto ? Color.white : UiKit.Muted);
                var col = v >= Inventory.PickupOff ? new Color(0.28f, 0.35f, 0.39f) : Item.RarityColor((Rarity)v);
                var bar = Slider(autoTab, new Vector2(20, y), 260, 0, Inventory.PickupOff, v, col, auto, x => Inventory.SetSlotMin(sl, x));
                if (v == (int)Rarity.Legendary) MythicTint.Follow(bar.fillRect.GetComponent<Image>());   // moves like the name beside it
                string hex = v >= Inventory.PickupOff ? "#7f9199" : Item.Hex((Rarity)v);
                UiKit.Text(autoTab, $"<color={hex}>{FilterNames[v]}</color>", 19, new Vector2(0.5f, 1), new Vector2(240, y), new Vector2(160, 30), TextAnchor.MiddleLeft).supportRichText = true;
            }

            float gy = -236 - slots.Length * 52 - 22;
            UiKit.Text(autoTab, "GEMS  |  lowest tier", 19, new Vector2(0.5f, 1), new Vector2(0, gy), new Vector2(620, 28), color: UiKit.Accent);
            int g = Inventory.GemMinTier;
            UiKit.Text(autoTab, "Gems", 19, new Vector2(0.5f, 1), new Vector2(-225, gy - 44), new Vector2(170, 30), TextAnchor.MiddleLeft, auto ? Color.white : UiKit.Muted);
            Slider(autoTab, new Vector2(20, gy - 44), 260, 1, Inventory.GemOff, g, g >= Inventory.GemOff ? new Color(0.28f, 0.35f, 0.39f) : new Color(0.82f, 0.6f, 1f), auto, x => Inventory.GemMinTier = x);
            UiKit.Text(autoTab, GemNames[g], 19, new Vector2(0.5f, 1), new Vector2(240, gy - 44), new Vector2(160, 30), TextAnchor.MiddleLeft, g >= Inventory.GemOff ? UiKit.Muted : new Color(0.85f, 0.7f, 1f));

            float oy = gy - 100;
            UiKit.Text(autoTab, "OTHER DROPS", 19, new Vector2(0.5f, 1), new Vector2(0, oy), new Vector2(620, 28), color: UiKit.Accent);
            Toggle(autoTab, "Materials", new Vector2(-205, oy - 50), 190, auto && Inventory.CollectResources, () => Inventory.CollectResources = !Inventory.CollectResources, new Vector2(0.5f, 1));
            Toggle(autoTab, "Tomes", new Vector2(0, oy - 50), 190, auto && Inventory.CollectTomes, () => Inventory.CollectTomes = !Inventory.CollectTomes, new Vector2(0.5f, 1));
            Toggle(autoTab, "Potions", new Vector2(205, oy - 50), 190, auto && Inventory.CollectPotions, () => Inventory.CollectPotions = !Inventory.CollectPotions, new Vector2(0.5f, 1));
        }

        /// <summary>
        /// The MATERIALS tab: the gem pouch (one cell per kind and tier, with the count), then everything else the
        /// hero carries for crafting and learning - zone materials, boss relics, tomes - and his scrap.
        /// They are spent at the town's Artisan, Armorer and on the skill screen; here they are shown.
        /// </summary>
        void MaterialsTab()
        {
            foreach (Transform c in matTab) Destroy(c.gameObject);
            const float size = 64, step = 70;
            float y = -98;

            var pouch = Inventory.GemPouch;
            int gems = 0;
            foreach (var c in pouch) gems += c.count;
            UiKit.Text(matTab, $"GEMS  {gems}", 20, new Vector2(0.5f, 1), new Vector2(-180, y), new Vector2(260, 30), TextAnchor.MiddleLeft, UiKit.Accent);
            UiKit.Text(matTab, "set them into gear at the Artisan", 16, new Vector2(0.5f, 1), new Vector2(120, y), new Vector2(340, 30), TextAnchor.MiddleRight, UiKit.Muted);
            y -= 30;
            if (pouch.Count == 0)
            {
                UiKit.Text(matTab, "No gems yet. They drop from monsters, elites and bosses.", 17, new Vector2(0.5f, 1), new Vector2(0, y - 24), new Vector2(620, 30), color: UiKit.Muted);
                y -= 56;
            }
            for (int i = 0; i < pouch.Count; i++)
            {
                var c = pouch[i];
                var g = new GemStone(c.kind, c.tier);
                var pos = new Vector2(-245 + (i % 8) * step, y - size / 2 - (i / 8) * step);
                MatCell(pos, size, Gems.Icon(g), c.count, g, null, new Color(0.75f, 0.6f, 0.95f),
                    $"<color={Gems.Hex(g)}>{Gems.Name(g)}</color>  x{c.count}\n<color=#94aab4>Gem  |  tier {g.tier} of {Gems.MaxTier}  |  fits {Gems.FitName(Gems.Info(g.kind).fit)}</color>\n{Gems.Bonus(g)}\n\n" +
                    "<color=#94aab4>At the Artisan: drag it into a socket, raise its tier with dust or shatter it into dust.</color>");
            }
            if (pouch.Count > 0) y -= ((pouch.Count + 7) / 8) * step;

            y -= 16;
            UiKit.Divider(matTab, new Vector2(0.5f, 1), new Vector2(0, y), 600);
            y -= 26;
            var res = new List<Inventory.ResStack>();
            foreach (var r in Inventory.Resources) if (r.count > 0) res.Add(r);
            UiKit.Text(matTab, "MATERIALS", 20, new Vector2(0.5f, 1), new Vector2(-180, y), new Vector2(260, 30), TextAnchor.MiddleLeft, UiKit.Accent);
            UiKit.Image(matTab, "Scrap Icon", Color.white, new Vector2(0.5f, 1), new Vector2(170, y), new Vector2(30, 30), ArtKit.Sprite("Craft/scrap")).raycastTarget = false;
            UiKit.Text(matTab, $"Scrap  {GameState.Scrap:N0}", 20, new Vector2(0.5f, 1), new Vector2(260, y), new Vector2(150, 30), TextAnchor.MiddleLeft, new Color(0.8f, 0.78f, 0.85f));
            y -= 30;
            if (res.Count == 0)
                UiKit.Text(matTab, "No materials yet. Zone materials and relics drop from monsters and bosses, scrap comes from salvaging gear.", 17,
                    new Vector2(0.5f, 1), new Vector2(0, y - 30), new Vector2(620, 56), color: UiKit.Muted).horizontalOverflow = HorizontalWrapMode.Wrap;
            for (int i = 0; i < res.Count; i++)
            {
                var r = res[i];
                bool relic = r.id.StartsWith("relic_"), tome = r.id.StartsWith("tome_");
                var col = relic ? Item.RarityColor(Rarity.Unique) : tome ? Item.RarityColor(Rarity.Rare) : new Color(0.6f, 0.56f, 0.66f);
                string use = relic ? "A boss relic: crafts that zone's unique at the Armorer."
                    : tome ? "A tome: raises a skill's stage (U - skills)."
                    : r.id == GameState.KeyId ? $"An abyss key: {GameState.HellKeys} open one run of a location on Hell (pick it on the map)."
                    : "A zone material: crafts an item of that zone's level at the Armorer.";
                var pos = new Vector2(-245 + (i % 8) * step, y - size / 2 - (i / 8) * step);
                MatCell(pos, size, Crafting.Icon(r.id), r.count, null, r.id, col,
                    $"<color=#{ColorUtility.ToHtmlStringRGB(col)}>{Crafting.Name(r.id)}</color>  x{r.count}\n\n<color=#94aab4>{use}</color>");
            }
            UiKit.Text(matTab, "They take no room in the bag. Drag a stack out of the windows to throw it away.", 17, new Vector2(0.5f, 0), new Vector2(0, 40), new Vector2(620, 30), color: UiKit.Muted);
        }

        void MatCell(Vector2 pos, float size, string icon, int count, GemStone? gem, string res, Color border, string info)
        {
            bool sel = matInfo == info;
            var frame = UiKit.Sliced(UiKit.Image(matTab, "Cell", sel ? Color.white : border, new Vector2(0.5f, 1), pos, new Vector2(size, size)), "slot_9s4");
            UiKit.Image(frame.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), new Vector2(0, 3), new Vector2(size - 20, size - 20), ArtKit.Sprite(icon)).raycastTarget = false;
            UiKit.Text(frame.transform, "x" + count, 15, new Vector2(1, 0), new Vector2(-14, 11), new Vector2(40, 20), TextAnchor.MiddleRight);
            frame.gameObject.AddComponent<Button>().onClick.AddListener(() => { selected = null; matInfo = info; matGem = gem; matRes = res; Rebuild(); });
            Drag.On(frame.gameObject, root, icon, size - 20, over => { if (over != emptyField) return; if (gem.HasValue) ThrowGem(gem.Value); else ThrowRes(res); });
        }

        void Pick(Item it, bool worn)
        {
            if (it == null) return;
            matInfo = null;
            selected = it;
            selectedWorn = worn;
            Rebuild();
        }

        void ShowSelected()
        {
            int lvl = HeroProgress.Level;
            if (selected == null)
            {
                tip.text = matInfo ?? "<color=#94aab4>Click an item to see it.</color>";
                ItemCompare.Build(compareRoot, null, false, 500, 440);
                actionButton.gameObject.SetActive(false);
                throwButton.gameObject.SetActive(matInfo != null);
                throwButton.interactable = ItemDrop.CanThrowHere;
                return;
            }
            tip.text = selected.Tooltip(lvl);
            // What changes for the hero if he wears it (or takes it off): gains green, losses red.
            ItemCompare.Build(compareRoot, selected, selectedWorn, 500, 440);
            actionButton.gameObject.SetActive(true);
            actionLabel.text = selectedWorn ? "Take off" : "Wear";
            actionButton.interactable = selectedWorn ? !Inventory.BagFull : lvl >= selected.RequiredLevel;
            throwButton.gameObject.SetActive(true);
            throwButton.interactable = Inventory.CanThrow(selected) && ItemDrop.CanThrowHere;
        }

        void DoAction()
        {
            if (selected == null) return;
            if (selectedWorn) { Inventory.Unequip(selected.slot); selectedWorn = false; }
            else if (Inventory.Equip(selected, HeroProgress.Level)) selectedWorn = true;
            HeroStats.RefreshLiveHero();
        }

        void SellUpTo(Rarity r)
        {
            int g = Inventory.SellUpTo(r);
            if (g > 0) Hud.Toast($"Sold for {g} ¤");
        }

        /// <summary>An on/off filter button: lit gold when on, dark when off.</summary>
        static void Toggle(Transform parent, string label, Vector2 pos, float width, bool on, System.Action flip, Vector2? anchor = null)
        {
            var b = UiKit.Button(parent, label, anchor ?? new Vector2(0.5f, 0.5f), pos, new Vector2(width, 46), flip, 18);
            b.GetComponentInChildren<Text>().color = on ? UiKit.Accent : UiKit.Dim;
            b.GetComponent<Image>().color = on ? new Color(0.13f, 0.24f, 0.28f) : new Color(0.053f, 0.092f, 0.113f);
        }

        /// <summary>A stepped slider (min..max) with its fill in `fill` colour; dead while `on` is false.</summary>
        internal static Slider Slider(Transform parent, Vector2 pos, float width, int min, int max, int value, Color fillColor, bool on, System.Action<int> set)
        {
            var back = UiKit.Sliced(UiKit.Image(parent, "Slider", Color.white, new Vector2(0.5f, 1), pos, new Vector2(width, 26)), "bar_back_9s3");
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
