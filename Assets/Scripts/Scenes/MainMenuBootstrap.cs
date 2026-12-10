using System;
using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Uncrowned.Scenes
{
    /// <summary>
    /// Title screen in the Weeping Hollows (1-2) as the game draws them: the location's parallax layers drifting, its
    /// drips, fog and fireflies, the hero idling on a pedestal of the zone's scenery on the right; the game's windows
    /// and buttons on the left, in the Hollows' colours (art: hollows_scenes.py menu_pedestal, menu_skin.py, menu_light.py).
    /// New Game takes a free save slot and leaves the others; Continue opens the save list (level, stage, Start).
    /// </summary>
    public class MainMenuBootstrap : MonoBehaviour
    {
        const string Prologue =
            "In the Kingdom of Etheraion, an old law says a child born with mismatched eyes\n" +
            "carries a curse upon the crown.\n\n" +
            "You were born a prince - with one eye violet, and one eye crimson.\n\n" +
            "They took your name, your title, your throne. Then they threw you into\n" +
            "the Abyss of Despair, where the kingdom buries what it fears.\n\n" +
            "No one has ever climbed out.\n\n" +
            "You will be the first. And when you reach the light,\n" +
            "every one of them will kneel - or fall.";

        const string Zone = "1-2";
        const float Zoom = 0.8f;    // the camera sees this much of the game's view: the hero reads bigger
        static readonly Color Teal = new(0.62f, 0.88f, 0.91f);

        readonly List<(Transform t, float x, float speed, float tile)> layers = new();
        SpriteRenderer hero;
        readonly Sprite[] idle = new Sprite[4];
        RectTransform root;
        GameObject menu, window;
        Transform windowBody;
        int pendingSlot = -1;

        void Start()
        {
            AudioListener.volume = GameSettings.Volume;
            BuildCave();

            UiKit.SkinFolder = "UI/Hollows/";   // the game's windows in the Hollows' slate and crystal (menu_skin.py)
            root = (RectTransform)UiKit.Canvas("Main Menu");
            // darker on the left, where the title and the buttons are read
            var shade = UiKit.Image(root, "Shade", new Color(1, 1, 1, 0.85f), new Vector2(0, 0.5f), new Vector2(560, 0), new Vector2(1120, 3000), ArtKit.Sprite("Menu/Light/fade"));
            shade.raycastTarget = false;

            // ---- title and buttons on the left
            menu = new GameObject("Menu", typeof(RectTransform));
            menu.transform.SetParent(root, false);
            Stretch(menu);
            var m = menu.transform;
            var title = UiKit.Text(m, "UNCROWNED", 118, new Vector2(0, 0.5f), new Vector2(480, 300), new Vector2(900, 160), color: Teal);
            title.font = UiKit.TitleFont;
            UiKit.Divider(m, new Vector2(0, 0.5f), new Vector2(480, 215), 600);
            UiKit.Text(m, "Cast into the Abyss for the colour of his eyes.\nHe will climb back - and take the crown.",
                25, new Vector2(0, 0.5f), new Vector2(480, 160), new Vector2(800, 80), color: UiKit.Muted);   // no synthetic italic: it smears the pixel face

            float y = 40;
            Btn(m, "New Game", new Vector2(480, y), NewGame, left: true);
            Btn(m, "Continue", new Vector2(480, y -= 104), ShowSaves, left: true).interactable = GameState.HasSave;
            Btn(m, "Settings", new Vector2(480, y -= 104), ShowSettings, left: true);
            Btn(m, "Quit", new Vector2(480, y -= 104), Quit, left: true);
            UiKit.Text(m, "prototype build", 18, new Vector2(1, 0), new Vector2(-120, 30), new Vector2(220, 30), color: new Color(1, 1, 1, 0.3f));

            // ---- one window for the save list, the prologue and the settings
            window = new GameObject("Window", typeof(RectTransform));
            window.transform.SetParent(root, false);
            Stretch(window);
            UiKit.Fill(window.transform, "Dim", new Color(0.01f, 0.02f, 0.025f, 0.78f));
            window.SetActive(false);
        }

        void OnDestroy() => UiKit.SkinFolder = UiKit.Hollows;

        /// <summary>
        /// The Weeping Hollows as the game builds them: the location's parallax layers, its road, pebbles and moss,
        /// the zone's drips, fog and fireflies; on the road a pedestal of the zone's scenery (hollows_scenes.py
        /// menu_pedestal) with the hero idling on top. The camera stands still and the layers drift past at their
        /// parallax speeds, as when the hero walks.
        /// </summary>
        void BuildCave()
        {
            var cam = Camera.main;
            if (cam == null) cam = new GameObject("Main Camera") { tag = "MainCamera" }.AddComponent<Camera>();
            LevelKit.SetupCamera(LevelKit.Abyss, null);
            Destroy(cam.GetComponent<CameraFollow>());
            LevelKit.EnsureGlobalLight();
            cam.orthographicSize = ArtKit.CameraSize * Zoom;
            float bottom = Arena.GroundY - ArtKit.GroundBelow;
            cam.transform.position = new Vector3(0, bottom + cam.orthographicSize, -10);

            string folder = Core.Levels.ZoneScenery.Folder(Zone, 1);
            var back = ArtKit.Backdrop(folder, cam);
            foreach (var p in back.GetComponentsInChildren<ParallaxLayer>())
            {
                layers.Add((p.transform, p.transform.position.x, 1f - p.factor, p.tileWidth));
                Destroy(p);
            }
            var level = LevelKit.LevelRoot();
            float half = cam.orthographicSize * cam.aspect + 4f;
            ArtKit.GroundStrip(level, folder + "/ground_tile", -half, half);
            GroundLife.Build(level, folder, -half, half, _ => Arena.GroundY, x => x < 2.5f || x > 6.5f, 12);
            Ambience.ForZone(Zone);

            // the pedestal stands on the road's far edge, like every scenery piece; its capstone's top is 2 px
            // under the sprite's top, and the hero's feet go there
            float px = cam.orthographicSize * cam.aspect * 0.45f;
            var ped = ArtKit.Place(level, "Backgrounds/Scenes/Hollows/menu_pedestal", new Vector2(px, Arena.GroundY + ArtKit.FarEdge), -28);
            Ambience.Pulse(level, (Vector2)ped.bounds.center + new Vector2(0, 0.1f), new Color(0.35f, 0.95f, 0.9f), 2.4f, 0.5f);
            for (int i = 0; i < idle.Length; i++) idle[i] = ArtKit.Sprite("Hero/knight_idle" + i);
            float top = ped.bounds.max.y - 2f / ArtKit.PPU;
            hero = ArtKit.Place(level, "Hero/knight_idle0", new Vector2(px, top), 5, new Vector2(54, 56));
            hero.flipX = true;   // he looks left, toward the buttons
            // pale light from the cave's roof, fading out on the capstone
            var shaft = ArtKit.Place(level, "Menu/Light/shaft", new Vector2(px, top - 0.6f), -29);
            shaft.transform.localScale = new Vector3(0.5f, 0.55f, 1);
        }

        void Update()
        {
            float t = Time.time;
            foreach (var (tr, x0, speed, tile) in layers)
            {
                float x = x0 - t * 0.35f * speed;
                if (tile > 0) x = x0 + Mathf.Repeat(x - x0 + tile / 2f, tile) - tile / 2f;
                tr.position = new Vector3(x, tr.position.y, tr.position.z);
            }
            hero.sprite = idle[(int)(t / 0.18f) % idle.Length];
            if (window.activeSelf && Keyboard.current != null && Keyboard.current.escapeKey.wasPressedThisFrame) CloseWindow();
        }

        // ---------------------------------------------------------------- pieces

        /// <summary>The game's button (UiKit.Button) in the Hollows skin; the label slides and lights up on hover.</summary>
        static Button Btn(Transform parent, string label, Vector2 pos, Action onClick, bool small = false, bool left = false)
        {
            var size = small ? new Vector2(240, 64) : new Vector2(440, 84);
            var b = UiKit.Button(parent, label, new Vector2(left ? 0 : 0.5f, 0.5f), pos, size, onClick, small ? 24 : 32);
            var t = b.GetComponentInChildren<Text>();
            t.font = UiKit.TitleFont;
            t.resizeTextForBestFit = true;
            t.resizeTextMaxSize = t.fontSize;
            t.resizeTextMinSize = 16;
            b.gameObject.AddComponent<SlabHover>().Init(b, t);
            return b;
        }

        Transform OpenWindow(string heading, Vector2 size)
        {
            if (windowBody != null) Destroy(windowBody.gameObject);
            window.SetActive(true);
            menu.SetActive(false);
            var p = UiKit.Frame(window.transform, "Window", new Vector2(0.5f, 0.5f), Vector2.zero, size).transform;
            windowBody = p;
            UiKit.Banner(p, heading, new Vector2(0.5f, 1), new Vector2(0, 0), Mathf.Min(620, size.x - 120)).color = Teal;
            UiKit.CloseButton(p, new Vector2(1, 1), new Vector2(-56, -56), CloseWindow).GetComponentInChildren<Text>().color = Teal;
            return p;
        }

        void CloseWindow()
        {
            if (windowBody != null) Destroy(windowBody.gameObject);
            window.SetActive(false);
            menu.SetActive(true);
        }

        // ---------------------------------------------------------------- new game

        void NewGame()
        {
            int slot = SaveSlots.FirstFree();
            if (slot < 0) { ShowSaves(full: true); return; }
            pendingSlot = slot;
            var p = OpenWindow("THE EXILE", new Vector2(1320, 860));
            UiKit.Text(p, Prologue, 28, new Vector2(0.5f, 0.5f), new Vector2(0, 40), new Vector2(1180, 560), color: new Color(0.86f, 0.88f, 0.95f));
            Btn(p, "Begin the climb", new Vector2(150, -340), Begin);
            Btn(p, "Back", new Vector2(-260, -340), CloseWindow, small: true);
        }

        void Begin()
        {
            GameState.NewGame(pendingSlot);
            SceneTransition.Load(GameState.WorldMapScene);
        }

        // ---------------------------------------------------------------- saves

        int confirmDelete = -1;

        void ShowSaves() => ShowSaves(false);

        void ShowSaves(bool full)
        {
            var p = OpenWindow(full ? "ALL SLOTS TAKEN" : "CONTINUE", new Vector2(1100, 940));
            if (full)
                UiKit.Text(p, "Delete a save to start a new game.", 22, new Vector2(0.5f, 1), new Vector2(0, -136), new Vector2(800, 30), color: UiKit.Muted);
            for (int i = 0; i < SaveSlots.Count; i++)
            {
                int slot = i;
                var info = SaveSlots.Read(slot);
                float y = 230 - i * 130;
                var card = UiKit.Inset(p, "Save " + slot, new Vector2(0.5f, 0.5f), new Vector2(-110, y), new Vector2(720, 114));
                card.color = info.used ? Color.white : new Color(1, 1, 1, 0.55f);
                var ct = card.transform;
                if (!info.used)
                {
                    UiKit.Text(ct, $"Slot {slot + 1}  -  empty", 24, new Vector2(0, 0.5f), new Vector2(360, 0), new Vector2(580, 40), TextAnchor.MiddleLeft, new Color(1, 1, 1, 0.35f));
                    continue;
                }
                // the level on the medallion; the stage on the first line, where he is and his gold under it,
                // when he was last played at the bottom
                UiKit.Sliced(UiKit.Image(ct, "Medal", Color.white, new Vector2(0, 0.5f), new Vector2(60, 0), new Vector2(92, 92)), "panel_9s8").raycastTarget = false;
                var lv = UiKit.Text(ct, info.level.ToString(), 32, new Vector2(0, 0.5f), new Vector2(60, 8), new Vector2(84, 44), color: Color.white);
                lv.font = UiKit.TitleFont;
                lv.resizeTextForBestFit = true;
                lv.resizeTextMaxSize = 32;
                UiKit.Text(ct, "LVL", 22, new Vector2(0, 0.5f), new Vector2(60, -24), new Vector2(70, 22), color: Teal);
                var name = UiKit.Text(ct, StageName(info.stage), 44, new Vector2(0, 0.5f), new Vector2(420, 26), new Vector2(590, 48), TextAnchor.MiddleLeft, Teal);
                name.font = UiKit.TitleFont;
                name.resizeTextForBestFit = true;
                name.resizeTextMaxSize = 44;
                // under the stage, a cell for each fact: where he is, his gold, when he was last played
                Cell(ct, 125, 152, "icon_map", $"{info.location} / {WorldMapData.LocationsPerZone}", UiKit.Muted);
                Cell(ct, 285, 130, "i_gold", UiKit.Num(info.gold), UiKit.Gold);
                if (info.played.HasValue)
                    Cell(ct, 423, 290, "i_cooldown", info.played.Value.ToString("dd.MM.yyyy HH:mm"), new Color(0.78f, 0.84f, 0.85f));

                Btn(p, "Start", new Vector2(370, y + 28), () => Play(slot), small: true).GetComponent<RectTransform>().sizeDelta = new Vector2(180, 50);
                var del = Btn(p, confirmDelete == slot ? "Sure?" : "Delete", new Vector2(370, y - 28), () =>
                {
                    if (confirmDelete != slot) { confirmDelete = slot; ShowSaves(full); return; }
                    confirmDelete = -1;
                    SaveSlots.Delete(slot);
                    if (!GameState.HasSave && !full) { CloseWindow(); RefreshContinue(); return; }
                    ShowSaves(full);
                }, small: true);
                del.GetComponent<RectTransform>().sizeDelta = new Vector2(180, 50);
            }
            Btn(p, "Back", new Vector2(0, -410), () => { confirmDelete = -1; CloseWindow(); RefreshContinue(); }, small: true);
        }

        /// <summary>A recessed cell on a save card from x (card units from its left edge), an icon and a value.</summary>
        static void Cell(Transform card, float x, float width, string icon, string value, Color color)
        {
            const float y = -27, h = 50;
            var c = UiKit.Inset(card, "Cell " + icon, new Vector2(0, 0.5f), new Vector2(x + width / 2f, y), new Vector2(width, h));
            c.raycastTarget = false;
            var i = UiKit.Image(c.transform, "Icon", Color.white, new Vector2(0, 0.5f), new Vector2(22, 0), new Vector2(28, 28), UiKit.Skin(icon));
            i.preserveAspect = true;
            i.raycastTarget = false;
            var t = UiKit.Text(c.transform, value, 24, new Vector2(0, 0.5f), new Vector2(44 + (width - 52) / 2f, 1), new Vector2(width - 52, h), TextAnchor.MiddleLeft, color);
            t.horizontalOverflow = HorizontalWrapMode.Overflow;   // a date never breaks over two lines
        }

        void RefreshContinue()
        {
            var b = menu.transform.Find("Button Continue");
            if (b != null) b.GetComponent<Button>().interactable = GameState.HasSave;
        }

        /// <summary>"1-3  Chasm of Echoes" -> "1-3 · Chasm of Echoes".</summary>
        static string StageName(string title)
        {
            if (string.IsNullOrEmpty(title)) return "";
            int s = title.IndexOf("  ", StringComparison.Ordinal);
            return s > 0 ? title.Substring(0, s) + "  ·  " + title.Substring(s + 2) : title;
        }

        static void Play(int slot)
        {
            SaveSlots.Select(slot);
            SceneTransition.Load(GameState.WorldMapScene);
        }

        // ---------------------------------------------------------------- settings

        void ShowSettings()
        {
            var p = OpenWindow("SETTINGS", new Vector2(900, 720));
            Row(p, 0, "Volume", () => $"{Mathf.RoundToInt(GameSettings.Volume * 100)}%", () => GameSettings.Volume = GameSettings.Volume >= 0.99f ? 0f : GameSettings.Volume + 0.2f);
            Row(p, 1, "Fullscreen", () => GameSettings.Fullscreen ? "On" : "Off", () => GameSettings.Fullscreen = !GameSettings.Fullscreen);
            Row(p, 2, "Screen shake", () => GameSettings.ScreenShake ? "On" : "Off", () => GameSettings.ScreenShake = !GameSettings.ScreenShake);
            Row(p, 3, "Damage numbers", () => GameSettings.DamageNumbers ? "On" : "Off", () => GameSettings.DamageNumbers = !GameSettings.DamageNumbers);
            Btn(p, "Back", new Vector2(0, -280), CloseWindow, small: true);
        }

        static void Row(Transform p, int i, string label, Func<string> value, Action change)
        {
            float y = 170 - i * 100;
            UiKit.Text(p, label, 28, new Vector2(0.5f, 0.5f), new Vector2(-150, y), new Vector2(380, 44), TextAnchor.MiddleLeft);
            Text valueText = null;
            var b = Btn(p, value(), new Vector2(200, y), () =>
            {
                change();
                PlayerPrefs.Save();
                valueText.text = value();
            }, small: true);
            valueText = b.transform.GetComponentInChildren<Text>();
        }

        // ---------------------------------------------------------------- leaving

        static void Quit()
        {
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }

        static void Stretch(GameObject go)
        {
            var rt = (RectTransform)go.transform;
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = rt.offsetMax = Vector2.zero;
        }
    }

    /// <summary>The slab's label slides right and turns echo-white under the cursor.</summary>
    public class SlabHover : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler
    {
        Button button;
        Text label;
        Vector2 home;
        bool over;

        public void Init(Button b, Text t)
        {
            button = b;
            label = t;
            home = t.rectTransform.anchoredPosition;
        }

        public void OnPointerEnter(PointerEventData e) => over = button.interactable;
        public void OnPointerExit(PointerEventData e) => over = false;

        void Update()
        {
            if (label == null) return;
            var to = home + (over ? new Vector2(8, 0) : Vector2.zero);
            label.rectTransform.anchoredPosition = Vector2.Lerp(label.rectTransform.anchoredPosition, to, 1 - Mathf.Exp(-14 * Time.unscaledDeltaTime));
            label.color = !button.interactable ? new Color(0.6f, 0.65f, 0.66f, 0.5f) : over ? Color.white : new Color(0.72f, 0.93f, 0.93f);
        }

        void OnDisable() => over = false;
    }

    /// <summary>Camera for UI-only scenes.</summary>
    public static class MenuCamera
    {
        public static Camera Setup(Color background)
        {
            var cam = Camera.main;
            if (cam == null)
            {
                var go = new GameObject("Main Camera") { tag = "MainCamera" };
                cam = go.AddComponent<Camera>();
            }
            cam.orthographic = true;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = background;
            return cam;
        }
    }
}
