using UnityEngine;

namespace Uncrowned.Core
{
    /// <summary>
    /// Floating damage number in world space: big bold digits (12.3K, 1.25M) with a dark outline (four dark copies
    /// behind), a quick pop, then it rises and fades out.
    /// </summary>
    public class DamageNumber : MonoBehaviour
    {
        static Font font;

        TextMesh text;
        TextMesh[] outline;
        float t;
        const float Life = 0.85f;
        Color color;
        Vector3 baseScale;

        /// <summary>A word instead of a number ("Dodge", "Block").</summary>
        public static void SpawnText(Vector2 pos, string text, Color color)
        {
            if (!UI.GameSettings.DamageNumbers) return;
            Spawn(pos, 0f, color, false, text);
        }

        public static void Spawn(Vector2 pos, float amount, Color color, bool big) => Spawn(pos, amount, color, big, null);

        static TextMesh Make(Transform parent, Vector3 local, string s, bool big, Color c, int order)
        {
            var go = new GameObject("Digits");
            go.transform.SetParent(parent, false);
            go.transform.localPosition = local;
            var tm = go.AddComponent<TextMesh>();
            tm.font = font;
            tm.text = s;
            tm.fontSize = big ? 96 : 64;
            tm.fontStyle = FontStyle.Bold;
            tm.characterSize = 0.075f;
            tm.anchor = TextAnchor.MiddleCenter;
            tm.alignment = TextAlignment.Center;
            tm.color = c;
            var mr = go.GetComponent<MeshRenderer>();
            mr.sharedMaterial = font.material;
            mr.sortingOrder = order;
            return tm;
        }

        static void Spawn(Vector2 pos, float amount, Color color, bool big, string text)
        {
            if (!UI.GameSettings.DamageNumbers) return;
            if (font == null) font = UI.UiKit.Font;

            var go = new GameObject("DamageNumber");
            go.transform.position = pos + new Vector2(Random.Range(-0.3f, 0.3f), 0.7f + Random.Range(0f, 0.25f));
            string s = text ?? UI.UiKit.Num(Mathf.Round(amount));   // 12.3K, 1.25M
            var dn = go.AddComponent<DamageNumber>();
            const float o = 0.045f;
            var dark = new Color(0.04f, 0.02f, 0.06f, 0.95f);
            dn.outline = new[]
            {
                Make(go.transform, new Vector3(o, -o), s, big, dark, 100), Make(go.transform, new Vector3(-o, -o), s, big, dark, 100),
                Make(go.transform, new Vector3(o, o), s, big, dark, 100), Make(go.transform, new Vector3(-o, o), s, big, dark, 100),
            };
            dn.text = Make(go.transform, Vector3.zero, s, big, color, 101);
            dn.color = color;
            dn.baseScale = Vector3.one;
        }

        void Update()
        {
            t += Time.deltaTime;
            transform.position += Vector3.up * (1.4f * Time.deltaTime);
            // Pop: 130% for an instant, settling to full size; fade only in the last 40%.
            transform.localScale = baseScale * (1f + 0.3f * Mathf.Clamp01(1f - t / 0.12f));
            float a = Mathf.Clamp01((Life - t) / (Life * 0.4f));
            text.color = new Color(color.r, color.g, color.b, a);
            foreach (var o in outline) o.color = new Color(0.04f, 0.02f, 0.06f, 0.95f * a);
            if (t >= Life) Destroy(gameObject);
        }
    }
}
