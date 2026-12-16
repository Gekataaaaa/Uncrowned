using System;
using Uncrowned.Core;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>Small helpers to build uGUI screens in code (menus, map, town prompts).</summary>
    public static class UiKit
    {
        /// <summary>
        /// A big number the Darkrise way: up to 9,999 in full, then 12.3K / 456K, 1.25M / 12.5M, 1.25B.
        /// </summary>
        public static string Num(float v)
        {
            float a = Mathf.Abs(v);
            string sign = v < 0 ? "-" : "";
            if (a < 10000f) return sign + a.ToString("#,0", System.Globalization.CultureInfo.InvariantCulture);
            if (a < 1e6f) return sign + (a / 1e3f).ToString(a < 1e5f ? "0.#" : "0", System.Globalization.CultureInfo.InvariantCulture) + "K";
            if (a < 1e9f) return sign + (a / 1e6f).ToString(a < 1e7f ? "0.##" : a < 1e8f ? "0.#" : "0", System.Globalization.CultureInfo.InvariantCulture) + "M";
            return sign + (a / 1e9f).ToString("0.##", System.Globalization.CultureInfo.InvariantCulture) + "B";
        }

        /// <summary>
        /// HUD numbers (health, mana, gold, cooldowns, counts): bigger, bold, with a dark outline so they read
        /// over any bar colour or background.
        /// </summary>
        public static Text Numeric(Text t, int size)
        {
            t.font = Font;
            t.fontSize = size;
            t.fontStyle = FontStyle.Normal;   // a pixel face: synthetic bold smears it, the outline does the work
            t.horizontalOverflow = HorizontalWrapMode.Overflow;
            t.verticalOverflow = VerticalWrapMode.Overflow;
            var o = t.gameObject.AddComponent<Outline>();
            o.effectColor = new Color(0.02f, 0.01f, 0.03f, 0.95f);
            o.effectDistance = new Vector2(2f, -2f);
            return t;
        }

        static Font font;
        /// <summary>
        /// The game's one face, everywhere: Alagard (pixel medieval, by Hewett Tsoi - credit in Fonts/alagard_CREDIT.txt).
        /// It has ASCII only; its importer falls back to system fonts for the rest. Else rpg_body, a system serif,
        /// Unity's default.
        /// </summary>
        public static Font Font
        {
            get
            {
                if (font != null) return font;
                font = Resources.Load<Font>("Fonts/alagard") ?? LoadFont("Fonts/rpg_body");
                // The glyphs are rastered without smoothing (the importer's Hinted Raster); sampling the atlas
                // bilinear would still blur them, so point, and again each time Unity rebuilds the atlas.
                Crisp(font);
                UnityEngine.Font.textureRebuilt -= Crisp;
                UnityEngine.Font.textureRebuilt += Crisp;
                return font;
            }
        }

        static void Crisp(Font f)
        {
            if (f != null && f == font && f.material != null && f.material.mainTexture != null) f.material.mainTexture.filterMode = FilterMode.Point;
        }
        /// <summary>Titles and buttons use the same face (the player asked for one font everywhere).</summary>
        public static Font TitleFont => titleFont ??= Font;
        static Font titleFont;

        static Font LoadFont(string resource)
        {
            var f = Resources.Load<Font>(resource);
            if (f != null) return f;
            foreach (var name in new[] { "Palatino Linotype", "Book Antiqua", "Constantia", "Georgia" })
                foreach (var installed in UnityEngine.Font.GetOSInstalledFontNames())
                    if (installed == name) return UnityEngine.Font.CreateDynamicFontFromOSFont(name, 32);
            return Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
        }

        // ---------------------------------------------------------------- skin (Resources/Art/UI, Tools/ArtGen/ui_skin.py)

        /// <summary>Screen units per art pixel of the skin: 4 (on the 1920x1080 reference canvas).</summary>
        public const float UiPixel = 4f;
        public static Sprite Skin(string name) =>
            SkinFolder != null && ArtKit.Sprite(SkinFolder + name, warnIfMissing: false) is { } own ? own : ArtKit.Sprite("UI/" + name);

        /// <summary>The slate-and-teal skin of the Weeping Hollows (Tools/ArtGen/menu_skin.py): the whole game's UI.</summary>
        public const string Hollows = "UI/Hollows/";

        /// <summary>
        /// Folder of the skin in use: a piece found there wins, any other comes from the game's own gold-and-violet
        /// skin in UI/. Null is that original skin.
        /// </summary>
        public static string SkinFolder = Hollows;

        /// <summary>Makes an image a 9-sliced skin piece drawn at UiPixel units per art pixel.</summary>
        public static Image Sliced(Image img, string skin)
        {
            img.sprite = Skin(skin);
            img.type = UnityEngine.UI.Image.Type.Sliced;
            img.pixelsPerUnitMultiplier = 100f / (ArtKit.PPU * UiPixel);
            return img;
        }

        /// <summary>Dark pill with half-circle ends (badges, purses), scaled to its height.</summary>
        public static Image Pill(Transform parent, Vector2 anchor, Vector2 pos, Vector2 size)
        {
            var img = Image(parent, "Pill", Color.white, anchor, pos, size, Skin("pill_9s7"));
            img.type = UnityEngine.UI.Image.Type.Sliced;
            img.pixelsPerUnitMultiplier = 100f / (ArtKit.PPU * Mathf.Max(2f, size.y / 16f));
            img.raycastTarget = false;
            return img;
        }

        /// <summary>Makes an image run from edge to edge of its parent, however wide the screen is.</summary>
        public static void Wide(Image img)
        {
            var rt = img.rectTransform;
            rt.anchorMin = new Vector2(0, rt.anchorMin.y);
            rt.anchorMax = new Vector2(1, rt.anchorMax.y);
            rt.sizeDelta = new Vector2(0, rt.sizeDelta.y);
        }

        /// <summary>A window: dark stone with a gold trim and corner studs.</summary>
        public static Image Frame(Transform parent, string name, Vector2 anchor, Vector2 pos, Vector2 size) =>
            Sliced(Image(parent, name, Color.white, anchor, pos, size), "panel_9s8");

        /// <summary>A recessed area inside a window.</summary>
        public static Image Inset(Transform parent, string name, Vector2 anchor, Vector2 pos, Vector2 size) =>
            Sliced(Image(parent, name, Color.white, anchor, pos, size), "inset_9s4");

        /// <summary>Crimson title ribbon with the text on it.</summary>
        public static Text Banner(Transform parent, string text, Vector2 anchor, Vector2 pos, float width, int fontSize = 34)
        {
            var r = Sliced(Image(parent, "Banner", Color.white, anchor, pos, new Vector2(width, 76)), "ribbon_9s10");
            r.raycastTarget = false;
            var t = Text(r.transform, text, fontSize, new Vector2(0.5f, 0.5f), new Vector2(0, 4), new Vector2(width - 80, 60), color: Accent);
            t.font = TitleFont;
            // Long titles ("The Pit of Exiles I · Nightmare · 40%") shrink to fit instead of wrapping off.
            t.resizeTextForBestFit = true;
            t.resizeTextMaxSize = fontSize;
            t.resizeTextMinSize = Mathf.Max(12, fontSize * 3 / 5);
            // A ribbon holds one line: CrispText steps the size down until the line fits, it never wraps.
            t.horizontalOverflow = HorizontalWrapMode.Overflow;
            return t;
        }

        /// <summary>Thin gold rule with a diamond in the middle.</summary>
        public static Image Divider(Transform parent, Vector2 anchor, Vector2 pos, float width)
        {
            var d = Image(parent, "Divider", Color.white, anchor, pos, new Vector2(width, 5 * UiPixel * 0.75f), Skin("divider"));
            d.raycastTarget = false;
            return d;
        }

        /// <summary>
        /// The quality colour poured into an item cell (as Darkrise does): a dark wash of the colour, brighter
        /// toward the bottom, behind the icon. Common stays a muted grey.
        /// </summary>
        /// <summary>
        /// Corner marks on an equipment cell: its level bottom-left (red while the hero is too low to wear it) and
        /// its forge level top-right. Gems, resources and potions have no level and get none.
        /// </summary>
        public static void ItemBadges(Transform cell, Items.Item it, float size)
        {
            if (it == null) return;
            int fs = Mathf.RoundToInt(Mathf.Clamp(size * 0.3f, 16, 32) / 8f) * 8;
            bool low = Player.HeroProgress.Level < it.RequiredLevel;
            Numeric(Text(cell, it.level.ToString(), fs, new Vector2(0, 0), new Vector2(size * 0.25f + 9, fs * 0.62f + 2), new Vector2(size * 0.5f, fs + 4),
                TextAnchor.MiddleLeft, low ? new Color(1f, 0.4f, 0.4f) : new Color(0.9f, 0.88f, 0.95f)), fs);
            if (it.upgrade > 0)
                Numeric(Text(cell, "+" + it.upgrade, fs, new Vector2(1, 1), new Vector2(-size * 0.25f - 9, -fs * 0.62f - 2), new Vector2(size * 0.5f, fs + 4),
                    TextAnchor.MiddleRight, Gold), fs);
        }

        public static Image CellFill(Transform cell, Color quality, float size)
        {
            var dark = new Color(0.038f, 0.07f, 0.086f);
            var top = UnityEngine.Color.Lerp(dark, quality, 0.28f);
            var bottom = UnityEngine.Color.Lerp(dark, quality, 0.55f);
            var fill = Image(cell, "Fill", top, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(size - 16, size - 16));
            fill.raycastTarget = false;
            var lower = Image(fill.transform, "Lower", bottom, new Vector2(0.5f, 0f), new Vector2(0, (size - 16) * 0.25f), new Vector2(size - 16, (size - 16) * 0.5f));
            lower.raycastTarget = false;
            return fill;
        }

        /// <summary>Square "X" close button for a window's top-right corner.</summary>
        public static Button CloseButton(Transform parent, Vector2 anchor, Vector2 pos, Action onClick)
        {
            var b = Round(parent, "X", anchor, pos, 72, onClick);
            Text(b.transform, "X", 32, new Vector2(0.5f, 0.5f), new Vector2(0, 2), new Vector2(72, 72), color: Accent).font = TitleFont;
            return b;
        }

        /// <summary>Put in any text made by <see cref="Text"/>: shows its icon there ("120 ¤").</summary>
        public const string Coin = "¤", Crystal = "\uE001", Scrap = "\uE002", Dust = "\uE003", Key = "\uE004", Point = "\uE005",
            Lock = "\uE006", Check = "\uE007", Skull = "\uE008", EnterKey = "\uE009", Map = "\uE00A";
        public const char CoinChar = '¤';
        internal static readonly char[] Marks = { CoinChar, Crystal[0], Scrap[0], Dust[0], Key[0], Point[0], Lock[0], Check[0], Skull[0], EnterKey[0], Map[0] };
        internal static Sprite MarkIcon(char mark) => mark switch
        {
            '\uE001' => Skin("i_crystal"),
            '\uE002' => ArtKit.Sprite("Craft/scrap"),
            '\uE003' => Skin("i_dust"),
            '\uE004' => ArtKit.Sprite("Craft/abyss_key"),
            '\uE005' => Skin("i_point"),
            '\uE006' => Skin("i_lock"),
            '\uE007' => Skin("i_check"),
            '\uE008' => Skin("i_skull"),
            '\uE009' => KeyIcons.Get("Enter"),
            '\uE00A' => Skin("icon_map"),
            _ => Skin("i_gold"),
        };

        /// <summary>A price as numbers with their icons; what the hero is short of is red.</summary>
        public static string Price(int gold, int crystals = 0, int scrap = 0, int dust = 0)
        {
            string s = "";
            void Part(int n, int have, string mark)
            {
                if (n <= 0) return;
                s += (s.Length > 0 ? "  " : "") + (have >= n ? $"{n:N0}" : $"<color={Short}>{n:N0}</color>") + " " + mark;
            }
            Part(gold, GameState.Gold, Coin);
            Part(crystals, GameState.Crystals, Crystal);
            Part(scrap, GameState.Scrap, Scrap);
            Part(dust, GameState.Dust, Dust);
            return s;
        }
        /// <summary>Text colour of something the hero has too little of.</summary>
        public const string Short = "#ff7a7a";

        /// <summary>What the hero owns, top-left of a window: gold and crystals, scrap and dust where they are spent.</summary>
        public static Text Purse(Transform root)
        {
            var t = Text(root, "", 32, new Vector2(0, 1), new Vector2(390, -52), new Vector2(700, 44), TextAnchor.MiddleLeft, Gold);
            TextPlate.Add(t);
            return t;
        }
        public static string PurseText(bool scrap = false, bool dust = false) =>
            $"{Coin}  {GameState.Gold:N0}     <color=#d1a8ff>{Crystal}  {GameState.Crystals:N0}</color>" +
            (scrap ? $"     <color=#ccc7d9>{Scrap}  {GameState.Scrap:N0}</color>" : "") + (dust ? $"     <color=#d1a8ff>{Dust}  {GameState.Dust:N0}</color>" : "");

        /// <summary>An icon that takes no clicks.</summary>
        public static Image Icon(Transform parent, Sprite sprite, Vector2 anchor, Vector2 pos, float size)
        {
            var i = Image(parent, "Icon", Color.white, anchor, pos, new Vector2(size, size), sprite);
            i.preserveAspect = true;
            i.raycastTarget = false;
            return i;
        }

        /// <summary>A button with a picture on it; what it does is said when the cursor rests on it.</summary>
        public static Button IconButton(Transform parent, Sprite sprite, string tip, Vector2 anchor, Vector2 pos, Vector2 size, Action onClick)
        {
            // a lone sign sits on a round plate, a wide button has round ends
            bool round = size.x < size.y * 1.6f;
            float d = Mathf.Min(size.x, size.y);
            var b = round ? Round(parent, sprite.name, anchor, pos, d, onClick) : Button(parent, "", anchor, pos, size, onClick);
            Icon(b.transform, sprite, new Vector2(0.5f, 0.5f), new Vector2(0, 2), Mathf.Max(28, Mathf.Floor((d - (round ? 26 : 16)) / 14f) * 14));
            Tip.On(b.gameObject, tip);
            return b;
        }

        /// <summary>The round plate of every round button. All buttons are round or have round ends.</summary>
        public static Button Round(Transform parent, string name, Vector2 anchor, Vector2 pos, float size, Action onClick)
        {
            var img = Image(parent, "Button " + name, Color.white, anchor, pos, new Vector2(size, size), Skin("round_button"));
            var b = img.gameObject.AddComponent<Button>();
            b.transition = Selectable.Transition.SpriteSwap;
            b.spriteState = new SpriteState { highlightedSprite = Skin("round_button_hover"), selectedSprite = Skin("round_button"), pressedSprite = Skin("round_button_down") };
            b.onClick.AddListener(() => onClick());
            return b;
        }

        /// <summary>A round button that opens a window: its sign whole, its key hanging from the rim, and on the corner how many
        /// points wait behind it (Badge).</summary>
        public static Button RoundButton(Transform parent, Sprite sprite, string key, string tip, Vector2 anchor, Vector2 pos, Action onClick)
        {
            var b = Round(parent, key, anchor, pos, 72, onClick);
            Icon(b.transform, sprite, new Vector2(0.5f, 0.5f), new Vector2(0, 3), 42);
            KeyIcons.Place(b.transform, key, new Vector2(0.5f, 0), new Vector2(0, -4)).rectTransform.localScale = Vector3.one * (2f / 3f);
            Tip.On(b.gameObject, tip);
            return b;
        }

        /// <summary>A number on a round button's corner; returns the text, whose pill hides while it is empty (SetBadge).</summary>
        public static Text Badge(Button b)
        {
            var pill = Pill(b.transform, new Vector2(1, 1), new Vector2(-6, -8), new Vector2(42, 32));
            pill.sprite = Skin("pill_mask_9s7");   // the plain light one, so the colour shows
            pill.color = new Color(0.5f, 0.3f, 0.82f);
            return Text(pill.transform, "", 16, new Vector2(0.5f, 0.5f), new Vector2(0, 1), new Vector2(42, 30));
        }
        public static void SetBadge(Text badge, int n)
        {
            badge.text = n.ToString();
            badge.transform.parent.gameObject.SetActive(n > 0);
        }

        /// <summary>A tab with a picture: the open one lit.</summary>
        public static Button Tab(Transform parent, Sprite sprite, string tip, Vector2 pos, float width, bool on, Action onClick)
        {
            var b = IconButton(parent, sprite, tip, new Vector2(0.5f, 1), pos, new Vector2(width, 60), onClick);
            b.GetComponent<Image>().color = on ? Color.white : new Color(0.42f, 0.52f, 0.56f);
            b.transform.Find("Icon").GetComponent<Image>().color = on ? Color.white : new Color(1, 1, 1, 0.45f);
            return b;
        }

        public static readonly Color Gold = new(1f, 0.82f, 0.35f);
        public static readonly Color Panel = new(0.04f, 0.07f, 0.09f, 0.92f);
        public static readonly Color Muted = new(0.66f, 0.76f, 0.8f);
        /// <summary>Light crystal teal: titles, button labels, active tabs (gold stays for money and item marks).</summary>
        public static readonly Color Teal = new(0.62f, 0.88f, 0.91f);
        public static Color Accent => Teal;
        /// <summary>An unselected tab's label.</summary>
        public static readonly Color Dim = new(0.48f, 0.57f, 0.61f);

        public static Transform Canvas(string name, int order = 0)
        {
            var go = new GameObject(name);
            var canvas = go.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = order;
            canvas.pixelPerfect = true;   // letters and skin pixels on whole screen pixels, not smeared across two
            go.AddComponent<CanvasScaler>();
            go.AddComponent<StepScaler>();   // the 1920x1080 layout in fixed steps of scale, so text keeps its fit
            go.AddComponent<GraphicRaycaster>();
            EnsureEventSystem();
            return go.transform;
        }

        public static void EnsureEventSystem()
        {
            if (UnityEngine.Object.FindAnyObjectByType<EventSystem>() != null) return;
            var es = new GameObject("EventSystem");
            es.AddComponent<EventSystem>();
            es.AddComponent<InputSystemUIInputModule>();
        }

        public static RectTransform Rect(Transform parent, string name, Vector2 anchor, Vector2 pos, Vector2 size)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var rt = (RectTransform)go.transform;
            rt.anchorMin = rt.anchorMax = anchor;
            rt.anchoredPosition = pos;
            rt.sizeDelta = size;
            return rt;
        }

        /// <summary>Stretches to fill the parent.</summary>
        public static Image Fill(Transform parent, string name, Color color)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var rt = (RectTransform)go.transform;
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = rt.offsetMax = Vector2.zero;
            var img = go.AddComponent<Image>();
            img.sprite = SpriteFactory.Square;
            img.color = color;
            return img;
        }

        public static Image Image(Transform parent, string name, Color color, Vector2 anchor, Vector2 pos, Vector2 size, Sprite sprite = null)
        {
            var img = Rect(parent, name, anchor, pos, size).gameObject.AddComponent<Image>();
            img.sprite = sprite != null ? sprite : SpriteFactory.Square;
            img.color = color;
            return img;
        }

        public static Text Text(Transform parent, string text, int size, Vector2 anchor, Vector2 pos, Vector2 box,
            TextAnchor align = TextAnchor.MiddleCenter, Color? color = null)
        {
            var t = Rect(parent, "Text", anchor, pos, box).gameObject.AddComponent<Text>();
            t.font = Font;
            t.fontSize = size;
            t.alignment = align;
            t.color = color ?? Color.white;
            t.text = text;
            t.raycastTarget = false;
            t.supportRichText = true;
            // A soft drop shadow, like painted letters on a dark panel.
            var sh = t.gameObject.AddComponent<Shadow>();
            sh.effectColor = new Color(0, 0, 0, 0.75f);
            sh.effectDistance = new Vector2(2, -2);
            t.gameObject.AddComponent<InlineCoins>();
            t.gameObject.AddComponent<MythicShimmer>();
            t.gameObject.AddComponent<CrispText>();   // whole multiples of the font's pixel grid on the screen
            return t;
        }

        public static Button Button(Transform parent, string label, Vector2 anchor, Vector2 pos, Vector2 size, Action onClick, int fontSize = 28)
        {
            // Crystal-rimmed plate with round ends that brightens on hover and sinks when pressed (sprite swap).
            var img = Sliced(Image(parent, "Button " + label, Color.white, anchor, pos, size), "button_9s7");
            var btn = img.gameObject.AddComponent<Button>();
            btn.transition = Selectable.Transition.SpriteSwap;
            btn.spriteState = new SpriteState
            {
                highlightedSprite = Skin("button_hover_9s7"),
                selectedSprite = Skin("button_9s7"),
                pressedSprite = Skin("button_down_9s7"),
                disabledSprite = Skin("button_off_9s7"),
            };
            btn.onClick.AddListener(() => onClick());
            var t = Text(img.transform, label, fontSize, new Vector2(0.5f, 0.5f), new Vector2(0, 2), size - new Vector2(16, 0));
            // The decorative title face only on big buttons; small ones (sort, filters) get the plain bold
            // face so short words don't wrap or clip.
            if (fontSize >= 24 && size.x >= 180) t.font = TitleFont;
            t.color = Accent;
            t.resizeTextForBestFit = true;   // CrispText: the biggest crisp size that fits the plate
            t.resizeTextMaxSize = fontSize;
            t.resizeTextMinSize = 10;
            return btn;
        }
    }
}
