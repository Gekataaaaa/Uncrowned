using Uncrowned.Items;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// Makes Mythic names shimmer through the rainbow in rich text: wherever the text has the placeholder colour
    /// <see cref="Item.MythicHex"/>, it is swapped every frame for the current <see cref="Item.Mythic"/> colour.
    /// Costs nothing for texts without it. UiKit.Text and the HUD add this to their texts.
    /// </summary>
    [RequireComponent(typeof(Text))]
    public class MythicShimmer : MonoBehaviour
    {
        Text text;
        string template, written;
        float next;

        void Awake() => text = GetComponent<Text>();

        void LateUpdate()
        {
            string t = text.text;
            if (t != written)   // changed by its owner (or by InlineCoins): take it as the new template
            {
                template = t != null && t.Contains(Item.MythicHex) ? t : null;
                written = t;
                next = 0f;
            }
            if (template == null || Time.unscaledTime < next) return;
            next = Time.unscaledTime + 0.05f;   // 20 colour steps a second is smooth enough and spares the text rebuilds
            written = template.Replace(Item.MythicHex, "#" + ColorUtility.ToHtmlStringRGB(Item.Mythic()));
            text.text = written;
        }
    }
}

namespace Uncrowned.UI
{
    /// <summary>
    /// The cell of a Mythic item: its frame and fill (UiKit.CellFill: "Fill" and its "Lower" half) follow the
    /// rainbow colour every frame. Added by the screens that draw item cells.
    /// </summary>
    public class MythicTint : MonoBehaviour
    {
        static readonly Color Dark = new(0.06f, 0.05f, 0.08f);
        UnityEngine.UI.Image frame, fill, lower;

        /// <summary>One image that takes the rainbow colour as it is (a slider's bar).</summary>
        public static void Follow(UnityEngine.UI.Image image) => image.gameObject.AddComponent<MythicTint>().frame = image;

        public static void On(GameObject cell, bool frameToo)
        {
            var t = cell.AddComponent<MythicTint>();
            if (frameToo) t.frame = cell.GetComponent<UnityEngine.UI.Image>();
            var f = cell.transform.Find("Fill");
            if (f != null)
            {
                t.fill = f.GetComponent<UnityEngine.UI.Image>();
                var l = f.Find("Lower");
                if (l != null) t.lower = l.GetComponent<UnityEngine.UI.Image>();
            }
        }

        void Update()
        {
            var c = Uncrowned.Items.Item.Mythic();
            if (frame != null) frame.color = c;
            if (fill != null) fill.color = Color.Lerp(Dark, c, 0.28f);
            if (lower != null) lower.color = Color.Lerp(Dark, c, 0.55f);
        }
    }
}
