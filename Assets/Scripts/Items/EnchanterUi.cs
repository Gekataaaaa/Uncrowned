using Uncrowned.Core;
using Uncrowned.UI;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>
    /// The Enchanter: +1 to +10 on one item, every level adds 8% to its stats; sure up to +5, then it can fail and only
    /// the price is lost. Nothing in the game rolls an item's stats or prefix again.
    /// </summary>
    public class EnchanterUi : TownWindow
    {
        protected override Service Kind => Service.Enchanter;
        protected override Tab[] Tabs => new[] { Tab.Bag };

        protected override void BuildLeft(Transform t)
        {
            item ??= FirstPiece();
            if (item == null) { EmptyBench(t); return; }
            ItemCard.Header(t, item, Inner);
            bool can = !ItemCatalog.IsCrown(item) && item.upgrade < TownServices.MaxUpgrade;
            Item next = null;
            if (can)
            {
                next = JsonUtility.FromJson<Item>(JsonUtility.ToJson(item));
                next.upgrade++;
            }
            ItemCard.Rows(t, item, Inner, -204, 420, next);

            var at = new Vector2(0.5f, 0);
            if (!can)
            {
                UiKit.Text(t, $"+{item.upgrade}", 48, at, new Vector2(0, 220), new Vector2(160, 60), color: UiKit.Gold);
                Action(t, item.upgrade >= TownServices.MaxUpgrade ? "Fully enchanted" : "Takes no enchantment", 70, () => { }, false);
                return;
            }
            UiKit.Text(t, $"+{item.upgrade}", 48, at, new Vector2(-110, 220), new Vector2(160, 60), color: UiKit.Muted);
            UiKit.Icon(t, UiKit.Skin("i_next"), at, new Vector2(0, 220), 42);
            UiKit.Text(t, $"+{next.upgrade}", 48, at, new Vector2(110, 220), new Vector2(160, 60), color: UiKit.Gold);
            float chance = TownServices.UpgradeChance(item);
            if (chance < 1f)
                Tip.On(UiKit.Text(t, $"{chance * 100:0}% chance", 32, at, new Vector2(0, 150), new Vector2(Inner, 44), color: new Color(1f, 0.69f, 0.44f)).gameObject,
                    "A failed try costs the price, the item stays whole");
            int gold = TownServices.UpgradeGold(item), crystals = TownServices.UpgradeCrystals(item);
            Action(t, $"Enchant  {UiKit.Price(gold, crystals)}", 70, () => Run(() => TownServices.Upgrade(item)), GameState.Gold >= gold && GameState.Crystals >= crystals);
        }
    }
}
