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
    /// Opened from the pause menu; Esc or X closes it.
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
        Text status, purse;

        void Start()
        {
            root = UiKit.Canvas("Shop Canvas", 520);
            root.SetParent(transform, false);
            UiKit.Fill(root, "Dim", new Color(0.007f, 0.026f, 0.032f, 1f)).raycastTarget = true;
            UiKit.Banner(root, "CROWN SHOP", new Vector2(0.5f, 1), new Vector2(0, -52), 520);
            UiKit.CloseButton(root, new Vector2(1, 1), new Vector2(-60, -50), Close);

            purse = UiKit.Purse(root);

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
            purse.text = UiKit.PurseText();

            int ci = 0, gi = 0;
            foreach (var p in ShopCatalog.Products)
            {
                if (p.kind == ProductKind.Crystals) CurrencyCard(p, new Vector2(-315 + ci++ * 210, -226));
                else if (p.kind == ProductKind.Gold) CurrencyCard(p, new Vector2(-210 + gi++ * 210, -638));
            }
            UiKit.Divider(left, new Vector2(0.5f, 1), new Vector2(0, -432), 820);

            BuildRelics();

            var b = Store.Backend;
            if (string.IsNullOrEmpty(status.text))
                status.text = b.Available ? $"<color=#94aab4>Payments: {b.Name}</color>" : $"<color=#ff9a7a>{b.UnavailableReason}</color>";
        }

        void CurrencyCard(ShopProduct p, Vector2 pos)
        {
            var card = UiKit.Inset(left, p.id, new Vector2(0.5f, 1), pos, new Vector2(196, 360)).transform;
            Tip.On(card.gameObject, p.title);
            UiKit.Image(card, "Glow", new Color(1f, 0.85f, 0.5f, 0.12f), new Vector2(0.5f, 1), new Vector2(0, -90), new Vector2(170, 130), ItemDrop.SoftGlow).raycastTarget = false;
            UiKit.Icon(card, ArtKit.Sprite(p.icon), new Vector2(0.5f, 1), new Vector2(0, -90), 98);
            bool cr = p.kind == ProductKind.Crystals;
            int amount = cr ? p.amount : p.GoldAmount(HeroProgress.Level);
            UiKit.Text(card, amount.ToString("N0"), 32, new Vector2(0.5f, 1), new Vector2(0, -184), new Vector2(186, 44),
                color: cr ? new Color(0.82f, 0.66f, 1f) : new Color(0.93f, 0.85f, 0.47f));
            if (!string.IsNullOrEmpty(p.blurb))
                UiKit.Text(card, p.blurb.Replace(" bonus", ""), 32, new Vector2(0.5f, 1), new Vector2(0, -228), new Vector2(186, 44), color: new Color(0.5f, 0.95f, 0.6f));
            var buy = UiKit.Button(card, p.Price, new Vector2(0.5f, 0), new Vector2(0, 48), new Vector2(168, 64), () => Buy(p), 32);
            buy.interactable = Store.Backend.Available;
        }

        ShopProduct relic;   // the one whose card is open

        /// <summary>The four relics in a row, and the picked one's card as every item in the game has it.</summary>
        void BuildRelics()
        {
            const float w = 760;
            var top = new Vector2(0.5f, 1);
            var relics = System.Array.FindAll(System.Linq.Enumerable.ToArray(ShopCatalog.Products), p => p.kind == ProductKind.Relic);
            relic ??= System.Array.Find(relics, p => !Store.Owns(p)) ?? relics[0];
            for (int i = 0; i < relics.Length; i++)
            {
                var p = relics[i];
                var cell = ItemCard.Cell(right, top, new Vector2((i - (relics.Length - 1) / 2f) * 176, -100), 128, Shown(p), p == relic);
                ItemCard.Clickable(cell, () => { relic = p; Rebuild(); });
                if (Store.Owns(p)) UiKit.Icon(cell.transform, UiKit.Skin("i_check"), new Vector2(1, 0), new Vector2(-18, 20), 42);
            }
            UiKit.Divider(right, top, new Vector2(0, -190), 820);

            var body = UiKit.Rect(right, "Card", top, new Vector2(0, -490), new Vector2(w, 560));
            var item = Shown(relic);
            ItemCard.Header(body, item, w);
            ItemCard.Rows(body, item, w, -204, 350);

            var low = new Vector2(0.5f, 0);
            if (!Store.Owns(relic))
                UiKit.Button(right, relic.Price, low, new Vector2(0, 66), new Vector2(400, 76), () => Buy(relic), 32).interactable = Store.Backend.Available;
            else if (Inventory.FindByName(relic.relic) == null)
                UiKit.Button(right, "Take it", low, new Vector2(0, 66), new Vector2(400, 76), () => Report(Store.Claim(relic)), 32);
            else
                UiKit.Text(right, $"{UiKit.Check}  Yours. It grows with your level", 32, low, new Vector2(0, 66), new Vector2(w, 50), color: new Color(0.5f, 0.95f, 0.6f));
        }

        /// <summary>The hero's own relic, or the one he would get.</summary>
        static Item Shown(ShopProduct p) => Inventory.FindByName(p.relic) is { } own && Store.Owns(p) ? own : Store.MakeRelic(p);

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
