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
        protected override Tab[] Tabs => new[] { Tab.Bag };
        protected override string BagHint => "Click an item to put it on the anvil.";

        int target;      // the level the slider stands at...
        Item targetOf;   // ...for this item

        protected override void BuildLeft(Transform t)
        {
            if (item == null)
            {
                Title(t, "ANVIL");
                Hint(t, "Pick a piece of gear:\nworn - in the middle,\nin the bag - on the right.\n\nThe smith raises its level up to yours,\nand its stats with it.\nEvery level costs more than the last.");
                return;
            }
            ItemHeader(t, item);
            Stats(t, item, -222, 380);
            int room = TownServices.RaiseRoom(item);
            if (room == 0)
            {
                Note(t, "<color=#eed878>It is as high as you are.</color>\n<color=#94aab4>Come back when you have grown.</color>");
                return;
            }
            // The slider keeps its place while the window redraws, until another item or a raise.
            if (targetOf != item || target <= item.level || target > HeroProgress.Level) target = item.level + 1;
            targetOf = item;
            var price = Note(t, "", 330);
            price.fontSize = 24;
            UiKit.Text(t, item.level.ToString(), 22, new Vector2(0, 1), new Vector2(50, -640), new Vector2(60, 30), color: UiKit.Muted);
            UiKit.Text(t, HeroProgress.Level.ToString(), 22, new Vector2(1, 1), new Vector2(-50, -640), new Vector2(60, 30), color: UiKit.Muted);
            var pay = Action(t, "", 0, () => Run(() => TownServices.Raise(item, target - item.level)), true, 420);
            var label = pay.GetComponentInChildren<Text>();
            void Show()
            {
                int gold = TownServices.RaiseGold(item, target - item.level);
                price.text = target > item.level ? $"Level {item.level} -> <color=#eed878>{target}</color>" : $"Level {item.level}";
                label.text = target > item.level ? $"Raise for {gold:N0} ¤" : "Pick a level";
                pay.interactable = target > item.level && GameState.Gold >= gold;
            }
            InventoryUi.Slider(t, new Vector2(0, -640), 420, item.level, HeroProgress.Level, target, UiKit.Accent, true, v => { target = v; Show(); });
            Show();
        }
    }
}
