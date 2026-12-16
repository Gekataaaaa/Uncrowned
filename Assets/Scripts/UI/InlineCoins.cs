using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// Draws an icon inside a uGUI Text wherever the text has its mark (<see cref="UiKit.Coin"/>, Crystal, Scrap and the
    /// others beside them): prices read "120 ¤" in code and show a coin on screen. The mark becomes a clear "M"
    /// (the room the icon takes), and an Image is laid over it from the text generator's character positions.
    /// UiKit.Text adds this to every text.
    /// </summary>
    [RequireComponent(typeof(Text))]
    public class InlineCoins : MonoBehaviour
    {
        const string Spacer = "<color=#00000000>M</color>";
        Text text;
        string shown;
        readonly List<Image> icons = new();
        readonly List<int> marks = new();
        readonly List<char> kinds = new();   // which icon each mark is, in order
        TextGenerator gen;
        Vector2 laidSize;

        void Awake() => text = GetComponent<Text>();

        void LateUpdate()
        {
            string t = text.text;
            if (t != shown)
            {
                if (t != null && t.IndexOfAny(UiKit.Marks) >= 0)
                {
                    kinds.Clear();
                    var sb = new System.Text.StringBuilder();
                    foreach (char c in t)
                        if (System.Array.IndexOf(UiKit.Marks, c) >= 0) { kinds.Add(c); sb.Append(Spacer); }
                        else sb.Append(c);
                    text.text = t = sb.ToString();
                }
                shown = t;
                laidSize = -Vector2.one;
            }
            Follow();
        }

        /// <summary>Lays the icons again where the text's size changed (CrispText calls it the moment it does).</summary>
        public void Follow()
        {
            var size = text.rectTransform.rect.size;
            if (size != laidSize || text.fontSize != laidFont) Lay(size);
        }

        int laidFont;

        void Lay(Vector2 size)
        {
            laidSize = size;
            laidFont = text.fontSize;
            marks.Clear();
            if (shown != null && shown.Contains(Spacer))
                for (int i = shown.IndexOf(Spacer); i >= 0; i = shown.IndexOf(Spacer, i + Spacer.Length))
                    marks.Add(i + Spacer.IndexOf('>') + 1);   // the "M"

            gen ??= new TextGenerator();
            if (marks.Count > 0) gen.Populate(shown, text.GetGenerationSettings(size));
            float ppu = text.pixelsPerUnit;
            int fontSize = gen.fontSizeUsedForBestFit > 0 && text.resizeTextForBestFit ? gen.fontSizeUsedForBestFit : text.fontSize;
            float icon = fontSize * 0.95f / ppu;
            var lines = marks.Count > 0 ? gen.lines : null;
            var chars = marks.Count > 0 ? gen.characters : null;
            for (int k = 0; k < Mathf.Max(marks.Count, icons.Count); k++)
            {
                bool on = k < marks.Count && marks[k] < chars.Count;
                if (k >= icons.Count)
                {
                    if (!on) break;
                    var img = UiKit.Image(transform, "Coin", Color.white, text.rectTransform.pivot, Vector2.zero, Vector2.one);
                    img.raycastTarget = false;
                    img.preserveAspect = true;
                    icons.Add(img);
                }
                icons[k].gameObject.SetActive(on);
                if (!on) continue;
                icons[k].sprite = UiKit.MarkIcon(k < kinds.Count ? kinds[k] : UiKit.CoinChar);
                var ch = chars[marks[k]];
                var line = lines[0];
                foreach (var l in lines) if (l.startCharIdx <= marks[k]) line = l;
                var rt = icons[k].rectTransform;
                rt.anchorMin = rt.anchorMax = text.rectTransform.pivot;
                rt.sizeDelta = new Vector2(icon, icon);
                rt.anchoredPosition = new Vector2((ch.cursorPos.x + ch.charWidth / 2f) / ppu, (line.topY - line.height * 0.45f) / ppu);
                var c = text.color;
                icons[k].color = new Color(1, 1, 1, c.a);
            }
        }
    }
}
