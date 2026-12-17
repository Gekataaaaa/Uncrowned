using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// The small "press E" plate shown when the hero stands at something he can use: a key-cap and what E
    /// does, on a dark plate, hung at a point in the world (under an NPC's name, over an item on the floor,
    /// at the road out). Call Show every frame it should be visible.
    /// </summary>
    public class InteractPrompt : MonoBehaviour
    {
        static InteractPrompt instance;
        static int shownFrame = -10;
        static Vector3 anchor;
        static string action, key = "E";
        static Sprite sign;
        static bool hang = true;

        RectTransform root, plate;
        Text actionText;
        Image keyIcon, signIcon;
        CanvasGroup group;

        /// <summary>Show the plate hanging from a world point (its top centre there), or standing on it
        /// (its bottom centre there) when hangBelow is false.</summary>
        public static void Show(Vector3 worldPoint, string what, bool hangBelow = true, Sprite icon = null)
        {
            hang = hangBelow;
            if (instance == null) instance = new GameObject("Interact Prompt").AddComponent<InteractPrompt>();
            anchor = worldPoint;
            action = what;
            sign = icon;
            shownFrame = Time.frameCount;
        }

        void Start()
        {
            root = (RectTransform)UiKit.Canvas("Interact Prompt Canvas", 450);
            root.SetParent(transform, false);
            var img = UiKit.Sliced(UiKit.Image(root, "Plate", new Color(0.015f, 0.037f, 0.045f, 0.78f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(200, 50)), "inset_9s4");
            img.raycastTarget = false;
            plate = img.rectTransform;
            plate.pivot = new Vector2(0.5f, 1f);
            group = img.gameObject.AddComponent<CanvasGroup>();
            group.blocksRaycasts = false;
            group.alpha = 0f;

            signIcon = UiKit.Icon(plate, null, new Vector2(0, 0.5f), new Vector2(76, 0), 42);
            keyIcon = KeyIcons.Place(plate, "E", new Vector2(0, 0.5f), new Vector2(27, 0));
            actionText = UiKit.Text(plate, "", 22, new Vector2(0, 0.5f), new Vector2(0, 0), new Vector2(600, 40), TextAnchor.MiddleLeft);
            actionText.rectTransform.pivot = new Vector2(0, 0.5f);
            actionText.rectTransform.anchoredPosition = new Vector2(54, 1);
        }

        void LateUpdate()
        {
            if (group == null) return;
            bool on = Time.frameCount - shownFrame <= 1;
            group.alpha = Mathf.MoveTowards(group.alpha, on ? 1f : 0f, Time.unscaledDeltaTime * 10f);
            if (!on) return;
            actionText.text = action;
            var keySprite = KeyIcons.Get(key);
            if (keyIcon.sprite != keySprite)
            {
                keyIcon.sprite = keySprite;
                keyIcon.rectTransform.sizeDelta = keySprite.rect.size * KeyIcons.Unit;
            }
            signIcon.enabled = sign != null;
            signIcon.sprite = sign;
            float from = sign != null ? 104 : 54;
            actionText.rectTransform.anchoredPosition = new Vector2(from, 1);
            plate.sizeDelta = new Vector2(from + Mathf.Min(actionText.preferredWidth, 600) + (actionText.text.Length > 0 ? 16 : 0), 50);
            plate.pivot = new Vector2(0.5f, hang ? 1f : 0f);
            var cam = Camera.main;
            if (cam == null) return;
            Vector2 screen = cam.WorldToScreenPoint(anchor);
            if (RectTransformUtility.ScreenPointToLocalPointInRectangle(root, screen, null, out var local))
            {
                // a long name by a gate at the location's end stays whole on the screen
                float room = Mathf.Max(0f, (root.rect.width - plate.sizeDelta.x) / 2f - 16f);
                plate.anchoredPosition = new Vector2(Mathf.Clamp(local.x, -room, room), local.y);
            }
        }

        void OnDestroy() { if (instance == this) instance = null; }
    }

    /// <summary>
    /// A dark, softly rounded plate behind a text that follows its length, so words stay readable over any
    /// background. Hidden while the text is empty.
    /// </summary>
    public class TextPlate : MonoBehaviour
    {
        public Text text;
        public Vector2 pad = new(26, 10);
        Image plate;
        float alpha;
        RectTransform rt, textRt;

        public static TextPlate Add(Text t, float alpha = 0.62f)
        {
            var go = new GameObject("Plate", typeof(RectTransform));
            go.transform.SetParent(t.transform.parent, false);
            go.transform.SetSiblingIndex(t.transform.GetSiblingIndex());   // behind the text
            var p = go.AddComponent<TextPlate>();
            p.text = t;
            p.alpha = alpha;
            p.plate = go.AddComponent<Image>();
            p.plate.sprite = UiKit.Skin("inset_9s4");
            p.plate.type = Image.Type.Sliced;
            p.plate.pixelsPerUnitMultiplier = 100f / (Core.ArtKit.PPU * 2f);
            p.plate.color = new Color(0.015f, 0.037f, 0.045f, alpha);
            p.plate.raycastTarget = false;
            p.rt = (RectTransform)go.transform;
            p.textRt = t.rectTransform;
            return p;
        }

        /// <summary>The gold-rimmed name tag (UI/nameplate_9s6) behind a townsperson's name.</summary>
        public static TextPlate Nameplate(Text t)
        {
            var p = Add(t, 0.95f);
            p.plate.sprite = UiKit.Skin("nameplate_9s6");
            p.plate.pixelsPerUnitMultiplier = 100f / (Core.ArtKit.PPU * UiKit.UiPixel);
            p.plate.color = new Color(1, 1, 1, 0.95f);
            p.pad = new Vector2(72, 22);
            return p;
        }

        void LateUpdate()
        {
            if (text == null) { Destroy(gameObject); return; }
            bool show = text.isActiveAndEnabled && !string.IsNullOrEmpty(text.text) && text.color.a > 0.05f;
            plate.enabled = show;
            if (!show) return;
            float w = Mathf.Min(text.preferredWidth, textRt.rect.width) + pad.x;
            float h = Mathf.Min(text.preferredHeight, textRt.rect.height) + pad.y;
            // Place the plate in the parent's space around where the glyphs actually sit in the text's box
            // (works for any anchors and pivot).
            var r = textRt.rect;
            Vector2 o = (Vector2)textRt.localPosition;
            float tw = w - pad.x, th = h - pad.y;
            var a = text.alignment;
            float cx = a switch
            {
                TextAnchor.UpperLeft or TextAnchor.MiddleLeft or TextAnchor.LowerLeft => r.xMin + tw / 2f,
                TextAnchor.UpperRight or TextAnchor.MiddleRight or TextAnchor.LowerRight => r.xMax - tw / 2f,
                _ => r.center.x,
            };
            float cy = a switch
            {
                TextAnchor.UpperLeft or TextAnchor.UpperCenter or TextAnchor.UpperRight => r.yMax - th / 2f,
                TextAnchor.LowerLeft or TextAnchor.LowerCenter or TextAnchor.LowerRight => r.yMin + th / 2f,
                _ => r.center.y,
            };
            rt.anchorMin = rt.anchorMax = rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(w, h);
            rt.localScale = textRt.localScale;
            rt.localPosition = o + Vector2.Scale(new Vector2(cx, cy), textRt.localScale);
            plate.color = new Color(plate.color.r, plate.color.g, plate.color.b, alpha * Mathf.Clamp01(text.color.a * 2f));
        }
    }
}
