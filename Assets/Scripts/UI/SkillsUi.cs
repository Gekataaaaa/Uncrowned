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
    /// a small twist at IV, the mastery that remakes it at X), Upgrade for tome points. Tomes are read here too.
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
        int pick;

        /// <summary>Ring colour by level: green I-III, blue IV-VI, violet VII-IX, gold X.</summary>
        static Color RingColor(int lvl) => lvl >= 10 ? UiKit.Gold : lvl >= 7 ? new Color(0.72f, 0.45f, 1f) : lvl >= 4 ? new Color(0.35f, 0.6f, 1f) : new Color(0.35f, 0.8f, 0.4f);

        void Start()
        {
            var root = UiKit.Canvas("Skills Canvas", 510);
            root.SetParent(transform, false);
            UiKit.Fill(root, "Dim", new Color(0.019f, 0.039f, 0.047f, 0.975f)).raycastTarget = true;

            var bar = UiKit.Image(root, "Top Bar", new Color(0.056f, 0.104f, 0.128f, 0.96f), new Vector2(0.5f, 1), new Vector2(0, -60), new Vector2(1920, 120));
            bar.raycastTarget = true;
            UiKit.Image(bar.transform, "Rule", new Color(0.31f, 0.77f, 0.78f, 0.6f), new Vector2(0.5f, 0), new Vector2(0, 1), new Vector2(1920, 3));
            UiKit.Image(bar.transform, "Icon", Color.white, new Vector2(0, 0.5f), new Vector2(70, 0), new Vector2(68, 68), IconFactory.Icon(Ability.Ultimate)).raycastTarget = false;
            var title = UiKit.Text(bar.transform, "SKILLS", 40, new Vector2(0, 0.5f), new Vector2(300, 0), new Vector2(360, 60), TextAnchor.MiddleLeft, new Color(0.92f, 0.88f, 0.8f));
            title.font = UiKit.TitleFont;
            var purse = UiKit.Pill(bar.transform, new Vector2(1, 0.5f), new Vector2(-300, 0), new Vector2(240, 64));
            UiKit.Image(purse.transform, "Tome", Color.white, new Vector2(0, 0.5f), new Vector2(40, 0), new Vector2(40, 40), Core.ArtKit.Sprite(Crafting.Icon(SkillBooks.TomeId(1)))).raycastTarget = false;
            tomePoints = UiKit.Text(purse.transform, "", 30, new Vector2(1, 0.5f), new Vector2(-80, 0), new Vector2(130, 50), TextAnchor.MiddleRight, new Color(0.9f, 0.75f, 1f));
            tomePoints.font = UiKit.TitleFont;
            UiKit.Button(bar.transform, "Passives (K)", new Vector2(1, 0.5f), new Vector2(-560, 0), new Vector2(210, 52), () => { Close(); SkillTreeUi.Open(); }, 20);
            SkillTreeUi.CornerClose(bar.transform, new Vector2(-90, 0), Close);

            // Left: the skills and the tomes.
            var left = UiKit.Frame(root, "Active", new Vector2(0.5f, 0.5f), new Vector2(-400, -60), new Vector2(1020, 800)).transform;
            var head = UiKit.Image(left, "Header", new Color(0.083f, 0.154f, 0.189f, 1f), new Vector2(0.5f, 1), new Vector2(0, -70), new Vector2(940, 70));
            head.raycastTarget = false;
            UiKit.Text(head.transform, "ACTIVE SKILLS", 32, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(900, 60), color: new Color(0.9f, 0.88f, 0.85f)).font = UiKit.TitleFont;
            UiKit.Image(head.transform, "Rule", new Color(0.3f, 0.6f, 0.66f, 0.7f), new Vector2(0.5f, 0), Vector2.zero, new Vector2(940, 3)).raycastTarget = false;
            grid = UiKit.Rect(left, "Grid", new Vector2(0.5f, 1), new Vector2(0, -260), new Vector2(940, 260));
            UiKit.Divider(left, new Vector2(0.5f, 1), new Vector2(0, -430), 800);
            UiKit.Text(left, "TOMES  |  read them for skill points", 22, new Vector2(0.5f, 1), new Vector2(0, -470), new Vector2(900, 32), color: UiKit.Muted);
            for (int t = 0; t < 3; t++)
            {
                int tt = t;
                string id = SkillBooks.TomeId(t);
                var box = UiKit.Inset(left, "Tome " + t, new Vector2(0.5f, 1), new Vector2(-300 + t * 300, -600), new Vector2(280, 190));
                UiKit.Image(box.transform, "Icon", Color.white, new Vector2(0.5f, 1), new Vector2(0, -56), new Vector2(64, 64), Core.ArtKit.Sprite(Crafting.Icon(id))).raycastTarget = false;
                var label = UiKit.Text(box.transform, "", 19, new Vector2(0.5f, 0.5f), new Vector2(0, -18), new Vector2(260, 46));
                label.name = "Label";
                var rb = UiKit.Button(box.transform, "Read", new Vector2(0.5f, 0), new Vector2(0, 34), new Vector2(150, 46), () => { status.text = SkillBooks.Read(tt); Rebuild(); }, 18);
                rb.name = "Read";
            }
            status = UiKit.Text(left, "", 22, new Vector2(0.5f, 0), new Vector2(0, 40), new Vector2(900, 34), color: new Color(0.85f, 0.75f, 1f));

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
                UiKit.Text(grid, Keys[i], 18, new Vector2(0.5f, 0.5f), pos + new Vector2(0, -118), new Vector2(160, 28), color: UiKit.Muted);
            }
            // Tome counts.
            var left = grid.parent;
            for (int t = 0; t < 3; t++)
            {
                var box = left.Find("Tome " + t);
                string id = SkillBooks.TomeId(t);
                int have = Inventory.ResCount(id);
                box.Find("Label").GetComponent<Text>().text = $"{SkillBooks.TomeName(id)}  x{have}\n<color=#c8a8ff>+{SkillBooks.PointsOf(t)} point{(SkillBooks.PointsOf(t) > 1 ? "s" : "")}</color>";
                box.Find("Read").GetComponent<Button>().interactable = have > 0;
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
            UiKit.Text(detail, $"Active skill  |  {Keys[pick]}  |  level {lvl} / {SkillBooks.MaxLevel}", 20, new Vector2(0.5f, 0.5f), new Vector2(110, 256), new Vector2(440, 30), TextAnchor.MiddleLeft, UiKit.Muted);
            for (int i = 0; i < SkillBooks.MaxLevel; i++)
            {
                // The stage levels (IV, X) are bigger gold diamonds.
                bool stageMark = i + 1 == SkillBooks.StageOne || i + 1 == SkillBooks.StageTwo;
                var on = stageMark ? UiKit.Gold : new Color(0.35f, 0.95f, 0.9f);
                var off = stageMark ? new Color(0.55f, 0.45f, 0.25f) : new Color(0.26f, 0.33f, 0.37f);
                float sz = stageMark ? 36 : 26;
                var dmd = UiKit.Image(detail, "Rank", i < lvl ? on : off, new Vector2(0.5f, 0.5f), new Vector2(-96 + i * 38, 208), new Vector2(sz, sz), UiKit.Skin("tree_diamond"));
                dmd.raycastTarget = false;
            }

            var lore = UiKit.Text(detail, Lore[pick], 19, new Vector2(0.5f, 0.5f), new Vector2(0, 126), new Vector2(660, 52), TextAnchor.UpperLeft, UiKit.Muted);
            lore.raycastTarget = false;
            string next = lvl >= SkillBooks.MaxLevel ? "<color=#eed878>Mastered</color>"
                : $"<color=#94aab4>At level {Roman[lvl]}:</color> {SkillBooks.Describe(a, lvl + 1)}";
            var body = UiKit.Text(detail, Numbers(a, lvl) + "\n" + next, 22, new Vector2(0.5f, 0.5f), new Vector2(0, 18), new Vector2(660, 150), TextAnchor.UpperLeft, new Color(0.88f, 0.86f, 0.82f));
            body.lineSpacing = 1.05f;

            // The two stages: a small twist at IV, the mastery at X.
            for (int st = 0; st < 2; st++)
            {
                var (sn, sd) = SkillBooks.Stages[pick][st];
                int at = st == 0 ? SkillBooks.StageOne : SkillBooks.StageTwo;
                bool have = lvl >= at;
                var box = UiKit.Inset(detail, "Stage " + st, new Vector2(0.5f, 0.5f), new Vector2(0, -118 - st * 106), new Vector2(680, 98));
                UiKit.Image(box.transform, "Mark", have ? UiKit.Gold : new Color(0.36f, 0.45f, 0.5f), new Vector2(0, 0.5f), new Vector2(36, 0), new Vector2(34, 34), UiKit.Skin("tree_diamond")).raycastTarget = false;
                string head = have ? $"<color=#eed878>{Roman[at - 1]}  |  {sn}</color>" : $"<color=#8ea4ae>{Roman[at - 1]}  |  {sn}</color>  <color=#ff9a7a>(level {Roman[at - 1]})</color>";
                var t = UiKit.Text(box.transform, head + "\n" + (have ? sd : $"<color=#7f9199>{sd}</color>"), 18, new Vector2(0.5f, 0.5f), new Vector2(28, 0), new Vector2(600, 90), TextAnchor.MiddleLeft);
                t.raycastTarget = false;
            }

            bool max = lvl >= SkillBooks.MaxLevel;
            int cost = max ? 0 : SkillBooks.Cost(lvl);
            var up = UiKit.Button(detail, max ? "Mastered" : $"Upgrade   {cost}", new Vector2(0.5f, 0), new Vector2(0, 70), new Vector2(420, 72), () => { status.text = SkillBooks.Upgrade(a); Rebuild(); }, 26);
            up.interactable = !max && HeroProgress.TomePoints >= cost;
            if (!max)
                UiKit.Image(up.transform, "Tome", Color.white, new Vector2(0.5f, 0.5f), new Vector2(110, 2), new Vector2(34, 34), Core.ArtKit.Sprite(Crafting.Icon(SkillBooks.TomeId(1)))).raycastTarget = false;
        }

        /// <summary>The skill's numbers now, with gear, passives and its level (WarriorCombat's base values), big numbers shortened.</summary>
        static string Numbers(Ability a, int lvl)
        {
            var s = HeroStats.Current;
            float l = lvl - 1, m = s.SkillMult;
            float cd(float b) => b * s.cooldownMult;
            float mana(float b) => b * (1f - s.manaCost);
            string Line(string k, string v) => $"<color=#94aab4>{k}:</color> {v}";
            string N(float v) => UiKit.Num(v);
            float k = 1 + 0.08f * l, ku = 1 + 0.1f * l;
            return a switch
            {
                Ability.Combo => string.Join("\n",
                    Line("Damage", $"{N(10 * k * (1 + s.basicDamage) * m)} / {N(10 * k * (1 + s.basicDamage) * m)} / {N(16 * k * (1 + s.basicDamage) * m * s.finisherMult)}"),
                    Line("Cooldown", "none") + "   " + Line("Mana", "+3 per hit")),
                Ability.Dash => string.Join("\n",
                    Line("Damage", N(12 * k * (1 + s.skillDamage) * m * s.dashDamageMult)),
                    Line("Cooldown", $"{cd(4f * (1 - 0.03f * l)) * s.dashCooldownMult:0.0} s") + "   " + Line("Mana", $"{mana(19):0}")),
                Ability.WideSwing => string.Join("\n",
                    Line("Damage", $"{N(7 * k * (1 + s.skillDamage) * m)} x {(4 + (int)l / 4) * (lvl >= SkillBooks.StageTwo ? 2 : 1) + s.extraCuts} cuts"),
                    Line("Cooldown", $"{cd(5f):0.0} s") + "   " + Line("Mana", $"{mana(25):0}")),
                Ability.WarCry => string.Join("\n",
                    Line("Effect", $"+{(0.2f + 0.02f * l) * 100:0}% damage, +20% attack speed for {6 + 0.5f * l + s.warCryBonus:0.#} s"),
                    Line("Cooldown", $"{cd(15f):0.0} s") + "   " + Line("Mana", $"{mana(38):0}")),
                _ => string.Join("\n",
                    Line("Damage", $"{N(15 * ku * (1 + s.skillDamage) * m)} + {N(75 * ku * (1 + s.skillDamage) * s.ultDamageMult * m)}"),
                    Line("Cooldown", $"{cd(20f * (1 - 0.03f * l)) * s.ultCooldownMult:0.0} s") + "   " + Line("Mana", $"{mana(63):0}")),
            };
        }
    }
}
