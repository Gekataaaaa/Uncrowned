using Uncrowned.Core;
using Uncrowned.Player;
using Uncrowned.UI;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>
    /// The Merchant: his eight wares and the potion shelf on the left. Click a ware to look at it (what it would
    /// change on you) and buy it; click your own bag item to look at it, right-click it to sell it. New wares for gold; bulk selling of
    /// Common (or Rare and lower) bag items. A potion goes onto the belt with one click.
    /// </summary>
    public class MerchantUi : TownWindow
    {
        protected override Service Kind => Service.Shop;
        protected override Tab[] Tabs => new[] { Tab.Bag };
        protected override string BagHint => "Right-click an item to sell it.";
        protected override string DollHint => "Take gear off (I) before selling it.";

        Item ware;          // the picked ware
        Potion? potion;     // the potion just looked at

        protected override void OnWornItem(Item it) => Say("Take it off first to sell it (I - inventory)");
        protected override void OnBagItem(Item it) { ware = null; potion = null; PutOnBench(it); }

        protected override void OnBagItemRight(Item it) => Run(() =>
            Inventory.IsShopRelic(it) || ItemCatalog.IsCrown(it) ? $"{it.DisplayName} cannot be sold" : $"Sold for {Inventory.Sell(it):N0} ¤");

        protected override void BuildLeft(Transform t)
        {
            if (ware != null && !TownServices.Stock.Contains(ware)) ware = null;
            Title(t, "WARES");
            ItemGrid(t, TownServices.Stock, 8, 4, -186, -120, 104, 124, w => { ware = ware == w ? null : w; item = null; potion = null; Say(""); Rebuild(); }, ware);

            // The potion shelf: a click buys one onto the belt.
            UiKit.Text(t, "POTIONS  |  click to buy one for the belt (keys 1-2)", 18, new Vector2(0.5f, 1), new Vector2(0, -320), new Vector2(580, 26), color: UiKit.Muted);
            for (int i = 0; i < PotionBelt.Count; i++)
            {
                var p = (Potion)i;
                var pi = PotionBelt.All[i];
                var pos = new Vector2(-(PotionBelt.Count - 1) * 92 / 2f + i * 92, -375);
                var frame = UiKit.Sliced(UiKit.Image(t, "Potion", PotionBelt.Full(p) ? Dim : PotionBelt.Tint(p), new Vector2(0.5f, 1), pos, new Vector2(72, 72)), "slot_9s4");
                UiKit.CellFill(frame.transform, PotionBelt.Tint(p), 72);
                UiKit.Image(frame.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(52, 52), UiKit.Skin(pi.icon)).raycastTarget = false;
                UiKit.Text(frame.transform, $"{PotionBelt.Have(p)}/{pi.stack}", 15, new Vector2(1, 0), new Vector2(-20, 12), new Vector2(50, 20), TextAnchor.MiddleRight);
                UiKit.Text(t, $"{PotionBelt.Price(p)} ¤", 17, new Vector2(0.5f, 1), pos + new Vector2(0, -50), new Vector2(90, 24), color: UiKit.Gold);
                frame.gameObject.AddComponent<UnityEngine.UI.Button>().onClick.AddListener(() =>
                {
                    potion = p; ware = null; item = null;
                    Run(() => PotionBelt.Buy(p));
                });
            }
            UiKit.Divider(t, new Vector2(0.5f, 1), new Vector2(0, -448), 560);

            // What is picked: a ware (price and the comparison), a bag item (its sell price) or a potion.
            var look = ware ?? item;
            if (look != null)
            {
                var info = UiKit.Text(t, look.Tooltip(HeroProgress.Level), 18, new Vector2(0.5f, 1), new Vector2(-140, -545), new Vector2(270, 170), TextAnchor.UpperLeft);
                info.resizeTextForBestFit = true; info.resizeTextMinSize = 12; info.resizeTextMaxSize = 18;
                var cmp = UiKit.Text(t, ItemCompare.Inline(look), 17, new Vector2(0.5f, 1), new Vector2(140, -545), new Vector2(270, 170), TextAnchor.UpperLeft);
                cmp.resizeTextForBestFit = true; cmp.resizeTextMinSize = 12; cmp.resizeTextMaxSize = 17;
            }
            else if (potion.HasValue)
            {
                var pi = PotionBelt.All[(int)potion.Value];
                UiKit.Text(t, $"{pi.name}  |  {PotionBelt.Price(potion.Value)} ¤\n{pi.desc}\n<color=#94aab4>Cooldown {pi.cooldown:0} s  |  the belt holds {pi.stack}</color>",
                    19, new Vector2(0.5f, 1), new Vector2(0, -545), new Vector2(560, 170), TextAnchor.UpperLeft);
            }
            else Hint(t, "Click a ware to look at it,\nor right-click an item of yours to sell it.", -150);

            if (ware != null)
                Action(t, $"Buy  {TownServices.BuyPrice(ware):N0} ¤", -140, () => { var w = ware; ware = null; Run(() => TownServices.Buy(w)); },
                    GameState.Gold >= TownServices.BuyPrice(ware) && !Inventory.BagFull, 250, 232);
            else Action(t, "Buy", -140, () => { }, false, 250, 232);
            Action(t, $"New wares ({TownServices.RefreshPrice} ¤)", 140, () => { ware = null; Run(TownServices.PaidRestock); }, GameState.Gold >= TownServices.RefreshPrice, 250, 232);
            Action(t, "Sell all Common", -140, () => Run(() => { int g = Inventory.SellUpTo(Rarity.Common); return g > 0 ? $"Sold for {g} ¤" : "Nothing to sell"; }), true, 250);
            Action(t, "Sell Rare and lower", 140, () => Run(() => { int g = Inventory.SellUpTo(Rarity.Magic); return g > 0 ? $"Sold for {g} ¤" : "Nothing to sell"; }), true, 250);
        }
    }
}
