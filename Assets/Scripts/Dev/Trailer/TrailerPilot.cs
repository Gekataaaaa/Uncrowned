#if UNITY_EDITOR
using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Enemies;
using Uncrowned.Player;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;

namespace Uncrowned.Dev.Trailer
{
    /// <summary>
    /// Trailer shoot only (editor, never in a build): plays the hero through a virtual keyboard and mouse, so the
    /// game runs its own input code. Walks right, jumps steps and gaps, fights whatever is close and fires every
    /// skill when it is ready. God mode and infinite mana keep a 10 s clip going; enemy damage is scaled so mobs
    /// fall in a few hits and bosses lose about half their health in a clip.
    /// </summary>
    public class TrailerPilot : MonoBehaviour
    {
        public bool autoplay;
        public float walkDir = 1f;
        /// <summary>Boss clips: chase and hit only the boss, never the minions.</summary>
        public bool bossOnly;
        float dodgeClock;
        int dodgeCount;
        /// <summary>Boss clips: hit hard enough to look good, never kill the boss inside the clip.</summary>
        public float bossShare = 0.01f, eliteShare = 0.15f, mobShare = 0.3f;

        Keyboard kb;
        Mouse ms;
        readonly HashSet<Key> held = new();
        readonly List<Key> taps = new();
        bool lmb, rmbTap, lmbTap;
        Vector2 mouseScreen = new(960, 540);
        Vector2 mouseGoal = new(960, 540);
        public bool snapMouse;

        InputSettings.BackgroundBehavior oldBackground;
        InputSettings.EditorInputBehaviorInPlayMode oldEditor;
        readonly HashSet<Health> scaled = new();

        float stuckTimer, lastX, jumpCooldown;
        public int skillsUsed;
        /// <summary>Skills are paced like a player would: one every few seconds, War Cry and the ultimate once a clip.</summary>
        public float skillGap = 2.5f;
        float sinceSkill = 99f;
        readonly int[] uses = new int[5];
        static readonly int[] MaxUses = { 99, 3, 3, 1, 1 };
        public void NewClip() { System.Array.Clear(uses, 0, uses.Length); sinceSkill = 1.5f; dodgeClock = 0; dodgeCount = 0; }

        bool TrySkill(WarriorCombat c, Ability a)
        {
            if (sinceSkill < skillGap || uses[(int)a] >= MaxUses[(int)a] || !Ready(c, a)) return false;
            uses[(int)a]++;
            sinceSkill = 0;
            skillsUsed |= 1 << (int)a;
            return true;
        }

        void OnEnable()
        {
            var s = InputSystem.settings;
            oldBackground = s.backgroundBehavior;
            oldEditor = s.editorInputBehaviorInPlayMode;
            s.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            s.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
            kb = InputSystem.AddDevice<Keyboard>("TrailerKeyboard");
            ms = InputSystem.AddDevice<Mouse>("TrailerMouse");
        }

        void OnDisable()
        {
            if (kb != null) InputSystem.RemoveDevice(kb);
            if (ms != null) InputSystem.RemoveDevice(ms);
            var s = InputSystem.settings;
            s.backgroundBehavior = oldBackground;
            s.editorInputBehaviorInPlayMode = oldEditor;
        }

        // ---- input primitives (used by the director for town and menu shots too)

        public void Tap(Key k) => taps.Add(k);
        public void Hold(Key k, bool on) { if (on) held.Add(k); else held.Remove(k); }
        public void ReleaseAll() { held.Clear(); lmb = false; }
        public void MouseTo(Vector2 screen, bool snap = false) { mouseGoal = screen; if (snap) mouseScreen = screen; }
        public void Click() => lmbTap = true;
        public void RightClick() => rmbTap = true;
        /// <summary>Holds the left button (drag and drop in menus).</summary>
        public void LeftButton(bool down) => lmb = down;
        public Vector2 MouseScreen => mouseScreen;

        void LateUpdate()
        {
            if (autoplay) Think();
            Flush();
            DrawCursor();
        }

        // The real cursor never shows in the recording: a pixel arrow follows the virtual mouse while a menu is open.
        RectTransform cursor;
        void DrawCursor()
        {
            if (cursor == null)
            {
                var c = new GameObject("Trailer Cursor").AddComponent<Canvas>();
                c.renderMode = RenderMode.ScreenSpaceOverlay;
                c.sortingOrder = 32000;
                c.transform.SetParent(transform, false);
                var img = new GameObject("Arrow").AddComponent<UnityEngine.UI.Image>();
                img.raycastTarget = false;
                img.sprite = Arrow();
                cursor = img.rectTransform;
                cursor.SetParent(c.transform, false);
                cursor.pivot = new Vector2(0, 1);
                cursor.anchorMin = cursor.anchorMax = Vector2.zero;
                cursor.sizeDelta = new Vector2(12 * 3, 19 * 3);
            }
            bool menu = UI.GameMenus.AnyOpen;
            cursor.gameObject.SetActive(menu);
            float scale = cursor.GetComponentInParent<Canvas>().scaleFactor;
            cursor.anchoredPosition = mouseScreen / Mathf.Max(0.01f, scale);
            cursor.localScale = Vector3.one * ((lmb || lmbTap) ? 0.85f : 1f);
        }

        static Sprite Arrow()
        {
            string[] rows =
            {
                "X...........", "XX..........", "XWX.........", "XWWX........", "XWWWX.......", "XWWWWX......", "XWWWWWX.....",
                "XWWWWWWX....", "XWWWWWWWX...", "XWWWWWWWWX..", "XWWWWWWWWWX.", "XWWWWWWXXXXX", "XWWWXWWX....", "XWWXXWWX....",
                "XWX..XWWX...", "XX...XWWX...", "X.....XWWX..", "......XWWX..", ".......XX...",
            };
            var tex = new Texture2D(12, 19) { filterMode = FilterMode.Point };
            for (int y = 0; y < 19; y++)
                for (int x = 0; x < 12; x++)
                {
                    char ch = rows[18 - y][x];
                    tex.SetPixel(x, y, ch == 'X' ? new Color(0.08f, 0.05f, 0.1f) : ch == 'W' ? new Color(0.96f, 0.9f, 0.75f) : Color.clear);
                }
            tex.Apply();
            return Sprite.Create(tex, new Rect(0, 0, 12, 19), new Vector2(0, 1), 1);
        }

        void Flush()
        {
            var keys = new List<Key>(held);
            keys.AddRange(taps);
            taps.Clear();
            InputSystem.QueueStateEvent(kb, new KeyboardState(keys.ToArray()));

            // The cursor glides like a hand on a mouse instead of jumping (it shows in menus and aims the hero).
            mouseScreen = snapMouse ? mouseGoal : Vector2.Lerp(mouseScreen, mouseGoal, 1f - Mathf.Exp(-Time.unscaledDeltaTime * 14f));
            var st = new MouseState { position = mouseScreen };
            if (lmb || lmbTap) st = st.WithButton(MouseButton.Left);
            if (rmbTap) st = st.WithButton(MouseButton.Right);
            lmbTap = rmbTap = false;
            InputSystem.QueueStateEvent(ms, st);
            kb.MakeCurrent();
            ms.MakeCurrent();
        }

        // ---- the autopilot

        static Vector2 Screen(Vector2 world)
        {
            var cam = Camera.main;
            return cam == null ? new Vector2(960, 540) : (Vector2)cam.WorldToScreenPoint(world);
        }

        public Enemy Boss { get; set; }

        void Think()
        {
            var hero = WarriorCombat.Live;
            held.Remove(Key.D); held.Remove(Key.A);
            lmb = false;
            if (hero == null) return;

            var hp = hero.GetComponent<Health>();
            hp.preventDeath = _ => true;
            if (hp.Current < hp.max * 0.45f) hp.Heal(hp.max, silent: true);
            hero.Mana?.Restore(999f);
            ScaleEnemies();

            Vector2 p = hero.transform.position;
            Transform target = null;
            bool targetBoss = false;
            float best = float.MaxValue;
            int near = 0;
            void Consider(Transform t, Health h, bool isBoss)
            {
                if (h == null || h.IsDead) return;
                Vector2 d = (Vector2)t.position - p;
                if (!isBoss && (Mathf.Abs(d.y) > 4.5f || Mathf.Abs(d.x) > 13f)) return;
                if (d.magnitude < 3.6f) near++;
                float score = Mathf.Abs(d.x) + (d.x * walkDir < 0 ? 3f : 0f);   // ahead first
                if (score < best) { best = score; target = t; targetBoss = isBoss; }
            }
            if (bossOnly) { if (Boss != null) Consider(Boss.transform, Boss.Health, true); }
            else foreach (var e in Object.FindObjectsByType<Enemy>()) Consider(e.transform, e.Health, e == Boss);

            float dt = Time.deltaTime;
            sinceSkill += dt;
            jumpCooldown -= dt;
            if (target != null)
            {
                Vector2 tp = (Vector2)target.transform.position + new Vector2(0, 0.4f);
                float dx = tp.x - p.x, dist = Mathf.Abs(dx);
                MouseTo(Screen(tp));
                bool boss = targetBoss;
                float reach = boss ? 2.6f : 2.2f;
                if (bossOnly && boss)
                {
                    // A fight, not a slugfest: hit for a while, then get out of the way - hop back, or vault over him.
                    if (dist < reach + 1.5f || dodgeClock > 0) dodgeClock += dt;
                    const float hit = 1.5f, dodge = 0.75f;
                    if (dodgeClock > hit)
                    {
                        if (dodgeClock - dt <= hit) { Tap(Key.Space); dodgeCount++; }
                        bool over = dodgeCount % 3 == 2;   // every third dodge goes over his head
                        float away = over ? Mathf.Sign(dx) : -Mathf.Sign(dx);
                        Hold(away > 0 ? Key.D : Key.A, true);
                        if (dodgeClock > hit + dodge) dodgeClock = 0;
                        return;
                    }
                }
                if (dist < reach)
                {
                    lmb = true;
                    if ((near >= 2 || boss) && TrySkill(hero, Ability.Ultimate)) Tap(Key.R);
                    else if (!hero.WarCryActive && TrySkill(hero, Ability.WarCry)) Tap(Key.Q);
                    else if (TrySkill(hero, Ability.WideSwing)) rmbTap = true;
                }
                else
                {
                    Hold(dx > 0 ? Key.D : Key.A, true);
                    if (dist > 4f && dist < 7.5f && TrySkill(hero, Ability.Dash)) Tap(Key.LeftShift);
                    Obstacles(p, dx > 0 ? 1 : -1);
                }
            }
            else
            {
                MouseTo(Screen(p + new Vector2(walkDir * 6f, 0.6f)));
                Hold(walkDir > 0 ? Key.D : Key.A, true);
                Obstacles(p, walkDir);
            }
        }

        static bool Ready(WarriorCombat c, Ability a) => c.CooldownRemaining(a) <= 0 && c.CanAfford(a);

        void Obstacles(Vector2 p, float dir)
        {
            // Wall or step ahead at knee height, or no floor ahead: jump. Stuck for a moment: jump.
            var knee = Physics2D.Raycast(p + new Vector2(0, -0.5f), new Vector2(dir, 0), 1.1f, 1 << 0);
            bool wall = knee.collider != null && !knee.collider.usedByEffector;
            var floor = Physics2D.Raycast(p + new Vector2(dir * 1.4f, 0), Vector2.down, 5f, 1 << 0);
            bool gap = floor.collider == null;
            if (Mathf.Abs(p.x - lastX) < 0.02f) stuckTimer += Time.deltaTime; else stuckTimer = 0;
            lastX = p.x;
            if ((wall || gap || stuckTimer > 0.35f) && jumpCooldown <= 0) { Tap(Key.Space); jumpCooldown = 0.45f; stuckTimer = 0; }
        }

        void ScaleEnemies()
        {
            foreach (var k in Object.FindObjectsByType<KingBoss>())
            {
                var h = k.GetComponent<Health>();
                if (h == null || !scaled.Add(h)) continue;
                var prev = h.incoming;
                h.incoming = (hh, d) =>
                {
                    if (prev != null) d = prev(hh, d);
                    return hh.max * bossShare * d / (10f * Mathf.Max(0.1f, HeroStats.Current.SkillMult));
                };
            }
            foreach (var e in Object.FindObjectsByType<Enemy>())
            {
                var h = e.Health;
                if (h == null || !scaled.Add(h)) continue;
                var prev = h.incoming;
                var enemy = e;
                h.incoming = (hh, d) =>
                {
                    if (prev != null) d = prev(hh, d);
                    float share = enemy == Boss ? bossShare : enemy.Elite ? eliteShare : mobShare;
                    float mult = Mathf.Max(0.1f, HeroStats.Current.SkillMult);
                    return hh.max * share * d / (10f * mult);
                };
            }
        }
    }
}
#endif
