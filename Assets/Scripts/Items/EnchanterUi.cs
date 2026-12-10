using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>
    /// The Enchanter, three works on one item: enchant it (+1 to +10, every level adds 8% to its stats; sure up to
    /// +5, then it can fail and only the price is lost), re-roll its random stats (the main one stays), roll a prefix.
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
                Hint(t, "Pick a piece of gear:\nworn - in the middle,\nin the bag - on the right.\n\nEnchant it up to +10,\nre-roll its random stats\nor roll a prefix.");
                return;
            }
            ItemHeader(t, item);
            Stats(t, item, -222, 280);

            if (ItemCatalog.IsCrown(item)) Work(t, 350, "<color=#94aab4>The crown takes no enchantment</color>", null, "Enchant", false, null);
            else if (item.upgrade >= TownServices.MaxUpgrade) Work(t, 350, "<color=#eed878>Fully enchanted</color>", null, "+10", false, null);
            else
            {
                float chance = TownServices.UpgradeChance(item);
                int gold = TownServices.UpgradeGold(item), crystals = TownServices.UpgradeCrystals(item);
                Work(t, 350, Price(gold, crystals), chance >= 1f ? "<color=#9fe09f>sure</color>" : $"<color=#ffb070>{chance * 100:0}% chance</color>",
                    $"Enchant  +{item.upgrade + 1}", CanPay(gold, crystals), () => TownServices.Upgrade(item));
            }

            if (!TownServices.CanEnchant(item)) Work(t, 278, "<color=#94aab4>No random stats</color>", null, "Re-roll stats", false, null);
            else
            {
                int gold = TownServices.EnchantGold(item), crystals = TownServices.EnchantCrystals(item);
                Work(t, 278, Price(gold, crystals), "<color=#94aab4>the main stat stays</color>", "Re-roll stats", CanPay(gold, crystals), () => TownServices.Enchant(item));
            }

            if (!TownServices.CanPrefix(item)) Work(t, 206, "<color=#94aab4>Uniques take no prefix</color>", null, "Roll prefix", false, null);
            else
            {
                int gold = TownServices.PrefixGold(item), crystals = TownServices.PrefixCrystals(item);
                string now = string.IsNullOrEmpty(item.prefix) ? "no prefix yet" : $"replaces {item.prefix}";
                Work(t, 206, Price(gold, crystals), $"<color=#94aab4>{now}</color>", "Roll prefix", CanPay(gold, crystals), () => TownServices.RollPrefix(item));
            }
        }

        static string Price(int gold, int crystals) => $"{gold:N0} ¤" + (crystals > 0 ? $", {crystals} crystals" : "");
        static bool CanPay(int gold, int crystals) => GameState.Gold >= gold && GameState.Crystals >= crystals;

        /// <summary>One line of work, y from the bottom: what it costs on the left, its button on the right.</summary>
        void Work(Transform t, float y, string price, string detail, string label, bool on, System.Func<string> act)
        {
            UI.UiKit.Text(t, detail == null ? price : price + "\n" + detail, 20, new Vector2(0.5f, 0), new Vector2(-140, y), new Vector2(270, 60), TextAnchor.MiddleLeft);
            Action(t, label, 145, () => Run(act), on, 270, y);
        }
    }
}
