using System.Collections;
using Uncrowned.Combat;
using Uncrowned.Core;
using Uncrowned.Enemies;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// Shown a moment after the hero falls in a location: pay abyss crystals to get back up on the spot with
    /// full health, or try the location again from its start (the town is in the pause menu). The price grows with the location's power tier
    /// (deeper zones and harder difficulties cost more) and doubles with each revive in the same visit.
    /// Above the buttons: a little play of the fatal blow and the way out of it (DodgeScene), and the location's road with its
    /// ambushes and chests (HudRoad) up to where he fell.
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
        GameObject ember;
        int reviveShown = -1;
        Text reviveLabel;
        float deadFor;

        Transform story;   // the part about this death, built anew each time
        Text killer;
        Tries.Entry before;   // this location's falls before this one, null for the first
        string Place => WorldMapData.LocationId(zone, location);
        StageDirector stage;

        /// <summary>The last blow he took.</summary>
        struct Struck { public string look, name, move, swing; public int level; }
        Struck last;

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
            var frame = UiKit.Frame(shade.transform, "Panel", new Vector2(0.5f, 0.5f), new Vector2(0, 10), new Vector2(680, 660)).transform;
            killer = UiKit.Banner(frame, "", new Vector2(0.5f, 1), Vector2.zero, 600, 48);
            story = UiKit.Rect(frame, "Story", new Vector2(0.5f, 1), new Vector2(0, -210), new Vector2(680, 420));
            var low = new Vector2(0.5f, 0);
            reviveButton = UiKit.Button(frame, "", low, new Vector2(0, 168), new Vector2(440, 84), Revive, 32);
            reviveLabel = reviveButton.GetComponentInChildren<Text>();
            // Ember of Rebirth: this one is free
            ember = UiKit.Icon(reviveButton.transform, UiKit.Skin("s_burn"), new Vector2(1, 0.5f), new Vector2(-64, 4), 48).gameObject;
            Tip.On(ember, "Free: Ember of Rebirth");
            // this location from its start; in Hell that is a new entry with its keys
            var again = MapLayout.Get(zone, location);
            string keys = GameState.Difficulty >= 2 ? $"  {GameState.HellKeys} {UiKit.Key}" : "";
            var retry = UiKit.Button(frame, "Try again" + keys, low, new Vector2(0, 70), new Vector2(440, 72), () => Travel.Go(again), 32);
            retry.interactable = GameState.Difficulty < 2 || GameState.Keys >= GameState.HellKeys;
            stage = FindAnyObjectByType<StageDirector>();
            if (hero != null)
            {
                hero.Struck += Remember;
                hero.Died += Fell;
                hero.Revived += () => last = default;
            }
            panel.SetActive(false);
        }

        bool InBossFight => stage != null && stage.Current == StageDirector.State.BossFight && stage.Boss != null;
        float BossLeft => stage.Boss.Health.Current / stage.Boss.Health.max;

        void Fell()
        {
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
            if (reviveShown == price && reviveLabel.color == (afford ? UiKit.Accent : UiKit.Dim)) return;
            reviveShown = price;
            reviveLabel.color = afford ? UiKit.Accent : UiKit.Dim;
            reviveLabel.text = price == 0 ? "Revive" : $"Revive  {UiKit.Price(0, price)}";
            ember.SetActive(price == 0);
        }

        void Remember(Blow by, float amount)
        {
            var b = new Struck { look = by.look, move = by.move };
            if (!by.Signed && stage != null && stage.Boss != null)
            {
                // a boss's scripted moves carry no signature
                b.look = stage.theme.boss;
                b.level = Items.LootTable.MonsterLevel(stage.Tier);
                b.move ??= stage.Boss.TryGetComponent<BossMoves>(out var m) ? m.LastMove : stage.Boss.TryGetComponent<KingBoss>(out var k) ? k.LastMove : null;
            }
            else if (by.Signed) b.level = Items.LootTable.MonsterLevel(by.tier);
            if (string.IsNullOrEmpty(b.move)) b.move = "Strike";
            if (stage != null && stage.Boss != null && b.look == stage.theme.boss && stage.Boss.TryGetComponent<BossAnimator>(out var a)) b.swing = a.LastSwing;
            b.name = b.look == null ? null : stage != null && b.look == stage.theme.boss ? stage.bossName : MobMoves.NameOf(b.look);
            last = b;
        }

        /// <summary>Fills the upper part: the blow's name, its play, and how much of the road or of the boss was left.</summary>
        void Tell()
        {
            foreach (Transform c in story) Destroy(c.gameObject);
            killer.text = last.name ?? "The Abyss";
            var at = new Vector2(0.5f, 1);
            var mid = new Vector2(0.5f, 0.5f);

            string move = last.move ?? "Strike";
            var blow = UiKit.Text(story, move, 32, at, new Vector2(0, -66), new Vector2(560, 44), color: new Color(1f, 0.59f, 0.55f));
            blow.raycastTarget = false;
            var box = UiKit.Inset(story, "Scene", at, new Vector2(0, -206), new Vector2(608, 236));
            if (last.look != null && ArtKit.Sprite("Mobs/" + last.look, warnIfMissing: false) != null)
            {
                var (way, words) = DodgeTips.For(last.look, move, stage != null && last.look == stage.theme.boss);
                DodgeScene.Build(box.rectTransform, zone, location, last.look, move, last.swing, way, stage?.theme.grunts[0]);
                Tip.On(box.gameObject, words);
            }
            else UiKit.Icon(box.transform, UiKit.Skin("i_skull"), mid, Vector2.zero, 112);
            if (last.level > 0)
            {
                var pill = UiKit.Pill(box.transform, new Vector2(1, 1), new Vector2(-52, -32), new Vector2(76, 40));
                pill.raycastTarget = false;
                UiKit.Text(pill.transform, last.level.ToString(), 32, mid, new Vector2(0, 1), new Vector2(76, 40), color: UiKit.Teal);
            }

            if (stage == null || stage.Layout == null) return;
            bool boss = InBossFight;
            float part = boss ? BossLeft : stage.Progress;
            const float wide = HudRoad.Width;
            var strip = Hud.Bar(story, "Road", at, new Vector2(boss ? -30 : -14, -376), new Vector2(wide, 32), boss ? Hud.BossColor : Hud.XpColor, out var fill);
            fill.fillAmount = part;
            float best = before == null || stage.FromExit ? -1f : boss ? before.bossLeft : before.road;
            // his best try stands there as a ghost; on the road only where he would not stand on top of it
            if (best > 0f && best <= 1f && (boss || Mathf.Abs(best - part) * wide > 24f))
            {
                var ghost = boss ? UiKit.Image(strip.transform, "Best", Color.white, new Vector2(0, 0.5f), new Vector2(best * wide, 0), new Vector2(4, 44))
                    : UiKit.Image(strip.transform, "Best", new Color(1, 1, 1, 0.45f), new Vector2(0, 0.5f), new Vector2(best * wide, 6), new Vector2(33, 39), ArtKit.Sprite("WorldMap/Icons/hero_marker"));
                Tip.On(ghost.gameObject, "Your best try here");
            }
            if (boss) UiKit.Icon(story, UiKit.Skin("i_skull"), at, new Vector2(262, -376), 42);
            else HudRoad.Build(strip, fill, stage, run: true);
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
    }
}
