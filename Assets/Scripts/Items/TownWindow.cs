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

        protected enum Tab { Bag, Gems, Materials }

        protected abstract Service Kind { get; }
        /// <summary>The left panel's content, rebuilt on every change.</summary>
        protected abstract void BuildLeft(Transform t);
        /// <summary>Puts the service's own thing in the middle in place of the worn gear; false leaves the gear there.</summary>
        protected virtual bool BuildMiddle(Transform t) => false;
        /// <summary>What stands under the bag grid: bulk buttons, what a click does.</summary>
        protected virtual void BuildBagFooter(Transform t) { }
        /// <summary>How far down the bag grid sits where it has neither tabs nor a footer.</summary>
        protected virtual float BagShift => -92;
        /// <summary>Tabs the inventory shows here, the first one open at the start.</summary>
        protected virtual Tab[] Tabs => new[] { Tab.Bag, Tab.Gems, Tab.Materials };
        /// <summary>Currencies the purse shows besides gold and crystals.</summary>
        protected virtual bool ShowScrap => false;
        /// <summary>The hero's level under the doll: only where it decides something.</summary>
        protected virtual bool ShowLevel => false;
        protected virtual bool ShowDust => false;

        /// <summary>A bag item was clicked.</summary>
        protected virtual void OnBagItem(Item it) => PutOnBench(it);
        /// <summary>A bag item was right-clicked (the Merchant sells it).</summary>
        protected virtual void OnBagItemRight(Item it) { }
        /// <summary>A worn item was clicked.</summary>
        protected virtual void OnWornItem(Item it) => PutOnBench(it);
        /// <summary>A gem stack in the inventory was clicked.</summary>
        protected virtual void OnGem(GemStone g) { }
        /// <summary>A material stack in the inventory was clicked.</summary>
        protected virtual void OnMaterial(string id) { }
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
        Transform left, doll, bag, leftContent, midContent, bagContent, dollRoot, dollCells;
        Text purse, status, dollLevel;

        protected virtual void Start()
        {
            tab = Tabs[0];
            root = UiKit.Canvas(Kind + " Canvas", 505);
            root.SetParent(transform, false);
            UiKit.Fill(root, "Dim", new Color(0.007f, 0.026f, 0.032f)).raycastTarget = true;   // the HUD must not show through
            UiKit.Banner(root, ServiceUi.Title(Kind), new Vector2(0.5f, 1), new Vector2(0, -52), 560);
            UiKit.CloseButton(root, new Vector2(1, 1), new Vector2(-60, -50), ServiceUi.Close);
            purse = UiKit.Purse(root);

            left = UiKit.Frame(root, "Service", new Vector2(0.5f, 0.5f), new Vector2(-600, -20), new Vector2(620, 900)).transform;
            doll = UiKit.Frame(root, "Worn", new Vector2(0.5f, 0.5f), new Vector2(20, -20), new Vector2(560, 900)).transform;
            bag = UiKit.Frame(root, "Inventory", new Vector2(0.5f, 0.5f), new Vector2(640, -20), new Vector2(600, 900)).transform;
            BuildDollStatic();
            status = UiKit.Text(root, "", 32, new Vector2(0.5f, 0), new Vector2(0, 34), new Vector2(1500, 44), color: new Color(0.75f, 0.9f, 0.95f));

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
            purse.text = UiKit.PurseText(ShowScrap, ShowDust);

            if (leftContent != null) Destroy(leftContent.gameObject);
            leftContent = UiKit.Rect(left, "Content", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(620, 900));
            BuildLeft(leftContent);
            if (midContent != null) Destroy(midContent.gameObject);
            midContent = UiKit.Rect(doll, "Content", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(560, 900));
            bool own = BuildMiddle(midContent);
            dollRoot.gameObject.SetActive(!own);
            if (!own) BuildDoll();
            BuildBag();
        }

        protected static bool Owned(Item it) => Inventory.Equipped(it.slot) == it || Has(Inventory.Bag, it);
        protected static bool Worn(Item it) => it != null && Inventory.Equipped(it.slot) == it;
        protected static bool Has(IReadOnlyList<Item> list, Item it) { foreach (var x in list) if (x == it) return true; return false; }

        /// <summary>The piece a service that improves gear opens with: the worn weapon, else the first thing he wears or carries.</summary>
        protected static Item FirstPiece()
        {
            if (Inventory.Equipped(Slot.Weapon) is { } w) return w;
            foreach (var it in Inventory.AllEquipped) return it;
            return Inventory.Bag.Count > 0 ? Inventory.Bag[0] : null;
        }

        /// <summary>A message in the line under the windows (it stays until the next one).</summary>
        protected void Say(string s) { if (status != null) status.text = s ?? ""; }

        /// <summary>Does an action, redraws, then shows what it said.</summary>
        protected void Run(System.Func<string> act)
        {
            string s = act();
            Rebuild();
            Say(s);
        }

        protected void PutOnBench(Item it)
        {
            item = it;
            Say("");
            Rebuild();
        }

        // ---------------------------------------------------------------- pieces for the left panel

        protected const float Inner = 548;   // width of what stands in the left panel

        /// <summary>The empty place for an item: a click on gear puts it there.</summary>
        protected static void EmptyBench(Transform t)
        {
            var c = ItemCard.Cell(t, new Vector2(0.5f, 0.5f), new Vector2(0, 60), 160, null);
            UiKit.Icon(c.transform, UiKit.Skin("i_next"), new Vector2(0.5f, 0.5f), Vector2.zero, 56).rectTransform.localScale = new Vector3(-1, 1, 1);   // it comes from the right
        }

        /// <summary>A button along the bottom of a panel, y from its bottom edge. A price goes into the label (UiKit.Price).</summary>
        protected static Button Action(Transform t, string label, float y, System.Action click, bool on, float width = Inner, float x = 0)
        {
            var b = UiKit.Button(t, label, new Vector2(0.5f, 0), new Vector2(x, y), new Vector2(width, 76), click, 32);
            b.interactable = on;
            if (!on) b.GetComponentInChildren<Text>().color = UiKit.Dim;
            return b;
        }

        /// <summary>A button that works on every plain item of the bag at once: its sign, then the qualities it takes as coloured squares.</summary>
        protected void Bulk(Transform t, float x, Rarity upTo, Sprite sign, string tip, System.Func<string> act)
        {
            var b = UiKit.Button(t, "", new Vector2(0.5f, 0), new Vector2(x, 66), new Vector2(170, 68), () => Run(act));
            Tip.On(b.gameObject, tip);
            var mid = new Vector2(0.5f, 0.5f);
            int n = (int)upTo + 1;
            float from = -(42 + n * 34) / 2f;
            UiKit.Icon(b.transform, sign, mid, new Vector2(from + 18, 2), 42);
            for (int i = 0; i < n; i++)
            {
                var color = Item.RarityColor((Rarity)i);
                var chip = UiKit.Sliced(UiKit.Image(b.transform, "Quality", color, mid, new Vector2(from + 60 + i * 34, 2), new Vector2(28, 28)), "slot_9s4");
                chip.raycastTarget = false;
                UiKit.CellFill(chip.transform, color, 28);
            }
        }

        /// <summary>What a click on a cell does here, as pictures: the mouse button, then where the thing goes.</summary>
        protected static void ClickSign(Transform t, float x, string button, Sprite to, string tip)
        {
            KeyIcons.Place(t, button, new Vector2(0.5f, 0), new Vector2(x - 52, 66));
            UiKit.Icon(t, UiKit.Skin("i_next"), new Vector2(0.5f, 0), new Vector2(x, 66), 28);
            Tip.On(UiKit.Icon(t, to, new Vector2(0.5f, 0), new Vector2(x + 50, 66), 42).gameObject, tip);
        }

        /// <summary>A grid of item cells inside a panel, from (x0, y0) at the top-left cell's centre.</summary>
        protected void ItemGrid(Transform t, IReadOnlyList<Item> items, int slots, int cols, float x0, float y0, float size, float step,
            System.Action<Item> click, Item highlight = null, System.Action<Item> rightClick = null)
        {
            for (int i = 0; i < slots; i++)
            {
                var it = i < items.Count ? items[i] : null;
                Cell(t, new Vector2(0.5f, 1), new Vector2(x0 + (i % cols) * step, y0 - (i / cols) * step), size, it,
                    it != null ? () => click(it) : null, highlight,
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
            if (count > 0) UiKit.Text(f.transform, count.ToString(), 24, new Vector2(1, 0), new Vector2(-38, 18), new Vector2(60, 30), TextAnchor.MiddleRight);
            if (Gems.Quality(g) == Rarity.Legendary && frame == Gems.Color(g)) MythicTint.On(f.gameObject, true);
            if (faded) { icon.color = new Color(1, 1, 1, 0.3f); f.color = new Color(frame.r, frame.g, frame.b, 0.4f); }
            Tip.On(f.gameObject, $"<color={Gems.Hex(g)}>{Gems.Name(g)}</color>\n{Gems.Bonus(g)}\n<color=#94aab4>{Gems.FitName(Gems.Info(g.kind).fit)}</color>");
            if (click != null) ItemCard.Clickable(f, click);
            return f;
        }

        /// <summary>A material stack cell: its icon and the count, framed by kind (relics green, tomes blue).</summary>
        protected Image MaterialCell(Transform t, Vector2 anchor, Vector2 pos, float size, string id, int count, bool picked, System.Action click)
        {
            var col = picked ? Color.white : MaterialColor(id);
            var f = UiKit.Sliced(UiKit.Image(t, "Material", col, anchor, pos, new Vector2(size, size)), "slot_9s4");
            UiKit.CellFill(f.transform, MaterialColor(id), size);
            UiKit.Image(f.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), new Vector2(0, 3), new Vector2(size - 20, size - 20), ArtKit.Sprite(Crafting.Icon(id))).raycastTarget = false;
            UiKit.Text(f.transform, count.ToString(), 24, new Vector2(1, 0), new Vector2(-38, 18), new Vector2(60, 30), TextAnchor.MiddleRight);
            Tip.On(f.gameObject, $"<color=#{ColorUtility.ToHtmlStringRGB(MaterialColor(id))}>{Crafting.Name(id)}</color>\n<color=#94aab4>{Crafting.Use(id)}</color>");
            if (click != null) ItemCard.Clickable(f, click);
            return f;
        }

        protected static Color MaterialColor(string id) =>
            id.StartsWith("relic_") ? Item.RarityColor(Rarity.Unique) : id.StartsWith("tome_") ? Item.RarityColor(Rarity.Magic) : new Color(0.6f, 0.56f, 0.66f);

        // ---------------------------------------------------------------- middle: the worn gear

        void BuildDollStatic()
        {
            dollRoot = UiKit.Rect(doll, "Doll", new Vector2(0.5f, 0.5f), new Vector2(0, 20), new Vector2(500, 440));
            UiKit.Image(dollRoot, "Pedestal Light", new Color(0.7f, 0.5f, 1f, 0.35f), new Vector2(0.5f, 0.5f), new Vector2(0, -150), new Vector2(260, 80), ItemDrop.SoftGlow).raycastTarget = false;
            var hero = UiKit.Rect(dollRoot, "Hero", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(260, 190)).gameObject.AddComponent<RawImage>();
            hero.raycastTarget = false;
            hero.gameObject.AddComponent<HeroPreview>().image = hero;
            dollCells = UiKit.Rect(dollRoot, "Worn Cells", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(500, 440));
            if (!ShowLevel) return;
            var badge = UiKit.Image(dollRoot, "Level", Color.white, new Vector2(0.5f, 0.5f), new Vector2(0, -230), new Vector2(84, 84), UiKit.Skin("round_button"));
            badge.raycastTarget = false;
            dollLevel = UiKit.Text(badge.transform, "", 32, new Vector2(0.5f, 0.5f), new Vector2(0, 2), new Vector2(80, 44), color: UiKit.Teal);
        }

        void BuildDoll()
        {
            foreach (Transform c in dollCells) Destroy(c.gameObject);
            foreach (var (slot, pos) in InventoryUi.EquipLayout)
            {
                var it = Inventory.Equipped(slot);
                Cell(dollCells, new Vector2(0.5f, 0.5f), new Vector2(pos.x * 0.95f, pos.y * 1.1f), 96, it, it != null ? () => OnWornItem(it) : null, slot: slot);
            }
            if (dollLevel != null) dollLevel.text = HeroProgress.Level.ToString();
        }

        // ---------------------------------------------------------------- right: the inventory

        static (Sprite icon, string tip) TabSign(Tab tb) => tb switch
        {
            Tab.Gems => (ArtKit.Sprite("Gems/ruby_5"), "Gems"),
            Tab.Materials => (ArtKit.Sprite("Craft/mat_1-3"), "Materials"),
            _ => (UiKit.Skin("icon_bag"), "Gear"),
        };

        void BuildBag()
        {
            if (bagContent != null) Destroy(bagContent.gameObject);
            bagContent = UiKit.Rect(bag, "Content", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(600, 900));
            var t = bagContent;
            // without tabs the count stands over the grid, and both keep to the middle of the window
            bool tabbed = Tabs.Length > 1;
            if (tabbed) Switch(t, tab, Tabs, tb => { tab = tb; Rebuild(); });
            else t = UiKit.Rect(bagContent, "Body", new Vector2(0.5f, 0.5f), new Vector2(0, BagShift), new Vector2(600, 900));
            UiKit.Inset(t, "Inset", new Vector2(0.5f, 1), new Vector2(0, GridY), new Vector2(576, 584));
            switch (tab)
            {
                case Tab.Bag:
                    ItemGrid(t, Inventory.Bag, Inventory.BagSize, 7, GridX, Row0, GridCell, GridStep, OnBagItem, item, OnBagItemRight);
                    Count(t, UiKit.Skin("icon_bag"), Inventory.Bag.Count, Inventory.BagSize, tabbed ? 162 : 848);
                    BuildBagFooter(bagContent);
                    break;
                case Tab.Gems:
                {
                    var pouch = Inventory.GemPouch;
                    if (pouch.Count == 0) Nothing(t, tab);
                    for (int i = 0; i < Mathf.Min(pouch.Count, 49); i++)
                    {
                        var c = pouch[i];
                        var g = new GemStone(c.kind, c.tier);
                        bool picked = gem.HasValue && gem.Value.kind == g.kind && gem.Value.tier == g.tier;
                        DecorateGem(GemCell(t, new Vector2(0.5f, 1), GridAt(i), GridCell, g, c.count, picked ? Color.white : GemFrame(g), GemFaded(g), () => OnGem(g)), g);
                    }
                    BuildGemsFooter(t);
                    break;
                }
                default:
                {
                    var res = new List<Inventory.ResStack>();
                    foreach (var r in Inventory.Resources) if (r.count > 0) res.Add(r);
                    if (res.Count == 0) Nothing(t, tab);
                    for (int i = 0; i < Mathf.Min(res.Count, 49); i++)
                    {
                        var r = res[i];
                        MaterialCell(t, new Vector2(0.5f, 1), GridAt(i), GridCell, r.id, r.count, false, () => OnMaterial(r.id));
                    }
                    break;
                }
            }
        }

        // the 7 x 7 grid both the bag and the chest use
        protected const float GridCell = 72, GridStep = 80, GridX = -240, GridY = -392, Row0 = -136;
        protected static Vector2 GridAt(int i) => new(GridX + i % 7 * GridStep, Row0 - i / 7 * GridStep);

        /// <summary>The tabs over a grid.</summary>
        protected static void Switch(Transform t, Tab open, Tab[] tabs, System.Action<Tab> pick)
        {
            float w = (576f - 8 * (tabs.Length - 1)) / tabs.Length;
            for (int i = 0; i < tabs.Length; i++)
            {
                var tb = tabs[i];
                var (icon, tip) = TabSign(tb);
                UiKit.Tab(t, icon, tip, new Vector2((i - (tabs.Length - 1) / 2f) * (w + 8), -52), w, tb == open, () => pick(tb));
            }
        }

        /// <summary>How full a grid is, under it or, without tabs, over it.</summary>
        protected static void Count(Transform t, Sprite sign, int have, int room, float y = 162)
        {
            UiKit.Icon(t, sign, new Vector2(0.5f, 0), new Vector2(-84, y), 42);
            UiKit.Text(t, $"{have} / {room}", 32, new Vector2(0.5f, 0), new Vector2(40, y), new Vector2(190, 44), TextAnchor.MiddleLeft, have >= room ? new Color(1f, 0.48f, 0.48f) : UiKit.Muted);
        }

        /// <summary>An empty grid: the sign of what would lie there, as a shadow.</summary>
        protected static void Nothing(Transform t, Tab tb) =>
            UiKit.Icon(t, TabSign(tb).icon, new Vector2(0.5f, 1), new Vector2(0, GridY), 168).color = new Color(0.4f, 0.55f, 0.6f, 0.16f);

        /// <summary>Under the gem grid: the Artisan cuts new gems here.</summary>
        protected virtual void BuildGemsFooter(Transform t) { }

        // ---------------------------------------------------------------- cells

        /// <summary>An item cell (ItemCard.Cell) that answers clicks, its sockets as pips: a set gem in its colour, an empty one dark.</summary>
        protected void Cell(Transform parent, Vector2 anchor, Vector2 pos, float size, Item it, System.Action click,
            Item highlight = null, System.Action rightClick = null, Slot? slot = null)
        {
            var frame = ItemCard.Cell(parent, anchor, pos, size, it, it != null && it == (highlight ?? item), slot);
            for (int s = 0; it != null && s < it.sockets; s++)
            {
                var pip = UiKit.Image(frame.transform, "Socket", s < it.gems.Count ? Gems.Color(it.gems[s]) : new Color(0.135f, 0.231f, 0.284f),
                    new Vector2(0, 1), new Vector2(11, -14 - s * 12), new Vector2(9, 9));
                pip.raycastTarget = false;
                pip.rectTransform.localRotation = Quaternion.Euler(0, 0, 45);
            }
            if (click != null) ItemCard.Clickable(frame, click);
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
