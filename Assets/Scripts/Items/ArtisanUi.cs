using Uncrowned.Core;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.Items
{
    /// <summary>
    /// The Artisan (gems and sockets), after Darkrise's gem screen. The WORKBENCH on the left shows the picked
    /// item and one row per socket, then "+ Add a socket". Drag a gem from the GEMS tab onto an empty socket to
    /// set it (gems that fit are lit); click a set gem to take it out (asks first; costs gold, the gem comes back
    /// whole). A picked gem can be raised a tier for dust or shattered into dust; dust also cuts new chipped gems.
    /// This is the only place gems are worked; the inventory only shows them.
    /// </summary>
    public class ArtisanUi : TownWindow
    {
        protected override Service Kind => Service.Artisan;
        protected override Tab[] Tabs => new[] { Tab.Bag, Tab.Gems };
        protected override string PurseExtra => $"      Dust {GameState.Dust:N0}";

        int socket = -1;   // the set gem asked to be taken out
        Item socketOf;     // ...of this item (another item on the bench forgets the question)

        protected override void BuildLeft(Transform t)
        {
            if (item == null || socketOf != item || socket >= item.gems.Count) socket = -1;
            if (item == null)
            {
                socket = -1;
                Title(t, "WORKBENCH");
                Hint(t, "Pick a piece of gear:\nworn - in the middle,\nin the bag - on the right.\n\nIts sockets show up here.");
                GemFooter(t);
                return;
            }

            ItemHeader(t, item);
            // One row per socket, then "+ Add a socket".
            float y = -270;
            for (int i = 0; i < item.sockets; i++, y -= 112)
            {
                int idx = i;
                if (i < item.gems.Count)
                {
                    var g = item.gems[i];
                    bool asked = socket == i;
                    SocketCell(t, y, asked ? Color.white : Gems.Color(g), Gems.Icon(g), null, () => { socket = asked ? -1 : idx; socketOf = item; Say(""); Rebuild(); }, g);
                    UiKit.Text(t, $"<color={Gems.Hex(g)}>{Gems.Name(g)}</color>\n{Gems.Bonus(g)}", 22, new Vector2(0.5f, 1), new Vector2(60, y), new Vector2(440, 80), TextAnchor.MiddleLeft);
                }
                else
                {
                    var f = SocketCell(t, y, Teal, null, "", () => { socket = -1; tab = Tab.Gems; Rebuild(); Say("Drag a gem from the right onto the socket"); });
                    f.gameObject.AddComponent<GemDropTarget>().onDrop = g => Run(() => Gems.Insert(item, g));
                    UiKit.Text(t, "<color=#5ae6d8>Empty socket</color>\n<color=#a09ab8>drag a gem here</color>",
                        22, new Vector2(0.5f, 1), new Vector2(60, y), new Vector2(440, 80), TextAnchor.MiddleLeft);
                }
            }
            if (item.sockets < Gems.MaxSockets)
            {
                SocketCell(t, y, Teal, null, "+", () => Run(() => Gems.AddSocket(item)));
                UiKit.Text(t, $"<color=#5ae6d8>Add a socket</color>\n<color=#a09ab8>{Gems.SocketGold(item):N0} ¤, {Gems.SocketCrystals(item)} crystals</color>",
                    22, new Vector2(0.5f, 1), new Vector2(60, y), new Vector2(440, 80), TextAnchor.MiddleLeft);
            }

            if (socket >= 0)
            {
                int idx = socket;
                var g = item.gems[idx];
                UiKit.Text(t, $"Take <color={Gems.Hex(g)}>{Gems.Name(g)}</color> out for {Gems.UnsetGold(item):N0} ¤?", 22, new Vector2(0.5f, 0), new Vector2(0, 250), new Vector2(560, 34));
                UiKit.Text(t, "It comes back to your gems whole.", 18, new Vector2(0.5f, 0), new Vector2(0, 212), new Vector2(560, 28), color: UiKit.Muted);
                Action(t, "Take out", -140, () => { socket = -1; Run(() => Gems.TakeOut(item, idx)); }, GameState.Gold >= Gems.UnsetGold(item), 250);
                Action(t, "Cancel", 140, () => { socket = -1; Say(""); Rebuild(); }, true, 250);
            }
            else GemFooter(t);
        }

        /// <summary>The picked gem under the bench: what it gives, and upgrade or shatter it for dust.</summary>
        void GemFooter(Transform t)
        {
            if (!gem.HasValue) return;
            var g = gem.Value;
            bool fits = item != null && Gems.Fits(g.kind, item.slot);
            bool room = item != null && item.gems.Count < item.sockets;
            UiKit.Image(t, "Gem", Color.white, new Vector2(0.5f, 0), new Vector2(-240, 255), new Vector2(56, 56), ArtKit.Sprite(Gems.Icon(g))).raycastTarget = false;
            UiKit.Text(t, $"<color={Gems.Hex(g)}>{Gems.Name(g)}</color>  x{Inventory.GemCount(g)}   <color=#a09ab8>{Item.RarityName(Gems.Quality(g))}</color>\n" +
                          $"{Gems.Bonus(g)}  |  fits {Gems.FitName(Gems.Info(g.kind).fit)}" +
                          (item != null && !fits ? $"\n<color=#ff8a8a>Doesn't fit a {Item.SlotName(item.slot).ToLowerInvariant()}</color>" : ""),
                19, new Vector2(0.5f, 0), new Vector2(40, 250), new Vector2(480, 90), TextAnchor.MiddleLeft);
            if (fits && room)
                UiKit.Text(t, "Drag it onto an empty socket.", 18, new Vector2(0.5f, 0), new Vector2(0, 190), new Vector2(560, 28), color: Teal);
            bool top = g.tier >= Gems.MaxTier;
            Action(t, top ? "Already perfect" : $"Upgrade ({Gems.UpgradeDust(g.tier)} dust)", -150, () => Run(() => Gems.Upgrade(g)),
                !top && GameState.Dust >= Gems.UpgradeDust(g.tier));
            Action(t, $"Shatter (+{Gems.DustFrom(g.tier)} dust)", 150, () => Run(() => Gems.Shatter(g)), true);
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
            f.gameObject.AddComponent<UnityEngine.UI.Button>().onClick.AddListener(() => click());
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
            UiKit.Text(t, FreeSocket ? "<color=#5ae6d8>Gems that fit are lit. Drag one onto the empty socket.</color>"
                                     : "Ruby, Bloodstone, Sunstone: weapons.  Onyx, Jade: armor.\nSapphire, Emerald, Amethyst: rings, amulets.  Diamond: any.",
                17, new Vector2(0.5f, 0), new Vector2(0, 170), new Vector2(570, 50), color: UiKit.Muted);
            var cut = UiKit.Button(t, $"Cut a new gem ({Gems.DustForNew} dust)", new Vector2(0.5f, 0), new Vector2(0, 75), new Vector2(380, 64),
                () => Run(() => Gems.CraftNew(gem.HasValue ? gem.Value.kind : (GemKind)Random.Range(0, 9))), 20);
            cut.interactable = GameState.Dust >= Gems.DustForNew;
            UiKit.Text(t, gem.HasValue ? $"of the picked kind  |  dust {GameState.Dust:N0}" : $"of a random kind  |  dust {GameState.Dust:N0}", 16,
                new Vector2(0.5f, 0), new Vector2(0, 125), new Vector2(560, 24), color: UiKit.Muted);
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
