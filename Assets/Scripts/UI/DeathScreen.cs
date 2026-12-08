using System.Collections;
using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// Shown a moment after the hero falls in a location: pay abyss crystals to get back up on the spot with
    /// full health, or go back to the nearest open town. The price grows with the location's power tier
    /// (deeper zones and harder difficulties cost more) and doubles with each revive in the same visit.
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

        void Awake() { revives = 0; rebirthUsed = false; }

        bool FreeRevive => Player.HeroStats.Current.rebirth && !rebirthUsed;

        static readonly float[] PriceBase = { 7f, 9f, 11f };   // Normal, Nightmare, Hell

        /// <summary>
        /// About what two locations pay out in crystals at this point of the game (elites, bosses, chests and
        /// salvaging its drops; see Tools/balance_sim.py crystals): Normal 7 -> 11, Nightmare 9 -> 14, Hell 11 -> 17,
        /// doubled for every revive already bought in this visit.
        /// </summary>
        public static int Price(string zone, int location, int revivesSoFar)
        {
            int d = Mathf.Clamp(GameState.Difficulty, 0, 2);
            float baseCost = PriceBase[d] * Mathf.Pow(Balance.RevivePriceGrowth, WorldMapData.Tier(zone, location) / 10f);
            return Mathf.RoundToInt(baseCost) * (1 << Mathf.Min(revivesSoFar, 6));
        }

        int CurrentPrice => FreeRevive ? 0 : Price(zone, location, revives);

        void Start()
        {
            var root = UiKit.Canvas("Death Screen", 300);
            root.SetParent(transform, false);
            var shade = UiKit.Image(root, "Shade", new Color(0.02f, 0, 0.03f, 0.55f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(4000, 3000));
            panel = shade.gameObject;
            var frame = UiKit.Frame(shade.transform, "Panel", new Vector2(0.5f, 0.5f), new Vector2(0, 20), new Vector2(680, 420)).transform;
            UiKit.Banner(frame, "YOU HAVE FALLEN", new Vector2(0.5f, 1), new Vector2(0, 0), 520, 34);
            UiKit.Text(frame, "The Abyss is not done with you yet.", 24, new Vector2(0.5f, 1), new Vector2(0, -105), new Vector2(600, 40), color: UiKit.Muted);
            reviveButton = UiKit.Button(frame, "", new Vector2(0.5f, 0.5f), new Vector2(0, -20), new Vector2(460, 70), Revive, 26);
            reviveLabel = reviveButton.GetComponentInChildren<Text>();
            reviveLabel.supportRichText = true;
            purse = UiKit.Text(frame, "", 18, new Vector2(0.5f, 0.5f), new Vector2(0, -72), new Vector2(600, 30), color: UiKit.Muted);
            purse.supportRichText = true;
            var town = WorldMapData.HomeTown(zone);
            UiKit.Button(frame, "Return to " + town.title, new Vector2(0.5f, 0.5f), new Vector2(0, -140), new Vector2(460, 62), () => GoToTown(town), 24);
            panel.SetActive(false);
        }

        void Update()
        {
            if (hero == null) return;
            deadFor = hero.IsDead ? deadFor + Time.unscaledDeltaTime : 0f;
            bool show = deadFor > 1.2f && !SceneTransition.Busy;
            if (panel.activeSelf != show) panel.SetActive(show);
            if (!show) return;
            int price = CurrentPrice;
            bool afford = GameState.Crystals >= price;
            reviveButton.interactable = afford;
            reviveLabel.text = price == 0 ? "Revive - free (Ember)" : $"Revive - {price} crystals";
            purse.text = $"Back on your feet here, full health.   You have <color=#d0a8ff>{GameState.Crystals}</color> crystals"
                         + (afford ? "" : "  -  <color=#ff7a7a>not enough</color>");
        }

        void Revive()
        {
            int price = CurrentPrice;
            if (!hero.IsDead || GameState.Crystals < price) return;
            if (price == 0) rebirthUsed = true;
            else { GameState.Crystals -= price; revives++; }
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
