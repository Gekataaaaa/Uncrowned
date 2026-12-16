using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// What a picture means, on a small plate by the cursor while it rests there. The windows show icons and numbers;
    /// the words are here. One plate serves them all.
    /// </summary>
    public class Tip : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler
    {
        const float Widest = 520;

        string text;
        static Tip over;
        static float left;   // when the cursor (or the picture under it) went away
        static RectTransform plate, canvas;
        static Text label;

        public static void On(GameObject go, string text)
        {
            if (string.IsNullOrEmpty(text)) return;
            if (go.TryGetComponent<Graphic>(out var g)) g.raycastTarget = true;
            (go.TryGetComponent<Tip>(out var t) ? t : go.AddComponent<Tip>()).text = text;
        }

        public void OnPointerEnter(PointerEventData e)
        {
            over = this;
            if (plate == null) Build();
            canvas.gameObject.SetActive(true);
            label.text = text;
            Place();
        }

        public void OnPointerExit(PointerEventData e) { if (over == this) Hide(); }
        void OnDisable() { if (over == this) Hide(); }

        static void Hide()
        {
            over = null;
            left = Time.unscaledTime;
        }

        /// <summary>Moves the plate with the cursor (here, so that hundreds of tips need no update of their own) and takes it away a moment after its picture is gone: a window that redraws itself under the cursor puts
        /// a new picture there at once, and the plate must not blink.</summary>
        class Keeper : MonoBehaviour
        {
            void LateUpdate()
            {
                if (over != null) Place();
                else if (Time.unscaledTime - left > 0.12f) gameObject.SetActive(false);
            }
        }

        static void Build()
        {
            canvas = (RectTransform)UiKit.Canvas("Tip Canvas", 600);
            Destroy(canvas.GetComponent<GraphicRaycaster>());
            canvas.gameObject.AddComponent<Keeper>();
            var img = UiKit.Sliced(UiKit.Image(canvas, "Plate", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero), "inset_9s4");
            img.raycastTarget = false;
            plate = img.rectTransform;
            label = UiKit.Text(plate, "", 24, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(Widest, 200));
            label.horizontalOverflow = HorizontalWrapMode.Wrap;
            label.verticalOverflow = VerticalWrapMode.Overflow;
        }

        /// <summary>Above and right of the cursor, kept whole on the screen.</summary>
        static void Place()
        {
            var size = new Vector2(Mathf.Min(label.preferredWidth, Widest) + 36, label.preferredHeight + 24);
            plate.sizeDelta = size;
            var mouse = UnityEngine.InputSystem.Mouse.current;
            if (mouse == null || !RectTransformUtility.ScreenPointToLocalPointInRectangle(canvas, mouse.position.ReadValue(), null, out var p)) return;
            var half = canvas.rect.size / 2f;
            p += new Vector2(size.x / 2f + 18, size.y / 2f + 14);
            if (p.x + size.x / 2f > half.x) p.x -= size.x + 36;
            if (p.y + size.y / 2f > half.y) p.y -= size.y + 40;
            plate.anchoredPosition = p;
        }
    }
}
