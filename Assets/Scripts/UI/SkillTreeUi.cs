using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.Items;
using Uncrowned.Player;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// Hero / Passive skills (K): the star web of SkillTree on a dark field, as in Darkrise. Drag to move it, the
    /// wheel zooms toward the cursor. Learned paths glow crystal teal, the rest is dim slate; nodes that can be learned
    /// now are lit in their arm's colour. Click a node for its card (name, effect, Learn). Respec is free.
    /// Active skills have their own window (SkillsUi, U).
    /// </summary>
    public class SkillTreeUi : MonoBehaviour
    {
        static SkillTreeUi open;
        public static bool IsOpen => open != null;

        public static void Toggle() { if (open != null) Close(); else Open(); }

        public static void Open()
        {
            if (open != null) return;
            InventoryUi.Close();
            SkillsUi.Close();
            open = new GameObject("Skill Tree UI").AddComponent<SkillTreeUi>();
        }

        public static void Close()
        {
            if (open != null) Destroy(open.gameObject);
            open = null;
        }

        /// <summary>FURY, PRECISION, CROWN, BULWARK, VIGOR, SHADOW (SkillTree.Branches); Fortune nodes are pale green-white.</summary>
        static readonly Color[] ArmColor =
        {
            new(0.95f, 0.42f, 0.36f), new(0.98f, 0.8f, 0.35f), new(0.76f, 0.5f, 0.98f),
            new(0.5f, 0.72f, 0.98f), new(0.5f, 0.88f, 0.55f), new(0.4f, 0.88f, 0.92f),
        };
        static readonly Color FortuneColor = new(0.86f, 0.95f, 0.82f);
        static readonly string[] SectorBlurb =
        {
            "damage  |  attack speed  |  Sword Chain", "crits  |  elites and bosses", "skills  |  mana  |  cooldowns",
            "armor  |  block  |  damage taken", "health  |  regeneration  |  lifesteal  |  resistances", "dodge  |  movement  |  reach",
        };
        static readonly Color Learned = new(0.55f, 0.95f, 0.95f);
        static readonly Color Dim = new(0.45f, 0.56f, 0.62f);
        static readonly Color DimLine = new(0.34f, 0.45f, 0.52f, 0.9f);

        Canvas canvas;
        RectTransform web, viewport;
        Text points, cardTitle, cardKind, cardBody, cardState;
        Button learnButton;
        GameObject card;
        SkillNode focus;
        float zoom = 0.255f;

        class NodeView { public SkillNode n; public Image ring, icon, glow; }
        readonly List<NodeView> views = new();
        readonly List<(SkillNode a, SkillNode b, Image img)> lines = new();

        void Start()
        {
            var root = UiKit.Canvas("Skill Tree Canvas", 510);
            root.SetParent(transform, false);
            canvas = root.GetComponent<Canvas>();
            UiKit.Fill(root, "Field", new Color(0.019f, 0.038f, 0.047f, 1f)).raycastTarget = true;

            // The web lives in a clipped viewport under the top bar; dragging the field moves it.
            var vp = UiKit.Fill(root, "Viewport", new Color(0, 0, 0, 0.001f));
            viewport = vp.rectTransform;
            viewport.offsetMax = new Vector2(0, -120);
            vp.gameObject.AddComponent<RectMask2D>();
            vp.gameObject.AddComponent<TreeDrag>().tree = this;
            web = UiKit.Rect(viewport, "Web", new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero);
            Vector2 lo = Vector2.positiveInfinity, hi = Vector2.negativeInfinity;
            foreach (var n in SkillTree.Nodes) { lo = Vector2.Min(lo, n.pos); hi = Vector2.Max(hi, n.pos); }
            web.anchoredPosition = -(lo + hi) / 2f * zoom;
            Stars();
            BuildWeb();
            SectorLabels();

            // Top bar: book, title, points, buttons.
            var bar = UiKit.Image(root, "Top Bar", new Color(0.056f, 0.104f, 0.128f, 0.96f), new Vector2(0.5f, 1), new Vector2(0, -60), new Vector2(1920, 120));
            bar.raycastTarget = true;
            UiKit.Image(bar.transform, "Rule", new Color(0.31f, 0.77f, 0.78f, 0.6f), new Vector2(0.5f, 0), new Vector2(0, 1), new Vector2(1920, 3));
            UiKit.Image(bar.transform, "Book", Color.white, new Vector2(0, 0.5f), new Vector2(70, 0), new Vector2(72, 72), UiKit.Skin("icon_book")).raycastTarget = false;
            var title = UiKit.Text(bar.transform, "Hero  /  Passive skills", 40, new Vector2(0, 0.5f), new Vector2(430, 0), new Vector2(620, 60), TextAnchor.MiddleLeft, new Color(0.92f, 0.88f, 0.8f));
            title.font = UiKit.TitleFont;
            points = UiKit.Text(bar.transform, "", 26, new Vector2(0.5f, 0.5f), new Vector2(-60, 0), new Vector2(680, 40), color: UiKit.Muted);
            UiKit.Button(bar.transform, "Reset", new Vector2(1, 0.5f), new Vector2(-590, 0), new Vector2(150, 52), () => { HeroProgress.Respec(); focus = null; ShowCard(); }, 20);
            UiKit.Button(bar.transform, "Skills (U)", new Vector2(1, 0.5f), new Vector2(-400, 0), new Vector2(190, 52), () => { Close(); SkillsUi.Open(); }, 20);
            CornerClose(bar.transform, new Vector2(-90, 0), Close);
            TextPlate.Add(UiKit.Text(root, "Drag - move   |   Wheel - zoom   |   Click a star - its card   |   K / Esc - close", 18,
                new Vector2(0, 0), new Vector2(420, 30), new Vector2(800, 28), TextAnchor.MiddleLeft, new Color(0.88f, 0.95f, 0.97f, 0.85f)));

            // The node card, bottom right.
            var c = UiKit.Frame(root, "Card", new Vector2(1, 0), new Vector2(-330, 170), new Vector2(600, 300));
            card = c.gameObject;
            cardTitle = UiKit.Text(c.transform, "", 30, new Vector2(0.5f, 1), new Vector2(0, -46), new Vector2(540, 40), TextAnchor.MiddleLeft, UiKit.Accent);
            cardTitle.font = UiKit.TitleFont;
            cardKind = UiKit.Text(c.transform, "", 18, new Vector2(0.5f, 1), new Vector2(0, -80), new Vector2(540, 26), TextAnchor.MiddleLeft, UiKit.Muted);
            cardBody = UiKit.Text(c.transform, "", 22, new Vector2(0.5f, 1), new Vector2(0, -140), new Vector2(540, 90), TextAnchor.UpperLeft);
            cardState = UiKit.Text(c.transform, "", 19, new Vector2(0, 0), new Vector2(200, 52), new Vector2(340, 40), TextAnchor.MiddleLeft);
            learnButton = UiKit.Button(c.transform, "Learn", new Vector2(1, 0), new Vector2(-120, 52), new Vector2(190, 58), () =>
            {
                if (focus != null) HeroProgress.Raise(focus.id);
            }, 22);

            if (HeroProgress.TreeWasReset)
            {
                HeroProgress.TreeWasReset = false;
                Hud.Toast("The passive tree changed - your points are back");
            }
            Apply();
            HeroProgress.Changed += Refresh;
            Refresh();
        }

        void OnDestroy()
        {
            HeroProgress.Changed -= Refresh;
            if (open == this) open = null;
        }

        /// <summary>Round close button (a cross) for a window's top-right corner.</summary>
        public static Button CornerClose(Transform parent, Vector2 pos, System.Action onClick)
        {
            var img = UiKit.Image(parent, "Back", Color.white, new Vector2(1, 0.5f), pos, new Vector2(84, 84), UiKit.Skin("round_button"));
            var b = img.gameObject.AddComponent<Button>();
            b.transition = Selectable.Transition.SpriteSwap;
            b.spriteState = new SpriteState { highlightedSprite = UiKit.Skin("round_button_hover"), pressedSprite = UiKit.Skin("round_button_down"), selectedSprite = UiKit.Skin("round_button") };
            b.onClick.AddListener(() => onClick());
            var t = UiKit.Text(img.transform, "X", 32, new Vector2(0.5f, 0.5f), new Vector2(0, 2), new Vector2(84, 84), color: UiKit.Accent);
            t.font = UiKit.TitleFont;
            return b;
        }

        // ---------------------------------------------------------------- the web

        /// <summary>Faint dust of stars behind the web.</summary>
        /// <summary>
        /// Dust of faint stars and dim decorative constellations (rings and chains no one can learn) around the
        /// real web, so it sits in a sky like the Darkrise tree rather than on a blank field.
        /// </summary>
        void Stars()
        {
            var rng = new System.Random(11);
            float R(float a, float b) => a + (float)rng.NextDouble() * (b - a);
            for (int i = 0; i < 260; i++)
            {
                float sz = R(2f, 5f);
                UiKit.Image(web, "Star", new Color(0.5f, 0.75f, 0.82f, R(0.08f, 0.22f)), new Vector2(0.5f, 0.5f), new Vector2(R(-2400, 2400), R(-2000, 2000)), new Vector2(sz, sz)).raycastTarget = false;
            }
            bool Free(Vector2 p)
            {
                foreach (var n in SkillTree.Nodes) if ((n.pos - p).sqrMagnitude < 220f * 220f) return false;
                return p.magnitude > 1000f;
            }
            var faint = new Color(0.32f, 0.46f, 0.52f, 0.11f);
            for (int c = 0, tries = 0; c < 26 && tries < 400; tries++)
            {
                var centre = new Vector2(R(-2300, 2300), R(-1900, 1900));
                if (!Free(centre)) continue;
                c++;
                int k = rng.Next(4, 8);
                float rad = R(60, 120), turn = R(0, 6.28f);
                bool ring = rng.NextDouble() < 0.5;
                Vector2 prev = Vector2.zero, first = Vector2.zero;
                for (int i = 0; i < k; i++)
                {
                    float t = turn + i * (ring ? 6.283f / k : 0.7f);
                    var p = ring ? centre + new Vector2(Mathf.Cos(t), Mathf.Sin(t)) * rad : centre + new Vector2(i * 70 - k * 35, Mathf.Sin(t) * 50);
                    UiKit.Image(web, "Dim Star", faint, new Vector2(0.5f, 0.5f), p, new Vector2(26, 26), UiKit.Skin(i == 0 && ring ? "tree_notable" : "tree_minor")).raycastTarget = false;
                    if (i > 0) Line(prev, p, faint, 3f);
                    else first = p;
                    prev = p;
                }
                if (ring) Line(prev, first, faint, 3f);
            }
        }

        Image Line(Vector2 a, Vector2 b, Color c, float w)
        {
            var d = b - a;
            var img = UiKit.Image(web, "Line", c, new Vector2(0.5f, 0.5f), (a + b) / 2f, new Vector2(d.magnitude, w));
            img.rectTransform.localRotation = Quaternion.Euler(0, 0, Mathf.Atan2(d.y, d.x) * Mathf.Rad2Deg);
            img.raycastTarget = false;
            return img;
        }

        void BuildWeb()
        {
            var seen = new HashSet<string>();
            foreach (var n in SkillTree.Nodes)
                foreach (var l in n.links)
                {
                    string key = string.CompareOrdinal(n.id, l) < 0 ? n.id + "|" + l : l + "|" + n.id;
                    if (!seen.Add(key)) continue;
                    var m = SkillTree.Get(l);
                    var d = m.pos - n.pos;
                    var img = UiKit.Image(web, "Link", DimLine, new Vector2(0.5f, 0.5f), (n.pos + m.pos) / 2f, new Vector2(d.magnitude, 4f));
                    img.rectTransform.localRotation = Quaternion.Euler(0, 0, Mathf.Atan2(d.y, d.x) * Mathf.Rad2Deg);
                    img.raycastTarget = false;
                    lines.Add((n, m, img));
                }

            foreach (var n in SkillTree.Nodes)
            {
                var node = n;
                float size = n.kind switch { StarKind.Origin => 110, StarKind.Keystone => 104, StarKind.Notable => 64, _ => 36 };
                var v = new NodeView { n = n };
                if (n.kind != StarKind.Minor)
                {
                    v.glow = UiKit.Image(web, "Glow", new Color(0.4f, 0.9f, 0.92f, 0f), new Vector2(0.5f, 0.5f), n.pos, new Vector2(size * 2.4f, size * 2.4f), ItemDrop.SoftGlow);
                    v.glow.raycastTarget = false;
                }
                string sprite = n.kind switch { StarKind.Keystone => "tree_hex", StarKind.Minor => "tree_minor", _ => "tree_notable" };
                v.ring = UiKit.Image(web, n.id, Dim, new Vector2(0.5f, 0.5f), n.pos, new Vector2(size, size), UiKit.Skin(sprite));
                if (n.kind != StarKind.Minor && n.icon != null)
                {
                    v.icon = UiKit.Image(v.ring.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(size * 0.5f, size * 0.5f), UiKit.Skin(n.icon));
                    v.icon.raycastTarget = false;
                }
                var b = v.ring.gameObject.AddComponent<Button>();
                b.transition = Selectable.Transition.None;
                b.onClick.AddListener(() => { focus = node; ShowCard(); });
                views.Add(v);
            }
        }

        static string Sector(SkillNode n) => SkillTree.SectorName(n);

        /// <summary>Each sector's name and what it grows, beyond its star point; FORTUNE in the hollows.</summary>
        void SectorLabels()
        {
            for (int s = 0; s < 6; s++)
            {
                float a = (90f - 60f * s) * Mathf.Deg2Rad;
                var dir = new Vector2(Mathf.Cos(a), Mathf.Sin(a));
                var pos = dir * (SkillTree.TipRadius + (Mathf.Abs(dir.y) > 0.9f ? 150f : 330f));
                // Top and bottom labels sit beside their point (there is no room above / below it).
                if (Mathf.Abs(dir.y) > 0.9f) pos = new Vector2(560f, dir.y * (SkillTree.TipRadius - 60f));
                var t = UiKit.Text(web, SkillTree.Branches[s], 96, new Vector2(0.5f, 0.5f), pos + new Vector2(0, 40), new Vector2(900, 110), color: ArmColor[s] * new Color(1, 1, 1, 0.95f));
                t.font = UiKit.TitleFont;
                var b = UiKit.Text(web, SectorBlurb[s], 56, new Vector2(0.5f, 0.5f), pos - new Vector2(0, 56), new Vector2(1300, 72), color: new Color(0.93f, 0.9f, 1f));
                foreach (var x in new[] { t, b })
                {
                    x.raycastTarget = false;
                    x.horizontalOverflow = HorizontalWrapMode.Overflow;
                    x.verticalOverflow = VerticalWrapMode.Overflow;
                }
                // A dark plate behind the blurb: the web's lines no longer run through the words.
                TextPlate.Add(b, 0.85f).pad = new Vector2(48, 14);
            }
            for (int s = 0; s < 6; s++)
            {
                float a = (60f - 60f * s) * Mathf.Deg2Rad;
                var t = UiKit.Text(web, "FORTUNE", 56, new Vector2(0.5f, 0.5f), new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * (SkillTree.TipRadius / Mathf.Sqrt(3f) + 120f), new Vector2(400, 64), color: new Color(FortuneColor.r, FortuneColor.g, FortuneColor.b, 0.95f));
                t.font = UiKit.TitleFont;
                t.raycastTarget = false;
                TextPlate.Add(t, 0.85f).pad = new Vector2(40, 12);
            }
        }

        void Refresh()
        {
            if (points == null) return;
            int free = HeroProgress.FreePoints;
            points.text = $"Level {HeroProgress.Level}   |   <color=#eed878>{free}</color> point{(free == 1 ? "" : "s")} to spend   |   {HeroProgress.SpentPoints} / {SkillTree.Nodes.Count - 1} stars";

            foreach (var (a, b, img) in lines)
            {
                bool la = SkillTree.Learned(a), lb = SkillTree.Learned(b);
                img.color = la && lb ? Learned : la || lb ? new Color(0.4f, 0.62f, 0.66f, 0.8f) : DimLine;
                img.rectTransform.sizeDelta = new Vector2(img.rectTransform.sizeDelta.x, la && lb ? 6f : 4f);
            }
            foreach (var v in views)
            {
                bool learned = SkillTree.Learned(v.n);
                bool can = !learned && SkillTree.Reachable(v.n);
                var arm = v.n.branch >= 0 ? ArmColor[v.n.branch] : FortuneColor;
                v.ring.color = learned ? Learned : can ? Color.Lerp(arm, Color.white, 0.2f) : Color.Lerp(Dim, arm, 0.35f);
                if (v.icon != null) v.icon.color = learned ? Color.white : can ? new Color(1, 1, 1, 0.85f) : new Color(0.5f, 0.6f, 0.66f, 0.45f);
                if (v.glow != null) v.glow.color = new Color(0.4f, 0.9f, 0.92f, learned ? 0.35f : 0f);
                v.ring.rectTransform.localScale = Vector3.one * (v.n == focus ? 1.2f : 1f);
            }
            ShowCard();
        }

        void ShowCard()
        {
            if (cardTitle == null) return;
            card.SetActive(focus != null);
            if (focus == null) return;
            cardTitle.text = focus.name;
            cardKind.text = focus.kind switch
            {
                StarKind.Keystone => "UNIQUE PASSIVE  |  " + Sector(focus),
                StarKind.Origin => "ORIGIN",
                StarKind.Notable => "NOTABLE  |  " + Sector(focus),
                _ => "PASSIVE  |  " + Sector(focus),
            };
            cardBody.text = focus.desc;
            bool learned = SkillTree.Learned(focus);
            string why = SkillTree.Lock(focus);
            cardState.text = learned ? "<color=#eed878>Learned</color>" : why != "" ? $"<color=#ff8a8a>{why}</color>" : "<color=#9fe09f>Can be learned: 1 point</color>";
            learnButton.gameObject.SetActive(!learned);
            learnButton.interactable = SkillTree.CanRaise(focus);
            foreach (var v in views) v.ring.rectTransform.localScale = Vector3.one * (v.n == focus ? 1.2f : 1f);
        }

        // ---------------------------------------------------------------- pan and zoom

        void Apply() => web.localScale = Vector3.one * zoom;

        public void Pan(Vector2 screenDelta)
        {
            web.anchoredPosition += screenDelta / canvas.scaleFactor;
            Clamp();
        }

        public void ZoomAt(float steps, Vector2 screenPos)
        {
            float z = Mathf.Clamp(zoom * (steps > 0 ? 1.15f : 1f / 1.15f), 0.22f, 1.4f);
            RectTransformUtility.ScreenPointToLocalPointInRectangle(viewport, screenPos, null, out var p);
            // Keep the point under the cursor in place.
            var before = (p - web.anchoredPosition) / zoom;
            zoom = z;
            Apply();
            web.anchoredPosition = p - before * zoom;
            Clamp();
        }

        void Clamp()
        {
            float lim = (SkillTree.TipRadius + 150f) * zoom;
            var a = web.anchoredPosition;
            web.anchoredPosition = new Vector2(Mathf.Clamp(a.x, -lim, lim), Mathf.Clamp(a.y, -lim, lim));
        }
    }

    /// <summary>Drag and wheel on the passive web's field.</summary>
    public class TreeDrag : MonoBehaviour, IDragHandler, IScrollHandler
    {
        public SkillTreeUi tree;
        public void OnDrag(PointerEventData e) => tree.Pan(e.delta);
        public void OnScroll(PointerEventData e) => tree.ZoomAt(Mathf.Sign(e.scrollDelta.y), e.position);
    }

    /// <summary>I / K / U / Esc for the inventory, the passive tree and the skills, the same in the stage, the town and the map.</summary>
    public static class GameMenus
    {
        /// <summary>Frame in which Esc closed the inventory or skill tree.</summary>
        public static int ConsumedFrame = -1;

        public static bool AnyOpen => DialogueUi.IsOpen || InventoryUi.IsOpen || SkillTreeUi.IsOpen || SkillsUi.IsOpen || PauseMenu.IsOpen || ServiceUi.IsOpen || ShopUi.IsOpen || Scenes.WorldMapBootstrap.OverlayOpen;

        /// <summary>Call every frame. Returns true while a menu is open (the scene should ignore its own keys).</summary>
        public static bool Handle()
        {
            var kb = Keyboard.current;
            if (kb == null) return AnyOpen;
            if (kb.iKey.wasPressedThisFrame) InventoryUi.Toggle();
            else if (kb.kKey.wasPressedThisFrame) SkillTreeUi.Toggle();
            else if (kb.uKey.wasPressedThisFrame) SkillsUi.Toggle();
            else if (kb.escapeKey.wasPressedThisFrame && (InventoryUi.IsOpen || SkillTreeUi.IsOpen || SkillsUi.IsOpen || PauseMenu.IsOpen || ServiceUi.IsOpen || ShopUi.IsOpen))
            {
                InventoryUi.Close();
                SkillTreeUi.Close();
                SkillsUi.Close();
                PauseMenu.Close();
                ServiceUi.Close();
                ShopUi.Close();
                ConsumedFrame = Time.frameCount;   // this Esc closed a menu: nothing else may act on it
                return true;
            }
            return AnyOpen;
        }
    }
}
