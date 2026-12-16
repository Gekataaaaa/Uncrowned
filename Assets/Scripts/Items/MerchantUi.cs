using Uncrowned.Core;
using Uncrowned.Player;
using Uncrowned.UI;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>
    /// The Merchant: his eight wares with their prices and the potion shelf on the left; new wares for gold. A click on a
    /// ware or on a bag item shows it in the middle: its stats, what it would change on the hero, and the button to buy or
    /// sell. A right click sells a bag item at once, the button under the bag all Common and Rare ones. A
    /// potion goes onto the belt with one click.
    /// </summary>
    public class MerchantUi : TownWindow
    {
        protected override Service Kind => Service.Shop;
        protected override Tab[] Tabs => new[] { Tab.Bag };

        protected override float BagShift => -16;

        Item ware;          // the picked ware

        protected override void OnWornItem(Item it) => Say("Take it off first to sell it");
        protected override void OnBagItem(Item it) { if (it == item) return; ware = null; PutOnBench(it); }
        protected override void OnBagItemRight(Item it) => Run(() => Sell(it));

        static bool Kept(Item it) => Inventory.IsShopRelic(it) || ItemCatalog.IsCrown(it);
        static string Sell(Item it) => Kept(it) ? $"{it.DisplayName} cannot be sold" : $"+{Inventory.Sell(it):N0} {UiKit.Coin}";
        static string SellAll(Rarity upTo) { int g = Inventory.SellUpTo(upTo); return g > 0 ? $"+{g:N0} {UiKit.Coin}" : ""; }

        protected override void BuildLeft(Transform t)
        {
            if (ware != null && !TownServices.Stock.Contains(ware)) ware = null;
            var top = new Vector2(0.5f, 1);
            for (int i = 0; i < TownServices.Stock.Count; i++)
            {
                var w = TownServices.Stock[i];
                var pos = new Vector2(-204 + i % 4 * 136, -96 - i / 4 * 168);
                Cell(t, top, pos, 112, w, () => { if (ware == w) return; ware = w; item = null; Say(""); Rebuild(); }, ware);
                Cost(t, TownServices.BuyPrice(w), pos - new Vector2(0, 78));
            }
            var fresh = Action(t, "", 364, () => { ware = null; Run(TownServices.PaidRestock); }, GameState.Gold >= TownServices.RefreshPrice, 300);
            UiKit.Icon(fresh.transform, UiKit.Skin("i_reroll"), new Vector2(0, 0.5f), new Vector2(50, 2), 42);
            UiKit.Text(fresh.transform, UiKit.Price(TownServices.RefreshPrice), 32, new Vector2(0.5f, 0.5f), new Vector2(30, 2), new Vector2(190, 50), color: UiKit.Gold);
            Tip.On(fresh.gameObject, "New wares");
            UiKit.Divider(t, new Vector2(0.5f, 0), new Vector2(0, 286), Inner);

            // The potion shelf: a click buys one onto the belt.
            for (int i = 0; i < PotionBelt.Count; i++)
            {
                var p = (Potion)i;
                var pi = PotionBelt.All[i];
                var pos = new Vector2(-(PotionBelt.Count - 1) * 190 / 2f + i * 190, -724);
                bool full = PotionBelt.Full(p);
                var frame = UiKit.Sliced(UiKit.Image(t, "Potion", full ? Dim : PotionBelt.Tint(p), top, pos, new Vector2(128, 128)), "slot_9s4");
                UiKit.CellFill(frame.transform, PotionBelt.Tint(p), 128);
                UiKit.Icon(frame.transform, UiKit.Skin(pi.icon), new Vector2(0.5f, 0.5f), new Vector2(0, 14), 70);
                UiKit.Text(frame.transform, $"{PotionBelt.Have(p)} / {pi.stack}", 24, new Vector2(0.5f, 0), new Vector2(0, 24), new Vector2(120, 30), color: full ? UiKit.Muted : Color.white);
                Cost(t, PotionBelt.Price(p), pos - new Vector2(0, 86));
                Tip.On(frame.gameObject, $"{pi.name}\n<color=#94aab4>{pi.desc}</color>");
                if (!full) ItemCard.Clickable(frame, () => Run(() => PotionBelt.Buy(p)));
            }
        }

        static void Cost(Transform t, int gold, Vector2 pos) =>
            UiKit.Text(t, UiKit.Price(gold), 24, new Vector2(0.5f, 1), pos, new Vector2(140, 34), color: UiKit.Gold);

        protected override bool BuildMiddle(Transform t)
        {
            var look = ware ?? item;
            if (look == null) return false;
            const float w = 496;
            ItemCard.Header(t, look, w);
            float y = ItemCard.Rows(t, look, w, -204, 300);
            if (!Worn(look)) ItemCompare.Build(t, look, w, y - 10, 900 + y - 10 - 130);
            if (ware != null)
            {
                int price = TownServices.BuyPrice(ware);
                Action(t, $"Buy  {UiKit.Price(price)}", 70, () => { var b = ware; ware = null; Run(() => TownServices.Buy(b)); }, GameState.Gold >= price && !Inventory.BagFull, w);
            }
            else Action(t, $"Sell  {look.SellPrice:N0} {UiKit.Coin}", 70, () => Run(() => Sell(look)), !Kept(look), w);
            return true;
        }

        protected override void BuildBagFooter(Transform t)
        {
            var coin = UiKit.Skin("i_gold");
            Bulk(t, -90, Rarity.Magic, coin, "Sell every Common and Rare item in the bag", () => SellAll(Rarity.Magic));
            ClickSign(t, 120, "RMB", coin, "A right click sells the item");
        }
    }
}
