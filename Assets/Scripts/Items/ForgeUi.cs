using Uncrowned.Core;
using Uncrowned.Player;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.Items
{
    /// <summary>
    /// The Blacksmith: raises the level of a piece of gear (worn or from the bag) to the one picked on a slider,
    /// up to the hero's own. The price grows with every level this item was raised already.
    /// </summary>
    public class ForgeUi : TownWindow
    {
        protected override Service Kind => Service.Forge;
        protected override bool ShowLevel => true;   // gear is raised up to it
        protected override Tab[] Tabs => new[] { Tab.Bag };

        int target;      // the level the slider stands at...
        Item targetOf;   // ...for this item

        protected override void BuildLeft(Transform t)
        {
            item ??= FirstPiece();
            if (item == null) { EmptyBench(t); return; }
            ItemCard.Header(t, item, Inner);
            var rows = UiKit.Rect(t, "Rows", new Vector2(0.5f, 1), new Vector2(0, -410), new Vector2(Inner, 420));
            int room = TownServices.RaiseRoom(item);
            // The slider keeps its place while the window redraws, until another item or a raise.
            if (targetOf != item || target <= item.level || target > HeroProgress.Level) target = item.level + 1;
            targetOf = item;
            if (room == 0)
            {
                ItemCard.Rows(rows, item, Inner, 0, 420);
                Levels(t, 250, item.level.ToString(), null);
                Action(t, "As high as you", 70, () => { }, false);
                return;
            }
            UnityEngine.UI.Text to = Levels(t, 250, item.level.ToString(), "");
            var pay = Action(t, "", 70, () => Run(() => TownServices.Raise(item, target - item.level)), true);
            var label = pay.GetComponentInChildren<UnityEngine.UI.Text>();
            void Show()
            {
                foreach (Transform c in rows) Destroy(c.gameObject);
                var next = JsonUtility.FromJson<Item>(JsonUtility.ToJson(item));
                ItemGen.SetLevel(next, target);
                ItemCard.Rows(rows, item, Inner, 0, 420, target > item.level ? next : null);
                int gold = TownServices.RaiseGold(item, target - item.level);
                to.text = target.ToString();
                label.text = $"Raise  {UiKit.Price(gold)}";
                pay.interactable = target > item.level && GameState.Gold >= gold;
            }
            InventoryUi.Slider(t, new Vector2(0, -730), 480, item.level, HeroProgress.Level, target, UiKit.Accent, true, v => { target = v; Show(); });
            Show();
        }

        /// <summary>"60 > 74": the item's level and what it will be. Returns the second number.</summary>
        static UnityEngine.UI.Text Levels(Transform t, float y, string now, string then)
        {
            var at = new Vector2(0.5f, 0);
            if (then == null) { UiKit.Text(t, now, 48, at, new Vector2(0, y), new Vector2(160, 60), color: UiKit.Muted); return null; }
            UiKit.Text(t, now, 48, at, new Vector2(-110, y), new Vector2(160, 60), color: UiKit.Muted);
            UiKit.Icon(t, UiKit.Skin("i_next"), at, new Vector2(0, y), 42);
            return UiKit.Text(t, then, 48, at, new Vector2(110, y), new Vector2(160, 60), color: UiKit.Teal);
        }
    }
}
