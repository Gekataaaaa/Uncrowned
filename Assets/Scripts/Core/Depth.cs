using UnityEngine;

namespace Uncrowned.Core
{
    /// <summary>
    /// How far a thing is from the player's plane, told by its brightness: the hero, monsters and what can be used
    /// are at full light; everything behind them is darker and cooler the further back it stands.
    /// </summary>
    public static class Depth
    {
        public const float Wall = 0.5f;       // things on the back wall (statues, towers, faces), hanging things
        public const float Prop = 0.55f;      // props on the road's far edge
        public const float Rubble = 0.5f;     // pebbles and grass on the far edge
        public const float Building = 0.78f;  // houses, the forge, landmarks
        public const float Near = 0.8f;       // rubble and grass at the hero's feet
        public const float Road = 0.82f;      // the top of the road
        public const float Flame = 0.85f;     // what burns or glows keeps its light
        public const float PropLight = 0.55f; // a crystal's glow behind the hero

        /// <summary>Darkens a picture to `k`, a hint cooler.</summary>
        public static void Push(SpriteRenderer sr, float k)
        {
            if (sr != null) sr.color = new Color(k, k, Mathf.Min(1f, k * 1.1f), sr.color.a);
        }

        /// <summary>The same, but fires and lamps stay near their own brightness.</summary>
        public static void PushProp(SpriteRenderer sr, string path, float k) => Push(sr, Burns(path) ? Mathf.Max(k, Flame) : k);

        static bool Burns(string path) => System.IO.Path.GetFileName(path) is
            "iron_brazier" or "candelabra" or "lamp_post" or "ember_pile" or "burning_tree" or "eye_chandelier" or "hanging_censer";
    }

    /// <summary>A thin pale rim around the hero: the same frame in one flat colour, a pixel out on each side, behind him.</summary>
    public class HeroRim : MonoBehaviour
    {
        static readonly Vector2[] Sides = { Vector2.left, Vector2.right, Vector2.up, Vector2.down };
        static readonly Color Rim = new(0.72f, 0.8f, 1f, 0.4f);
        static Material flat;
        SpriteRenderer body;
        readonly SpriteRenderer[] copies = new SpriteRenderer[4];

        public static void Add(SpriteRenderer body)
        {
            var r = body.gameObject.AddComponent<HeroRim>();
            r.body = body;
            if (flat == null) flat = new Material(Shader.Find("GUI/Text Shader") ?? UI.UiKit.Font.material.shader) { hideFlags = HideFlags.HideAndDontSave };
            for (int i = 0; i < 4; i++)
            {
                var go = new GameObject("Rim");
                go.transform.SetParent(body.transform, false);
                go.transform.localPosition = Sides[i] / ArtKit.PPU;
                var sr = go.AddComponent<SpriteRenderer>();
                sr.sharedMaterial = flat;
                sr.color = Rim;
                sr.sortingOrder = body.sortingOrder - 1;
                r.copies[i] = sr;
            }
        }

        void LateUpdate()
        {
            foreach (var c in copies)
            {
                c.sprite = body.sprite;
                c.flipX = body.flipX;
                c.enabled = body.enabled;
            }
        }
    }
}
