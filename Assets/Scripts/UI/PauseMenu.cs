using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.Items;
using Uncrowned.Player;
using Uncrowned.Scenes;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>Player settings, saved in PlayerPrefs.</summary>
    public static class GameSettings
    {
        public static float Volume
        {
            get => PlayerPrefs.GetFloat("uncrowned.volume", 0.8f);
            set { PlayerPrefs.SetFloat("uncrowned.volume", Mathf.Clamp01(value)); AudioListener.volume = Mathf.Clamp01(value); }
        }
        public static bool ScreenShake
        {
            get => PlayerPrefs.GetInt("uncrowned.shake", 1) == 1;
            set => PlayerPrefs.SetInt("uncrowned.shake", value ? 1 : 0);
        }
        public static bool DamageNumbers
        {
            get => PlayerPrefs.GetInt("uncrowned.numbers", 1) == 1;
            set => PlayerPrefs.SetInt("uncrowned.numbers", value ? 1 : 0);
        }
        public static bool Fullscreen
        {
            get => Screen.fullScreen;
            set => Screen.fullScreen = value;
        }
    }

    /// <summary>
    /// Pause menu (Esc or the pause button): the game stops underneath. Resume, inventory, skills, world map,
    /// journal (what to do next, from the save), settings, back to town, main menu.
    /// </summary>
    public class PauseMenu : MonoBehaviour
    {
        static PauseMenu open;
        public static bool IsOpen => open != null;
        public static void Toggle() { if (open != null) Close(); else Open(); }

        public static void Open()
        {
            if (open != null) return;
            InventoryUi.Close();
            SkillTreeUi.Close();
            SkillsUi.Close();
            open = new GameObject("Pause Menu").AddComponent<PauseMenu>();
        }

        public static void Close()
        {
            if (open != null) Destroy(open.gameObject);
            open = null;
        }

        Transform page;
        Text pageTitle;

        void Start()
        {
            var root = UiKit.Canvas("Pause Canvas", 490);
            root.SetParent(transform, false);
            UiKit.Fill(root, "Dim", new Color(0.02f, 0.01f, 0.04f, 0.78f)).raycastTarget = true;
            UiKit.CloseButton(root, new Vector2(1, 1), new Vector2(-60, -50), Close);
            UiKit.Banner(root, "PAUSED", new Vector2(0.5f, 1), new Vector2(0, -70), 420);

            // Left: the menu.
            var menu = UiKit.Frame(root, "Menu", new Vector2(0.5f, 0.5f), new Vector2(-380, -40), new Vector2(380, 760)).transform;
            bool inLevel = FindAnyObjectByType<PrototypeBootstrap>() != null;
            var items = new List<(string, System.Action)>
            {
                ("Resume (Esc)", Close),
                ("Inventory (I)", () => { Close(); InventoryUi.Open(); }),
                ("Passives (K)", () => { Close(); SkillTreeUi.Open(); }),
                ("Skills (U)", () => { Close(); SkillsUi.Open(); }),
                ("Crown Shop", () => { Close(); ShopUi.Open(); }),
                ("World map (M)", () => { Close(); WorldMapBootstrap.OpenOverlay(); }),
                ("Journal", ShowJournal),
                ("Settings", ShowSettings),
            };
            if (inLevel) items.Add(("Return to town", ReturnToTown));
            items.Add(("Main menu", () => { Close(); Time.timeScale = 1f; SceneTransition.Load(GameState.MainMenuScene); }));
            for (int i = 0; i < items.Count; i++)
            {
                var (label, act) = items[i];
                UiKit.Button(menu, label, new Vector2(0.5f, 1), new Vector2(0, -66 - i * 70), new Vector2(300, 58), act, 23);
            }

            // Right: the page (journal or settings).
            var right = UiKit.Frame(root, "Page", new Vector2(0.5f, 0.5f), new Vector2(240, -40), new Vector2(760, 760)).transform;
            pageTitle = UiKit.Text(right, "", 30, new Vector2(0.5f, 1), new Vector2(0, -50), new Vector2(700, 44), color: UiKit.Gold);
            pageTitle.font = UiKit.TitleFont;
            UiKit.Divider(right, new Vector2(0.5f, 1), new Vector2(0, -84), 640);
            page = UiKit.Rect(right, "Content", new Vector2(0.5f, 0.5f), new Vector2(0, -40), new Vector2(700, 640));
            ShowJournal();
        }

        void OnDestroy() { if (open == this) open = null; }

        void Clear()
        {
            foreach (Transform c in page) Destroy(c.gameObject);
        }

        // ---------------------------------------------------------------- journal

        void ShowJournal()
        {
            Clear();
            pageTitle.text = "JOURNAL";
            float y = 270;
            var quests = Quests();
            float step = Mathf.Min(92f, 560f / Mathf.Max(1, quests.Count - 1));   // a long list closes up to stay inside the frame
            foreach (var (icon, title, detail, done) in quests)
            {
                UiKit.Image(page, "Icon", Color.white, new Vector2(0.5f, 0.5f), new Vector2(-320, y - 4), new Vector2(36, 36), UiKit.Skin(icon)).raycastTarget = false;
                UiKit.Text(page, title, 24, new Vector2(0.5f, 0.5f), new Vector2(30, y + 10), new Vector2(640, 32), TextAnchor.MiddleLeft,
                    done ? new Color(0.5f, 0.85f, 0.5f) : UiKit.Gold).font = UiKit.TitleFont;
                UiKit.Text(page, detail, 19, new Vector2(0.5f, 0.5f), new Vector2(30, y - 20), new Vector2(640, 28), TextAnchor.MiddleLeft, UiKit.Muted);
                y -= step;
            }
        }

        /// <summary>What to do next, read from the save: the story goal, the current zone, the hero.</summary>
        static List<(string icon, string title, string detail, bool done)> Quests()
        {
            var q = new List<(string, string, string, bool)>();
            // Quests from the town elders (Story/Quests.cs): ready ones, then active, then the next chapter to take.
            foreach (var st in new[] { Story.QuestState.Ready, Story.QuestState.Active })
                foreach (var quest in Story.Quests.All)
                    if (Story.Quests.State(quest) == st)
                        q.Add((quest.main ? "i_skull" : "i_chest", (quest.main ? "" : "Bounty: ") + quest.title,
                            st == Story.QuestState.Ready ? $"Done - return to {Story.Quests.GiverTitle(quest)}"
                                : $"{quest.Goal}" + (Story.Quests.Need(quest) > 1 ? $"  |  {Story.Quests.Count(quest)} / {Story.Quests.Need(quest)}" : ""),
                            st == Story.QuestState.Ready));
            var main = Story.Quests.CurrentMain();
            if (main == null) q.Add(("i_xp", "The Road Back - complete", "The crown is yours. Farm higher difficulties for better gear.", true));
            else if (Story.Quests.State(main) == Story.QuestState.Available)
                q.Add(("i_skull", "Next chapter: " + main.title, $"Talk to {Story.Quests.GiverTitle(main)}", false));
            int lvl = HeroProgress.Level;
            int goal = Mathf.Min(HeroProgress.MaxLevel, (lvl / 5 + 1) * 5);
            q.Add(("i_xp", $"Grow stronger: reach level {goal}", $"Level {lvl}  |  XP {HeroProgress.Xp} / {HeroProgress.XpToNext}", false));
            if (HeroProgress.FreePoints > 0)
                q.Add(("i_crit", "Unspent skill points: " + HeroProgress.FreePoints, "Open the skill tree (K) and learn new passives.", false));
            if (q.Count > 6) q.RemoveRange(6, q.Count - 6);
            int worn = 0;
            foreach (var _ in Inventory.AllEquipped) worn++;
            q.Add(("i_armor", $"Gear up: {worn} / 7 slots worn", "Monsters, chests and bosses drop gear; wear it in the inventory (I).", worn == 7));
            q.Add(("i_crystal", $"Abyss crystals: {GameState.Crystals}", "Kept for the Enchanter. Elites, bosses and hidden caches drop them.", false));
            return q;
        }

        // ---------------------------------------------------------------- settings

        void ShowSettings()
        {
            Clear();
            pageTitle.text = "SETTINGS";
            Row(0, "Volume", () => $"{Mathf.RoundToInt(GameSettings.Volume * 100)}%", () => GameSettings.Volume = GameSettings.Volume >= 0.99f ? 0f : GameSettings.Volume + 0.2f);
            Row(1, "Fullscreen", () => GameSettings.Fullscreen ? "On" : "Off", () => GameSettings.Fullscreen = !GameSettings.Fullscreen);
            Row(2, "Screen shake", () => GameSettings.ScreenShake ? "On" : "Off", () => GameSettings.ScreenShake = !GameSettings.ScreenShake);
            Row(3, "Damage numbers", () => GameSettings.DamageNumbers ? "On" : "Off", () => GameSettings.DamageNumbers = !GameSettings.DamageNumbers);
            // Per-slot filters live in the inventory's Auto-collect tab.
            Row(4, "Auto-collect", () => Inventory.AutoCollect ? "On" : "Off", () => Inventory.AutoCollect = !Inventory.AutoCollect);
            UiKit.Text(page, "Controls: A / D move, Space jump, S drop down, LMB / RMB / Shift / Q / R skills,\nE pick up, I inventory, K skills, M map, F1 help, Esc pause.", 18,
                new Vector2(0.5f, 0.5f), new Vector2(0, -230), new Vector2(660, 60), color: UiKit.Muted);
        }

        void Row(int i, string label, System.Func<string> value, System.Action change)
        {
            float y = 240 - i * 86;
            UiKit.Text(page, label, 24, new Vector2(0.5f, 0.5f), new Vector2(-170, y), new Vector2(320, 40), TextAnchor.MiddleLeft);
            Text valueText = null;
            var b = UiKit.Button(page, value(), new Vector2(0.5f, 0.5f), new Vector2(190, y), new Vector2(260, 60), () =>
            {
                change();
                PlayerPrefs.Save();
                valueText.text = value();
            }, 22);
            valueText = b.GetComponentInChildren<Text>();
        }

        // ---------------------------------------------------------------- leaving

        /// <summary>The furthest town already open: where the hero walks back to rest and sell.</summary>
        static void ReturnToTown()
        {
            MapNode town = null;
            foreach (var n in WorldMapData.Nodes)
                if (n.kind == NodeKind.Town && WorldMapData.IsUnlocked(n)) town = n;
            if (town == null) return;
            Close();
            Time.timeScale = 1f;
            GameState.CurrentStageId = town.id;
            SceneTransition.Load(town);
        }
    }
}
