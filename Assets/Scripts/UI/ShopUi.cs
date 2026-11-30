using Uncrowned.Core;
using Uncrowned.Items;
using Uncrowned.Player;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// The Crown Shop (real money): abyss crystals and gold on the left, the four relics on the right (uniques that
    /// never drop, each with a stat nothing else has). Payment goes through Store.Backend (Steam once connected).
    /// Opened from the world map, the town and the pause menu; Esc or X closes it.
    /// </summary>
    public class ShopUi : MonoBehaviour
    {
        static ShopUi open;
        public static bool IsOpen => open != null;

        public static void Open()
        {
            if (open != null) return;
            InventoryUi.Close();
            SkillTreeUi.Close();
            SkillsUi.Close();
            ServiceUi.Close();
            PauseMenu.Close();
            open = new GameObject("Shop UI").AddComponent<ShopUi>();
        }

        public static void Close()
        {
            if (open != null) Destroy(open.gameObject);
            open = null;
        }

        Transform root, left, right;
        Text status, gold, crystals;

        void Start()
        {
            root = UiKit.Canvas("Shop Canvas", 520);
            root.SetParent(transform, false);
            UiKit.Fill(root, "Dim", new Color(0.02f, 0.01f, 0.04f, 1f)).raycastTarget = true;
            UiKit.Banner(root, "CROWN SHOP", new Vector2(0.5f, 1), new Vector2(0, -52), 520);
            UiKit.CloseButton(root, new Vector2(1, 1), new Vector2(-60, -50), Close);

            // Purse, top-left.
            UiKit.Image(root, "Gold", Color.white, new Vector2(0, 1), new Vector2(60, -50), new Vector2(34, 34), UiKit.Skin("i_gold")).raycastTarget = false;
            gold = UiKit.Text(root, "", 26, new Vector2(0, 1), new Vector2(175, -50), new Vector2(180, 40), TextAnchor.MiddleLeft, new Color(0.93f, 0.85f, 0.47f));
            UiKit.Image(root, "Crystals", Color.white, new Vector2(0, 1), new Vector2(300, -50), new Vector2(34, 34), UiKit.Skin("i_crystal")).raycastTarget = false;
            crystals = UiKit.Text(root, "", 26, new Vector2(0, 1), new Vector2(415, -50), new Vector2(180, 40), TextAnchor.MiddleLeft, new Color(0.82f, 0.66f, 1f));

            left = UiKit.Frame(root, "Currency", new Vector2(0.5f, 0.5f), new Vector2(-470, -30), new Vector2(900, 880)).transform;
            right = UiKit.Frame(root, "Relics", new Vector2(0.5f, 0.5f), new Vector2(470, -30), new Vector2(900, 880)).transform;
            status = UiKit.Text(root, "", 22, new Vector2(0.5f, 0), new Vector2(0, 24), new Vector2(1400, 34));
            status.supportRichText = true;
            Store.Changed += Rebuild;
            Rebuild();
        }

        void OnDestroy()
        {
            Store.Changed -= Rebuild;
            if (open == this) open = null;
        }

        void Rebuild()
        {
            if (left == null) return;
            foreach (Transform c in left) Destroy(c.gameObject);
            foreach (Transform c in right) Destroy(c.gameObject);
            gold.text = GameState.Gold.ToString("N0");
            crystals.text = GameState.Crystals.ToString("N0");

            Heading(left, "ABYSS CRYSTALS", -40);
            UiKit.Text(left, "Revive where you fell, forge past +4, enchant, open sockets.", 18, new Vector2(0.5f, 1), new Vector2(0, -78), new Vector2(820, 26), color: UiKit.Muted);
            Heading(left, "GOLD", -470);
            UiKit.Text(left, $"Packs grow with your level (now {HeroProgress.Level}).", 18, new Vector2(0.5f, 1), new Vector2(0, -508), new Vector2(820, 26), color: UiKit.Muted);
            int ci = 0, gi = 0;
            foreach (var p in ShopCatalog.Products)
            {
                if (p.kind == ProductKind.Crystals) CurrencyCard(p, new Vector2(-315 + ci++ * 210, -265));
                else if (p.kind == ProductKind.Gold) CurrencyCard(p, new Vector2(-210 + gi++ * 210, -695));
            }

            Heading(right, "CROWN RELICS", -40);
            UiKit.Text(right, "Uniques that never drop, each with a power no other item has. Re-attune them to your level for free.", 18,
                new Vector2(0.5f, 1), new Vector2(0, -78), new Vector2(840, 26), color: UiKit.Muted);
            int ri = 0;
            foreach (var p in ShopCatalog.Products)
                if (p.kind == ProductKind.Relic) RelicRow(p, -190 - ri++ * 172);

            var b = Store.Backend;
            if (string.IsNullOrEmpty(status.text))
                status.text = b.Available ? $"<color=#a09ab8>Payments: {b.Name}</color>" : $"<color=#ff9a7a>{b.UnavailableReason}</color>";
        }

        static void Heading(Transform parent, string text, float y)
        {
            var t = UiKit.Text(parent, text, 26, new Vector2(0.5f, 1), new Vector2(0, y), new Vector2(820, 36), color: UiKit.Gold);
            t.font = UiKit.TitleFont;
        }

        void CurrencyCard(ShopProduct p, Vector2 pos)
        {
            var card = UiKit.Inset(left, p.id, new Vector2(0.5f, 1), pos, new Vector2(196, 300)).transform;
            UiKit.Image(card, "Glow", new Color(1f, 0.85f, 0.5f, 0.12f), new Vector2(0.5f, 1), new Vector2(0, -70), new Vector2(150, 110), ItemDrop.SoftGlow).raycastTarget = false;
            UiKit.Image(card, "Icon", Color.white, new Vector2(0.5f, 1), new Vector2(0, -70), new Vector2(64, 64), ArtKit.Sprite(p.icon)).raycastTarget = false;
            UiKit.Text(card, p.title, 18, new Vector2(0.5f, 1), new Vector2(0, -132), new Vector2(186, 26), color: UiKit.Muted);
            bool cr = p.kind == ProductKind.Crystals;
            int amount = cr ? p.amount : p.GoldAmount(HeroProgress.Level);
            UiKit.Text(card, amount.ToString("N0"), 30, new Vector2(0.5f, 1), new Vector2(0, -166), new Vector2(186, 38),
                color: cr ? new Color(0.82f, 0.66f, 1f) : new Color(0.93f, 0.85f, 0.47f)).fontStyle = FontStyle.Bold;
            if (!string.IsNullOrEmpty(p.blurb))
                UiKit.Text(card, p.blurb, 16, new Vector2(0.5f, 1), new Vector2(0, -198), new Vector2(186, 24), color: new Color(0.5f, 0.95f, 0.6f));
            var buy = UiKit.Button(card, p.Price, new Vector2(0.5f, 0), new Vector2(0, 40), new Vector2(160, 52), () => Buy(p), 22);
            buy.interactable = Store.Backend.Available;
        }

        void RelicRow(ShopProduct p, float y)
        {
            var def = ItemCatalog.Relic(p.relic);
            if (def == null) return;
            var row = UiKit.Inset(right, p.id, new Vector2(0.5f, 1), new Vector2(0, y), new Vector2(840, 160)).transform;
            var preview = Store.MakeRelic(p);
            var cell = UiKit.Sliced(UiKit.Image(row, "Cell", Item.RarityColor(Rarity.Unique), new Vector2(0, 0.5f), new Vector2(75, 0), new Vector2(110, 110)), "slot_9s4");
            UiKit.CellFill(cell.transform, Item.RarityColor(Rarity.Unique), 110);
            UiKit.Image(cell.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(90, 90), ArtKit.Sprite(preview.IconPath)).raycastTarget = false;

            var name = UiKit.Text(row, def.name, 24, new Vector2(0, 1), new Vector2(390, -26), new Vector2(480, 32), TextAnchor.MiddleLeft, Item.RarityColor(Rarity.Unique));
            name.font = UiKit.TitleFont;
            UiKit.Text(row, $"{Item.SlotName(def.slot)}  ·  level {preview.level}  ·  \"{def.lore}\"", 15, new Vector2(0, 1), new Vector2(390, -54), new Vector2(480, 22),
                TextAnchor.MiddleLeft, UiKit.Muted);
            // The exclusive stat first and bright, then the rest.
            var sb = new System.Text.StringBuilder();
            foreach (var r in preview.stats)
            {
                if (ItemGen.IsExclusive(r.stat)) sb.Insert(0, $"<color=#ffd76a><b>{Item.StatText(r.stat, r.value)}</b></color>\n");
                else if (r.stat != preview.stats[0].stat || preview.stats.Count == 1) sb.Append($"<color=#8fb4ff>{Item.StatText(r.stat, r.value)}</color>   ");
            }
            var stats = UiKit.Text(row, sb.ToString(), 16, new Vector2(0, 1), new Vector2(390, -100), new Vector2(480, 64), TextAnchor.UpperLeft);
            stats.supportRichText = true;

            bool owned = Store.Owns(p);
            var btn = UiKit.Button(row, owned ? "Re-attune" : p.Price, new Vector2(1, 0.5f), new Vector2(-100, 0), new Vector2(170, 56),
                () => { if (Store.Owns(p)) Report(Store.Reattune(p)); else Buy(p); }, 22);
            btn.interactable = owned || Store.Backend.Available;
            if (owned) UiKit.Text(row, "OWNED", 15, new Vector2(1, 0.5f), new Vector2(-100, 44), new Vector2(170, 22), color: new Color(0.5f, 0.95f, 0.6f));
        }

        void Buy(ShopProduct p) => Store.Buy(p, Report);

        void Report(string message)
        {
            if (status == null) return;
            status.text = message;
            Rebuild();
        }

        void Update()
        {
            // Esc closes the shop (in a location GameMenus pauses the fight while it is open).
            var kb = UnityEngine.InputSystem.Keyboard.current;
            if (kb != null && kb.escapeKey.wasPressedThisFrame)
            {
                GameMenus.ConsumedFrame = Time.frameCount;
                Close();
            }
        }
    }
}
