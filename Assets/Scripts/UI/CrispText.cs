using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// Keeps a pixel font crisp. Alagard is drawn on a 16 px grid and reads cleanly only at whole multiples of that
    /// on the screen (16, 32, 48 px); at 19 or 25 px, or at 28 x the canvas's 0.67 scale, its strokes come out one
    /// and two pixels wide at random. So the size a text was given (in canvas units) is turned into the nearest
    /// whole multiple on the screen, a best-fit text takes the biggest multiple that fits
    /// its box. Where even 16 px does not fit the box (small windows) the text keeps the size it was made for. Its shadow and outline move by whole screen pixels. Redone when the screen scale,
    /// the size or (for best fit) the text changes. Added by <see cref="UiKit.Text"/> (not the 3x5 glyph font of PixelText).
    /// </summary>
    [RequireComponent(typeof(Text)), DefaultExecutionOrder(10)]   // after InlineCoins has put the room for its icons in
    public class CrispText : MonoBehaviour
    {
        public const int Grid = 16;

        Text t;
        Canvas root;
        float scale = -1f;
        int designed, applied = -1, fitMax, fitMin;
        bool fit;
        string fitText;
        Shadow[] effects;
        Vector2[] distances;

        void Awake() => t = GetComponent<Text>();

        void OnEnable() => scale = -1f;

        void LateUpdate()
        {
            if (root == null)
            {
                var c = GetComponentInParent<Canvas>();
                if (c == null) return;
                root = c.rootCanvas;
                if (root.renderMode == RenderMode.WorldSpace) { enabled = false; return; }
                effects = GetComponents<Shadow>();   // Outline is a Shadow too
                distances = new Vector2[effects.Length];
                for (int i = 0; i < effects.Length; i++) distances[i] = effects[i].effectDistance;
            }
            if (t.fontSize != applied || t.resizeTextForBestFit)
            {
                // set from outside since the last pass: that is the size meant now
                designed = t.fontSize;
                fit = t.resizeTextForBestFit;
                fitMax = fit ? Mathf.Max(t.resizeTextMaxSize, 1) : designed;
                fitMin = fit ? Mathf.Clamp(t.resizeTextMinSize, 1, fitMax) : designed;
                t.resizeTextForBestFit = false;
                scale = -1f;
            }
            float s = root.scaleFactor;
            if (Mathf.Approximately(s, scale) && (!fit || fitText == t.text)) return;
            scale = s;
            fitText = t.text;

            // the nearest whole multiple; a best-fit text (titles, buttons) starts one up and steps down until it fits
            int n = fit ? Mathf.CeilToInt(fitMax * s / Grid - 0.1f) : Mathf.RoundToInt(designed * s / Grid);
            if (fit && n > 1 && Size(n, s) > fitMax * 1.45f) n--;   // not much past the size it was given
            n = Mathf.Max(1, n);
            if (fit)
                while (n > 1 && !Fits(Size(n, s))) n--;
            int size = Size(n, s);
            // A small window (UI scale 2/3 or 1/2) has too few pixels for the font's smallest clean size (16 px)
            // in this box: at 16 px it would be 1.5-2x the size it was made for and spill out of its frame. Then
            // fitting wins over crispness: the size it was made for (best fit: the largest that fits, down to
            // its minimum), drawn a little softer.
            var laid = ((RectTransform)transform).rect.size;   // zero before a layout group has placed it: no box to fit yet
            if ((fit || size > designed) && laid.x >= 1 && laid.y >= 1 && !Fits(size))
            {
                size = Mathf.Min(size, fit ? fitMax : designed);
                if (fit) while (size > fitMin && !Fits(size)) size--;
            }
            t.fontSize = applied = size;
            if (TryGetComponent<InlineCoins>(out var coins)) coins.Follow();
            // grown past what its box was made for (the 16 px minimum on a small screen): Unity drops a line that
            // does not fit the box's height altogether, so it may hang out of the box instead
            if (applied > (fit ? fitMax : designed)) t.verticalOverflow = VerticalWrapMode.Overflow;

            for (int i = 0; i < effects.Length; i++)
            {
                var d = distances[i];
                effects[i].effectDistance = new Vector2(Whole(d.x, s), Whole(d.y, s));
            }
        }

        static int Size(int n, float s) => Mathf.RoundToInt(n * Grid / s);

        static float Whole(float d, float s) => d == 0 ? 0 : Mathf.Sign(d) * Mathf.Max(1, Mathf.Round(Mathf.Abs(d) * s)) / s;

        bool Fits(int size)
        {
            var box = ((RectTransform)transform).rect.size;
            float tall = box.y * 1.3f + 0.5f;   // a line's box is taller than its letters: they may reach past it a little
            var set = t.GetGenerationSettings(box);
            set.fontSize = size;
            set.resizeTextForBestFit = false;
            var gen = t.cachedTextGeneratorForLayout;
            float ppu = t.pixelsPerUnit;
            if (t.horizontalOverflow == HorizontalWrapMode.Wrap)
            {
                // wrapped: fits if no word is wider than the box and the lines fit its height
                return gen.GetPreferredHeight(t.text, set) / ppu <= tall && LongestWord(gen, set, ppu) <= box.x + 0.5f;
            }
            return gen.GetPreferredWidth(t.text, set) / ppu <= box.x + 0.5f && gen.GetPreferredHeight(t.text, set) / ppu <= tall;
        }

        float LongestWord(TextGenerator gen, TextGenerationSettings set, float ppu)
        {
            set.horizontalOverflow = HorizontalWrapMode.Overflow;
            float w = 0;
            foreach (var word in t.text.Split(' ', '\n'))
                if (word.Length > 0) w = Mathf.Max(w, gen.GetPreferredWidth(word, set) / ppu);
            return w;
        }
    }
}
