using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.Enemies;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// The road of the location as a strip at the top: how far the hero has come, the ambushes (skulls), the chests in plain
    /// sight and the gate or the lair at its end. What is behind goes dark. Hidden caches are not on it. Gone during the boss fight.
    /// </summary>
    public class HudRoad : MonoBehaviour
    {
        const float Width = 520f, Gap = 40f;

        StageDirector stage;
        Image fill;
        RectTransform hero;
        readonly List<(Image icon, Image ring, System.Func<bool> done)> marks = new();

        /// <param name="fill">The strip's own fill, made by Hud.Bar.</param>
        public static HudRoad Build(Image strip, Image fill, StageDirector stage)
        {
            var r = strip.gameObject.AddComponent<HudRoad>();
            r.stage = stage;
            r.fill = fill;
            return r;
        }

        void Place()
        {
            var taken = new List<float>();
            float At(float x) => Mathf.Clamp01(x / stage.RoadEnd) * Width;
            bool Free(float at) => at < Width - Gap && !taken.Exists(t => Mathf.Abs(t - at) < Gap);
            foreach (var a in stage.Layout.ambushes)
            {
                float at = Mathf.Min(At((a.x0 + a.x1) / 2f), Width - Gap - 1f);
                taken.Add(at);
                Mark(at, "i_skull", true, () => a.done);
            }
            foreach (var c in stage.Layout.chests)
            {
                if (c.secret || !Free(At(c.pos.x))) continue;
                taken.Add(At(c.pos.x));
                Mark(At(c.pos.x), "i_chest", false, () => c.done);
            }
            Mark(Width, stage.HasBoss ? null : "icon_door", true, () => false);
            var m = UiKit.Image(transform, "Hero", Color.white, new Vector2(0, 0.5f), Vector2.zero, new Vector2(33, 39), ArtKit.Sprite("WorldMap/Icons/hero_marker"));
            m.raycastTarget = false;
            hero = m.rectTransform;
        }

        /// <summary>An icon on the strip; null is the boss's lair. Only the big stops sit in a ring.</summary>
        void Mark(float at, string icon, bool ringed, System.Func<bool> done)
        {
            var left = new Vector2(0, 0.5f);
            Image ring = null;
            if (ringed)
            {
                ring = UiKit.Image(transform, "Ring", Color.white, left, new Vector2(at, 0), new Vector2(56, 56), UiKit.Skin("round_slot"));
                ring.raycastTarget = false;
            }
            var img = UiKit.Image(transform, "Mark", Color.white, left, new Vector2(at, 0), icon == null ? new Vector2(26, 30) : new Vector2(28, 28),
                icon == null ? ArtKit.Sprite("WorldMap/Icons/node_boss") : UiKit.Skin(icon));
            img.raycastTarget = false;
            marks.Add((img, ring, done));
        }

        void Update()
        {
            if (stage == null || stage.Layout == null) return;
            if (hero == null) Place();
            float p = stage.Current == StageDirector.State.Cleared ? 1f : stage.Progress;
            fill.fillAmount = p;
            hero.anchoredPosition = new Vector2(p * Width, 6);
            foreach (var (icon, ring, done) in marks)
            {
                bool d = done();
                icon.color = d ? new Color(0.42f, 0.45f, 0.48f) : Color.white;
                if (ring != null) ring.color = d ? new Color(0.43f, 0.59f, 0.62f) : Color.white;
            }
        }
    }
}
