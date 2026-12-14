using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// The UI's scale in fixed steps, not any value the window gives. The font is crisp only at whole multiples of
    /// 16 px (<see cref="CrispText"/>), so with a smooth scale the boxes grew with the window while the letters
    /// jumped, and text sat loose or cramped by turns. Here the canvas takes the biggest step at which the
    /// 1920x1080 layout still fits the window, and between steps nothing changes size. The steps are thirds, so text
    /// made 48 units tall is 16, 32, 48, 64 px... at every step; 16 and 32 stay crisp at x1, x2, x3.
    /// </summary>
    [RequireComponent(typeof(CanvasScaler))]
    public class StepScaler : MonoBehaviour
    {
        public static readonly float[] Steps = { 0.5f, 2f / 3f, 1f, 4f / 3f, 2f, 8f / 3f, 3f };
        public const float RefW = 1920f, RefH = 1080f;

        CanvasScaler scaler;
        int w, h;

        void Awake()
        {
            scaler = GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ConstantPixelSize;
            Apply();
        }

        void Update()
        {
            if (Screen.width != w || Screen.height != h) Apply();
        }

        void Apply()
        {
            w = Screen.width;
            h = Screen.height;
            scaler.scaleFactor = For(w, h);
        }

        /// <summary>The step for a window: the largest that fits the reference layout (a little short is allowed).</summary>
        public static float For(int width, int height)
        {
            float fit = Mathf.Min(width / RefW, height / RefH) * 1.02f;
            float s = Steps[0];
            foreach (var step in Steps) if (step <= fit) s = step;
            return s;
        }
    }
}
