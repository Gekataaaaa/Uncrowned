using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>
    /// The Altar of Salvage: lay a bag item on the altar and break it into scrap (for the Armorer), abyss
    /// crystals and a little gold; its set gems come back. Asks before breaking anything Epic or better.
    /// Bulk buttons break every Common (or Rare and lower) bag item at once; uniques are never taken in bulk.
    /// </summary>
    public class SalvageUi : TownWindow
    {
        protected override Service Kind => Service.Salvage;
        protected override Tab[] Tabs => new[] { Tab.Bag, Tab.Materials };
        protected override string PurseExtra => $"      Scrap {GameState.Scrap:N0}";
        protected override string BagHint => "Click an item to lay it on the altar.";
        protected override string DollHint => "Take gear off (I) before salvaging it.";

        bool asked;   // "really break it?" shown for a valuable item

        protected override void OnWornItem(Item it) => Say("Take it off first (I - inventory)");
        protected override void OnBagItem(Item it) { asked = false; PutOnBench(it); }

        protected override void BuildLeft(Transform t)
        {
            Title(t, "ALTAR");
            if (item == null)
                Hint(t, "Lay a bag item on the altar:\nit breaks into scrap for the Armorer,\nabyss crystals and a little gold.\nSet gems come back to you.", 120);
            else
            {
                ItemHeader(t, item);
                Stats(t, item, -222, 260);
                var gives = $"Gives  <color=#eed878>{TownServices.SalvageScrap(item)} scrap, {TownServices.SalvageCrystals(item)} crystals, {TownServices.SalvageGold(item)} ¤</color>" +
                            (item.gems.Count > 0 ? $"\n<color=#a09ab8>Its {item.gems.Count} gem(s) come back.</color>" : "");
                UiKit_Note(t, gives, -520);
                bool valuable = item.rarity >= Rarity.Rare || item.upgrade >= 5;
                if (valuable && asked)
                {
                    Action(t, "Break it", -140, () => { asked = false; Run(() => TownServices.Salvage(item)); }, true, 250, 232);
                    Action(t, "Cancel", 140, () => { asked = false; Say(""); Rebuild(); }, true, 250, 232);
                    Say($"Break {item.DisplayName}? It can't be undone.");
                }
                else
                    Action(t, "Salvage", 0, () =>
                    {
                        if (valuable) { asked = true; Rebuild(); return; }
                        Run(() => TownServices.Salvage(item));
                    }, true, 360, 232);
            }
            // Always there: the bulk buttons.
            Action(t, "All Common", -140, () => Run(() => TownServices.SalvageUpTo(Rarity.Common)), true, 250);
            Action(t, "Rare and lower", 140, () => Run(() => TownServices.SalvageUpTo(Rarity.Magic)), true, 250);
        }

        static void UiKit_Note(Transform t, string text, float y) =>
            UI.UiKit.Text(t, text, 20, new Vector2(0.5f, 1), new Vector2(0, y), new Vector2(560, 60));
    }
}
