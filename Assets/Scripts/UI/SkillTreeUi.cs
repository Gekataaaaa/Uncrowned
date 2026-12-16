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
    /// now are lit in their arm's colour and glow while there are points. Every star carries the sign of what it gives. Hover tells
    /// what it is, click opens a node for its card (name, effect, Learn). Respec is free.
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
        /// <summary>What each sector grows, as the stats' signs.</summary>
        static readonly string[][] SectorSigns =
        {
            new[] { "i_damage", "i_speed" }, new[] { "i_crit", "i_skull" }, new[] { "i_mana", "i_cooldown" },
            new[] { "i_armor", "s_stoneskin" }, new[] { "i_health", "i_lifesteal", "i_regen" }, new[] { "i_move", "i_magnet" },
        };
        /// <summary>Web units per art pixel of the nodes and their signs.</summary>
        const float Art = 3f;
        static readonly Color Learned = new(0.44f, 0.8f, 0.82f);
        static readonly Color Dim = new(0.45f, 0.56f, 0.62f);
        static readonly Color DimLine = new(0.34f, 0.45f, 0.52f, 0.9f);

        Canvas canvas;
        RectTransform web, viewport, cardSigns;
        Text points, stars, cardTitle, cardBody, cardState;
        GameObject done;
        Button learnButton;
        GameObject card;
        SkillNode focus;
        float zoom;
        float[] zooms;   // the steps of the wheel: whole screen pixels per art pixel, so the signs stay crisp
        int step;

        class NodeView { public SkillNode n; public Image ring, glow; public readonly List<Image> icons = new(); }
        readonly List<NodeView> views = new();
        readonly List<(SkillNode a, SkillNode b, Image img)> lines = new();

        void Start()
        {
            var root = UiKit.Canvas("Skill Tree Canvas", 510);
            root.SetParent(transform, false);
            canvas = root.GetComponent<Canvas>();
            UiKit.Fill(root, "Field", new Color(0.019f, 0.038f, 0.047f, 1f)).raycastTarget = true;

            // The web lives in a viewport under the top bar (which covers what slides beneath it); dragging the field moves it.
            // It is a canvas of its own: then a drag or a zoom moves one transform, while inside the window's canvas every one
            // of its ~2000 pictures would be laid out again each frame (clipped, and snapped to the pixel grid one by one).
            var vp = UiKit.Fill(root, "Viewport", new Color(0, 0, 0, 0.001f));
            viewport = vp.rectTransform;
            viewport.offsetMax = new Vector2(0, -120);
            vp.gameObject.AddComponent<TreeDrag>().tree = this;
            web = UiKit.Rect(viewport, "Web", new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero);
            var own = web.gameObject.AddComponent<Canvas>();
            own.overridePixelPerfect = true;
            own.pixelPerfect = false;
            web.gameObject.AddComponent<GraphicRaycaster>();
            // First the whole star, then every zoom where an art pixel is 1, 2, 3... screen pixels.
            float px = 1f / (Art * StepScaler.For(Screen.width, Screen.height));
            var steps = new List<float> { 0.275f };
            for (int k = 1; k * px <= 1.4f; k++) if (k * px > 0.36f) steps.Add(k * px);
            zooms = steps.ToArray();
            step = 1;
            zoom = zooms[step];
            // Open where the hero has got to.
            Vector2 sum = Vector2.zero;
            int count = 0;
            foreach (var n in SkillTree.Nodes) if (SkillTree.Learned(n)) { sum += n.pos; count++; }
            web.anchoredPosition = -sum / Mathf.Max(1, count) * zoom;
            Clamp();
            Stars();
            BuildWeb();
            CornerSigns();

            // Top bar: the window's name on the left; points, stars and taking them back in the middle; the cross in the corner.
            var bar = UiKit.Image(root, "Top Bar", new Color(0.056f, 0.104f, 0.128f, 1f), new Vector2(0.5f, 1), new Vector2(0, -60), new Vector2(1920, 120));
            bar.raycastTarget = true;
            UiKit.Wide(bar);
            UiKit.Wide(UiKit.Image(bar.transform, "Rule", new Color(0.31f, 0.77f, 0.78f, 0.6f), new Vector2(0.5f, 0), new Vector2(0, 1), new Vector2(1920, 3)));
            UiKit.Image(bar.transform, "Book", Color.white, new Vector2(0, 0.5f), new Vector2(70, 0), new Vector2(72, 72), UiKit.Skin("icon_tree")).raycastTarget = false;
            var title = UiKit.Text(bar.transform, "PASSIVE TREE", 40, new Vector2(0, 0.5f), new Vector2(350, 0), new Vector2(460, 60), TextAnchor.MiddleLeft, new Color(0.92f, 0.88f, 0.8f));
            title.font = UiKit.TitleFont;
            var centre = new Vector2(0.5f, 0.5f);
            points = UiKit.Text(bar.transform, "", 48, centre, new Vector2(-190, 0), new Vector2(140, 64), TextAnchor.MiddleRight, UiKit.Teal);
            Tip.On(points.gameObject, "Points to spend");
            Tip.On(UiKit.Icon(bar.transform, UiKit.Skin("i_check"), centre, new Vector2(-60, 0), 42).gameObject, "Stars learned");
            stars = UiKit.Text(bar.transform, "", 32, centre, new Vector2(64, 0), new Vector2(180, 44), TextAnchor.MiddleLeft, UiKit.Muted);
            UiKit.IconButton(bar.transform, UiKit.Skin("i_reroll"), "Take every point back", centre, new Vector2(210, 0), new Vector2(72, 72), () => { HeroProgress.Respec(); focus = null; ShowCard(); });
            CornerClose(bar.transform, new Vector2(-90, 0), Close);
            KeyIcons.Place(root, "LMB", new Vector2(0, 0), new Vector2(44, 40));
            UiKit.Icon(root, UiKit.Skin("i_drag"), new Vector2(0, 0), new Vector2(92, 40), 42);
            KeyIcons.Place(root, "Wheel", new Vector2(0, 0), new Vector2(160, 40));
            UiKit.Icon(root, UiKit.Skin("i_magicfind"), new Vector2(0, 0), new Vector2(206, 40), 42);

            // The node card, bottom right.
            var c = UiKit.Frame(root, "Card", new Vector2(1, 0), new Vector2(-330, 170), new Vector2(600, 300));
            card = c.gameObject;
            cardSigns = UiKit.Rect(c.transform, "Signs", new Vector2(0, 1), new Vector2(64, -54), new Vector2(80, 80));
            cardTitle = UiKit.Text(c.transform, "", 32, new Vector2(0.5f, 1), new Vector2(46, -54), new Vector2(444, 44), TextAnchor.MiddleLeft, UiKit.Accent);
            cardTitle.font = UiKit.TitleFont;
            cardBody = UiKit.Text(c.transform, "", 24, new Vector2(0.5f, 1), new Vector2(0, -158), new Vector2(540, 112), TextAnchor.UpperLeft);
            cardState = UiKit.Text(c.transform, "", 24, new Vector2(0, 0), new Vector2(200, 56), new Vector2(340, 60), TextAnchor.MiddleLeft);
            cardState.horizontalOverflow = HorizontalWrapMode.Wrap;
            done = UiKit.Icon(c.transform, UiKit.Skin("i_check"), new Vector2(1, 0), new Vector2(-60, 56), 56).gameObject;
            learnButton = UiKit.Button(c.transform, "Learn", new Vector2(1, 0), new Vector2(-124, 56), new Vector2(200, 64), () =>
            {
                if (focus != null) HeroProgress.Raise(focus.id);
            }, 32);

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
            var b = UiKit.Round(parent, "Back", new Vector2(1, 0.5f), pos, 84, onClick);
            var t = UiKit.Text(b.transform, "X", 32, new Vector2(0.5f, 0.5f), new Vector2(0, 2), new Vector2(84, 84), color: UiKit.Accent);
            t.font = UiKit.TitleFont;
            return b;
        }

        // ---------------------------------------------------------------- the web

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
                float size = Art * n.kind switch { StarKind.Keystone => 50, StarKind.Minor => 18, StarKind.Origin => 44, _ => 34 };
                var mid = new Vector2(0.5f, 0.5f);
                var v = new NodeView { n = n };
                if (n.kind != StarKind.Minor)   // only passive skills glow; a plus to a stat is told by its ring
                {
                    v.glow = UiKit.Image(web, "Glow", Color.clear, mid, n.pos, Vector2.one * size * 1.8f, ItemDrop.SoftGlow);
                    v.glow.raycastTarget = false;
                }
                string sprite = n.kind switch { StarKind.Keystone => "tree_hex", StarKind.Minor => "tree_minor", _ => "tree_notable" };
                v.ring = UiKit.Image(web, n.id, Dim, mid, n.pos, new Vector2(size, size), UiKit.Skin(sprite));
                var signs = n.icon.Split('+');
                for (int i = 0; i < signs.Length; i++)
                {
                    var sign = UiKit.Skin(signs[i]);
                    // two signs stand corner to corner, the second over the first
                    var at = signs.Length == 1 ? Vector2.zero : (i == 0 ? new Vector2(-5, 4) : new Vector2(5, -4)) * Art;
                    var icon = UiKit.Image(v.ring.transform, "Icon", Color.white, mid, at, sign.rect.size * Art, sign);
                    icon.raycastTarget = false;
                    v.icons.Add(icon);
                }
                Tip.On(v.ring.gameObject, $"<color=#9ee0e8>{n.name}</color>\n{n.desc}");
                var b = v.ring.gameObject.AddComponent<Button>();
                b.transition = Selectable.Transition.None;
                b.onClick.AddListener(() => { focus = node; ShowCard(); });
                views.Add(v);
            }
        }

        /// <summary>At each of the star's six corners, the signs of what its sector grows: centred over the top and the bottom one,
        /// in line with the side ones, outwards.</summary>
        void CornerSigns()
        {
            const float size = 14 * Art * 3, step = size + 20, gap = 25 * Art + 24 + size / 2f;
            for (int s = 0; s < 6; s++)
            {
                float a = (90f - 60f * s) * Mathf.Deg2Rad;
                var tip = new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * SkillTree.TipRadius;
                var signs = SectorSigns[s];
                bool side = Mathf.Abs(tip.x) > 1f;
                for (int k = 0; k < signs.Length; k++)
                    UiKit.Icon(web, UiKit.Skin(signs[k]), new Vector2(0.5f, 0.5f), tip + (side
                        ? new Vector2(Mathf.Sign(tip.x) * (gap + k * step), 0)
                        : new Vector2((k - (signs.Length - 1) / 2f) * step, Mathf.Sign(tip.y) * gap)), size);
            }
        }

        void Refresh()
        {
            if (points == null) return;
            int free = HeroProgress.FreePoints;
            points.text = "+" + free;
            points.color = free > 0 ? UiKit.Gold : UiKit.Dim;
            stars.text = $"{HeroProgress.SpentPoints} / {SkillTree.Nodes.Count - 1}";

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
                // keystones wear gold, so the twelve that change how he fights stand out at any zoom
                v.ring.color = v.n.keystone ? (learned ? UiKit.Gold : can ? new Color(0.85f, 0.68f, 0.32f) : new Color(0.5f, 0.42f, 0.26f))
                    : learned ? Learned : can ? Color.Lerp(arm, Color.white, 0.2f) : Color.Lerp(Dim, arm, 0.35f) * new Color(0.8f, 0.8f, 0.8f, 1f);
                foreach (var icon in v.icons) icon.color = learned || can ? Color.white : new Color(0.5f, 0.56f, 0.6f, 0.75f);
                v.ring.rectTransform.localScale = Vector3.one * (v.n == focus ? 1.2f : 1f);
                if (v.glow == null) continue;
                v.glow.color = learned ? new Color(0.4f, 0.9f, 0.92f, 0.1f) : can && free > 0 ? new Color(arm.r, arm.g, arm.b, 0.2f) : Color.clear;
                v.glow.enabled = v.glow.color.a > 0;
            }
            ShowCard();
        }

        void ShowCard()
        {
            if (cardTitle == null) return;
            card.SetActive(focus != null);
            if (focus == null) return;
            cardTitle.text = focus.name;
            foreach (Transform old in cardSigns) Destroy(old.gameObject);
            var signs = focus.icon.Split('+');
            for (int i = 0; i < signs.Length; i++)
            {
                var sign = UiKit.Skin(signs[i]);
                UiKit.Icon(cardSigns, sign, new Vector2(0.5f, 0.5f), signs.Length == 1 ? Vector2.zero : new Vector2(i * 30 - 15, 12 - i * 24), sign.rect.width * (sign.rect.width > 14 ? 4 : signs.Length == 1 ? 4 : 3));
            }
            cardBody.text = focus.desc;
            bool learned = SkillTree.Learned(focus);
            string why = SkillTree.Lock(focus);
            cardState.text = learned ? "" : $"<color=#ff8a8a>{why}</color>";
            done.SetActive(learned);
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
            step = Mathf.Clamp(step + (steps > 0 ? 1 : -1), 0, zooms.Length - 1);
            float z = zooms[step];
            RectTransformUtility.ScreenPointToLocalPointInRectangle(viewport, screenPos, null, out var p);
            // Keep the point under the cursor in place.
            var before = (p - web.anchoredPosition) / zoom;
            zoom = z;
            Apply();
            web.anchoredPosition = step == 0 ? Vector2.zero : p - before * zoom;   // zoomed out, the whole star is centred
            Clamp();
        }

        void Clamp()
        {
            float lim = (SkillTree.TipRadius + 150f) * zoom;
            var a = web.anchoredPosition;
            float s = canvas.scaleFactor;   // on whole screen pixels, so the signs stay crisp
            web.anchoredPosition = new Vector2(Mathf.Round(Mathf.Clamp(a.x, -lim, lim) * s), Mathf.Round(Mathf.Clamp(a.y, -lim, lim) * s)) / s;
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
