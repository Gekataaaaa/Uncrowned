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

        /// <summary>Critical hits: orange digits.</summary>
        public static readonly Color CritColor = new(1f, 0.55f, 0.12f);
        static readonly Color CritLabelColor = new(1f, 0.75f, 0.4f);
        static readonly Color Dark = new(0.04f, 0.02f, 0.06f, 0.95f);

        TextMesh text, label;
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

        /// <param name="crit">Adds a small "CRIT" on the left of the number.</param>
        public static void Spawn(Vector2 pos, float amount, Color color, bool big, bool crit = false) => Spawn(pos, amount, color, big, null, crit);

        static TextMesh Make(Transform parent, Vector3 local, string s, int size, Color c, int order, TextAnchor anchor = TextAnchor.MiddleCenter)
        {
            var go = new GameObject("Digits");
            go.transform.SetParent(parent, false);
            go.transform.localPosition = local;
            var tm = go.AddComponent<TextMesh>();
            tm.font = font;
            tm.text = s;
            tm.fontSize = size;
            tm.characterSize = 0.075f;
            tm.anchor = anchor;
            tm.alignment = TextAlignment.Center;
            tm.color = c;
            var mr = go.GetComponent<MeshRenderer>();
            mr.sharedMaterial = font.material;
            mr.sortingOrder = order;
            return tm;
        }

        static void Spawn(Vector2 pos, float amount, Color color, bool big, string text, bool crit = false)
        {
            if (!UI.GameSettings.DamageNumbers) return;
            if (font == null) font = UI.UiKit.Font;

            var go = new GameObject("DamageNumber");
            go.transform.position = pos + new Vector2(Random.Range(-0.3f, 0.3f), 0.7f + Random.Range(0f, 0.25f));
            string s = text ?? UI.UiKit.Num(Mathf.Round(amount));   // 12.3K, 1.25M
            var dn = go.AddComponent<DamageNumber>();
            int size = big ? 96 : 64;
            var dark = new System.Collections.Generic.List<TextMesh>();
            Outline(go.transform, Vector3.zero, s, size, TextAnchor.MiddleCenter, dark);
            dn.text = Make(go.transform, Vector3.zero, s, size, color, 101);
            if (crit)
            {
                // A small "CRIT" just left of the digits, on their baseline-ish middle.
                float half = dn.text.GetComponent<MeshRenderer>().bounds.extents.x;
                var at = new Vector3(-half - 0.08f, -0.05f);
                Outline(go.transform, at, "CRIT", 36, TextAnchor.MiddleRight, dark);
                dn.label = Make(go.transform, at, "CRIT", 36, CritLabelColor, 101, TextAnchor.MiddleRight);
            }
            dn.outline = dark.ToArray();
            dn.color = color;
            dn.baseScale = Vector3.one;
        }

        /// <summary>Four dark copies of a text, one each way, behind it.</summary>
        static void Outline(Transform parent, Vector3 at, string s, int size, TextAnchor anchor, System.Collections.Generic.List<TextMesh> into)
        {
            const float o = 0.045f;
            foreach (var d in new[] { new Vector3(o, -o), new Vector3(-o, -o), new Vector3(o, o), new Vector3(-o, o) })
                into.Add(Make(parent, at + d, s, size, Dark, 100, anchor));
        }

        void Update()
        {
            t += Time.deltaTime;
            transform.position += Vector3.up * (1.4f * Time.deltaTime);
            // Pop: 130% for an instant, settling to full size; fade only in the last 40%.
            transform.localScale = baseScale * (1f + 0.3f * Mathf.Clamp01(1f - t / 0.12f));
            float a = Mathf.Clamp01((Life - t) / (Life * 0.4f));
            text.color = new Color(color.r, color.g, color.b, a);
            if (label != null) label.color = new Color(CritLabelColor.r, CritLabelColor.g, CritLabelColor.b, a);
            foreach (var o in outline) o.color = new Color(Dark.r, Dark.g, Dark.b, Dark.a * a);
            if (t >= Life) Destroy(gameObject);
        }
    }
}
