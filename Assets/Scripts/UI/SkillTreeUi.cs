using Uncrowned.Items;
using Uncrowned.Player;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// The Warrior's skill tree (K): three branches of passives, rows opening at levels 2, 5, 10, 15, 25, 35;
    /// the last two rows are unique passives. Click a node to spend a point; respec is free.
    /// </summary>
    public class SkillTreeUi : MonoBehaviour
    {
        static SkillTreeUi open;
        public static bool IsOpen => open != null;

        public static void Toggle() { if (open != null) Close(); else Open(); }

        public static void Open()
        {
            if (open != null) return;
            InventoryUi.Close();
            open = new GameObject("Skill Tree UI").AddComponent<SkillTreeUi>();
        }

        public static void Close()
        {
            if (open != null) Destroy(open.gameObject);
            open = null;
        }

        Transform root, nodesRoot, skillsRoot, passiveRoot;
        bool skillsPage;
        Text points, detail;
        SkillNode focus;

        static readonly Color[] BranchColor = { new(0.95f, 0.45f, 0.4f), new(0.5f, 0.7f, 0.95f), new(0.95f, 0.8f, 0.35f) };
        static readonly string[] BranchText =
        {
            "Damage, critical hits, lifesteal",
            "Health, armor, healing",
            "Mana, cooldowns, skills",
        };

        void Start()
        {
            root = UiKit.Canvas("Skill Tree Canvas", 510);
            root.SetParent(transform, false);
            UiKit.Fill(root, "Dim", new Color(0.02f, 0.01f, 0.04f, 0.97f)).raycastTarget = true;
            UiKit.Banner(root, "WARRIOR  ·  SKILL TREE", new Vector2(0.5f, 1), new Vector2(0, -52), 700);
            points = UiKit.Text(root, "", 26, new Vector2(0.5f, 1), new Vector2(0, -112), new Vector2(900, 36), color: new Color(0.8f, 0.6f, 1f));
            UiKit.Button(root, "Inventory (I)", new Vector2(1, 1), new Vector2(-380, -50), new Vector2(240, 56), () => InventoryUi.Open(), 22);
            UiKit.Button(root, "Close (K)", new Vector2(1, 1), new Vector2(-140, -50), new Vector2(200, 56), Close, 22);
            UiKit.Button(root, "Reset points", new Vector2(0, 1), new Vector2(150, -50), new Vector2(240, 56), HeroProgress.Respec, 22);

            for (int b = 0; b < 3; b++)
            {
                float x = (b - 1) * 520f;
                UiKit.Text(root, SkillTree.Branches[b], 30, new Vector2(0.5f, 1), new Vector2(x, -160), new Vector2(480, 40), color: BranchColor[b]).fontStyle = FontStyle.Bold;
                UiKit.Text(root, BranchText[b], 18, new Vector2(0.5f, 1), new Vector2(x, -192), new Vector2(480, 26), color: UiKit.Muted);
                // The spine the nodes hang on.
                UiKit.Image(root, "Spine", new Color(BranchColor[b].r, BranchColor[b].g, BranchColor[b].b, 0.25f),
                    new Vector2(0.5f, 1), new Vector2(x, -520), new Vector2(6, 600)).raycastTarget = false;
            }
            for (int r = 0; r < SkillTree.RowLevels.Length; r++)
                UiKit.Text(root, "Lv " + SkillTree.RowLevels[r], 20, new Vector2(0.5f, 1), new Vector2(-860, -260 - r * 104), new Vector2(120, 30), color: UiKit.Muted);

            nodesRoot = UiKit.Rect(root, "Nodes", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1920, 1080));
            skillsRoot = UiKit.Rect(root, "Skills", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1920, 1080));
            UiKit.Button(root, "Passives", new Vector2(0.5f, 1), new Vector2(-640, -112), new Vector2(240, 52), () => { skillsPage = false; Rebuild(); }, 20);
            UiKit.Button(root, "Active skills (tomes)", new Vector2(0.5f, 1), new Vector2(640, -112), new Vector2(280, 52), () => { skillsPage = true; Rebuild(); }, 20);
            var panel = UiKit.Frame(root, "Detail", new Vector2(0.5f, 0), new Vector2(0, 80), new Vector2(1200, 110));
            detail = UiKit.Text(panel.transform, "", 22, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1160, 100));
            detail.supportRichText = true;

            HeroProgress.Changed += Rebuild;
            Rebuild();
        }

        void OnDestroy()
        {
            HeroProgress.Changed -= Rebuild;
            if (open == this) open = null;
        }

        void Rebuild()
        {
            if (nodesRoot == null) return;
            foreach (Transform c in nodesRoot) Destroy(c.gameObject);
            foreach (Transform c in skillsRoot) Destroy(c.gameObject);
            // The branch headers and spines belong to the passives page.
            foreach (Transform c in root)
                if (c.name is "Text" or "Spine" && c.GetComponent<RectTransform>().anchoredPosition.y < -150 && c.GetComponent<RectTransform>().anchoredPosition.y > -900)
                    c.gameObject.SetActive(!skillsPage);
            if (skillsPage) { BuildSkills(); return; }
            int free = HeroProgress.FreePoints;
            points.text = $"Level {HeroProgress.Level}   ·   {free} point{(free == 1 ? "" : "s")} to spend";

            foreach (var n in SkillTree.Nodes)
            {
                var node = n;
                int rank = HeroProgress.Rank(n.id);
                bool can = SkillTree.CanRaise(n);
                bool locked = SkillTree.Lock(n) != "";
                var bc = BranchColor[n.branch];
                var border = rank >= n.maxRank ? UiKit.Gold : can ? bc : locked ? new Color(0.2f, 0.18f, 0.24f) : bc * 0.6f;
                var pos = new Vector2((n.branch - 1) * 520f, 280 - n.row * 104);
                var frame = UiKit.Sliced(UiKit.Image(nodesRoot, n.id, border, new Vector2(0.5f, 0.5f), pos, new Vector2(n.keystone ? 400 : 360, 86)), "slot_9s4");
                if (n.keystone)
                {
                    var warm = UiKit.Image(frame.transform, "Warm", new Color(0.6f, 0.35f, 0.1f, 0.22f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(384, 70));
                    warm.raycastTarget = false;
                }
                var title = UiKit.Text(frame.transform, (n.keystone ? "★ " : "") + n.name, 22, new Vector2(0.5f, 0.5f), new Vector2(0, 14), new Vector2(380, 30),
                    color: locked ? new Color(0.45f, 0.42f, 0.5f) : n.keystone ? new Color(1f, 0.7f, 0.3f) : Color.white);
                title.fontStyle = FontStyle.Bold;
                UiKit.Text(frame.transform, n.keystone ? (rank > 0 ? "UNIQUE - learned" : "UNIQUE") : $"{rank} / {n.maxRank}", 18,
                    new Vector2(0.5f, 0.5f), new Vector2(0, -18), new Vector2(380, 26), color: rank > 0 ? UiKit.Gold : UiKit.Muted);
                var btn = frame.gameObject.AddComponent<Button>();
                btn.onClick.AddListener(() =>
                {
                    focus = node;
                    if (!HeroProgress.Raise(node.id)) ShowDetail();
                });
            }
            ShowDetail();
        }

        /// <summary>Active skills: level 1..10 each, raised with tome points; tomes are read here.</summary>
        void BuildSkills()
        {
            points.text = $"Tome points: {HeroProgress.TomePoints}";
            var abilities = new[] { Ability.Combo, Ability.Dash, Ability.WideSwing, Ability.WarCry, Ability.Ultimate };
            string[] names = { "Sword Chain", "Dash", "Sweeping Arc", "War Cry", "Crown's Judgement" };
            for (int i = 0; i < abilities.Length; i++)
            {
                var a = abilities[i];
                int lvl = HeroProgress.AbilityLevel(a);
                float y = 250 - i * 110;
                var row = UiKit.Frame(skillsRoot, names[i], new Vector2(0.5f, 0.5f), new Vector2(-150, y), new Vector2(1100, 96));
                UiKit.Image(row.transform, "Icon", Color.white, new Vector2(0, 0.5f), new Vector2(60, 0), new Vector2(64, 64), IconFactory.Icon(a)).raycastTarget = false;
                UiKit.Text(row.transform, $"{names[i]}  ·  level {lvl}/{SkillBooks.MaxLevel}", 24, new Vector2(0, 0.5f), new Vector2(330, 16), new Vector2(460, 34), TextAnchor.MiddleLeft, UiKit.Gold).font = UiKit.TitleFont;
                string next = lvl < SkillBooks.MaxLevel ? $"Next: {SkillBooks.Describe(a, lvl + 1)}  (cost {SkillBooks.Cost(lvl)})" : "Mastered";
                UiKit.Text(row.transform, $"Now: {SkillBooks.Describe(a, lvl)}     {next}", 18, new Vector2(0, 0.5f), new Vector2(520, -18), new Vector2(840, 30), TextAnchor.MiddleLeft, UiKit.Muted);
                var b = UiKit.Button(row.transform, "Upgrade", new Vector2(1, 0.5f), new Vector2(-110, 0), new Vector2(180, 60), () => { detail.text = SkillBooks.Upgrade(a); Rebuild(); }, 22);
                b.interactable = lvl < SkillBooks.MaxLevel && HeroProgress.TomePoints >= SkillBooks.Cost(lvl);
            }
            // Tomes to read.
            for (int t = 0; t < 3; t++)
            {
                int tt = t;
                string id = SkillBooks.TomeId(t);
                float y = 250 - t * 130;
                var box = UiKit.Frame(skillsRoot, "Tome " + t, new Vector2(0.5f, 0.5f), new Vector2(640, y), new Vector2(300, 120));
                UiKit.Image(box.transform, "Icon", Color.white, new Vector2(0, 0.5f), new Vector2(50, 10), new Vector2(56, 56), Core.ArtKit.Sprite(Items.Crafting.Icon(id))).raycastTarget = false;
                UiKit.Text(box.transform, $"{SkillBooks.TomeName(id)} x{Items.Inventory.ResCount(id)}\n+{SkillBooks.PointsOf(t)} points", 18, new Vector2(0, 0.5f), new Vector2(180, 18), new Vector2(200, 50), TextAnchor.MiddleLeft);
                var rb = UiKit.Button(box.transform, "Read", new Vector2(0, 0.5f), new Vector2(180, -30), new Vector2(150, 44), () => { detail.text = SkillBooks.Read(tt); Rebuild(); }, 18);
                rb.interactable = Items.Inventory.ResCount(id) > 0;
            }
            detail.text ??= "";
        }

        void ShowDetail()
        {
            if (focus == null) { detail.text = "<color=#a09ab8>Click a passive to learn it. Rows open as the hero levels up; each needs the one above it. The unique passives also need 15 / 20 points spent in their branch - one point per level, 49 in all: enough to finish two branches.</color>"; return; }
            int rank = HeroProgress.Rank(focus.id);
            string now = rank > 0 ? $"Now: {focus.describe(rank)}" : "Not learned";
            string next = rank < focus.maxRank ? $"   ·   Next: {focus.describe(rank + 1)}" : "";
            string why = SkillTree.Lock(focus);
            string req = why != "" ? $"   <color=#ff5a5a>{why}</color>" : "";
            detail.text = $"<b>{focus.name}</b>{(focus.keystone ? " <color=#ff9a3c>(unique passive)</color>" : "")}\n{now}{next}{req}";
        }
    }

    /// <summary>I / K / Esc for the inventory and skill tree, the same in the stage, the town and the map.</summary>
    public static class GameMenus
    {
        /// <summary>Frame in which Esc closed the inventory or skill tree.</summary>
        public static int ConsumedFrame = -1;

        public static bool AnyOpen => DialogueUi.IsOpen || InventoryUi.IsOpen || SkillTreeUi.IsOpen || PauseMenu.IsOpen || ServiceUi.IsOpen || ShopUi.IsOpen || Scenes.WorldMapBootstrap.OverlayOpen;

        /// <summary>Call every frame. Returns true while a menu is open (the scene should ignore its own keys).</summary>
        public static bool Handle()
        {
            var kb = Keyboard.current;
            if (kb == null) return AnyOpen;
            if (kb.iKey.wasPressedThisFrame) InventoryUi.Toggle();
            else if (kb.kKey.wasPressedThisFrame) SkillTreeUi.Toggle();
            else if (kb.escapeKey.wasPressedThisFrame && (InventoryUi.IsOpen || SkillTreeUi.IsOpen || PauseMenu.IsOpen || ServiceUi.IsOpen || ShopUi.IsOpen))
            {
                InventoryUi.Close();
                SkillTreeUi.Close();
                PauseMenu.Close();
                ServiceUi.Close();
                ShopUi.Close();
                ConsumedFrame = Time.frameCount;   // this Esc closed a menu: nothing else may act on it
                return true;
            }
            return AnyOpen;
        }
    }
}
