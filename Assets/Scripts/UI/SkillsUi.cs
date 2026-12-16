using Uncrowned.Items;
using Uncrowned.Player;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// Skills (U), as in Darkrise: the five active skills as round icons in rings coloured by their level (I..X),
    /// and the picked skill on the right - big icon, level diamonds (the stage levels IV and X are bigger and
    /// gold), its numbers with the hero's gear and passives, the next level, and its two stages (SkillBooks.Stages:
    /// a small twist at IV, the mastery that remakes it at X), Upgrade for skill points. Tomes are read here too.
    /// </summary>
    public class SkillsUi : MonoBehaviour
    {
        static SkillsUi open;
        public static bool IsOpen => open != null;
        public static void Toggle() { if (open != null) Close(); else Open(); }

        public static void Open()
        {
            if (open != null) return;
            InventoryUi.Close();
            SkillTreeUi.Close();
            open = new GameObject("Skills UI").AddComponent<SkillsUi>();
        }

        public static void Close()
        {
            if (open != null) Destroy(open.gameObject);
            open = null;
        }

        static readonly Ability[] Skills = { Ability.Combo, Ability.Dash, Ability.WideSwing, Ability.WarCry, Ability.Ultimate };
        static readonly string[] Names = { "Sword Chain", "Dash", "Sweeping Arc", "War Cry", "Crown's Judgement" };
        static readonly string[] Keys = { "LMB", "Shift", "RMB", "Q", "R" };
        static readonly string[] Lore =
        {
            "Three swings in a row; the third is heavy and cuts wide. Free, and every hit gives mana back.",
            "A dash toward the cursor that cuts everything in its path.",
            "A whirling arc around you that cuts several times, both sides at once.",
            "A cry that makes you hit harder and faster for a while.",
            "A launching sweep throws enemies into the air, then a crushing cleave from above.",
        };
        static readonly string[] Roman = { "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X" };

        Transform grid, detail;
        Text tomePoints, status;
        readonly (Image box, Text count, Button read)[] tomes = new (Image, Text, Button)[3];
        int pick;

        /// <summary>Ring colour by level: green I-III, blue IV-VI, violet VII-IX, gold X.</summary>
        static Color RingColor(int lvl) => lvl >= 10 ? UiKit.Gold : lvl >= 7 ? new Color(0.72f, 0.45f, 1f) : lvl >= 4 ? new Color(0.35f, 0.6f, 1f) : new Color(0.35f, 0.8f, 0.4f);

        void Start()
        {
            var root = UiKit.Canvas("Skills Canvas", 510);
            root.SetParent(transform, false);
            UiKit.Fill(root, "Dim", new Color(0.019f, 0.039f, 0.047f)).raycastTarget = true;

            var bar = UiKit.Image(root, "Top Bar", new Color(0.056f, 0.104f, 0.128f, 0.96f), new Vector2(0.5f, 1), new Vector2(0, -60), new Vector2(1920, 120));
            bar.raycastTarget = true;
            UiKit.Wide(bar);
            UiKit.Wide(UiKit.Image(bar.transform, "Rule", new Color(0.31f, 0.77f, 0.78f, 0.6f), new Vector2(0.5f, 0), new Vector2(0, 1), new Vector2(1920, 3)));
            UiKit.Image(bar.transform, "Icon", Color.white, new Vector2(0, 0.5f), new Vector2(70, 0), new Vector2(70, 70), UiKit.Skin("icon_book")).raycastTarget = false;
            var title = UiKit.Text(bar.transform, "SKILLS", 40, new Vector2(0, 0.5f), new Vector2(300, 0), new Vector2(360, 60), TextAnchor.MiddleLeft, new Color(0.92f, 0.88f, 0.8f));
            title.font = UiKit.TitleFont;
            var purse = UiKit.Pill(bar.transform, new Vector2(1, 0.5f), new Vector2(-300, 0), new Vector2(240, 64));
            UiKit.Image(purse.transform, "Tome", Color.white, new Vector2(0, 0.5f), new Vector2(40, 0), new Vector2(42, 42), UiKit.Skin("i_point")).raycastTarget = false;
            purse.raycastTarget = true;
            Tip.On(purse.gameObject, "Skill points. Tomes give them, skills take them");
            tomePoints = UiKit.Text(purse.transform, "", 30, new Vector2(1, 0.5f), new Vector2(-80, 0), new Vector2(130, 50), TextAnchor.MiddleRight, new Color(0.9f, 0.75f, 1f));
            tomePoints.font = UiKit.TitleFont;
            var points = UiKit.Badge(UiKit.RoundButton(bar.transform, UiKit.Skin("icon_tree"), "K", "Passive skills", new Vector2(1, 0.5f), new Vector2(-490, 4), () => { Close(); SkillTreeUi.Open(); }));
            UiKit.SetBadge(points, HeroProgress.FreePoints);
            SkillTreeUi.CornerClose(bar.transform, new Vector2(-90, 0), Close);

            // Left: the skills and the tomes.
            var left = UiKit.Frame(root, "Active", new Vector2(0.5f, 0.5f), new Vector2(-400, -60), new Vector2(1020, 800)).transform;
            grid = UiKit.Rect(left, "Grid", new Vector2(0.5f, 1), new Vector2(0, -190), new Vector2(940, 260));
            UiKit.Divider(left, new Vector2(0.5f, 1), new Vector2(0, -380), 800);
            // The tomes he holds, and under each a button that turns them into skill points.
            for (int t = 0; t < tomes.Length; t++)
            {
                int tt = t;
                string id = SkillBooks.TomeId(t);
                float x = -290 + t * 290;
                var top = new Vector2(0.5f, 1);
                var box = UiKit.Sliced(UiKit.Image(left, "Tome " + t, Color.white, top, new Vector2(x, -490), new Vector2(160, 160)), "slot_9s4");
                UiKit.Icon(box.transform, Core.ArtKit.Sprite(Crafting.Icon(id)), new Vector2(0.5f, 0.5f), new Vector2(0, 8), 112);
                var count = UiKit.Text(box.transform, "", 32, new Vector2(1, 0), new Vector2(-52, 30), new Vector2(80, 44), TextAnchor.MiddleRight);
                Tip.On(box.gameObject, $"{SkillBooks.TomeName(id)}: {SkillBooks.PointsOf(t)} {UiKit.Point}\n<color=#94aab4>Monsters drop tomes, bosses always do</color>");
                var read = UiKit.Button(left, "", top, new Vector2(x, -624), new Vector2(250, 72), () => { status.text = SkillBooks.Read(tt); Rebuild(); }, 32);
                tomes[t] = (box, count, read);
            }
            status = UiKit.Text(left, "", 32, new Vector2(0.5f, 0), new Vector2(0, 52), new Vector2(940, 44), color: new Color(0.85f, 0.75f, 1f));

            // Right: the picked skill.
            detail = UiKit.Frame(root, "Detail", new Vector2(0.5f, 0.5f), new Vector2(560, -60), new Vector2(760, 800)).transform;

            HeroProgress.Changed += Rebuild;
            Inventory.Changed += Rebuild;
            Rebuild();
        }

        void OnDestroy()
        {
            HeroProgress.Changed -= Rebuild;
            Inventory.Changed -= Rebuild;
            if (open == this) open = null;
        }

        void Rebuild()
        {
            if (grid == null) return;
            tomePoints.text = HeroProgress.TomePoints.ToString();
            foreach (Transform c in grid) Destroy(c.gameObject);
            for (int i = 0; i < Skills.Length; i++)
            {
                int k = i;
                int lvl = HeroProgress.AbilityLevel(Skills[i]);
                var pos = new Vector2(-376 + i * 188, 20);
                if (i == pick)
                {
                    var glow = UiKit.Image(grid, "Glow", new Color(1f, 0.6f, 0.2f, 0.55f), new Vector2(0.5f, 0.5f), pos, new Vector2(230, 230), ItemDrop.SoftGlow);
                    glow.raycastTarget = false;
                }
                var cell = Round(grid, Skills[i], lvl, pos, 150);
                cell.gameObject.AddComponent<Button>().onClick.AddListener(() => { pick = k; status.text = ""; Rebuild(); });
                KeyIcons.Place(grid, Keys[i], new Vector2(0.5f, 0.5f), pos + new Vector2(0, -120));
            }
            for (int t = 0; t < tomes.Length; t++)
            {
                int have = Inventory.ResCount(SkillBooks.TomeId(t));
                var (box, count, read) = tomes[t];
                count.text = have > 0 ? have.ToString() : "";
                box.color = have > 0 ? Item.RarityColor(Rarity.Rare) : new Color(0.3f, 0.38f, 0.42f);
                box.transform.Find("Icon").GetComponent<Image>().color = have > 0 ? Color.white : new Color(1, 1, 1, 0.35f);
                var label = read.GetComponentInChildren<Text>();
                label.text = $"Read  +{SkillBooks.PointsOf(t) * Mathf.Max(1, have)} {UiKit.Point}";
                label.color = have > 0 ? UiKit.Accent : UiKit.Dim;
                read.interactable = have > 0;
            }
            Detail();
        }

        /// <summary>A skill icon in its level ring, with the level in roman numerals on a badge.</summary>
        static Image Round(Transform parent, Ability a, int lvl, Vector2 pos, float size)
        {
            var well = UiKit.Image(parent, "Skill", Color.white, new Vector2(0.5f, 0.5f), pos, new Vector2(size, size), UiKit.Skin("round_well"));
            UiKit.Image(well.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(size * 0.62f, size * 0.62f), IconFactory.Icon(a)).raycastTarget = false;
            UiKit.Image(well.transform, "Ring", RingColor(lvl), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(size, size), UiKit.Skin("round_ring")).raycastTarget = false;
            var badge = UiKit.Pill(well.transform, new Vector2(0.5f, 0), new Vector2(0, 4), new Vector2(size * 0.42f, size * 0.24f));
            var t = UiKit.Text(badge.transform, Roman[Mathf.Clamp(lvl - 1, 0, 9)], Mathf.Max(16, Mathf.RoundToInt(size * 0.15f / 8f) * 8), new Vector2(0.5f, 0.5f), new Vector2(0, 1), new Vector2(size * 0.42f, size * 0.24f), color: UiKit.Accent);
            t.font = UiKit.TitleFont;
            return well;
        }

        void Detail()
        {
            foreach (Transform c in detail) Destroy(c.gameObject);
            var a = Skills[pick];
            int lvl = HeroProgress.AbilityLevel(a);
            Round(detail, a, lvl, new Vector2(-230, 260), 190).raycastTarget = false;
            var name = UiKit.Text(detail, Names[pick], 40, new Vector2(0.5f, 0.5f), new Vector2(110, 300), new Vector2(440, 54), TextAnchor.MiddleLeft, new Color(0.95f, 0.9f, 0.8f));
            name.font = UiKit.TitleFont;
            name.resizeTextForBestFit = true;
            name.resizeTextMinSize = 22;
            name.resizeTextMaxSize = 40;
            KeyIcons.Place(detail, Keys[pick], new Vector2(0.5f, 0.5f), new Vector2(-110, 250)).rectTransform.pivot = new Vector2(0, 0.5f);
            for (int i = 0; i < SkillBooks.MaxLevel; i++)
            {
                // The stage levels (IV, X) are bigger gold diamonds.
                bool stageMark = i + 1 == SkillBooks.StageOne || i + 1 == SkillBooks.StageTwo;
                var on = stageMark ? UiKit.Gold : new Color(0.35f, 0.95f, 0.9f);
                var off = stageMark ? new Color(0.55f, 0.45f, 0.25f) : new Color(0.26f, 0.33f, 0.37f);
                float sz = stageMark ? 36 : 26;
                var dmd = UiKit.Image(detail, "Rank", i < lvl ? on : off, new Vector2(0.5f, 0.5f), new Vector2(-96 + i * 38, 200), new Vector2(sz, sz), UiKit.Skin("tree_diamond"));
                dmd.raycastTarget = false;
            }

            UiKit.Text(detail, Lore[pick], 24, new Vector2(0.5f, 0.5f), new Vector2(0, 122), new Vector2(680, 60), TextAnchor.UpperLeft, UiKit.Muted);
            Numbers(a, lvl);
            if (lvl < SkillBooks.MaxLevel)
            {
                UiKit.Icon(detail, UiKit.Skin("i_up"), new Vector2(0.5f, 0.5f), new Vector2(-322, -42), 42);
                var next = UiKit.Text(detail, SkillBooks.Describe(a, lvl + 1), 24, new Vector2(0.5f, 0.5f), new Vector2(24, -42), new Vector2(630, 56), TextAnchor.MiddleLeft, new Color(0.56f, 0.96f, 0.56f));
                next.horizontalOverflow = HorizontalWrapMode.Wrap;
            }

            // The two stages: a small twist at IV, the mastery at X.
            for (int st = 0; st < 2; st++)
            {
                var (sn, sd) = SkillBooks.Stages[pick][st];
                int at = st == 0 ? SkillBooks.StageOne : SkillBooks.StageTwo;
                bool have = lvl >= at;
                var box = UiKit.Inset(detail, "Stage " + st, new Vector2(0.5f, 0.5f), new Vector2(0, -128 - st * 112), new Vector2(680, 106));
                UiKit.Image(box.transform, "Mark", have ? UiKit.Gold : new Color(0.36f, 0.45f, 0.5f), new Vector2(0, 0.5f), new Vector2(36, 16), new Vector2(34, 34), UiKit.Skin("tree_diamond")).raycastTarget = false;
                UiKit.Text(box.transform, Roman[at - 1], 24, new Vector2(0, 0.5f), new Vector2(36, -20), new Vector2(50, 34), color: have ? UiKit.Gold : UiKit.Dim);
                // what it does; its name is in the tip
                var t = UiKit.Text(box.transform, sd, 24, new Vector2(0.5f, 0.5f), new Vector2(28, 0), new Vector2(600, 100), TextAnchor.MiddleLeft, have ? Color.white : UiKit.Dim);
                t.horizontalOverflow = HorizontalWrapMode.Wrap;
                t.raycastTarget = false;
                Tip.On(box.gameObject, sn);
            }

            bool max = lvl >= SkillBooks.MaxLevel;
            int cost = max ? 0 : SkillBooks.Cost(lvl);
            var up = UiKit.Button(detail, max ? "Mastered" : $"Upgrade  {cost} {UiKit.Point}", new Vector2(0.5f, 0), new Vector2(0, 62), new Vector2(420, 72), () => { status.text = SkillBooks.Upgrade(a); Rebuild(); }, 32);
            up.interactable = !max && HeroProgress.TomePoints >= cost;
            if (!up.interactable) up.GetComponentInChildren<Text>().color = UiKit.Dim;
        }

        /// <summary>The skill's numbers now as signs: damage (or the cry's strength), cooldown, mana. With gear, passives and its
        /// level (WarriorCombat's base values), big numbers shortened.</summary>
        void Numbers(Ability a, int lvl)
        {
            var s = HeroStats.Current;
            float l = lvl - 1, m = s.SkillMult;
            float cd(float b) => b * s.cooldownMult;
            string mana(float b) => $"{b * (1f - s.manaCost):0}";
            string N(float v) => UiKit.Num(v);
            float k = 1 + 0.08f * l, ku = 1 + 0.1f * l;
            var (hits, wait, cost) = a switch
            {
                Ability.Combo => ($"{N(10 * k * (1 + s.basicDamage) * m)}  {N(10 * k * (1 + s.basicDamage) * m)}  {N(16 * k * (1 + s.basicDamage) * m * s.finisherMult)}", null, "+3"),
                Ability.Dash => (N(12 * k * (1 + s.skillDamage) * m * s.dashDamageMult), $"{cd(4f * (1 - 0.03f * l)) * s.dashCooldownMult:0.0} s", mana(19)),
                Ability.WideSwing => ($"{N(7 * k * (1 + s.skillDamage) * m)} x {(4 + (int)l / 4) * (lvl >= SkillBooks.StageTwo ? 2 : 1) + s.extraCuts}", $"{cd(5f):0.0} s", mana(25)),
                Ability.WarCry => ($"+{(0.2f + 0.02f * l) * 100:0}%  for {6 + 0.5f * l + s.warCryBonus:0.#} s", $"{cd(15f):0.0} s", mana(38)),
                _ => ($"{N(15 * ku * (1 + s.skillDamage) * m)}  {N(75 * ku * (1 + s.skillDamage) * s.ultDamageMult * m)}", $"{cd(20f * (1 - 0.03f * l)) * s.ultCooldownMult:0.0} s", mana(63)),
            };
            void Cell(string icon, string tip, string value, float x, float w)
            {
                if (value == null) return;
                var box = UiKit.Inset(detail, "Number", new Vector2(0.5f, 0.5f), new Vector2(x + w / 2f, 36), new Vector2(w, 64));
                Tip.On(box.gameObject, tip);
                UiKit.Icon(box.transform, UiKit.Skin(icon), new Vector2(0, 0.5f), new Vector2(32, 0), 42);
                var t = UiKit.Text(box.transform, value, 32, new Vector2(0, 0.5f), new Vector2(60 + (w - 70) / 2f, 1), new Vector2(w - 70, 44), TextAnchor.MiddleLeft);
                t.horizontalOverflow = HorizontalWrapMode.Overflow;
            }
            float wide = wait == null ? 520 : 350;
            Cell("i_damage", a == Ability.WarCry ? "Extra damage" : "Damage of each hit", hits, -344, wide);
            Cell("i_cooldown", "Cooldown", wait, 16, 170);
            Cell("i_mana", a == Ability.Combo ? "Mana back for every hit" : "Mana", cost, 196, 148);
        }
    }
}
