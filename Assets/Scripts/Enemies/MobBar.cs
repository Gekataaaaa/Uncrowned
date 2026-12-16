using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Enemies
{
    /// <summary>
    /// Health bar over a monster's head with its level in a badge on the left (Darkrise style). Elites get a gold
    /// frame and an orange bar; the white "chip" behind the fill shows the last hit draining away. Bosses use the
    /// big bar in the HUD instead. Sprites and a TextMesh, no canvas per monster.
    /// </summary>
    public class MobBar : MonoBehaviour
    {
        const float Width = 1.0f, Height = 0.13f;

        Enemy enemy;
        Health hp;
        Transform root, fill, chip;
        TextMesh level;
        SpriteRenderer[] parts;
        float[] baseAlpha;
        float chipValue = 1f, fade = 1f;
        SpriteRenderer frame, badgeFrame, fillSr;
        bool wasElite;
        int lastTier = -1;

        void Start()
        {
            enemy = GetComponent<Enemy>();
            hp = GetComponent<Health>();
            var col = GetComponent<BoxCollider2D>();
            // over the sprite's top, not the collider's: the collider is only 0.8 of its height (Enemy.Spawn), so on tall
            // mobs the bar lay across the face
            float top = col != null ? col.size.y * (1f / 0.8f - 0.5f) + col.offset.y : 0.8f;

            root = new GameObject("Mob Bar").transform;
            root.SetParent(transform, false);
            root.localPosition = new Vector3(0, top + 0.14f, 0);
            bool elite = enemy != null && enemy.Elite;
            var frameColor = elite ? new Color(0.93f, 0.75f, 0.32f) : new Color(0.05f, 0.04f, 0.07f);

            frame = Rect("Frame", 0, Width + 0.06f, Height + 0.06f, frameColor, 40);
            Rect("Back", 0, Width, Height, new Color(0.12f, 0.04f, 0.06f), 41);
            chip = Rect("Chip", 0, Width, Height, new Color(1f, 0.95f, 0.85f, 0.9f), 42).transform;
            fillSr = Rect("Fill", 0, Width, Height, elite ? new Color(1f, 0.55f, 0.15f) : new Color(0.86f, 0.16f, 0.16f), 43);
            fill = fillSr.transform;
            wasElite = elite;
            // Level badge on the left.
            float bx = -Width / 2f - 0.24f;
            badgeFrame = Rect("Badge Frame", bx, 0.42f, 0.34f, frameColor, 40);
            Rect("Badge", bx, 0.36f, 0.28f, new Color(0.1f, 0.08f, 0.14f), 41);
            var lt = new GameObject("Level");
            lt.transform.SetParent(root, false);
            lt.transform.localPosition = new Vector3(bx, 0.005f, 0);
            level = lt.AddComponent<TextMesh>();
            level.font = UI.UiKit.Font;
            level.GetComponent<MeshRenderer>().sharedMaterial = UI.UiKit.Font.material;
            level.GetComponent<MeshRenderer>().sortingOrder = 44;
            level.fontSize = 48;
            level.characterSize = 0.05f;
            level.anchor = TextAnchor.MiddleCenter;
            level.alignment = TextAlignment.Center;
            level.color = elite ? new Color(1f, 0.85f, 0.4f) : new Color(0.95f, 0.92f, 0.85f);
            parts = root.GetComponentsInChildren<SpriteRenderer>();
            baseAlpha = new float[parts.Length];
            for (int i = 0; i < parts.Length; i++) baseAlpha[i] = parts[i].color.a;
        }

        SpriteRenderer Rect(string name, float x, float w, float h, Color c, int order)
        {
            var go = new GameObject(name);
            go.transform.SetParent(root, false);
            go.transform.localPosition = new Vector3(x, 0, 0);
            go.transform.localScale = new Vector3(w, h, 1);
            return SpriteFactory.AddRenderer(go, SpriteFactory.Square, c, order);
        }

        static void SetWidth(Transform t, float frac)
        {
            // Left-anchored: the bar shrinks toward its left end.
            frac = Mathf.Clamp01(frac);
            t.localScale = new Vector3(Width * frac, Height, 1);
            t.localPosition = new Vector3(-Width / 2f + Width * frac / 2f, 0, 0);
        }

        void LateUpdate()
        {
            if (hp == null || root == null) return;
            if (enemy != null && enemy.Tier != lastTier)
            {
                lastTier = enemy.Tier;
                level.text = Items.LootTable.MonsterLevel(lastTier).ToString();
            }
            if (enemy != null && enemy.Elite && !wasElite)
            {
                // Became empowered after the bar was built: gold frame, orange bar.
                wasElite = true;
                frame.color = badgeFrame.color = new Color(0.93f, 0.75f, 0.32f);
                fillSr.color = new Color(1f, 0.55f, 0.15f);
                level.color = new Color(1f, 0.85f, 0.4f);
                for (int i = 0; i < parts.Length; i++) baseAlpha[i] = parts[i].color.a;
            }
            float v = hp.max > 0 ? hp.Current / hp.max : 0f;
            chipValue = v >= chipValue ? v : Mathf.MoveTowards(chipValue, v, Time.deltaTime * 0.8f);
            SetWidth(fill, v);
            SetWidth(chip, chipValue);
            // Keep it upright and unmirrored whatever the body does, and fade it out with the monster.
            var s = transform.lossyScale;
            root.localScale = new Vector3(1f / Mathf.Max(0.01f, Mathf.Abs(s.x)), 1f / Mathf.Max(0.01f, Mathf.Abs(s.y)), 1);
            fade = Mathf.MoveTowards(fade, hp.IsDead ? 0f : 1f, Time.deltaTime * 4f);
            for (int i = 0; i < parts.Length; i++) { var c = parts[i].color; c.a = baseAlpha[i] * fade; parts[i].color = c; }
            var lc = level.color; lc.a = fade; level.color = lc;
        }
    }
}
