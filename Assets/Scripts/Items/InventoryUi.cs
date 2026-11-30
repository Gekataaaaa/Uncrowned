using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.Player;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.Items
{
    /// <summary>
    /// Inventory screen (I): worn gear and hero stats on the left, the bag in the middle with selling and the
    /// auto-pickup filter, the picked item (compared with what is worn) on the right. Built in code, over
    /// everything; the stage pauses while it is open.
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
        static readonly (Slot slot, Vector2 pos)[] EquipLayout =
        {
            (Slot.Helmet, new(-185, 165)), (Slot.Armor, new(-185, 55)), (Slot.Gloves, new(-185, -55)), (Slot.Boots, new(-185, -165)),
            (Slot.Amulet, new(185, 165)), (Slot.Ring, new(185, 55)), (Slot.Weapon, new(185, -110)),
        };
        static readonly string[] FilterNames = { "All", "Magic+", "Rare+", "Epic+", "Legendary+", "Unique", "Off" };

        Transform root, bagRoot, equipRoot, filterRoot, slotRoot;
        Button autoButton;
        Text autoLabel;
        Slider qualitySlider;
        Text stats, bagTitle, tip, compare, gold, crystals, filterLabel;
        Transform statRows;
        Button actionButton, sellButton;
        Text actionLabel;
        Item selected;
        bool selectedWorn;

        void Start()
        {
            root = UiKit.Canvas("Inventory Canvas", 500);
            root.SetParent(transform, false);
            var dim = UiKit.Fill(root, "Dim", new Color(0.02f, 0.01f, 0.04f, 0.97f));
            dim.raycastTarget = true;

            UiKit.Banner(root, "INVENTORY", new Vector2(0.5f, 1), new Vector2(0, -52), 520);
            UiKit.Button(root, "Passives (K)", new Vector2(1, 1), new Vector2(-230, -50), new Vector2(240, 56), () => SkillTreeUi.Open(), 22);
            UiKit.CloseButton(root, new Vector2(1, 1), new Vector2(-60, -50), Close);

            // Left: worn gear and stats.
            var left = UiKit.Frame(root, "Hero", new Vector2(0.5f, 0.5f), new Vector2(-650, -30), new Vector2(560, 920)).transform;
            UiKit.Text(left, "WORN", 22, new Vector2(0.5f, 1), new Vector2(0, -30), new Vector2(500, 30), color: UiKit.Muted);
            // The hero himself between his gear, idling on a lit pedestal.
            var doll = UiKit.Rect(left, "Hero Preview", new Vector2(0.5f, 0.5f), new Vector2(0, 120), new Vector2(500, 440));
            var light = UiKit.Image(doll, "Pedestal Light", new Color(0.7f, 0.5f, 1f, 0.35f), new Vector2(0.5f, 0.5f), new Vector2(0, -150), new Vector2(300, 90), ItemDrop.SoftGlow);
            light.raycastTarget = false;
            UiKit.Image(doll, "Halo", new Color(0.93f, 0.85f, 0.47f, 0.12f), new Vector2(0.5f, 0.5f), new Vector2(0, 10), new Vector2(330, 330), ItemDrop.SoftGlow).raycastTarget = false;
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

            // Middle: the bag, selling, auto-pickup filter.
            var mid = UiKit.Frame(root, "Bag", new Vector2(0.5f, 0.5f), new Vector2(0, -30), new Vector2(680, 920)).transform;
            bagTitle = UiKit.Text(mid, "", 22, new Vector2(0.5f, 1), new Vector2(-220, -30), new Vector2(200, 30), TextAnchor.MiddleLeft, UiKit.Muted);
            SortButtons(mid, false);
            UiKit.Inset(mid, "Bag Inset", new Vector2(0.5f, 1), new Vector2(0, -300), new Vector2(648, 492));
            bagRoot = UiKit.Rect(mid, "Cells", new Vector2(0.5f, 1), new Vector2(0, -300), new Vector2(624, 468));
            UiKit.Divider(mid, new Vector2(0.5f, 1), new Vector2(0, -660), 600);
            // Purse: gold and abyss crystals.
            UiKit.Image(mid, "Gold Icon", Color.white, new Vector2(0.5f, 1), new Vector2(-250, -565), new Vector2(32, 32), UiKit.Skin("i_gold")).raycastTarget = false;
            gold = UiKit.Text(mid, "", 24, new Vector2(0.5f, 1), new Vector2(-140, -565), new Vector2(180, 34), TextAnchor.MiddleLeft, new Color(0.93f, 0.85f, 0.47f));
            UiKit.Image(mid, "Crystal Icon", Color.white, new Vector2(0.5f, 1), new Vector2(60, -565), new Vector2(32, 32), UiKit.Skin("i_crystal")).raycastTarget = false;
            crystals = UiKit.Text(mid, "", 24, new Vector2(0.5f, 1), new Vector2(170, -565), new Vector2(180, 34), TextAnchor.MiddleLeft, new Color(0.82f, 0.66f, 1f));
            UiKit.Text(mid, "Sell at the Merchant, salvage at the Altar of Salvage (in every town).", 17, new Vector2(0.5f, 1), new Vector2(0, -620), new Vector2(620, 30), color: UiKit.Muted);

            // Auto-collect, as in Darkrise: the switch top-left of the screen, the filter under the bag
            // (lowest quality on a slider, then what kinds of drops). Anything filtered out waits for E.
            autoButton = UiKit.Button(root, "", new Vector2(0, 1), new Vector2(160, -50), new Vector2(280, 56), () => Inventory.AutoCollect = !Inventory.AutoCollect, 22);
            autoLabel = autoButton.GetComponentInChildren<Text>();
            autoLabel.supportRichText = true;
            UiKit.Text(mid, "AUTO-COLLECT FILTER   (anything else: E)", 19, new Vector2(0.5f, 1), new Vector2(0, -688), new Vector2(620, 28), color: UiKit.Muted);
            UiKit.Text(mid, "Min quality", 19, new Vector2(0.5f, 1), new Vector2(-235, -732), new Vector2(150, 30), TextAnchor.MiddleLeft, UiKit.Muted);
            qualitySlider = QualitySlider(mid, new Vector2(10, -732), 300);
            filterLabel = UiKit.Text(mid, "", 20, new Vector2(0.5f, 1), new Vector2(240, -732), new Vector2(150, 30), TextAnchor.MiddleLeft);
            filterRoot = UiKit.Rect(mid, "Kinds", new Vector2(0.5f, 1), new Vector2(0, -785), new Vector2(640, 50));
            slotRoot = UiKit.Rect(mid, "Slots", new Vector2(0.5f, 1), new Vector2(0, -850), new Vector2(640, 60));

            // Right: the picked item, and what it would replace.
            var right = UiKit.Frame(root, "Item", new Vector2(0.5f, 0.5f), new Vector2(650, -30), new Vector2(560, 920)).transform;
            tip = UiKit.Text(right, "", 21, new Vector2(0.5f, 1), new Vector2(0, -190), new Vector2(500, 330), TextAnchor.UpperLeft);
            tip.supportRichText = true;
            compare = UiKit.Text(right, "", 19, new Vector2(0.5f, 1), new Vector2(0, -520), new Vector2(500, 300), TextAnchor.UpperLeft);
            compare.supportRichText = true;
            actionButton = UiKit.Button(right, "", new Vector2(0.5f, 0), new Vector2(0, 70), new Vector2(260, 60), DoAction, 24);
            actionLabel = actionButton.GetComponentInChildren<Text>();
            sellButton = UiKit.Button(right, "Sell", new Vector2(0.5f, 0), new Vector2(130, 70), new Vector2(240, 60), () => { }, 24);
            sellButton.gameObject.SetActive(false);   // selling happens at the Merchant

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
            foreach (Transform c in filterRoot) Destroy(c.gameObject);
            foreach (Transform c in slotRoot) Destroy(c.gameObject);

            foreach (var (slot, pos) in EquipLayout)
            {
                var it = Inventory.Equipped(slot);
                Cell(equipRoot, pos, 92, it, () => Pick(it, true), it == null ? Item.SlotName(slot) : null);
            }

            var bag = Inventory.Bag;
            for (int i = 0; i < Inventory.BagSize; i++)
            {
                var it = i < bag.Count ? bag[i] : null;
                var pos = new Vector2(-273 + (i % 8) * 78, 195 - (i / 8) * 78);
                Cell(bagRoot, pos, 72, it, it != null ? () => Pick(it, false) : null, null);
            }
            bagTitle.text = $"BAG  {bag.Count} / {Inventory.BagSize}";
            gold.text = GameState.Gold.ToString("N0");
            crystals.text = GameState.Crystals.ToString("N0");

            var st = HeroStats.Current;
            stats.text = $"<color=#eed878><b>Level {lvl}</b></color>   <color=#a09ab8>XP {HeroProgress.Xp} / {HeroProgress.XpToNext}</color>" +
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
                    var h = UiKit.Text(statRows, label, 18, new Vector2(0.5f, 1), new Vector2(0, y), new Vector2(480, 26), TextAnchor.MiddleLeft, UiKit.Gold);
                    h.font = UiKit.TitleFont;
                    continue;
                }
                UiKit.Image(statRows, "Icon", Color.white, new Vector2(0.5f, 1), new Vector2(-228, y), new Vector2(22, 22), UiKit.Skin(icon)).raycastTarget = false;
                UiKit.Text(statRows, label, 18, new Vector2(0.5f, 1), new Vector2(-96, y), new Vector2(230, 26), TextAnchor.MiddleLeft, UiKit.Muted);
                UiKit.Text(statRows, value, 18, new Vector2(0.5f, 1), new Vector2(124, y), new Vector2(230, 26), TextAnchor.MiddleRight);
            }

            bool auto = Inventory.AutoCollect;
            autoLabel.text = auto ? "Auto-collect: <color=#7fe87f>ON</color>" : "Auto-collect: <color=#ff7a7a>OFF</color>";
            int q = Mathf.Min(Inventory.AutoPickupMin, (int)Rarity.Unique);
            qualitySlider.SetValueWithoutNotify(q);
            qualitySlider.fillRect.GetComponent<Image>().color = Item.RarityColor((Rarity)q);
            qualitySlider.interactable = auto;
            filterLabel.text = $"<color={Item.Hex((Rarity)q)}>{FilterNames[q]}</color>";
            Toggle(filterRoot, "Gems", new Vector2(-205, 0), 190, auto && Inventory.CollectGems, () => Inventory.CollectGems = !Inventory.CollectGems);
            Toggle(filterRoot, "Resources", new Vector2(0, 0), 190, auto && Inventory.CollectResources, () => Inventory.CollectResources = !Inventory.CollectResources);
            Toggle(filterRoot, "Equipment", new Vector2(205, 0), 190, auto && Inventory.CollectEquipment, () => Inventory.CollectEquipment = !Inventory.CollectEquipment);
            var slots = (Slot[])System.Enum.GetValues(typeof(Slot));
            for (int i = 0; i < slots.Length; i++)
            {
                var s = slots[i];
                Toggle(slotRoot, s.ToString(), new Vector2(-273 + i * 91, 0), 86, auto && Inventory.CollectEquipment && Inventory.SlotAllowed(s), () => Inventory.ToggleSlot(s));
            }

            // Keep the selection if it still exists where it was.
            if (selected != null && !(selectedWorn ? Inventory.Equipped(selected.slot) == selected : ContainsRef(bag, selected))) selected = null;
            ShowSelected();
        }

        static bool ContainsRef(IReadOnlyList<Item> list, Item it)
        {
            foreach (var x in list) if (x == it) return true;
            return false;
        }

        void Cell(Transform parent, Vector2 pos, float size, Item it, System.Action onClick, string emptyLabel)
        {
            // Slot frame tinted with the quality colour; the picked one shines white.
            var border = it != null ? it.Color : new Color(0.38f, 0.34f, 0.44f);
            if (it != null && it == selected) border = Color.white;
            var frame = UiKit.Sliced(UiKit.Image(parent, "Cell", border, new Vector2(0.5f, 0.5f), pos, new Vector2(size, size)), "slot_9s4");
            if (it != null) UiKit.CellFill(frame.transform, it.Color, size);
            if (it != null)
            {
                var icon = UiKit.Image(frame.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(size - 16, size - 16),
                    ArtKit.Sprite(it.IconPath));
                icon.raycastTarget = false;
                if (HeroProgress.Level < it.RequiredLevel) icon.color = new Color(1f, 0.45f, 0.45f);
            }
            else if (emptyLabel != null)
                UiKit.Text(frame.transform, emptyLabel, 15, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(size, size), color: new Color(0.45f, 0.42f, 0.5f));
            if (onClick != null) frame.gameObject.AddComponent<Button>().onClick.AddListener(() => onClick());
        }

        /// <summary>Sort row over a grid: type, quality, level, newest.</summary>
        public static void SortButtons(Transform panel, bool stash)
        {
            var modes = new[] { (Inventory.SortMode.Type, "Type"), (Inventory.SortMode.Quality, "Quality"), (Inventory.SortMode.Level, "Level"), (Inventory.SortMode.Newest, "New") };
            UiKit.Text(panel, "Sort:", 18, new Vector2(0.5f, 1), new Vector2(-60, -30), new Vector2(80, 30), TextAnchor.MiddleRight, UiKit.Muted);
            for (int i = 0; i < modes.Length; i++)
            {
                var (mode, label) = modes[i];
                UiKit.Button(panel, label, new Vector2(0.5f, 1), new Vector2(20 + i * 84, -30), new Vector2(80, 34), () => Inventory.Sort(mode, stash), 15);
            }
        }

        void Pick(Item it, bool worn)
        {
            if (it == null) return;
            selected = it;
            selectedWorn = worn;
            Rebuild();
        }

        void ShowSelected()
        {
            int lvl = HeroProgress.Level;
            if (selected == null)
            {
                tip.text = "<color=#a09ab8>Click an item to see it.</color>";
                compare.text = "";
                actionButton.gameObject.SetActive(false);
                sellButton.gameObject.SetActive(false);
                return;
            }
            tip.text = selected.Tooltip(lvl);
            var worn = selectedWorn ? null : Inventory.Equipped(selected.slot);
            compare.text = worn != null ? "<color=#a09ab8>WORN NOW</color>\n" + worn.Tooltip(lvl) : "";
            actionButton.gameObject.SetActive(true);
            actionLabel.text = selectedWorn ? "Take off" : "Wear";
            actionButton.interactable = selectedWorn ? !Inventory.BagFull : lvl >= selected.RequiredLevel;
            sellButton.gameObject.SetActive(false);
        }

        void DoAction()
        {
            if (selected == null) return;
            if (selectedWorn) { Inventory.Unequip(selected.slot); selectedWorn = false; }
            else if (Inventory.Equip(selected, HeroProgress.Level)) selectedWorn = true;
            HeroStats.RefreshLiveHero();
        }

        void SellSelected()
        {
            if (selected == null || selectedWorn) return;
            Inventory.Sell(selected);
            selected = null;
            Rebuild();
        }

        void SellUpTo(Rarity r)
        {
            int g = Inventory.SellUpTo(r);
            if (g > 0) Hud.Toast($"Sold for {g} ¤");
        }

        /// <summary>An on/off filter button: lit gold when on, dark when off.</summary>
        static void Toggle(Transform parent, string label, Vector2 pos, float width, bool on, System.Action flip)
        {
            var b = UiKit.Button(parent, label, new Vector2(0.5f, 0.5f), pos, new Vector2(width, 46), flip, 17);
            b.GetComponentInChildren<Text>().color = on ? UiKit.Gold : new Color(0.4f, 0.37f, 0.45f);
            b.GetComponent<Image>().color = on ? new Color(0.22f, 0.17f, 0.3f) : new Color(0.08f, 0.07f, 0.1f);
        }

        /// <summary>Lowest quality auto-collected: Common ... Unique, the fill in that quality's colour.</summary>
        static Slider QualitySlider(Transform parent, Vector2 pos, float width)
        {
            var back = UiKit.Sliced(UiKit.Image(parent, "Quality Slider", Color.white, new Vector2(0.5f, 1), pos, new Vector2(width, 26)), "bar_back_9s3");
            var area = UiKit.Rect(back.transform, "Fill Area", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(width - 16, 14));
            var fill = UiKit.Image(area, "Fill", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero, UiKit.Skin("bar_fill"));
            fill.raycastTarget = false;
            fill.rectTransform.anchorMin = Vector2.zero;
            fill.rectTransform.anchorMax = new Vector2(0, 1);
            fill.rectTransform.sizeDelta = Vector2.zero;
            var handleArea = UiKit.Rect(back.transform, "Handle Area", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(width - 16, 26));
            var handle = UiKit.Image(handleArea, "Handle", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(30, 30), UiKit.Skin("gem"));
            handle.rectTransform.anchorMin = new Vector2(0, 0.5f);
            handle.rectTransform.anchorMax = new Vector2(0, 0.5f);
            var s = back.gameObject.AddComponent<Slider>();
            s.fillRect = fill.rectTransform;
            s.handleRect = handle.rectTransform;
            s.targetGraphic = handle;
            s.minValue = 0;
            s.maxValue = (int)Rarity.Unique;
            s.wholeNumbers = true;
            s.onValueChanged.AddListener(v => Inventory.AutoPickupMin = (int)v);
            return s;
        }

        /// <summary>Gear changed mid-level: health and speed follow right away.</summary>
        static void RefreshHero()
        {
            var hp = LevelHero.Player;
            if (hp == null) return;
            float frac = hp.Current / hp.max;
            var st = HeroStats.Current;
            hp.max = st.maxHealth;
            hp.Heal(Mathf.Max(0, st.maxHealth * frac - hp.Current), silent: true);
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
