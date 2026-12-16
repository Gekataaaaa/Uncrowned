using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using Uncrowned.Enemies;
using Uncrowned.Player;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>uGUI HUD built in code: portrait, health, mana, experience, skill bar with cooldowns, menu buttons, location.</summary>
    public class Hud : MonoBehaviour
    {
        public Health player;
        public WarriorCombat combat;
        /// <summary>The location's director; null in a town, which shows <see cref="placeName"/> instead.</summary>
        public StageDirector stage;
        public string placeName;

        Image hpFill;
        Text hpText;
        Image manaFill;
        Text manaText;
        Image[] icons;
        Image[] cdOverlays;
        Text[] cdTexts;
        Text waveText;
        Text centerText;
        Image warCryGlow;
        GameObject road;         // the location's road strip (HudRoad); gone while the boss bar is up
        GameObject bagNews, pointNews;
        readonly Image[] chainPips = new Image[3];
        GameObject ultReady;
        // Not readonly: Unity skips readonly fields when it reloads scripts in Play mode, and a reset array
        // of nulls made Update throw every frame after a recompile.
        Image[] potionIcons = new Image[Player.PotionBelt.Count], potionCds = new Image[Player.PotionBelt.Count];
        Text[] potionCounts = new Text[Player.PotionBelt.Count];
        Image rollIcon, rollCd;

        static readonly Ability[] Slots = { Ability.Combo, Ability.WideSwing, Ability.Dash, Ability.WarCry, Ability.Ultimate };
        static readonly string[] Keys = { "LMB", "RMB", "Shift", "Q", "R" };

        Text goldText;
        Text toastText;
        Text hintText;
        Text levelText;
        Image xpFill;
        static string hint;
        static int hintFrame;

        /// <summary>One-line prompt near the bottom (e.g. "E - pick up ..."); call it every frame it should show.</summary>
        public static void Hint(string message)
        {
            hint = message;
            hintFrame = Time.frameCount;
        }
        static string toast;
        static float toastTime;

        /// <summary>Short message in the middle of the screen for ~2 s (secrets, ambushes).</summary>
        public static void Toast(string message)
        {
            toast = message;
            toastTime = Time.time;
        }

        Image bossBar;
        GameObject bossBarRoot;
        static readonly string[] Names = { "Sword Chain", "Sweeping Arc", "Dash", "War Cry", "Crown's Judgement" };

        Text bossName, bossHp;
        Text crystalText;
        GameObject helpPanel;

        // Effects on the hero by the portrait (IStatusSource): icon, a dark sweep for the time used, seconds left.
        const int StatusCells = 8;
        Image[] statusIcons = new Image[StatusCells], statusSweeps = new Image[StatusCells], statusFrames = new Image[StatusCells];
        Text[] statusTimes = new Text[StatusCells];
        readonly List<Player.StatusEntry> statuses = new();
        Player.IStatusSource[] statusSources;

        /// <summary>
        /// PC layout in the spirit of Darkrise: portrait with level, experience running round it, health and mana bars
        /// top-left; the location's name and its road (HudRoad) top-centre; menu buttons (a diamond: something new
        /// behind it) and the purse top-right; finds bottom-left (HudLoot); the skill bar with its keys bottom-centre,
        /// the sword chain's blows over the sword, a mark over the ready ultimate. F1 shows the controls.
        /// </summary>
        // Slate-and-teal like the rest of the UI; health, mana and the two currencies keep their colours.
        static readonly Color Ring = new(0.64f, 0.8f, 0.84f), CdRing = new(0.31f, 0.77f, 0.78f);          // skill and potion rims
        internal static readonly Color XpColor = new(0.3f, 0.78f, 0.8f), BossColor = new(0.62f, 0.2f, 0.72f);

        void Start() => Build();

        void Build()
        {
            var root = UiKit.Canvas("HUD Canvas");
            root.SetParent(transform, false);

            // ---------------- top-left: portrait, level, bars
            warCryGlow = MakeImage(root, "WarCry", new Color(1f, 0.4f, 0.2f, 0f), new Vector2(0, 1), new Vector2(108, -108), new Vector2(198, 198));
            warCryGlow.sprite = UiKit.Skin("round_disc");
            // Round portrait (as Darkrise): dark well, the knight's face clipped to a disc, gold ring on top.
            Round(root, "XP Ring Back", "xp_ring_back", Color.white, new Vector2(0, 1), new Vector2(108, -108), 186);
            xpFill = Round(root, "XP Ring", "xp_ring", Color.white, new Vector2(0, 1), new Vector2(108, -108), 186);
            xpFill.type = Image.Type.Filled;
            xpFill.fillMethod = Image.FillMethod.Radial360;
            xpFill.fillOrigin = (int)Image.Origin360.Top;
            var portrait = Round(root, "Portrait", "round_well", Color.white, new Vector2(0, 1), new Vector2(108, -108), 144);
            var faceMask = Round(portrait.transform, "Face Mask", "round_disc", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, 112);
            faceMask.gameObject.AddComponent<Mask>().showMaskGraphic = false;
            var face = UiKit.Rect(faceMask.transform, "Face", new Vector2(0.5f, 0.5f), new Vector2(0, -4), new Vector2(124, 124)).gameObject.AddComponent<RawImage>();
            var heroSprite = ArtKit.Sprite("Hero/knight_idle0");
            if (heroSprite != null)
            {
                face.texture = heroSprite.texture;
                face.uvRect = new Rect(43f / 112f, 17f / 64f, 22f / 112f, 22f / 64f);   // the knight's head
            }
            face.raycastTarget = false;
            Round(portrait.transform, "Frame", "round_frame", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, 144);
            var badge = Round(portrait.transform, "Level Badge", "round_button", Color.white, new Vector2(1, 0), new Vector2(-10, 10), 60);
            levelText = UiKit.Numeric(UiKit.Text(badge.transform, "", 22, new Vector2(0.5f, 0.5f), new Vector2(0, 1), new Vector2(58, 40), color: UiKit.Teal), 24);
            levelText.font = UiKit.TitleFont;

            var hpBg = Bar(root, "HP", new Vector2(0, 1), new Vector2(432, -66), new Vector2(424, 48), new Color(0.85f, 0.16f, 0.18f), out hpFill);
            hpText = UiKit.Numeric(UiKit.Text(hpBg.transform, "", 19, new Vector2(0.5f, 0.5f), new Vector2(0, 1), new Vector2(430, 36)), 27);
            var manaBg = Bar(root, "Mana", new Vector2(0, 1), new Vector2(390, -112), new Vector2(340, 32), new Color(0.22f, 0.45f, 0.98f), out manaFill);
            manaText = UiKit.Numeric(UiKit.Text(manaBg.transform, "", 16, new Vector2(0.5f, 0.5f), new Vector2(0, 1), new Vector2(430, 30)), 23);
            for (int i = 0; i < StatusCells; i++)
            {
                var cell = MakeImage(root, "Status " + i, Color.white, new Vector2(0, 1), new Vector2(250 + i * 62, -166), new Vector2(54, 54));
                cell.sprite = UiKit.Skin("round_slot");
                cell.raycastTarget = false;
                statusFrames[i] = cell;
                statusIcons[i] = MakeImage(cell.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), new Vector2(0, 1), new Vector2(32, 32));
                statusIcons[i].raycastTarget = false;
                var sweep = MakeImage(cell.transform, "Sweep", new Color(0, 0, 0, 0.55f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(54, 54));
                sweep.sprite = UiKit.Skin("round_fill");
                sweep.type = Image.Type.Filled;
                sweep.fillMethod = Image.FillMethod.Radial360;
                sweep.fillOrigin = (int)Image.Origin360.Top;
                sweep.fillClockwise = false;
                sweep.raycastTarget = false;
                statusSweeps[i] = sweep;
                statusTimes[i] = UiKit.Numeric(UiKit.Text(cell.transform, "", 19, new Vector2(0.5f, 0), new Vector2(0, -14), new Vector2(60, 26)), 24);
                cell.gameObject.SetActive(false);
            }

            // ---------------- top-centre: where we are
            if (stage == null) waveText = UiKit.Banner(root, "", new Vector2(0.5f, 1), new Vector2(0, -52), 620, 26);
            else
            {
                waveText = UiKit.Text(root, "", 32, new Vector2(0.5f, 1), new Vector2(0, -32), new Vector2(760, 44));
                waveText.font = UiKit.TitleFont;
                var strip = Bar(root, "Road", new Vector2(0.5f, 1), new Vector2(0, -86), new Vector2(520, 32), XpColor, out var roadFill);
                HudRoad.Build(strip, roadFill, stage);
                road = strip.gameObject;
            }
            waveText.color = UiKit.Teal;

            // Boss bar under the banner, only during the boss fight: low and narrow enough to clear the hero's
            // health / mana / experience bars on the left and the menu buttons on the right; its health on it.
            var bossBg = Bar(root, "Boss", new Vector2(0.5f, 1), new Vector2(0, -205), new Vector2(700, 30), BossColor, out bossBar);
            bossName = UiKit.Text(bossBg.transform, stage != null ? stage.bossName : "", 22, new Vector2(0.5f, 1), new Vector2(0, 18), new Vector2(700, 30), color: new Color(0.95f, 0.85f, 1f));
            bossName.font = UiKit.TitleFont;
            bossHp = UiKit.Numeric(UiKit.Text(bossBg.transform, "", 17, new Vector2(0.5f, 0.5f), new Vector2(0, 1), new Vector2(700, 30), color: Color.white), 22);
            bossHp.raycastTarget = false;
            bossBarRoot = bossBg.gameObject;

            // ---------------- top-right: menu buttons with their keys, gold
            bagNews = MenuButton(root, UiKit.Skin("icon_bag"), "I", -386, () => Items.InventoryUi.Toggle());
            MenuButton(root, IconFactory.Icon(Ability.Ultimate), "U", -302, () => SkillsUi.Toggle());
            pointNews = MenuButton(root, UiKit.Skin("icon_book"), "K", -218, () => SkillTreeUi.Toggle());
            MenuButton(root, UiKit.Skin("icon_map"), "M", -134, () => Scenes.WorldMapBootstrap.OpenOverlay());
            MenuButton(root, UiKit.Skin("i_gear"), "Esc", -50, () => PauseMenu.Open());
            goldText = Purse(root, "Gold", "i_gold", -112, 196, new Color(0.93f, 0.85f, 0.47f));
            crystalText = Purse(root, "Crystal", "i_crystal", -310, 180, new Color(0.82f, 0.66f, 1f));

            HudLoot.Build(root);

            // ---------------- bottom-centre: the skill bar
            icons = new Image[Slots.Length];
            cdOverlays = new Image[Slots.Length];
            cdTexts = new Text[Slots.Length];
            const float slot = 96f, gap = 18f;
            float barW = Slots.Length * slot + (Slots.Length - 1) * gap + 48f;
            Pill(root, "Skill Bar", new Vector2(0.5f, 0), new Vector2(0, 84), new Vector2(barW, 112)).color = new Color(1, 1, 1, 0.92f);
            for (int i = 0; i < Slots.Length; i++)
            {
                bool ult = Slots[i] == Ability.Ultimate;
                float x = -barW / 2f + 24f + slot / 2f + i * (slot + gap);
                var cell = Round(root, "Skill " + Names[i], "round_well", Color.white, new Vector2(0.5f, 0), new Vector2(x, 84), slot);
                var icon = MakeImage(cell.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(slot - 30, slot - 30));
                icon.sprite = IconFactory.Icon(Slots[i]);
                icon.raycastTarget = false;
                icons[i] = icon;
                Round(cell.transform, "Ring", "round_ring", ult ? new Color(0.75f, 1f, 0.98f) : Ring, new Vector2(0.5f, 0.5f), Vector2.zero, slot);
                // the time left runs round the rim; the number in the middle stays readable over the dimmed icon
                var ov = Round(cell.transform, "Cooldown", "round_ring", CdRing, new Vector2(0.5f, 0.5f), Vector2.zero, slot);
                ov.type = Image.Type.Filled;
                ov.fillMethod = Image.FillMethod.Radial360;
                ov.fillOrigin = (int)Image.Origin360.Top;
                ov.fillClockwise = false;
                cdOverlays[i] = ov;
                cdTexts[i] = UiKit.Numeric(UiKit.Text(cell.transform, "", 30, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(slot, slot)), 40);
                KeyIcons.Place(cell.transform, Keys[i], new Vector2(0.5f, 0), new Vector2(0, -6));
                var above = new Vector2(0.5f, 1);
                if (Slots[i] == Ability.Combo)
                    for (int k = 0; k < chainPips.Length; k++)   // the third blow is the heavy one: a bigger mark
                    {
                        chainPips[k] = Round(cell.transform, "Blow " + k, "tree_diamond", Color.white, above, new Vector2(-28 + k * 28, 16), k == 2 ? 27 : 18);
                    }
                if (ult)
                {
                    var ready = UiKit.Rect(cell.transform, "Ready", above, Vector2.zero, Vector2.zero);
                    Round(ready, "Gem", "gem", Color.white, above, new Vector2(0, 18), 35);
                    Round(ready, "Gem L", "gem", Color.white, above, new Vector2(-26, 10), 21);
                    Round(ready, "Gem R", "gem", Color.white, above, new Vector2(26, 10), 21);
                    ultReady = ready.gameObject;
                }
            }

            // ---------------- the potion belt, right of the skill bar (keys 1-2, or click)
            const float pc = 62f, pgap = 12f;
            float beltW = Player.PotionBelt.Count * pc + (Player.PotionBelt.Count - 1) * pgap + 30f;
            float beltX = barW / 2f + 16f + beltW / 2f;
            Pill(root, "Potion Belt", new Vector2(0.5f, 0), new Vector2(beltX, 84), new Vector2(beltW, 80)).color = new Color(1, 1, 1, 0.92f);
            for (int i = 0; i < Player.PotionBelt.Count; i++)
            {
                var p = (Player.Potion)i;
                float x = beltX - beltW / 2f + 15f + pc / 2f + i * (pc + pgap);
                var cell = Round(root, "Potion " + p, "round_well", Color.white, new Vector2(0.5f, 0), new Vector2(x, 84), pc);
                cell.raycastTarget = true;
                cell.gameObject.AddComponent<Button>().onClick.AddListener(() => Player.PotionBelt.Live?.Drink(p));
                potionIcons[i] = MakeImage(cell.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), new Vector2(0, 1), new Vector2(40, 40));
                potionIcons[i].sprite = UiKit.Skin(Player.PotionBelt.All[i].icon);
                potionIcons[i].raycastTarget = false;
                var ov = Round(cell.transform, "Cooldown", "round_disc", new Color(0, 0, 0, 0.7f), new Vector2(0.5f, 0.5f), Vector2.zero, pc - 10);
                ov.type = Image.Type.Filled;
                ov.fillMethod = Image.FillMethod.Radial360;
                ov.fillOrigin = (int)Image.Origin360.Top;
                ov.fillClockwise = false;
                potionCds[i] = ov;
                var tint = Player.PotionBelt.Tint(p);
                Round(cell.transform, "Ring", "round_ring", Color.Lerp(Ring, tint, 0.45f), new Vector2(0.5f, 0.5f), Vector2.zero, pc);
                potionCounts[i] = UiKit.Numeric(UiKit.Text(cell.transform, "", 18, new Vector2(1, 0), new Vector2(-22, 12), new Vector2(40, 28), TextAnchor.MiddleRight), 24);   // inside its own ring, clear of the next one
                KeyIcons.Place(cell.transform, (i + 1).ToString(), new Vector2(0.5f, 1), new Vector2(0, 6));
            }

            // ---------------- the roll, left of the skill bar: the potion belt's mirror (Ctrl)
            const float rc = 66f;
            float rollW = rc + 30f, rollX = -(barW / 2f + 16f + rollW / 2f);
            Pill(root, "Roll", new Vector2(0.5f, 0), new Vector2(rollX, 84), new Vector2(rollW, 80)).color = new Color(1, 1, 1, 0.92f);
            var rollCell = Round(root, "Roll Slot", "round_well", Color.white, new Vector2(0.5f, 0), new Vector2(rollX, 84), rc);
            rollIcon = MakeImage(rollCell.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(rc - 18, rc - 18));
            rollIcon.sprite = IconFactory.Roll;
            rollIcon.raycastTarget = false;
            rollCd = Round(rollCell.transform, "Cooldown", "round_disc", new Color(0, 0, 0, 0.7f), new Vector2(0.5f, 0.5f), Vector2.zero, rc - 10);
            rollCd.type = Image.Type.Filled;
            rollCd.fillMethod = Image.FillMethod.Radial360;
            rollCd.fillOrigin = (int)Image.Origin360.Top;
            rollCd.fillClockwise = false;
            Round(rollCell.transform, "Ring", "round_ring", Color.Lerp(Ring, new Color(0.55f, 0.85f, 1f), 0.35f), new Vector2(0.5f, 0.5f), Vector2.zero, rc);
            KeyIcons.Place(rollCell.transform, "Ctrl", new Vector2(0.5f, 1), new Vector2(0, 6));

            // ---------------- messages
            toastText = UiKit.Text(root, "", 34, new Vector2(0.5f, 0.5f), new Vector2(0, 260), new Vector2(1000, 60), color: new Color(0.75f, 0.9f, 0.95f));
            toastText.font = UiKit.TitleFont;
            TextPlate.Add(toastText);
            toast = null;
            hintText = UiKit.Text(root, "", 24, new Vector2(0.5f, 0), new Vector2(0, 205), new Vector2(1000, 40));
            centerText = UiKit.Text(root, "", 44, new Vector2(0.5f, 0.5f), new Vector2(0, 80), new Vector2(1100, 200), color: UiKit.Teal);
            centerText.font = UiKit.TitleFont;
            TextPlate.Add(centerText);

            // ---------------- controls (F1)
            KeyIcons.Place(root, "F1", new Vector2(0, 0), new Vector2(40, 30)).color = new Color(1, 1, 1, 0.75f);
            TextPlate.Add(UiKit.Text(root, "controls", 16, new Vector2(0, 0), new Vector2(142, 30), new Vector2(120, 30), TextAnchor.MiddleLeft, new Color(1, 1, 1, 0.5f)));
            var help = UiKit.Frame(root, "Controls", new Vector2(0, 0.5f), new Vector2(290, 40), new Vector2(520, 440));
            UiKit.Text(help.transform, "A / D - move     Space - jump     Ctrl - roll     S - drop down\nMouse - aim     E - pick up\n\nLMB - Sword Chain (3rd hit is heavy)\nRMB - Sweeping Arc, both sides\nShift - Dash toward the cursor\nQ - War Cry: +20% damage and speed\nR - Crown's Judgement\n\n1 - health potion     2 - mana potion\nI - inventory     K - passives     U - skills\nM - world map     Esc - pause",
                20, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(460, 400), TextAnchor.MiddleLeft);
            helpPanel = help.gameObject;
            helpPanel.SetActive(false);
        }

        /// <summary>A round menu button at x from the right edge; returns its "something new" diamond, hidden.</summary>
        GameObject MenuButton(Transform root, Sprite icon, string key, float x, System.Action onClick)
        {
            var img = Round(root, "Button " + key, "round_button", Color.white, new Vector2(1, 1), new Vector2(x, -50), 72);
            img.raycastTarget = true;
            var b = img.gameObject.AddComponent<Button>();
            b.transition = Selectable.Transition.SpriteSwap;
            b.spriteState = new SpriteState
            {
                highlightedSprite = UiKit.Skin("round_button_hover"),
                selectedSprite = UiKit.Skin("round_button"),
                pressedSprite = UiKit.Skin("round_button_down"),
            };
            b.onClick.AddListener(() => onClick());
            UiKit.Image(b.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), new Vector2(0, 3), new Vector2(42, 42), icon).raycastTarget = false;
            KeyIcons.Place(b.transform, key, new Vector2(0.5f, 0), new Vector2(0, -4)).rectTransform.localScale = Vector3.one * (2f / 3f);
            var news = Round(b.transform, "News", "news", Color.white, new Vector2(1, 1), new Vector2(-8, -8), 27).gameObject;
            news.SetActive(false);
            return news;
        }

        Text Purse(Transform root, string name, string icon, float x, float width, Color color)
        {
            var box = Pill(root, name + " Box", new Vector2(1, 1), new Vector2(x, -142), new Vector2(width, 48));
            UiKit.Image(box.transform, name, Color.white, new Vector2(0, 0.5f), new Vector2(30, 0), new Vector2(28, 28), UiKit.Skin(icon)).raycastTarget = false;
            var t = UiKit.Numeric(UiKit.Text(box.transform, "", 32, new Vector2(1, 0.5f), new Vector2(-22 - (width - 76) / 2f, 0), new Vector2(width - 76, 40), TextAnchor.MiddleRight, color), 32);
            t.resizeTextForBestFit = true;   // millions step down a size and stay in the box
            t.resizeTextMaxSize = 32;
            t.resizeTextMinSize = 16;
            return t;
        }

        /// <summary>A round skin piece (round_*) at a square size, not a raycast target.</summary>
        Image Round(Transform parent, string name, string skin, Color color, Vector2 anchor, Vector2 pos, float size)
        {
            var img = MakeImage(parent, name, color, anchor, pos, new Vector2(size, size));
            img.sprite = UiKit.Skin(skin);
            img.raycastTarget = false;
            return img;
        }

        static Image PillPiece(Transform parent, string name, string skin, Color color, Vector2 anchor, Vector2 pos, Vector2 size)
        {
            var img = MakeImage(parent, name, color, anchor, pos, size);
            img.sprite = UiKit.Skin(skin);
            img.type = Image.Type.Sliced;
            // The 16 px tall pill art spans the piece's full height, so the ends are always half circles
            // (at least 2 screen units per art pixel).
            img.pixelsPerUnitMultiplier = 100f / (ArtKit.PPU * Mathf.Max(2f, size.y / 16f));
            img.raycastTarget = false;
            return img;
        }

        /// <summary>Dark pill with rounded ends (key labels, money boxes, the skill bar backdrop).</summary>
        static Image Pill(Transform parent, string name, Vector2 anchor, Vector2 pos, Vector2 size) =>
            PillPiece(parent, name, "pill_9s7", Color.white, anchor, pos, size);

        void Update()
        {
            if (hpFill == null) return;
            var kb = UnityEngine.InputSystem.Keyboard.current;
            if (kb != null && kb.f1Key.wasPressedThisFrame) helpPanel.SetActive(!helpPanel.activeSelf);

            hpFill.fillAmount = player.Current / player.max;
            hpText.text = $"{UiKit.Num(Mathf.Ceil(player.Current))} / {UiKit.Num(player.max)}";

            var mana = combat.Mana;
            manaFill.fillAmount = mana.Current / mana.max;
            manaText.text = $"{Mathf.FloorToInt(mana.Current)} / {mana.max}";
            warCryGlow.color = new Color(1f, 0.4f, 0.2f, combat.WarCryActive ? 0.45f : 0f);

            // Effects by the portrait: buffs first (green rim), then debuffs (red rim).
            statusSources ??= player.GetComponents<Player.IStatusSource>();
            statuses.Clear();
            foreach (var src in statusSources) src.CollectStatus(statuses);
            statuses.Sort((a, b) => a.debuff.CompareTo(b.debuff));
            for (int i = 0; i < StatusCells; i++)
            {
                bool on = i < statuses.Count && !player.IsDead;
                if (statusFrames[i].gameObject.activeSelf != on) statusFrames[i].gameObject.SetActive(on);
                if (!on) continue;
                var st = statuses[i];
                statusIcons[i].sprite = UiKit.Skin(st.icon);
                statusFrames[i].color = st.debuff ? new Color(1f, 0.35f, 0.3f) : new Color(0.45f, 1f, 0.5f);
                statusSweeps[i].fillAmount = st.total > 0 ? 1f - Mathf.Clamp01(st.left / st.total) : 0f;
                statusTimes[i].text = st.left >= 10f ? Mathf.CeilToInt(st.left).ToString() : st.left.ToString("0.0");
            }

            for (int i = 0; i < Slots.Length; i++)
            {
                // Not enough mana: icon goes dim blue.
                bool cooling = Slots[i] != Ability.Combo && combat.CooldownRemaining(Slots[i]) > 0.05f;
                icons[i].color = !combat.CanAfford(Slots[i]) ? new Color(0.35f, 0.45f, 0.9f, 0.55f) : cooling ? new Color(0.35f, 0.38f, 0.42f) : Color.white;
                cdOverlays[i].fillAmount = combat.CooldownFraction(Slots[i]);
                float rem = combat.CooldownRemaining(Slots[i]);
                cdTexts[i].text = rem > 0.05f && Slots[i] != Ability.Combo ? rem.ToString(rem < 1 ? "0.0" : "0") : "";
            }

            for (int k = 0; k < chainPips.Length; k++)
                if (chainPips[k] != null) chainPips[k].color = k < combat.ComboStep ? new Color(1f, 0.92f, 0.59f) : new Color(0.33f, 0.43f, 0.47f);
            bool ready = combat.CooldownRemaining(Ability.Ultimate) <= 0f && combat.CanAfford(Ability.Ultimate);
            if (ultReady.activeSelf != ready) ultReady.SetActive(ready);

            rollCd.fillAmount = combat.RollCooldownFraction;
            rollIcon.color = combat.RollAllowed ? Color.white : new Color(1, 1, 1, 0.35f);

            var belt = Player.PotionBelt.Live;
            for (int i = 0; i < Player.PotionBelt.Count; i++)
            {
                var p = (Player.Potion)i;
                int n = Player.PotionBelt.Have(p);
                potionCounts[i].text = n.ToString();
                potionCounts[i].color = n > 0 ? Color.white : new Color(1f, 0.45f, 0.4f);
                potionIcons[i].color = n > 0 ? Color.white : new Color(1, 1, 1, 0.3f);
                potionCds[i].fillAmount = belt != null ? belt.CooldownFraction(p) : 0f;
            }

            bool bossFight = stage != null && stage.Current == StageDirector.State.BossFight && stage.Boss != null;
            bossBarRoot.SetActive(bossFight);
            if (road != null) road.SetActive(!bossFight);
            if (bossFight)
            {
                bossBar.fillAmount = stage.Boss.Health.Current / stage.Boss.Health.max;
                bossHp.text = $"{UiKit.Num(Mathf.Ceil(stage.Boss.Health.Current))} / {UiKit.Num(stage.Boss.Health.max)}";
            }

            if (stage == null) waveText.text = placeName;
            else waveText.text = stage.Current switch
            {
                _ when GameState.Difficulty > 0 && stage.Current == StageDirector.State.Road => $"{stage.LocationLabel}  |  {GameState.DifficultyNames[GameState.Difficulty].ToUpperInvariant()}",
                StageDirector.State.Road => $"{stage.LocationLabel}",
                StageDirector.State.Ambush => $"{stage.LocationLabel}  |  AMBUSH",
                StageDirector.State.BossFight => $"{stage.LocationLabel}  |  BOSS",
                _ => $"{stage.LocationLabel}  |  CLEARED"
            };
            if (Items.InventoryUi.IsOpen) HudLoot.BagNews = false;
            if (bagNews.activeSelf != HudLoot.BagNews) bagNews.SetActive(HudLoot.BagNews);
            bool points = HeroProgress.FreePoints > 0;
            if (pointNews.activeSelf != points) pointNews.SetActive(points);
            goldText.text = GameState.Gold.ToString("N0");
            crystalText.text = GameState.Crystals.ToString("N0");
            levelText.text = HeroProgress.Level.ToString();
            xpFill.fillAmount = HeroProgress.XpToNext > 0 ? HeroProgress.Xp / (float)HeroProgress.XpToNext : 1f;
            hintText.text = Time.frameCount - hintFrame <= 1 ? hint : "";
            float age = Time.time - toastTime;
            toastText.text = toast != null && age < 2.2f ? toast : "";
            toastText.color = new Color(0.75f, 0.9f, 0.95f, Mathf.Clamp01((2.2f - age) * 2f));
            centerText.text = player.IsDead || stage == null ? ""
                : stage.Current != StageDirector.State.Cleared ? ""
                : WorldMapData.TownAfter(WorldMapData.LocationId(stage.stageId, stage.locationIndex)) is { } town ? "Stage cleared!\nEnter - travel to " + town.title
                : stage.HasBoss ? "Stage cleared!\nEnter - return to the world map"
                : "";
        }

        /// <summary>Skinned bar: dark trough, shaded fill in the given colour, gold frame on top. Returns the trough.</summary>
        internal static Image Bar(Transform root, string name, Vector2 anchor, Vector2 pos, Vector2 size, Color color, out Image fill)
        {
            // Pill trough; the fill is clipped by a pill mask so its ends are round too; gold outline on top.
            var back = Pill(root, name + " Bg", anchor, pos, size);
            var clip = PillPiece(back.transform, name + " Clip", "pill_mask_9s7", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, size - new Vector2(8, 8));
            clip.gameObject.AddComponent<Mask>().showMaskGraphic = false;
            fill = MakeImage(clip.transform, name + " Fill", color, new Vector2(0.5f, 0.5f), Vector2.zero, size - new Vector2(8, 8));
            fill.sprite = UiKit.Skin("bar_fill");
            fill.type = Image.Type.Filled;
            fill.fillMethod = Image.FillMethod.Horizontal;
            fill.raycastTarget = false;
            PillPiece(back.transform, name + " Frame", "pill_frame_9s7", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, size);
            return back;
        }

        static Image MakeImage(Transform parent, string name, Color color, Vector2 anchor, Vector2 pos, Vector2 size)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var rt = (RectTransform)go.transform;
            rt.anchorMin = rt.anchorMax = anchor;
            rt.anchoredPosition = pos;
            rt.sizeDelta = size;
            var img = go.AddComponent<Image>();
            img.sprite = SpriteFactory.Square;
            img.color = color;
            return img;
        }
    }
}
