using Uncrowned.Core;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.Items
{
    /// <summary>
    /// The Artisan (gems and sockets), after Darkrise's gem screen: the picked item with one row per socket, the last of
    /// them to open another. A gem from the gem tab is dragged onto an empty socket, or picked and then the socket
    /// clicked (gems that fit are lit); a click on a set gem offers to take it out for gold, the gem comes back whole. A
    /// picked gem can be raised a tier for dust or shattered into dust; dust also cuts new chipped gems.
    /// This is the only place gems are worked; the inventory only shows them.
    /// </summary>
    public class ArtisanUi : TownWindow
    {
        protected override Service Kind => Service.Artisan;
        protected override Tab[] Tabs => new[] { Tab.Bag, Tab.Gems };
        protected override bool ShowDust => true;

        int socket = -1;   // the set gem asked to be taken out
        Item socketOf;     // ...of this item (another item on the bench forgets the question)

        protected override void BuildLeft(Transform t)
        {
            item ??= FirstPiece();
            if (item == null || socketOf != item || socket >= item.gems.Count) socket = -1;
            if (item == null) { EmptyBench(t); GemFooter(t); return; }

            ItemCard.Header(t, item, Inner, sockets: false);
            float y = -258;
            for (int i = 0; i < item.sockets; i++, y -= 112)
            {
                int idx = i;
                if (i < item.gems.Count)
                {
                    var g = item.gems[i];
                    bool asked = socket == i;
                    SocketCell(t, y, asked ? Color.white : Gems.Color(g), Gems.Icon(g), null, () => { socket = asked ? -1 : idx; socketOf = item; Say(""); Rebuild(); }, g);
                    UiKit.Text(t, $"<color={Gems.Hex(g)}>{Gems.Bonus(g)}</color>", 32, new Vector2(0.5f, 1), new Vector2(60, y), new Vector2(430, 80), TextAnchor.MiddleLeft);
                }
                else
                {
                    bool takes = gem.HasValue && Gems.Fits(gem.Value.kind, item.slot);
                    var f = SocketCell(t, y, takes ? Color.white : Teal, null, "", () =>
                    {
                        if (takes) { var g = gem.Value; Run(() => Gems.Insert(item, g)); return; }
                        socket = -1; tab = Tab.Gems; Rebuild();
                    });
                    f.gameObject.AddComponent<GemDropTarget>().onDrop = g => Run(() => Gems.Insert(item, g));
                    Tip.On(f.gameObject, "Empty socket: drag a gem here");
                }
            }
            if (item.sockets < Gems.MaxSockets)
            {
                Tip.On(SocketCell(t, y, Dim, null, "+", () => Run(() => Gems.AddSocket(item))).gameObject, "Open a socket");
                UiKit.Text(t, UiKit.Price(Gems.SocketGold(item), Gems.SocketCrystals(item)), 32, new Vector2(0.5f, 1), new Vector2(60, y), new Vector2(430, 80), TextAnchor.MiddleLeft, UiKit.Gold);
            }

            if (socket < 0) { GemFooter(t); return; }
            int at = socket;
            Action(t, $"Take out  {UiKit.Price(Gems.UnsetGold(item))}", 74, () => { socket = -1; Run(() => Gems.TakeOut(item, at)); }, GameState.Gold >= Gems.UnsetGold(item));
        }

        /// <summary>The picked gem under the bench: what it gives and where it goes, and upgrade or shatter it for dust.</summary>
        void GemFooter(Transform t)
        {
            if (!gem.HasValue) return;
            var g = gem.Value;
            var low = new Vector2(0.5f, 0);
            UiKit.Divider(t, low, new Vector2(0, 294), Inner);
            GemCell(t, low, new Vector2(-224, 218), 96, g, Inventory.GemCount(g), Gems.Color(g), false, null);
            UiKit.Text(t, $"<color={Gems.Hex(g)}>{Gems.Bonus(g)}</color>", 32, low, new Vector2(58, 244), new Vector2(430, 44), TextAnchor.MiddleLeft);
            int n = 0;
            foreach (Slot s in System.Enum.GetValues(typeof(Slot)))
                if (Gems.Fits(g.kind, s)) UiKit.Icon(t, ArtKit.Sprite(ItemCard.SlotIcon(s)), low, new Vector2(-138 + n++ * 48, 196), 42);
            bool top = g.tier >= Gems.MaxTier;
            Sign(Action(t, top ? "" : UiKit.Price(0, dust: Gems.UpgradeDust(g.tier)), 74, () => Run(() => Gems.Upgrade(g)), !top && GameState.Dust >= Gems.UpgradeDust(g.tier), 268, -140),
                UiKit.Skin("i_up"), top ? "It is already perfect" : "Raise it a tier");
            Sign(Action(t, $"+{Gems.DustFrom(g.tier)} {UiKit.Dust}", 74, () => Run(() => Gems.Shatter(g)), true, 268, 140), UiKit.Skin("i_skull"), "Shatter it into dust");
        }

        static void Sign(Button b, Sprite icon, string tip)
        {
            UiKit.Icon(b.transform, icon, new Vector2(0, 0.5f), new Vector2(40, 2), 42);
            var l = b.GetComponentInChildren<Text>().rectTransform;
            l.anchoredPosition += new Vector2(24, 0);
            l.sizeDelta -= new Vector2(56, 0);
            Tip.On(b.gameObject, tip);
        }

        Image SocketCell(Transform t, float y, Color frameColor, string icon, string mark, System.Action click, GemStone? g = null)
        {
            var f = UiKit.Sliced(UiKit.Image(t, "Socket", frameColor, new Vector2(0.5f, 1), new Vector2(-215, y), new Vector2(96, 96)), "slot_9s4");
            if (icon != null)
            {
                UiKit.CellFill(f.transform, g.HasValue ? Gems.Color(g.Value) : Teal, 96);
                UiKit.Image(f.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(64, 64), ArtKit.Sprite(icon)).raycastTarget = false;
                if (g.HasValue && Gems.Quality(g.Value) == Rarity.Legendary) MythicTint.On(f.gameObject, frameColor != Color.white);
            }
            if (!string.IsNullOrEmpty(mark))
            {
                var m = UiKit.Text(f.transform, mark, 48, new Vector2(0.5f, 0.5f), new Vector2(0, 2), new Vector2(90, 90), color: Teal);
                m.font = UiKit.TitleFont;
            }
            ItemCard.Clickable(f, click);
            return f;
        }

        // ---------------------------------------------------------------- the inventory side

        bool FreeSocket => item != null && item.gems.Count < item.sockets;

        protected override void OnGem(GemStone g)
        {
            gem = gem.HasValue && gem.Value.kind == g.kind && gem.Value.tier == g.tier ? null : g;
            socket = -1;
            Say("");
            Rebuild();
        }

        // With a free socket on the bench, the gems that fit are lit and the rest fade.
        protected override Color GemFrame(GemStone g) => FreeSocket && Gems.Fits(g.kind, item.slot) ? Teal : Gems.Color(g);
        protected override bool GemFaded(GemStone g) => item != null && !Gems.Fits(g.kind, item.slot);

        protected override void DecorateGem(Image cell, GemStone g)
        {
            var drag = cell.gameObject.AddComponent<GemDrag>();
            drag.gem = g;
            drag.layer = root;
        }

        protected override void BuildGemsFooter(Transform t)
        {
            var cut = Action(t, UiKit.Price(0, dust: Gems.DustForNew), 74, () => Run(() => Gems.CraftNew(gem.HasValue ? gem.Value.kind : (GemKind)Random.Range(0, 9))),
                GameState.Dust >= Gems.DustForNew, 300);
            // the kind it will be: the picked one's, or any
            Sign(cut, ArtKit.Sprite(Gems.Icon(new GemStone(gem.HasValue ? gem.Value.kind : GemKind.Diamond, 1))), gem.HasValue ? $"Cut a new {Gems.Info(gem.Value.kind).name}" : "Cut a new gem of a random kind");
        }

        // ---------------------------------------------------------------- drag and drop

        /// <summary>A gem cell that can be dragged: a copy of its icon follows the pointer until it is dropped.</summary>
        class GemDrag : MonoBehaviour, UnityEngine.EventSystems.IBeginDragHandler, UnityEngine.EventSystems.IDragHandler, UnityEngine.EventSystems.IEndDragHandler
        {
            public static GemStone? Dragged;
            public GemStone gem;
            public Transform layer;   // the window's canvas: the icon is drawn over everything in it
            Image ghost;

            public void OnBeginDrag(UnityEngine.EventSystems.PointerEventData e)
            {
                Dragged = gem;
                ghost = UiKit.Image(layer, "Dragged Gem", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(72, 72), ArtKit.Sprite(Gems.Icon(gem)));
                ghost.raycastTarget = false;   // so the socket under it gets the drop
                OnDrag(e);
            }

            public void OnDrag(UnityEngine.EventSystems.PointerEventData e)
            {
                if (ghost != null) ghost.transform.position = e.position;   // screen-space overlay canvas: screen = world
            }

            public void OnEndDrag(UnityEngine.EventSystems.PointerEventData e)
            {
                if (ghost != null) Destroy(ghost.gameObject);
                Dragged = null;
            }

            void OnDestroy() { if (ghost != null) { Destroy(ghost.gameObject); Dragged = null; } }
        }

        /// <summary>An empty socket that takes a dragged gem.</summary>
        class GemDropTarget : MonoBehaviour, UnityEngine.EventSystems.IDropHandler
        {
            public System.Action<GemStone> onDrop;

            public void OnDrop(UnityEngine.EventSystems.PointerEventData e)
            {
                if (GemDrag.Dragged is { } g) onDrop?.Invoke(g);
            }
        }
    }
}
