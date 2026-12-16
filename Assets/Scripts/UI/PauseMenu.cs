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
    /// Pause menu (Esc or the pause button): the game stops underneath. A grid of tiles in the manner of a
    /// Start screen: big Resume and Inventory, the two skill windows, a wide Crown Shop, world map, journal
    /// (what to do next, from the save), back to town (grey outside a level), settings, main menu.
    /// Journal and settings open as a page in place of the grid, with a Back button.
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
        GameObject grid, pageFrame;
        Text pageTitle;

        // Tile grid: 6 columns x 4 rows of 150-unit cells with 12-unit gaps (960 x 636).
        const float Cell = 150f, Gap = 12f;
        const int Cols = 6, Rows = 4;

        void Start()
        {
            // The main menu's skin (slate and teal crystal, Art/UI/Hollows) while the menu is built; the sprites
            // are taken at creation, so the folder goes back at once and windows opened from here keep their own.
            Build();
        }

        static readonly Color Slate = new(0.36f, 0.5f, 0.55f), Crystal = new(0.27f, 0.62f, 0.66f), DeepSlate = new(0.24f, 0.33f, 0.37f);
        static Color Teal => UiKit.Teal;

        void Build()
        {
            var root = UiKit.Canvas("Pause Canvas", 490);
            root.SetParent(transform, false);
            UiKit.Fill(root, "Dim", new Color(0.01f, 0.02f, 0.025f, 0.78f)).raycastTarget = true;
            UiKit.CloseButton(root, new Vector2(1, 1), new Vector2(-60, -50), Close);
            UiKit.Banner(root, "PAUSED", new Vector2(0.5f, 1), new Vector2(0, -70), 420);

            var g = UiKit.Rect(root, "Tiles", new Vector2(0.5f, 0.5f), new Vector2(0, -40),
                new Vector2(Cols * Cell + (Cols - 1) * Gap, Rows * Cell + (Rows - 1) * Gap));
            grid = g.gameObject;
            bool inLevel = FindAnyObjectByType<PrototypeBootstrap>() != null;
            int points = HeroProgress.FreePoints;
            var main = Story.Quests.CurrentMain();

            Tile(g, 0, 0, 2, 2, "Resume", UiKit.Skin("icon_play"), Crystal, Close);
            Tile(g, 2, 0, 2, 2, "Inventory", UiKit.Skin("icon_bag"), Slate,
                () => { Close(); InventoryUi.Open(); });
            Tile(g, 4, 0, 2, 1, "Passive Tree", UiKit.Skin("icon_book"), Slate,
                () => { Close(); SkillTreeUi.Open(); }, points > 0 ? $"{points} point{(points == 1 ? "" : "s")} to spend" : null);
            Tile(g, 4, 1, 2, 1, "Skills", IconFactory.Icon(Ability.Ultimate), Slate,
                () => { Close(); SkillsUi.Open(); });
            Tile(g, 0, 2, 4, 1, "Crown Shop", UiKit.Skin("i_crystal"), Crystal,
                () => { Close(); ShopUi.Open(); }, "Crystals, gold and relics");
            Tile(g, 4, 2, 2, 1, "World Map", UiKit.Skin("icon_map"), Slate,
                () => { Close(); WorldMapBootstrap.OpenOverlay(); },
                enabled: UnityEngine.SceneManagement.SceneManager.GetActiveScene().name != GameState.WorldMapScene);   // already there
            Tile(g, 0, 3, 2, 1, "Journal", UiKit.Skin("icon_scroll"), Slate, ShowJournal,
                main != null ? main.title : null);
            Tile(g, 2, 3, 1, 1, "To Town", UiKit.Skin("icon_town"), DeepSlate, ReturnToTown,
                enabled: inLevel && LastTown() != null);
            Tile(g, 3, 3, 1, 1, "Settings", UiKit.Skin("i_gear"), DeepSlate, ShowSettings);
            Tile(g, 4, 3, 2, 1, "Main Menu", UiKit.Skin("icon_door"), DeepSlate,
                () => { Close(); Time.timeScale = 1f; SceneTransition.Load(GameState.MainMenuScene); });

            // The page (journal or settings) takes the grid's place; Back returns to the tiles.
            var pf = UiKit.Frame(root, "Page", new Vector2(0.5f, 0.5f), new Vector2(0, -40), new Vector2(960, 800));
            pageFrame = pf.gameObject;
            var right = pf.transform;
            pageTitle = UiKit.Text(right, "", 32, new Vector2(0.5f, 1), new Vector2(0, -50), new Vector2(700, 48), color: Teal);
            pageTitle.font = UiKit.TitleFont;
            UiKit.Divider(right, new Vector2(0.5f, 1), new Vector2(0, -84), 800);
            page = UiKit.Rect(right, "Content", new Vector2(0.5f, 0.5f), new Vector2(0, 10), new Vector2(700, 600));
            UiKit.Button(right, "Back", new Vector2(0.5f, 0), new Vector2(0, 52), new Vector2(240, 60), ShowTiles, 32);
            ShowTiles();
        }

        /// <summary>
        /// One tile at grid cell (col, row), w x h cells: a tinted plate under a gold rim, the icon, the name
        /// and an optional live line under the name (free points, the current chapter).
        /// </summary>
        void Tile(Transform g, int col, int row, int w, int h, string label, Sprite icon, Color color,
            System.Action act, string info = null, bool enabled = true)
        {
            var size = new Vector2(w * Cell + (w - 1) * Gap, h * Cell + (h - 1) * Gap);
            var pos = new Vector2(col * (Cell + Gap) + size.x / 2, -(row * (Cell + Gap) + size.y / 2));
            var face = UiKit.Sliced(UiKit.Image(g, "Tile " + label, enabled ? color : new Color(0.2f, 0.25f, 0.27f),
                new Vector2(0, 1), pos, size), "tile_face_9s4");
            var btn = face.gameObject.AddComponent<Button>();
            btn.transition = Selectable.Transition.ColorTint;
            var cb = ColorBlock.defaultColorBlock;
            cb.normalColor = new Color(0.72f, 0.72f, 0.72f);   // the plate lights up to its full colour on hover
            cb.highlightedColor = Color.white;
            cb.selectedColor = cb.normalColor;
            cb.pressedColor = new Color(0.55f, 0.55f, 0.55f);
            cb.disabledColor = new Color(0.72f, 0.72f, 0.72f);
            cb.fadeDuration = 0.08f;
            btn.colors = cb;
            btn.interactable = enabled;
            btn.onClick.AddListener(() => act());
            var rim = UiKit.Fill(face.transform, "Rim", Color.white);
            UiKit.Sliced(rim, "tile_frame_9s4").raycastTarget = false;

            var ink = enabled ? Color.white : UiKit.Muted;
            // Big (2x2): icon in the middle, name bottom-left. Wide (4x1): icon on the left, name beside it.
            // Medium (2x1): icon top-left, name bottom-left over the full width. Small (1x1): icon, name under it.
            bool big = h >= 2, small = w == 1, wide = w >= 4 && h == 1;
            float iconSize = big ? 14 * 6 : 14 * 4;
            var iconPos = big ? new Vector2(0, 22) : small ? new Vector2(0, 16)
                : wide ? new Vector2(-size.x / 2 + 24 + iconSize / 2, 0)
                : new Vector2(-size.x / 2 + 20 + iconSize / 2, size.y / 2 - 14 - iconSize / 2);
            var ic = UiKit.Image(face.transform, "Icon", enabled ? Color.white : new Color(1, 1, 1, 0.35f),
                new Vector2(0.5f, 0.5f), iconPos, new Vector2(iconSize, iconSize), icon);
            ic.preserveAspect = true;
            ic.raycastTarget = false;

            Text name;
            if (small)
                name = UiKit.Text(face.transform, label, 16, new Vector2(0.5f, 0), new Vector2(0, 28), new Vector2(size.x - 16, 28), color: ink);
            else
            {
                float left = wide ? 24 + iconSize + 20 : 20;
                float boxW = size.x - left - 20;
                float y = wide ? size.y / 2 + (info != null ? 14 : 0) : info != null ? 60 : 36;
                name = UiKit.Text(face.transform, label, 32, new Vector2(0, 0), new Vector2(left + boxW / 2, y), new Vector2(boxW, 44),
                    TextAnchor.MiddleLeft, ink);
                if (info != null)
                {
                    var t = UiKit.Text(face.transform, info, 16, new Vector2(0, 0), new Vector2(left + boxW / 2, y - 34), new Vector2(boxW, 26),
                        TextAnchor.MiddleLeft, enabled ? Teal : UiKit.Muted);
                    t.horizontalOverflow = HorizontalWrapMode.Overflow;
                }
            }
            name.font = UiKit.TitleFont;
            // One size for every tile name (no best fit, which gave each tile its own size); CrispText still
            // shrinks a name that would not fit its box in a small window.
            name.horizontalOverflow = HorizontalWrapMode.Overflow;
        }

        void ShowTiles()
        {
            grid.SetActive(true);
            pageFrame.SetActive(false);
        }

        void ShowPage(string title)
        {
            grid.SetActive(false);
            pageFrame.SetActive(true);
            pageTitle.text = title;
            Clear();
        }

        void OnDestroy() { if (open == this) open = null; }

        void Clear()
        {
            foreach (Transform c in page) Destroy(c.gameObject);
        }

        // ---------------------------------------------------------------- journal

        void ShowJournal()
        {
            ShowPage("JOURNAL");
            float y = 270;
            var quests = Quests();
            float step = Mathf.Min(92f, 560f / Mathf.Max(1, quests.Count - 1));   // a long list closes up to stay inside the frame
            foreach (var (icon, title, detail, done) in quests)
            {
                UiKit.Image(page, "Icon", Color.white, new Vector2(0.5f, 0.5f), new Vector2(-320, y - 4), new Vector2(36, 36), UiKit.Skin(icon)).raycastTarget = false;
                UiKit.Text(page, title, 24, new Vector2(0.5f, 0.5f), new Vector2(30, y + 10), new Vector2(640, 32), TextAnchor.MiddleLeft,
                    done ? new Color(0.5f, 0.85f, 0.5f) : Teal).font = UiKit.TitleFont;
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
            ShowPage("SETTINGS");
            Row(0, "Volume", () => $"{Mathf.RoundToInt(GameSettings.Volume * 100)}%", () => GameSettings.Volume = GameSettings.Volume >= 0.99f ? 0f : GameSettings.Volume + 0.2f);
            Row(1, "Fullscreen", () => GameSettings.Fullscreen ? "On" : "Off", () => GameSettings.Fullscreen = !GameSettings.Fullscreen);
            Row(2, "Screen shake", () => GameSettings.ScreenShake ? "On" : "Off", () => GameSettings.ScreenShake = !GameSettings.ScreenShake);
            Row(3, "Damage numbers", () => GameSettings.DamageNumbers ? "On" : "Off", () => GameSettings.DamageNumbers = !GameSettings.DamageNumbers);
            // Per-slot filters live in the inventory's Auto-collect tab.
            Row(4, "Auto-collect", () => Inventory.AutoCollect ? "On" : "Off", () => Inventory.AutoCollect = !Inventory.AutoCollect);
            UiKit.Text(page, "Controls: A / D move, Space jump, Ctrl roll, S drop down, LMB / RMB / Shift / Q / R skills,\nE pick up, I inventory, K passives, U skills, M map, F1 help, Esc pause.", 18,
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
        static MapNode LastTown()
        {
            MapNode town = null;
            foreach (var n in WorldMapData.Nodes)
                if (n.kind == NodeKind.Town && WorldMapData.IsUnlocked(n)) town = n;
            return town;
        }

        static void ReturnToTown()
        {
            var town = LastTown();
            if (town == null) return;
            Close();
            Time.timeScale = 1f;
            GameState.CurrentStageId = town.id;
            SceneTransition.Load(town);
        }
    }
}
