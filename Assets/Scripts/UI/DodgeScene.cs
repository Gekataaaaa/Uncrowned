using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.Enemies;
using Uncrowned.Scenes;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// The little play on the death screen: on the location's own ground the killer strikes his fatal blow again and again, with
    /// his own frames, and the hero gets away from it the way DodgeTips says. The danger is red (UI/Hollows/fx_*, drawn by
    /// Tools/ArtGen/dodge_icons.py). Everything stands at one scale, so a boss is as big beside him as in the fight.
    /// </summary>
    public class DodgeScene : MonoBehaviour
    {
        const float Cycle = 3.4f, Hit = 1.5f;   // seconds: the whole play, and the moment the blow lands
        const float Ground = 44f;

        static readonly Color Hurt = new(1f, 0.55f, 0.5f);

        string way;
        float t, k, w, mobX, heroX, mobUp;
        BossAnimator.Reel reel;
        Image mob, hero, danger, shadow, cap;
        readonly List<Image> minions = new();

        public static void Build(RectTransform box, string zone, int index, string look, string move, string swing, string way, string minion)
        {
            var size = box.sizeDelta - new Vector2(8, 8);
            var mid = new Vector2(0.5f, 0.5f);
            var clip = UiKit.Rect(box, "Clip", mid, Vector2.zero, size);
            clip.gameObject.AddComponent<RectMask2D>();
            var s = clip.gameObject.AddComponent<DodgeScene>();
            var still = ArtKit.Sprite("Mobs/" + look, warnIfMissing: false);
            s.way = way;
            s.w = size.x;
            s.reel = BossAnimator.ReelOf(look, move, swing);
            // as big as he fits, in half steps; under 1.5 the backdrop would not reach the top
            s.k = Mathf.Clamp(Mathf.Floor((size.y - Ground - 6f) / still.rect.height * 2f) / 2f, 1.5f, 3f);
            s.mobUp = StageTheme.Flies(look) ? 12f * s.k : 0f;
            bool close = way is "behind" or "hold";
            s.mobX = s.w * (close ? 0.52f : 0.72f);
            s.heroX = close ? s.mobX - (still.rect.width / 2f + 24f) * s.k : s.w * (way == "away" ? 0.38f : 0.24f);
            s.heroX = Mathf.Max(s.heroX, 20f * s.k);

            var back = UiKit.Rect(clip, "Back", mid, Vector2.zero, size);
            LocationPreview.Backdrop(back, zone, index, new Color(0.74f, 0.74f, 0.78f), s.k, Ground);

            s.shadow = s.Put("fx_shadow");
            if (way == "minions" && minion != null)
                for (int i = 0; i < 2; i++)
                {
                    var m = UiKit.Image(clip, "Minion", Color.white, Vector2.zero, Vector2.zero, Vector2.zero);
                    m.raycastTarget = false;
                    s.Set(m, ArtKit.Sprite("Mobs/" + minion), s.heroX + (34f + i * 24f) * s.k, StageTheme.Flies(minion) ? 10f * s.k : 0f);
                    s.minions.Add(m);
                }
            s.mob = s.Put(null);
            s.hero = s.Put(null);
            s.danger = s.Put(way switch { "jump" => "fx_wave", "roll" => "fx_bolt", "away" => "fx_fall", "behind" => "fx_slash", "hold" => "fx_dome", "potion" => "s_burn", _ => null });
            if (way == "hold") s.danger.rectTransform.sizeDelta *= Mathf.Max(1f, still.rect.height * 1.1f / s.danger.sprite.rect.height);   // all of him under it
            string key = way == "roll" ? "Ctrl" : way == "jump" ? "Space" : null;
            if (key != null) s.cap = KeyIcons.Place(clip, key, Vector2.zero, new Vector2(s.heroX, 22));
            s.Update();
        }

        Image Put(string skin)
        {
            var i = UiKit.Image(transform, skin ?? "Actor", Color.clear, Vector2.zero, Vector2.zero, Vector2.zero, skin != null ? UiKit.Skin(skin) : null);
            i.raycastTarget = false;
            if (skin != null) i.rectTransform.sizeDelta = i.sprite.rect.size * k;
            return i;
        }

        /// <summary>A sprite by its own pivot (the feet) at x, `up` over the road.</summary>
        void Set(Image i, Sprite s, float x, float up, bool flip = false)
        {
            if (s == null) return;
            i.sprite = s;
            i.rectTransform.pivot = new Vector2(s.pivot.x / s.rect.width, s.pivot.y / s.rect.height);
            i.rectTransform.sizeDelta = s.rect.size * k;
            i.rectTransform.localScale = new Vector3(flip ? -1 : 1, 1, 1);
            i.rectTransform.anchoredPosition = new Vector2(Mathf.Round(x), Mathf.Round(Ground - k + up));
        }

        void Hero(string anim, int frame, float x, float up = 0, bool flip = false) =>
            Set(hero, ArtKit.Sprite("Hero/knight_" + anim + frame, warnIfMissing: false), x, up, flip);

        static int Step(float s, int n) => Mathf.Clamp((int)(s * n), 0, n - 1);

        void At(Image i, float x, float up, Color c)
        {
            i.color = c;
            i.rectTransform.anchoredPosition = new Vector2(Mathf.Round(x), Mathf.Round(Ground + up));
        }

        void Update()
        {
            t += Time.unscaledDeltaTime;
            if (t > Cycle) t %= Cycle;
            float u = t - Hit;   // seconds from the blow

            Set(mob, reel.At(u, t), mobX, mobUp);
            mob.color = Color.white;
            int idle = (int)(t / 0.18f) % 4;
            Hero("idle", idle, heroX);
            Color tint = Color.white;
            danger.color = shadow.color = Color.clear;
            bool press = false;

            switch (way)
            {
                case "jump":
                {
                    // a wave runs along the floor under him
                    const float run = 0.95f;
                    float from = mobX - 16f * k, meet = run * (from - heroX) / (from + 40f);
                    if (u > 0 && u < run) At(danger, Mathf.Lerp(from, -40f, u / run), 4f * k, Color.white);
                    float s = (u - meet + 0.3f) / 0.6f;
                    press = s > 0 && s < 0.4f;
                    if (s > 0 && s < 1) Hero("jump", s < 0.5f ? 1 : 2, heroX, 4f * 24f * k * s * (1 - s));
                    break;
                }
                case "roll":
                {
                    // he goes through what flies at him
                    const float run = 0.6f;
                    float from = mobX - 16f * k, far = Mathf.Min(77f * k, mobX - heroX - 34f * k), meet = run * (from - heroX - far / 2f) / (from + 60f);
                    if (u > 0 && u < run) At(danger, Mathf.Lerp(from, -60f, u / run), 15f * k, Color.white);
                    float s = (u - meet + 0.18f) / 0.36f;
                    press = s > 0 && s < 1;
                    if (press) Hero("roll", Step(s, 5), heroX + far * s);
                    else if (s >= 1) Hero("idle", idle, heroX + far);
                    break;
                }
                case "away":
                {
                    // the shadow grows where he stands; he steps back
                    float fall = (u + 0.1f) / 0.45f, grow = Mathf.Clamp01((u + 0.9f) / 1.2f), s = (u + 0.55f) / 0.65f, step = 40f * k;
                    if (grow > 0 && fall < 1.6f)
                    {
                        At(shadow, heroX, 0, new Color(1, 1, 1, 0.35f + 0.5f * grow));
                        shadow.rectTransform.localScale = new Vector3(0.3f + 0.7f * grow, 1, 1);
                    }
                    if (fall > 0 && fall < 1.6f) At(danger, heroX, Mathf.Lerp(190f, 8f * k, fall * fall), new Color(1, 1, 1, Mathf.Clamp01((1.6f - fall) / 0.4f)));
                    if (s > 0 && s < 1) Hero("walk", (int)(t / 0.1f) % 3, heroX - step * s, flip: true);
                    else if (s >= 1) Hero("idle", idle, heroX - step);
                    break;
                }
                case "behind":
                {
                    // through him while the arm is up, and a blow in the back
                    float far = 2f * (mobX - heroX), s = (u + 0.4f) / 0.36f, hit = (u - 0.3f) / 0.4f;
                    if (u > 0 && u < 0.3f) At(danger, (mobX + heroX) / 2f, 16f * k, new Color(1, 1, 1, 1 - u / 0.3f));
                    if (s > 0 && s < 1) Hero("roll", Step(s, 5), heroX + far * s);
                    else if (hit > 0 && hit < 1) Hero("atkA", Step(hit, 5), heroX + far, flip: true);
                    else if (s >= 1) Hero("idle", idle, heroX + far, flip: true);
                    if (hit > 0.4f && hit < 0.8f) mob.color = Hurt;
                    break;
                }
                case "hold":
                {
                    // he waits while the guard is up, then strikes
                    float s = (u - 1f) / 0.4f;
                    if (u > -0.5f && u < 0.8f) At(danger, mobX, danger.rectTransform.sizeDelta.y / 2f - k, new Color(1, 1, 1, 0.75f + 0.25f * Mathf.Sin(t * 9f)));
                    if (s > 0 && s < 1) Hero("atkA", Step(s, 5), heroX);
                    if (s > 0.4f && s < 0.8f) mob.color = Hurt;
                    break;
                }
                case "minions":
                {
                    for (int i = 0; i < minions.Count; i++)
                    {
                        float s = (t - 0.5f - i * 0.9f) / 0.4f;
                        if (s > 0 && s < 1) Hero("atkA", Step(s, 5), heroX + i * 24f * k);
                        else if (s >= 1) Hero("idle", idle, heroX + i * 24f * k);
                        minions[i].color = new Color(1, s > 0.4f ? 0.55f : 1, s > 0.4f ? 0.5f : 1, 1 - Mathf.Clamp01((s - 0.4f) / 0.8f));
                    }
                    break;
                }
                case "potion":
                {
                    // he burns, then drinks
                    bool drunk = u > 0;
                    danger.sprite = UiKit.Skin(drunk ? "p_heal" : "s_burn");
                    danger.rectTransform.sizeDelta = danger.sprite.rect.size * 2f;
                    if (u < 0.9f) At(danger, heroX, 44f * k + (drunk ? 0 : 3f * Mathf.Sin(t * 12f)), Color.white);
                    if (!drunk) tint = (int)(t / 0.15f) % 2 == 0 ? Hurt : Color.white;
                    else if (u < 0.5f) tint = new Color(0.65f, 1f, 0.75f);
                    break;
                }
            }

            // the play begins again: he is back at his place
            tint.a = Mathf.Clamp01(Mathf.Min(t, Cycle - t) / 0.2f);
            hero.color = tint;
            if (cap != null)
            {
                cap.color = press ? new Color(0.55f, 0.95f, 0.95f) : Color.white;
                cap.rectTransform.anchoredPosition = new Vector2(heroX, press ? 19 : 22);
            }
        }
    }
}
