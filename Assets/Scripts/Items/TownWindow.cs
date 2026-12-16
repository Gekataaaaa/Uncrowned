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
    /// The layout every town service shares, after Darkrise: three columns.
    /// Left - the service's own panel (workbench, altar, wares, chest, recipes), built by the subclass.
    /// Middle - the hero's worn gear around him. Right - the hero's inventory: BAG, GEMS and MATERIALS tabs.
    /// Everything the hero owns lives in his inventory (or the stash, if he put it there); a service only shows
    /// it and works on it. ServiceUi hosts the window (open/close, E, Esc).
    /// </summary>
    public abstract class TownWindow : MonoBehaviour
    {
        protected static readonly Color Teal = new(0.35f, 0.9f, 0.85f);
        protected static readonly Color Dim = new(0.3f, 0.38f, 0.42f);
        protected static readonly Color StatusColor = new(0.75f, 0.9f, 0.95f);

        protected enum Tab { Bag, Gems, Materials }

        protected abstract Service Kind { get; }
        /// <summary>The left panel's content, rebuilt on every change. Its status line is already in place.</summary>
        protected abstract void BuildLeft(Transform t);
        /// <summary>Tabs the inventory shows here, the first one open at the start.</summary>
        protected virtual Tab[] Tabs => new[] { Tab.Bag, Tab.Gems, Tab.Materials };
        /// <summary>Extra currencies in the purse after gold and crystals.</summary>
        protected virtual string PurseExtra => "";
        /// <summary>One line under the bag telling what a click on it does here.</summary>
        protected virtual string BagHint => "Click an item to put it on the workbench.";
        /// <summary>One line under the worn gear telling what a click on it does here.</summary>
        protected virtual string DollHint => "Click a piece of gear to work on it.";

        /// <summary>A bag item was clicked.</summary>
        protected virtual void OnBagItem(Item it) => PutOnBench(it);
        /// <summary>A bag item was right-clicked (the Merchant sells it).</summary>
        protected virtual void OnBagItemRight(Item it) { }
        /// <summary>A worn item was clicked.</summary>
        protected virtual void OnWornItem(Item it) => PutOnBench(it);
        /// <summary>A gem stack in the inventory was clicked.</summary>
        protected virtual void OnGem(GemStone g) => Say($"{Gems.Name(g)}: {Gems.Bonus(g)}  ({Gems.FitName(Gems.Info(g.kind).fit)})");
        /// <summary>A material stack in the inventory was clicked.</summary>
        protected virtual void OnMaterial(string id) => Say($"{Crafting.Name(id)}  x{Inventory.ResCount(id)}");
        /// <summary>A chance to add behaviour to a gem cell in the inventory (the Artisan makes them draggable).</summary>
        protected virtual void DecorateGem(Image cell, GemStone g) { }
        /// <summary>Frame colour of a gem cell in the inventory (by default its quality).</summary>
        protected virtual Color GemFrame(GemStone g) => Gems.Color(g);
        /// <summary>Gems that do not apply here are drawn faded.</summary>
        protected virtual bool GemFaded(GemStone g) => false;

        protected Transform root;
        protected Item item;          // on the workbench (services that work on one item)
        protected Tab tab;
        protected GemStone? gem;      // the picked gem stack
        Transform left, doll, bag, leftContent, bagContent, dollCells;
        Text purse, status, dollLevel;
        string statusText = "";

        protected virtual void Start()
        {
            tab = Tabs[0];
            root = UiKit.Canvas(Kind + " Canvas", 505);
            root.SetParent(transform, false);
            UiKit.Fill(root, "Dim", new Color(0.007f, 0.026f, 0.032f, 0.985f)).raycastTarget = true;   // the HUD must not show through
            UiKit.Banner(root, ServiceUi.Title(Kind), new Vector2(0.5f, 1), new Vector2(0, -52), 560);
            UiKit.CloseButton(root, new Vector2(1, 1), new Vector2(-60, -50), ServiceUi.Close);
            UiKit.Pill(root, new Vector2(0, 1), new Vector2(330, -52), new Vector2(600, 56));
            purse = UiKit.Text(root, "", 24, new Vector2(0, 1), new Vector2(340, -52), new Vector2(540, 40), TextAnchor.MiddleLeft, UiKit.Gold);

            left = UiKit.Frame(root, "Service", new Vector2(0.5f, 0.5f), new Vector2(-600, -40), new Vector2(620, 900)).transform;
            doll = UiKit.Frame(root, "Worn", new Vector2(0.5f, 0.5f), new Vector2(20, -40), new Vector2(560, 900)).transform;
            bag = UiKit.Frame(root, "Inventory", new Vector2(0.5f, 0.5f), new Vector2(640, -40), new Vector2(600, 900)).transform;
            BuildDollStatic();

            Inventory.Changed += Rebuild;
            HeroProgress.Changed += Rebuild;
            Rebuild();
        }

        protected virtual void OnDestroy()
        {
            Inventory.Changed -= Rebuild;
            HeroProgress.Changed -= Rebuild;
        }

        /// <summary>Redraws all three columns from the current state.</summary>
        protected void Rebuild()
        {
            if (root == null) return;
            if (item != null && !Owned(item)) item = null;   // sold, salvaged, stored or swapped elsewhere
            if (gem.HasValue && Inventory.GemCount(gem.Value) <= 0) gem = null;
            purse.text = $"¤ {GameState.Gold:N0}      Crystals {GameState.Crystals:N0}{PurseExtra}";

            if (leftContent != null) Destroy(leftContent.gameObject);
            leftContent = UiKit.Rect(left, "Content", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(620, 900));
            status = UiKit.Text(leftContent, statusText, 22, new Vector2(0.5f, 0), new Vector2(0, 150), new Vector2(560, 34), color: StatusColor);
            status.font = UiKit.TitleFont;
            status.resizeTextForBestFit = true;   // long item names must not cut the line off
            status.resizeTextMinSize = 14;
            status.resizeTextMaxSize = 22;
            BuildLeft(leftContent);
            BuildDoll();
            BuildBag();
        }

        protected static bool Owned(Item it) => Inventory.Equipped(it.slot) == it || Has(Inventory.Bag, it);
        protected static bool Worn(Item it) => it != null && Inventory.Equipped(it.slot) == it;
        protected static bool Has(IReadOnlyList<Item> list, Item it) { foreach (var x in list) if (x == it) return true; return false; }

        /// <summary>A message in the status line (it stays until the next one).</summary>
        protected void Say(string s)
        {
            statusText = s ?? "";
            if (status != null) status.text = statusText;
        }

        /// <summary>Does an action, redraws, then shows what it said.</summary>
        protected void Run(System.Func<string> act)
        {
            string s = act();
            Rebuild();
            Say(s);
        }

        protected void PutOnBench(Item it)
        {
            item = item == it ? null : it;
            Say("");
            Rebuild();
        }

        // ---------------------------------------------------------------- pieces for the left panel

        /// <summary>"WORKBENCH"-style title at the top of the left panel.</summary>
        protected static void Title(Transform t, string text) =>
            UiKit.Text(t, text, 22, new Vector2(0.5f, 1), new Vector2(0, -40), new Vector2(560, 30), color: UiKit.Muted);

        /// <summary>A grey hint in the middle of an empty panel.</summary>
        protected static void Hint(Transform t, string text, float y = 80) =>
            UiKit.Text(t, text, 24, new Vector2(0.5f, 0.5f), new Vector2(0, y), new Vector2(520, 260), color: UiKit.Muted);

        /// <summary>The item on the bench: a big cell, its name in its quality's colour, kind, level and sockets. Ends at y -200.</summary>
        protected void ItemHeader(Transform t, Item it)
        {
            Cell(t, new Vector2(0.5f, 1), new Vector2(-215, -110), 120, it, null, true);
            var name = UiKit.Text(t, $"<color={Item.Hex(it.rarity)}>{it.DisplayName}</color>", 26, new Vector2(0.5f, 1), new Vector2(75, -82), new Vector2(420, 40), TextAnchor.MiddleLeft);
            name.resizeTextForBestFit = true;
            name.resizeTextMinSize = 16;
            name.resizeTextMaxSize = 26;
            UiKit.Text(t, $"{Item.RarityName(it.rarity)} {Item.SlotName(it.slot)}  |  level {it.level}" + (it.upgrade > 0 ? $"  |  +{it.upgrade}" : ""),
                19, new Vector2(0.5f, 1), new Vector2(75, -118), new Vector2(420, 28), TextAnchor.MiddleLeft, UiKit.Muted);
            UiKit.Text(t, Worn(it) ? "Worn" : "In the bag", 19, new Vector2(0.5f, 1), new Vector2(75, -146), new Vector2(420, 28), TextAnchor.MiddleLeft, UiKit.Muted);
            UiKit.Divider(t, new Vector2(0.5f, 1), new Vector2(0, -200), 560);
        }

        /// <summary>The item's stats (its tooltip without the name lines) in a box from y `top` down, `height` tall.</summary>
        protected static Text Stats(Transform t, Item it, float top, float height)
        {
            var lines = it.Tooltip(HeroProgress.Level, price: false).Split('\n');
            string body = string.Join("\n", lines, 2, Mathf.Max(0, lines.Length - 2)).TrimEnd();
            var s = UiKit.Text(t, body, 20, new Vector2(0.5f, 1), new Vector2(0, top - height / 2f), new Vector2(540, height), TextAnchor.UpperLeft);
            s.resizeTextForBestFit = true;
            s.resizeTextMinSize = 14;
            s.resizeTextMaxSize = 20;
            return s;
        }

        /// <summary>A button along the bottom of the left panel (y 75 from the bottom; the status line sits at 150).</summary>
        protected static Button Action(Transform t, string label, float x, System.Action click, bool on, float width = 270, float y = 75)
        {
            var b = UiKit.Button(t, label, new Vector2(0.5f, 0), new Vector2(x, y), new Vector2(width, 64), click, 20);
            b.interactable = on;
            return b;
        }

        /// <summary>Two lines of rich text just above the buttons: costs, warnings.</summary>
        protected static Text Note(Transform t, string text, float y = 232) =>
            UiKit.Text(t, text, 20, new Vector2(0.5f, 0), new Vector2(0, y), new Vector2(560, 60));

        /// <summary>A grid of item cells inside a panel, from (x0, y0) at the top-left cell's centre.</summary>
        protected void ItemGrid(Transform t, IReadOnlyList<Item> items, int slots, int cols, float x0, float y0, float size, float step,
            System.Action<Item> click, Item highlight = null, System.Action<Item> rightClick = null)
        {
            for (int i = 0; i < slots; i++)
            {
                var it = i < items.Count ? items[i] : null;
                Cell(t, new Vector2(0.5f, 1), new Vector2(x0 + (i % cols) * step, y0 - (i / cols) * step), size, it,
                    it != null ? () => click(it) : null, false, null, highlight,
                    it != null && rightClick != null ? () => rightClick(it) : null);
            }
        }

        /// <summary>A gem stack cell: frame in the gem's quality colour, its icon and the count.</summary>
        protected Image GemCell(Transform t, Vector2 anchor, Vector2 pos, float size, GemStone g, int count, Color frame, bool faded, System.Action click)
        {
            var f = UiKit.Sliced(UiKit.Image(t, "Gem", frame, anchor, pos, new Vector2(size, size)), "slot_9s4");
            UiKit.CellFill(f.transform, Gems.Color(g), size);
            var icon = UiKit.Image(f.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), new Vector2(0, 4), new Vector2(size - 16, size - 16), ArtKit.Sprite(Gems.Icon(g)));
            icon.raycastTarget = false;
            if (count > 0) UiKit.Text(f.transform, "x" + count, 18, new Vector2(1, 0), new Vector2(-22, 14), new Vector2(44, 24), TextAnchor.MiddleRight);
            if (Gems.Quality(g) == Rarity.Legendary && frame == Gems.Color(g)) MythicTint.On(f.gameObject, true);
            if (faded) { icon.color = new Color(1, 1, 1, 0.3f); f.color = new Color(frame.r, frame.g, frame.b, 0.4f); }
            if (click != null) f.gameObject.AddComponent<UnityEngine.UI.Button>().onClick.AddListener(() => click());
            return f;
        }

        /// <summary>A material stack cell: its icon and the count, framed by kind (relics green, tomes blue).</summary>
        protected Image MaterialCell(Transform t, Vector2 anchor, Vector2 pos, float size, string id, int count, bool picked, System.Action click)
        {
            var col = picked ? Color.white : MaterialColor(id);
            var f = UiKit.Sliced(UiKit.Image(t, "Material", col, anchor, pos, new Vector2(size, size)), "slot_9s4");
            UiKit.CellFill(f.transform, MaterialColor(id), size);
            UiKit.Image(f.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), new Vector2(0, 3), new Vector2(size - 20, size - 20), ArtKit.Sprite(Crafting.Icon(id))).raycastTarget = false;
            UiKit.Text(f.transform, "x" + count, 18, new Vector2(1, 0), new Vector2(-22, 14), new Vector2(50, 24), TextAnchor.MiddleRight);
            if (click != null) f.gameObject.AddComponent<UnityEngine.UI.Button>().onClick.AddListener(() => click());
            return f;
        }

        protected static Color MaterialColor(string id) =>
            id.StartsWith("relic_") ? Item.RarityColor(Rarity.Unique) : id.StartsWith("tome_") ? Item.RarityColor(Rarity.Magic) : new Color(0.6f, 0.56f, 0.66f);

        // ---------------------------------------------------------------- middle: the worn gear

        void BuildDollStatic()
        {
            UiKit.Text(doll, "WORN", 22, new Vector2(0.5f, 1), new Vector2(0, -40), new Vector2(500, 30), color: UiKit.Muted);
            var stage = UiKit.Rect(doll, "Hero Preview", new Vector2(0.5f, 0.5f), new Vector2(0, 60), new Vector2(500, 440));
            UiKit.Image(stage, "Pedestal Light", new Color(0.7f, 0.5f, 1f, 0.35f), new Vector2(0.5f, 0.5f), new Vector2(0, -150), new Vector2(260, 80), ItemDrop.SoftGlow).raycastTarget = false;
            var hero = UiKit.Rect(stage, "Hero", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(260, 190)).gameObject.AddComponent<RawImage>();
            hero.raycastTarget = false;
            hero.gameObject.AddComponent<HeroPreview>().image = hero;
            dollCells = UiKit.Rect(doll, "Worn Cells", new Vector2(0.5f, 0.5f), new Vector2(0, 60), new Vector2(500, 440));
            dollLevel = UiKit.Text(doll, "", 22, new Vector2(0.5f, 0), new Vector2(0, 230), new Vector2(500, 30));
            UiKit.Text(doll, DollHint, 18, new Vector2(0.5f, 0), new Vector2(0, 80), new Vector2(500, 50), color: UiKit.Muted)
                .horizontalOverflow = HorizontalWrapMode.Wrap;
        }

        void BuildDoll()
        {
            foreach (Transform c in dollCells) Destroy(c.gameObject);
            foreach (var (slot, pos) in InventoryUi.EquipLayout)
            {
                var it = Inventory.Equipped(slot);
                Cell(dollCells, new Vector2(0.5f, 0.5f), new Vector2(pos.x * 0.95f, pos.y), 92, it, it != null ? () => OnWornItem(it) : null, false, Item.SlotName(slot));
            }
            dollLevel.text = $"<color=#eed878>Level {HeroProgress.Level}</color>";
        }

        // ---------------------------------------------------------------- right: the inventory

        void BuildBag()
        {
            if (bagContent != null) Destroy(bagContent.gameObject);
            bagContent = UiKit.Rect(bag, "Content", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(600, 900));
            var t = bagContent;
            var tabs = Tabs;
            float w = tabs.Length == 1 ? 520 : tabs.Length == 2 ? 260 : 180;
            for (int i = 0; i < tabs.Length; i++)
            {
                var tb = tabs[i];
                string label = tb switch { Tab.Gems => "GEMS", Tab.Materials => "MATERIALS", _ => "BAG" };
                var b = UiKit.Button(t, label, new Vector2(0.5f, 1), new Vector2((i - (tabs.Length - 1) / 2f) * (w + 8), -40), new Vector2(w, 52), () => { tab = tb; Rebuild(); }, 20);
                b.GetComponentInChildren<Text>().color = tab == tb ? UiKit.Accent : UiKit.Dim;
                b.GetComponent<Image>().color = tab == tb ? Color.white : new Color(0.52f, 0.62f, 0.66f);
            }
            UiKit.Inset(t, "Inset", new Vector2(0.5f, 1), new Vector2(0, -382), new Vector2(576, 584));
            const float cell = 72, step = 80, x0 = -240, y0 = -126;
            switch (tab)
            {
                case Tab.Bag:
                    ItemGrid(t, Inventory.Bag, Inventory.BagSize, 7, x0, y0, cell, step, OnBagItem, item, OnBagItemRight);
                    UiKit.Text(t, $"BAG  {Inventory.Bag.Count} / {Inventory.BagSize}", 19, new Vector2(0.5f, 0), new Vector2(0, 150), new Vector2(560, 28), color: UiKit.Muted);
                    UiKit.Text(t, BagHint, 18, new Vector2(0.5f, 0), new Vector2(0, 110), new Vector2(560, 28), color: UiKit.Muted);
                    break;
                case Tab.Gems:
                {
                    var pouch = Inventory.GemPouch;
                    if (pouch.Count == 0)
                        UiKit.Text(t, "No gems yet.\nThey drop from monsters, elites and bosses.", 20, new Vector2(0.5f, 1), new Vector2(0, -300), new Vector2(520, 120), color: UiKit.Muted);
                    for (int i = 0; i < Mathf.Min(pouch.Count, 49); i++)
                    {
                        var c = pouch[i];
                        var g = new GemStone(c.kind, c.tier);
                        bool picked = gem.HasValue && gem.Value.kind == g.kind && gem.Value.tier == g.tier;
                        var f = GemCell(t, new Vector2(0.5f, 1), new Vector2(x0 + (i % 7) * step, y0 - (i / 7) * step), cell, g, c.count,
                            picked ? Color.white : GemFrame(g), GemFaded(g), () => OnGem(g));
                        DecorateGem(f, g);
                    }
                    BuildGemsFooter(t);
                    break;
                }
                default:
                {
                    var res = new List<Inventory.ResStack>();
                    foreach (var r in Inventory.Resources) if (r.count > 0) res.Add(r);
                    if (res.Count == 0)
                        UiKit.Text(t, "No materials yet.\nZone materials and relics drop from monsters and bosses.", 20, new Vector2(0.5f, 1), new Vector2(0, -300), new Vector2(520, 120), color: UiKit.Muted);
                    for (int i = 0; i < Mathf.Min(res.Count, 49); i++)
                    {
                        var r = res[i];
                        MaterialCell(t, new Vector2(0.5f, 1), new Vector2(x0 + (i % 7) * step, y0 - (i / 7) * step), cell, r.id, r.count, false, () => OnMaterial(r.id));
                    }
                    UiKit.Text(t, $"Scrap {GameState.Scrap:N0}      Dust {GameState.Dust:N0}", 19, new Vector2(0.5f, 0), new Vector2(0, 150), new Vector2(560, 28), color: UiKit.Muted);
                    UiKit.Text(t, "Gems and materials take no room in the bag.", 18, new Vector2(0.5f, 0), new Vector2(0, 110), new Vector2(560, 28), color: UiKit.Muted);
                    break;
                }
            }
        }

        /// <summary>Under the gem grid: by default the count; the Artisan puts its dust work here.</summary>
        protected virtual void BuildGemsFooter(Transform t)
        {
            int n = 0;
            foreach (var c in Inventory.GemPouch) n += c.count;
            UiKit.Text(t, $"GEMS  {n}", 19, new Vector2(0.5f, 0), new Vector2(0, 150), new Vector2(560, 28), color: UiKit.Muted);
            UiKit.Text(t, "Set and upgrade gems at the Artisan.", 18, new Vector2(0.5f, 0), new Vector2(0, 110), new Vector2(560, 28), color: UiKit.Muted);
        }

        // ---------------------------------------------------------------- cells

        /// <summary>An item cell: frame and fill in its quality colour (white when it is the picked one), icon, level, forge level, socket pips.</summary>
        protected void Cell(Transform parent, Vector2 anchor, Vector2 pos, float size, Item it, System.Action click, bool big,
            string emptyLabel = null, Item highlight = null, System.Action rightClick = null)
        {
            highlight ??= item;
            bool lit = it != null && it == highlight && !big;
            var border = it == null ? Dim : lit ? Color.white : it.Color;
            var frame = UiKit.Sliced(UiKit.Image(parent, "Cell", border, anchor, pos, new Vector2(size, size)), "slot_9s4");
            if (it != null)
            {
                UiKit.CellFill(frame.transform, it.Color, size);
                var icon = UiKit.Image(frame.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(size - 16, size - 16), ArtKit.Sprite(it.IconPath));
                icon.raycastTarget = false;
                UiKit.ItemBadges(frame.transform, it, size);
                // Socket pips down the left side: a set gem in its quality colour, an empty socket dark.
                for (int s = 0; s < it.sockets; s++)
                {
                    var pip = UiKit.Image(frame.transform, "Socket", s < it.gems.Count ? Gems.Color(it.gems[s]) : new Color(0.135f, 0.231f, 0.284f),
                        new Vector2(0, 1), new Vector2(11, -14 - s * 12), new Vector2(9, 9));
                    pip.raycastTarget = false;
                    pip.rectTransform.localRotation = Quaternion.Euler(0, 0, 45);
                }
                if (it.rarity == Rarity.Legendary) MythicTint.On(frame.gameObject, !lit);
            }
            else if (emptyLabel != null)
                UiKit.Text(frame.transform, emptyLabel, 16, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(size - 14, size - 14), color: new Color(0.45f, 0.42f, 0.5f))
                    .horizontalOverflow = HorizontalWrapMode.Wrap;
            if (click != null) frame.gameObject.AddComponent<UnityEngine.UI.Button>().onClick.AddListener(() => click());
            if (rightClick != null) frame.gameObject.AddComponent<RightClick>().act = rightClick;
        }

        /// <summary>Right clicks on a cell (a Button only answers the left one).</summary>
        class RightClick : MonoBehaviour, IPointerClickHandler
        {
            public System.Action act;
            public void OnPointerClick(PointerEventData e) { if (e.button == PointerEventData.InputButton.Right) act(); }
        }
    }
}
