using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>
    /// The Enchanter: put a Rare to Mythic item on the table and re-roll its random stats for gold and crystals.
    /// Its main stat (and its kind's own stat) stays.
    /// </summary>
    public class EnchanterUi : TownWindow
    {
        protected override Service Kind => Service.Enchanter;
        protected override Tab[] Tabs => new[] { Tab.Bag };
        protected override string BagHint => "Click an item to put it on the table.";

        protected override void BuildLeft(Transform t)
        {
            if (item == null)
            {
                Title(t, "ENCHANTING TABLE");
                Hint(t, "Pick a Rare, Epic, Legendary\nor Mythic item:\nworn - in the middle,\nin the bag - on the right.\n\nIts random stats are rolled anew;\nthe main stat stays.");
                return;
            }
            ItemHeader(t, item);
            Stats(t, item, -222, 380);
            if (!TownServices.CanEnchant(item))
            {
                Note(t, "<color=#ff8a8a>Common items and uniques can't be enchanted.</color>");
                return;
            }
            int gold = TownServices.EnchantGold(item), crystals = TownServices.EnchantCrystals(item);
            Note(t, $"Re-roll the random stats:  {gold:N0} ¤, {crystals} crystals\n<color=#a09ab8>The first stat stays as it is.</color>");
            Action(t, "Enchant", 0, () => Run(() => TownServices.Enchant(item)), GameState.Gold >= gold && GameState.Crystals >= crystals, 360);
        }
    }
}
