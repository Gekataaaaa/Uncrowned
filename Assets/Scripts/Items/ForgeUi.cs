using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>
    /// The Forge: put a piece of gear on the anvil (worn or from the bag) and raise its forge level, +1 to +10;
    /// every level adds 8% to all its stats. Sure up to +5, then it can fail (the price is spent, the item stays).
    /// </summary>
    public class ForgeUi : TownWindow
    {
        protected override Service Kind => Service.Forge;
        protected override Tab[] Tabs => new[] { Tab.Bag };
        protected override string BagHint => "Click an item to put it on the anvil.";

        protected override void BuildLeft(Transform t)
        {
            if (item == null)
            {
                Title(t, "ANVIL");
                Hint(t, "Pick a piece of gear to forge:\nworn - in the middle,\nin the bag - on the right.\n\nEvery forge level: +8% to all its stats.\nSure up to +5, then it can fail.");
                return;
            }
            ItemHeader(t, item);
            Stats(t, item, -222, 380);
            if (item.upgrade >= TownServices.MaxUpgrade)
            {
                Note(t, "<color=#eed878>Fully forged: +10.</color>");
                return;
            }
            int gold = TownServices.ForgeGold(item), crystals = TownServices.ForgeCrystals(item);
            float chance = TownServices.ForgeChance(item);
            string chanceText = chance >= 1f ? "<color=#9fe09f>sure</color>" : $"<color=#ffb070>{chance * 100:0}% chance</color> (a failure keeps the item)";
            Note(t, $"+{item.upgrade} -> <color=#eed878>+{item.upgrade + 1}</color>:  {gold:N0} ¤" + (crystals > 0 ? $", {crystals} crystals" : "") + $"\n{chanceText}");
            Action(t, $"Forge  +{item.upgrade + 1}", 0, () => Run(() => TownServices.Forge(item)),
                GameState.Gold >= gold && GameState.Crystals >= crystals, 360);
        }
    }
}
