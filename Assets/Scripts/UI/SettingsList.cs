using System;
using Uncrowned.Core;
using Uncrowned.Items;
using Uncrowned.Player;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>The settings rows (pause menu, main menu) and the picture of the keys (settings, F1 in a fight).</summary>
    public static class SettingsList
    {
        /// <summary>Volume as a slider and the switches, one under another from y (the panel's middle is 0).</summary>
        public static void Build(Transform t, float y)
        {
            Label(t, "Volume", y);
            InventoryUi.Slider(t, new Vector2(180, y), 280, 0, 10, Mathf.RoundToInt(GameSettings.Volume * 10), UiKit.Accent, true, v => { GameSettings.Volume = v / 10f; PlayerPrefs.Save(); }, new Vector2(0.5f, 0.5f));
            Switch(t, "Fullscreen", y - 84, () => GameSettings.Fullscreen, v => GameSettings.Fullscreen = v);
            Switch(t, "Screen shake", y - 168, () => GameSettings.ScreenShake, v => GameSettings.ScreenShake = v);
            Switch(t, "Damage numbers", y - 252, () => GameSettings.DamageNumbers, v => GameSettings.DamageNumbers = v);
        }

        static void Label(Transform t, string what, float y) =>
            UiKit.Text(t, what, 32, new Vector2(0.5f, 0.5f), new Vector2(-170, y), new Vector2(340, 48), TextAnchor.MiddleLeft);

        static void Switch(Transform t, string what, float y, Func<bool> get, Action<bool> set)
        {
            Label(t, what, y);
            var box = UiKit.Sliced(UiKit.Image(t, "Switch", new Color(0.5f, 0.64f, 0.68f), new Vector2(0.5f, 0.5f), new Vector2(180, y), new Vector2(64, 64)), "slot_9s4");
            var tick = UiKit.Icon(box.transform, UiKit.Skin("i_check"), new Vector2(0.5f, 0.5f), Vector2.zero, 42).gameObject;
            tick.SetActive(get());
            ItemCard.Clickable(box, () => { set(!get()); tick.SetActive(get()); PlayerPrefs.Save(); });
        }

        /// <summary>Every key beside the picture of what it does, in rows of five around the middle of t.</summary>
        public static void Keys(Transform t, float y)
        {
            (string key, Sprite what, string tip)[] keys =
            {
                ("A", UiKit.Skin("i_next"), "Left"), ("D", UiKit.Skin("i_next"), "Right"), ("Space", UiKit.Skin("i_up"), "Jump"),
                ("S", UiKit.Skin("i_drop"), "Drop down"), ("E", UiKit.Skin("i_chest"), "Pick up, open, talk"),
                ("LMB", IconFactory.Icon(Ability.Combo), "Sword Chain"), ("RMB", IconFactory.Icon(Ability.WideSwing), "Sweeping Arc"),
                ("Shift", IconFactory.Icon(Ability.Dash), "Dash"), ("Q", IconFactory.Icon(Ability.WarCry), "War Cry"),
                ("R", IconFactory.Icon(Ability.Ultimate), "Crown's Judgement"), ("Ctrl", IconFactory.Roll, "Roll"),
                ("1", UiKit.Skin("p_heal"), "Health potion"), ("2", UiKit.Skin("p_mana"), "Mana potion"),
                ("I", UiKit.Skin("icon_bag"), "Inventory"), ("K", UiKit.Skin("icon_tree"), "Passive skills"),
                ("U", UiKit.Skin("icon_book"), "Active skills"), ("M", UiKit.Skin("icon_map"), "World map"),
            };
            var mid = new Vector2(0.5f, 0.5f);
            for (int i = 0; i < keys.Length; i++)
            {
                var at = new Vector2(-300 + i % 5 * 136, y - i / 5 * 58);
                KeyIcons.Place(t, keys[i].key, mid, at);
                var what = UiKit.Icon(t, keys[i].what, mid, at + new Vector2(62, 0), 42);
                if (keys[i].key == "A") what.rectTransform.localScale = new Vector3(-1, 1, 1);
                Tip.On(what.gameObject, keys[i].tip);
            }
        }
    }
}
