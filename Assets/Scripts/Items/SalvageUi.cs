using Uncrowned.Core;
using Uncrowned.UI;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>
    /// The Altar of Salvage: lay a bag item on the altar and break it into scrap (for the Armorer), abyss
    /// crystals and a little gold; its set gems come back. Asks before breaking anything Epic or better.
    /// The bulk button breaks every Common and Rare bag item at once; uniques are never taken in bulk.
    /// </summary>
    public class SalvageUi : TownWindow
    {
        protected override Service Kind => Service.Salvage;
        protected override Tab[] Tabs => new[] { Tab.Bag, Tab.Materials };
        protected override bool ShowScrap => true;

        bool asked;   // a valuable item: the button waits for a second press

        protected override void OnWornItem(Item it) => Say("Take it off first");
        protected override void OnBagItem(Item it) { asked = false; PutOnBench(it); }

        protected override void BuildLeft(Transform t)
        {
            if (item == null) { EmptyBench(t); return; }
            ItemCard.Header(t, item, Inner);
            ItemCard.Rows(t, item, Inner, -204, 400);
            // what comes out of it, its gems back too
            UiKit.Icon(t, UiKit.Skin("i_next"), new Vector2(0.5f, 0), new Vector2(-240, 172), 42);
            UiKit.Text(t, $"{TownServices.SalvageScrap(item)} {UiKit.Scrap}   <color=#d1a8ff>{TownServices.SalvageCrystals(item)} {UiKit.Crystal}</color>   <color=#ffd159>{TownServices.SalvageGold(item)} {UiKit.Coin}</color>",
                32, new Vector2(0.5f, 0), new Vector2(-20, 172), new Vector2(370, 50), TextAnchor.MiddleLeft);
            for (int i = 0; i < item.gems.Count; i++)
                UiKit.Icon(t, ArtKit.Sprite(Gems.Icon(item.gems[i])), new Vector2(0.5f, 0), new Vector2(250 - i * 44, 172), 42);
            bool valuable = item.rarity >= Rarity.Rare || item.upgrade >= 5;
            var b = Action(t, valuable && asked ? "Break it for good?" : "Salvage", 74, () =>
            {
                if (valuable && !asked) { asked = true; Rebuild(); return; }
                asked = false;
                Run(() => TownServices.Salvage(item));
            }, true);
            if (valuable && asked) b.GetComponentInChildren<UnityEngine.UI.Text>().color = new Color(1f, 0.48f, 0.48f);
        }

        protected override void BuildBagFooter(Transform t)
        {
            var scrap = ArtKit.Sprite("Craft/scrap");
            Bulk(t, 0, Rarity.Magic, scrap, "Salvage every Common and Rare item in the bag", () => TownServices.SalvageUpTo(Rarity.Magic));
        }
    }
}
