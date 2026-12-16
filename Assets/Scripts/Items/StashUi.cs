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

        Tab chestTab;

        protected override void OnWornItem(Item it) => Say("Take it off first");
        protected override void OnBagItem(Item it) => Run(() => Inventory.ToStash(it) ? "" : "The chest is full");
        protected override void OnGem(GemStone g) => Run(() => { Inventory.MoveGem(g, true); return ""; });
        protected override void OnMaterial(string id) => Run(() => { Inventory.MoveRes(id, true); return ""; });
        protected override void BuildBagFooter(Transform t) => ClickSign(t, 0, "LMB", UiKit.Skin("i_chest"), "A click puts it in the chest, the same one in every town");
        protected override void BuildGemsFooter(Transform t) => BuildBagFooter(t);

        protected override void BuildLeft(Transform t)
        {
            Switch(t, chestTab, Tabs, tb => { chestTab = tb; Say(""); Rebuild(); });
            UiKit.Inset(t, "Inset", new Vector2(0.5f, 1), new Vector2(0, GridY), new Vector2(576, 584));
            var top = new Vector2(0.5f, 1);
            switch (chestTab)
            {
                case Tab.Bag:
                {
                    ItemGrid(t, Inventory.Stash, Inventory.StashSize, 7, GridX, Row0, GridCell, GridStep, it => Run(() => Inventory.FromStash(it) ? "" : "The bag is full"));
                    Count(t, UiKit.Skin("i_chest"), Inventory.Stash.Count, Inventory.StashSize);
                    UiKit.IconButton(t, UiKit.Skin("i_sort"), "Sort the chest", new Vector2(0.5f, 0), new Vector2(236, 162), new Vector2(64, 64),
                        () => { Inventory.Sort(Inventory.SortMode.Type, stash: true); Rebuild(); });
                    break;
                }
                case Tab.Gems:
                {
                    var list = Inventory.StashGems;
                    if (list.Count == 0) Nothing(t, chestTab);
                    for (int i = 0; i < Mathf.Min(list.Count, 49); i++)
                    {
                        var g = new GemStone(list[i].kind, list[i].tier);
                        GemCell(t, top, GridAt(i), GridCell, g, list[i].count, Gems.Color(g), false, () => Run(() => { Inventory.MoveGem(g, false); return ""; }));
                    }
                    break;
                }
                default:
                {
                    var list = Inventory.StashRes;
                    if (list.Count == 0) Nothing(t, chestTab);
                    for (int i = 0; i < Mathf.Min(list.Count, 49); i++)
                    {
                        var r = list[i];
                        MaterialCell(t, top, GridAt(i), GridCell, r.id, r.count, false, () => Run(() => { Inventory.MoveRes(r.id, false); return ""; }));
                    }
                    break;
                }
            }
            ClickSign(t, 0, "LMB", UiKit.Skin("icon_bag"), "A click takes it back");
        }
    }
}
