using Uncrowned.UI;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>
    /// The Stash: the chest on the left (items, gems, materials; shared by every town), the hero's inventory on the
    /// right with the same three tabs. A click moves a thing across: a bag item into the chest, a chest item back
    /// into the bag, a gem or material stack as a whole.
    /// </summary>
    public class StashUi : TownWindow
    {
        protected override Service Kind => Service.Stash;
        protected override string BagHint => "Click an item to put it in the chest.";
        protected override string DollHint => "Take gear off (I) before storing it.";

        Tab chestTab;

        protected override void OnWornItem(Item it) => Say("Take it off first (I - inventory)");
        protected override void OnBagItem(Item it) => Run(() => Inventory.ToStash(it) ? "Stored" : "The chest is full");
        protected override void OnGem(GemStone g) => Run(() => Inventory.MoveGem(g, true) ? $"{Gems.Name(g)} stored" : "");
        protected override void OnMaterial(string id) => Run(() => Inventory.MoveRes(id, true) ? $"{Crafting.Name(id)} stored" : "");
        protected override void BuildGemsFooter(Transform t) =>
            UiKit.Text(t, "Click a gem to put the whole stack in the chest.", 18, new Vector2(0.5f, 0), new Vector2(0, 110), new Vector2(560, 28), color: UiKit.Muted);

        protected override void BuildLeft(Transform t)
        {
            // The chest's own tabs.
            var tabs = new[] { (Tab.Bag, "ITEMS"), (Tab.Gems, "GEMS"), (Tab.Materials, "MATERIALS") };
            for (int i = 0; i < tabs.Length; i++)
            {
                var (tb, label) = tabs[i];
                var b = UiKit.Button(t, label, new Vector2(0.5f, 1), new Vector2((i - 1) * 196, -40), new Vector2(188, 52), () => { chestTab = tb; Say(""); Rebuild(); }, 20);
                b.GetComponentInChildren<UnityEngine.UI.Text>().color = chestTab == tb ? UiKit.Gold : new Color(0.55f, 0.5f, 0.62f);
                b.GetComponent<UnityEngine.UI.Image>().color = chestTab == tb ? Color.white : new Color(0.6f, 0.55f, 0.65f);
            }
            UiKit.Inset(t, "Inset", new Vector2(0.5f, 1), new Vector2(0, -382), new Vector2(596, 584));
            const float cell = 72, step = 80, x0 = -240, y0 = -126;
            switch (chestTab)
            {
                case Tab.Bag:
                    ItemGrid(t, Inventory.Stash, Inventory.StashSize, 7, x0, y0, cell, step, it => Run(() => Inventory.FromStash(it) ? "Taken" : "The bag is full"));
                    UiKit.Text(t, $"CHEST  {Inventory.Stash.Count} / {Inventory.StashSize}", 19, new Vector2(0.5f, 0), new Vector2(0, 222), new Vector2(560, 28), color: UiKit.Muted);
                    Action(t, "Sort the chest", 0, () => { Inventory.Sort(Inventory.SortMode.Type, stash: true); Rebuild(); }, Inventory.Stash.Count > 1, 300);
                    break;
                case Tab.Gems:
                {
                    var list = Inventory.StashGems;
                    if (list.Count == 0) Hint(t, "No gems in the chest.", 40);
                    for (int i = 0; i < Mathf.Min(list.Count, 49); i++)
                    {
                        var c = list[i];
                        var g = new GemStone(c.kind, c.tier);
                        GemCell(t, new Vector2(0.5f, 1), new Vector2(x0 + (i % 7) * step, y0 - (i / 7) * step), cell, g, c.count, Gems.Color(g), false,
                            () => Run(() => Inventory.MoveGem(g, false) ? $"{Gems.Name(g)} taken" : ""));
                    }
                    break;
                }
                default:
                {
                    var list = Inventory.StashRes;
                    if (list.Count == 0) Hint(t, "No materials in the chest.", 40);
                    for (int i = 0; i < Mathf.Min(list.Count, 49); i++)
                    {
                        var r = list[i];
                        MaterialCell(t, new Vector2(0.5f, 1), new Vector2(x0 + (i % 7) * step, y0 - (i / 7) * step), cell, r.id, r.count, false,
                            () => Run(() => Inventory.MoveRes(r.id, false) ? $"{Crafting.Name(r.id)} taken" : ""));
                    }
                    break;
                }
            }
            UiKit.Text(t, "Click to take it back. The chest is the same in every town.", 18, new Vector2(0.5f, 0), new Vector2(0, 190), new Vector2(560, 28), color: UiKit.Muted);
        }
    }
}
