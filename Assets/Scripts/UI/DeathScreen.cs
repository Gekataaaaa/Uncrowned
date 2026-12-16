using System.Collections;
using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using Uncrowned.Enemies;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// Shown a moment after the hero falls in a location: pay abyss crystals to get back up on the spot with
    /// full health, or go back to the nearest open town. The price grows with the location's power tier
    /// (deeper zones and harder difficulties cost more) and doubles with each revive in the same visit.
    /// Above the buttons: who struck him down and with what, the last blows, and how far he had come (Blow signs them).
    /// </summary>
    public class DeathScreen : MonoBehaviour
    {
        public Health hero;
        public string zone;
        public int location;

        static int revives;   // each location scene builds a new screen, so this counts per visit
        static bool rebirthUsed;   // Ember of Rebirth (Crown Shop relic): one free revive per visit

        GameObject panel;
        Button reviveButton;
        Text reviveLabel, purse;
        float deadFor;

        Transform story;   // the part about this death, built anew each time
        Tries.Entry before;   // this location's falls before this one, null for the first
        string Place => WorldMapData.LocationId(zone, location);
        StageDirector stage;

        struct Struck { public string look, name, move; public int level; public float amount; }
        /// <summary>The newest last; a burn's ticks and repeats of one attack in a row add up.</summary>
        readonly List<Struck> blows = new();
        const int Kept = 3;

        void Awake() { revives = 0; rebirthUsed = false; }

        bool FreeRevive => Player.HeroStats.Current.rebirth && !rebirthUsed;

        const float PriceBase = 7f;   // times the difficulty's Reward: crystals drop that much more there

        /// <summary>
        /// About what two locations pay out in crystals at this point of the game (elites, bosses, chests and
        /// salvaging its drops; see Tools/balance_sim.py crystals): 7 -> 11 on Normal, x1.5 on Hard, x2.5 in Hell,
        /// doubled for every revive already bought in this visit.
        /// </summary>
        public static int Price(string zone, int location, int revivesSoFar)
        {
            float baseCost = PriceBase * Balance.Reward * Mathf.Pow(Balance.RevivePriceGrowth, WorldMapData.Tier(zone, location) / 10f);
            return Mathf.RoundToInt(baseCost) * (1 << Mathf.Min(revivesSoFar, 6));
        }

        int CurrentPrice => FreeRevive ? 0 : Price(zone, location, revives);

        void Start()
        {
            var root = UiKit.Canvas("Death Screen", 300);
            root.SetParent(transform, false);
            var shade = UiKit.Image(root, "Shade", new Color(0.02f, 0, 0.03f, 0.55f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(4000, 3000));
            panel = shade.gameObject;
            var frame = UiKit.Frame(shade.transform, "Panel", new Vector2(0.5f, 0.5f), new Vector2(0, 10), new Vector2(900, 820)).transform;
            UiKit.Banner(frame, "YOU HAVE FALLEN", new Vector2(0.5f, 1), new Vector2(0, 0), 620, 48);
            story = UiKit.Rect(frame, "Story", new Vector2(0.5f, 1), new Vector2(0, -300), new Vector2(900, 600));
            reviveButton = UiKit.Button(frame, "", new Vector2(0.5f, 0), new Vector2(0, 168), new Vector2(520, 84), Revive, 32);
            reviveLabel = reviveButton.GetComponentInChildren<Text>();
            reviveLabel.supportRichText = true;
            purse = UiKit.Text(frame, "", 18, new Vector2(0.5f, 0), new Vector2(0, 110), new Vector2(700, 30), color: UiKit.Muted);
            purse.supportRichText = true;
            var town = WorldMapData.HomeTown(zone);
            UiKit.Button(frame, "Return to " + town.title, new Vector2(0.5f, 0), new Vector2(0, 56), new Vector2(420, 66), () => GoToTown(town), 32);
            stage = FindAnyObjectByType<StageDirector>();
            if (hero != null)
            {
                hero.Struck += Remember;
                hero.Died += Fell;
                hero.Revived += blows.Clear;
            }
            panel.SetActive(false);
        }

        bool InBossFight => stage != null && stage.Current == StageDirector.State.BossFight && stage.Boss != null;
        float BossLeft => stage.Boss.Health.Current / stage.Boss.Health.max;

        void Fell()
        {
            var last = blows.Count > 0 ? blows[^1] : default;
            // come in from the far end, the road behind him says nothing about how far he got
            int falls = stage == null ? 0 : Tries.Fell(Place, stage.FromExit ? -1f : stage.Progress, InBossFight ? BossLeft : 2f, out before).deaths;
            PlayLog.Add("death", last.look, last.move, falls);
        }

        void Update()
        {
            if (hero == null) return;
            deadFor = hero.IsDead ? deadFor + Time.unscaledDeltaTime : 0f;
            bool show = deadFor > 1.2f && !SceneTransition.Busy;
            if (panel.activeSelf != show)
            {
                panel.SetActive(show);
                if (show) Tell();
            }
            if (!show) return;
            int price = CurrentPrice;
            bool afford = GameState.Crystals >= price;
            reviveButton.interactable = afford;
            reviveLabel.text = price == 0 ? "Revive - free (Ember)" : $"Revive - {price} crystals";
            purse.text = $"Back on your feet here, full health.   You have <color=#d0a8ff>{GameState.Crystals}</color> crystals"
                         + (afford ? "" : "  -  <color=#ff7a7a>not enough</color>");
        }

        void Remember(Blow by, float amount)
        {
            var b = new Struck { look = by.look, move = by.move, amount = amount };
            if (!by.Signed && stage != null && stage.Boss != null)
            {
                // a boss's scripted moves carry no signature
                b.look = stage.theme.boss;
                b.level = Items.LootTable.MonsterLevel(stage.Tier);
                b.move ??= stage.Boss.TryGetComponent<BossMoves>(out var m) ? m.LastMove : stage.Boss.TryGetComponent<KingBoss>(out var k) ? k.LastMove : null;
            }
            else if (by.Signed) b.level = Items.LootTable.MonsterLevel(by.tier);
            if (string.IsNullOrEmpty(b.move)) b.move = "Strike";
            b.name = b.look == null ? null : stage != null && b.look == stage.theme.boss ? stage.bossName : MobMoves.NameOf(b.look);
            if (blows.Count > 0 && blows[^1].look == b.look && blows[^1].move == b.move)
            {
                b.amount += blows[^1].amount;
                blows.RemoveAt(blows.Count - 1);
            }
            blows.Add(b);
            if (blows.Count > Kept) blows.RemoveAt(0);
        }

        /// <summary>Fills the upper part: the killer's picture and name, the last blows (the fatal one first) and the road, or
        /// what was left of the boss.</summary>
        void Tell()
        {
            foreach (Transform c in story) Destroy(c.gameObject);
            var left = new Vector2(0, 1);
            var red = new Color(1f, 0.59f, 0.55f);
            var last = blows.Count > 0 ? blows[^1] : default;

            var box = UiKit.Inset(story, "Killer", left, new Vector2(168, -222), new Vector2(252, 300));
            var sprite = last.look != null ? ArtKit.Sprite("Mobs/" + last.look, warnIfMissing: false) : UiKit.Skin("i_skull");
            if (sprite != null)
            {
                // whole pixels where it fits, half steps for the big ones
                float fit = Mathf.Min(228f / sprite.rect.width, 276f / sprite.rect.height);
                float k = fit >= 2f ? Mathf.Min(6f, Mathf.Floor(fit)) : Mathf.Max(0.5f, Mathf.Floor(fit * 2f) / 2f);
                UiKit.Image(box.transform, "Picture", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, sprite.rect.size * k, sprite).raycastTarget = false;
            }

            Text Line(string s, int size, float x, float y, float w, TextAnchor align, Color color)
            {
                var t = UiKit.Text(story, s, size, left, new Vector2(x + w / 2f, y), new Vector2(w, size + 12), align, color);
                t.horizontalOverflow = HorizontalWrapMode.Overflow;
                return t;
            }
            Line("SLAIN BY", 16, 330, -86, 520, TextAnchor.MiddleLeft, UiKit.Accent);
            var name = Line(last.name ?? "The Abyss", 48, 330, -124, 520, TextAnchor.MiddleLeft, red);
            name.font = UiKit.TitleFont;
            name.resizeTextForBestFit = true;
            name.resizeTextMaxSize = 48;
            name.resizeTextMinSize = 16;
            if (last.level > 0) Line("level " + last.level, 32, 330, -168, 520, TextAnchor.MiddleLeft, UiKit.Muted);

            Line("THE LAST BLOWS", 16, 330, -220, 520, TextAnchor.MiddleLeft, UiKit.Accent);
            float most = 1f;
            foreach (var b in blows) most = Mathf.Max(most, b.amount);
            for (int i = 0; i < blows.Count; i++)
            {
                var b = blows[blows.Count - 1 - i];
                float y = -254 - i * 46;
                // another monster's blow says whose it was
                bool other = b.look != last.look && b.name != null;
                if (other) Line(b.name, 16, 560, y - 2, 190, TextAnchor.MiddleRight, UiKit.Dim);
                var t = Line(b.move, 32, 330, y, other ? 250 : 400, TextAnchor.MiddleLeft, i == 0 ? Color.white : UiKit.Muted);
                t.resizeTextForBestFit = true;
                t.resizeTextMaxSize = 32;
                t.resizeTextMinSize = 16;
                Line(UiKit.Num(Mathf.Ceil(b.amount)), 32, 730, y, 120, TextAnchor.MiddleRight, i == 0 ? red : UiKit.Muted);
                float w = 520f * b.amount / most;
                UiKit.Image(story, "Share", i == 0 ? new Color(0.85f, 0.16f, 0.18f) : new Color(0.43f, 0.16f, 0.18f), left,
                    new Vector2(330 + w / 2f, y - 20), new Vector2(w, 4)).raycastTarget = false;
            }

            UiKit.Divider(story, left, new Vector2(450, -408), 800);
            if (stage == null || stage.Layout == null) return;
            bool boss = InBossFight;
            float part = boss ? BossLeft : stage.Progress;
            int pct = boss ? Mathf.CeilToInt(part * 100) : Mathf.FloorToInt(part * 100);
            if (last.move != null)
            {
                var tip = Line(DodgeTips.For(last.look, last.move, last.look == stage.theme.boss), 32, 50, -442, 800, TextAnchor.MiddleCenter, UiKit.Accent);
                tip.resizeTextForBestFit = true;
                tip.resizeTextMaxSize = 32;
                tip.resizeTextMinSize = 16;
            }
            var road = Line(boss ? $"{stage.bossName} had {pct}% health left" : $"{pct}% of {stage.LocationLabel} behind you", 32, 50, -488, 800, TextAnchor.MiddleCenter, UiKit.Muted);
            road.resizeTextForBestFit = true;
            road.resizeTextMaxSize = 32;
            road.resizeTextMinSize = 16;
            var strip = Hud.Bar(story, "Road", left, new Vector2(450, -530), new Vector2(640, 32), boss ? Hud.BossColor : Hud.XpColor, out var fill);
            fill.fillAmount = part;
            float best = before == null ? -1f : boss ? before.bossLeft : before.road;
            if (best > 0f && best <= 1f)
            {
                // a mark where the best try before this one ended
                UiKit.Image(strip.transform, "Best", Color.white, new Vector2(0, 0.5f), new Vector2(best * 640f, 0), new Vector2(4, 32)).raycastTarget = false;
            }
            string than = Versus(boss, part, best);
            if (than != null) Line(than, 16, 50, -570, 800, TextAnchor.MiddleCenter, UiKit.Accent);
            if (!boss)
                UiKit.Image(strip.transform, "Hero", Color.white, new Vector2(0, 0.5f), new Vector2(part * 640f, 6), new Vector2(33, 39),
                    ArtKit.Sprite("WorldMap/Icons/hero_marker")).raycastTarget = false;
        }

        /// <summary>This try beside the best one before it: "best" is the boss's health left or the share of the road.</summary>
        string Versus(bool boss, float now, float best)
        {
            if (before == null || stage.FromExit) return null;
            if (boss && best > 1f) return "Your first try that reached the boss";
            if (!boss && before.bossLeft <= 1f) return "Your best try reached the boss";
            int was = boss ? Mathf.CeilToInt(best * 100) : Mathf.FloorToInt(best * 100), is_ = boss ? Mathf.CeilToInt(now * 100) : Mathf.FloorToInt(now * 100);
            bool better = boss ? is_ < was : is_ > was;
            return better ? $"Your best try here! Before: {was}%" : $"Your best try: {was}%";
        }

        void Revive()
        {
            int price = CurrentPrice;
            if (!hero.IsDead || GameState.Crystals < price) return;
            if (price == 0) rebirthUsed = true;
            else { GameState.Crystals -= price; revives++; }
            PlayLog.Add("revive", n: price);
            hero.Revive();
            StartCoroutine(Shield());
        }

        /// <summary>Two seconds untouchable after getting up, so whatever killed him cannot do it again at once.</summary>
        IEnumerator Shield()
        {
            hero.Invulnerable = true;
            yield return new WaitForSeconds(2f);
            if (hero != null) hero.Invulnerable = false;
        }

        static void GoToTown(MapNode town)
        {
            if (SceneTransition.Busy) return;
            GameState.CurrentStageId = town.id;
            SceneTransition.Load(town);
        }
    }
}
