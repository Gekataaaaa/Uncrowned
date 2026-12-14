using System;
using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.Player;
using UnityEngine;

namespace Uncrowned.Items
{
    public enum ProductKind { Crystals, Gold, Relic }

    /// <summary>One thing for sale in the Crown Shop, priced in US cents (Steam takes cents in InitTxn).</summary>
    public class ShopProduct
    {
        public string id, title, blurb, icon;
        public ProductKind kind;
        public int priceCents;
        public int amount;          // crystals; for gold, the amount at level 1 (see GoldAmount)
        public string relic;        // UniqueDef name for a relic

        public string Price => $"${priceCents / 100}.{priceCents % 100:00}";

        /// <summary>Gold packs grow with the hero, so they stay worth buying at level 50 (forging costs grow too).</summary>
        public int GoldAmount(int heroLevel) => Mathf.RoundToInt(amount * (1f + heroLevel / 10f) / 50f) * 50;
    }

    /// <summary>What the Crown Shop sells. Product ids are what the Steam backend (or any store) charges for.</summary>
    public static class ShopCatalog
    {
        public static readonly List<ShopProduct> Products = new()
        {
            // Abyss crystals: a revive costs about two locations' crystals (7 at the start, 17 at the end of Hell, doubling per revive in a visit).
            new() { id = "crystals_60", kind = ProductKind.Crystals, title = "Pouch of Crystals", amount = 60, priceCents = 99, icon = "UI/i_crystal" },
            new() { id = "crystals_330", kind = ProductKind.Crystals, title = "Sack of Crystals", amount = 330, priceCents = 499, icon = "UI/i_crystal", blurb = "+10% bonus" },
            new() { id = "crystals_720", kind = ProductKind.Crystals, title = "Chest of Crystals", amount = 720, priceCents = 999, icon = "UI/i_crystal", blurb = "+20% bonus" },
            new() { id = "crystals_1600", kind = ProductKind.Crystals, title = "Hoard of the Deep", amount = 1600, priceCents = 1999, icon = "UI/i_crystal", blurb = "+33% bonus" },
            // Gold: scales with the hero's level when bought.
            new() { id = "gold_s", kind = ProductKind.Gold, title = "Purse of Gold", amount = 1000, priceCents = 99, icon = "UI/i_gold" },
            new() { id = "gold_m", kind = ProductKind.Gold, title = "Coffer of Gold", amount = 6000, priceCents = 499, icon = "UI/i_gold", blurb = "+20% bonus" },
            new() { id = "gold_l", kind = ProductKind.Gold, title = "Royal Treasury", amount = 13000, priceCents = 999, icon = "UI/i_gold", blurb = "+30% bonus" },
            // Relics: uniques that never drop, each with a stat nothing else has (ItemCatalog.R).
            new() { id = "relic_echo", kind = ProductKind.Relic, relic = "Echo of the First Crown", priceCents = 499 },
            new() { id = "relic_aegis", kind = ProductKind.Relic, relic = "Aegis of the Fallen King", priceCents = 499 },
            new() { id = "relic_ember", kind = ProductKind.Relic, relic = "Ember of Rebirth", priceCents = 499 },
            new() { id = "relic_signet", kind = ProductKind.Relic, relic = "Signet of the Gilded Deep", priceCents = 499 },
        };

        public static ShopProduct Get(string id) => Products.Find(p => p.id == id);
    }

    public struct PurchaseResult
    {
        public bool ok;
        public string orderId, message;
    }

    /// <summary>Takes the payment for a product. The shop grants the goods only on ok with a fresh order id.</summary>
    public interface IStoreBackend
    {
        string Name { get; }
        /// <summary>False when purchases can't be made here (shop shows the prices, buttons stay off).</summary>
        bool Available { get; }
        string UnavailableReason { get; }
        void Purchase(ShopProduct p, Action<PurchaseResult> done);
    }

    /// <summary>
    /// Editor and development builds only: every purchase succeeds at once and nothing is charged,
    /// so the shop, the goods and the order bookkeeping can be tested without a store.
    /// </summary>
    public class TestStoreBackend : IStoreBackend
    {
        public string Name => "Test store (no money is charged)";
        public bool Available => Application.isEditor || Debug.isDebugBuild;
        public string UnavailableReason => "Test purchases only work in the editor and development builds";
        public void Purchase(ShopProduct p, Action<PurchaseResult> done) =>
            done(new PurchaseResult { ok = true, orderId = "test-" + Guid.NewGuid().ToString("N"), message = "Test purchase" });
    }

    /// <summary>
    /// Steam microtransactions. Not connected yet: it needs Steamworks.NET in the project, the game's Steam App ID
    /// and a small server of ours that holds the publisher Web API key. The flow, once wired:
    ///   1. the game asks our server to start an order for (steam id, product id);
    ///   2. the server calls ISteamMicroTxn/InitTxn with the price in cents; Steam shows its overlay;
    ///   3. the player approves: Steam raises MicroTxnAuthorizationResponse_t in the game;
    ///   4. the game tells our server, which calls FinalizeTxn and answers with the order id;
    ///   5. the game grants the goods through Store.Grant (order ids are remembered, so it never grants twice).
    /// </summary>
    public class SteamStoreBackend : IStoreBackend
    {
        public string Name => "Steam";
        public bool Available => false;
        public string UnavailableReason => "The Steam store is not connected yet";
        public void Purchase(ShopProduct p, Action<PurchaseResult> done) =>
            done(new PurchaseResult { ok = false, message = UnavailableReason });
    }

    /// <summary>The Crown Shop's bookkeeping: which backend takes the money, what was granted, what is owned.</summary>
    public static class Store
    {
        const string OrdersKey = "uncrowned.shop.orders";
        const string OwnedPrefix = "uncrowned.shop.owned.";

        static IStoreBackend backend;

        /// <summary>Steam once it is connected; until then the test store in the editor and development builds.</summary>
        public static IStoreBackend Backend
        {
            get
            {
                if (backend != null) return backend;
                var steam = new SteamStoreBackend();
                backend = steam.Available ? steam : new TestStoreBackend();
                return backend;
            }
            set => backend = value;
        }

        public static event Action Changed;

        public static bool Owns(ShopProduct p) => p.kind == ProductKind.Relic && PlayerPrefs.GetInt(OwnedPrefix + p.id, 0) == 1;

        public static void Buy(ShopProduct p, Action<string> report)
        {
            var b = Backend;
            if (!b.Available) { report(b.UnavailableReason); return; }
            if (Owns(p)) { report("You already own it - re-attune it instead"); return; }
            if (p.kind == ProductKind.Relic && Inventory.BagFull) { report("Bag is full - make room for the relic"); return; }
            b.Purchase(p, r => report(r.ok ? Grant(r.orderId, p) : r.message ?? "The purchase did not go through"));
        }

        /// <summary>Gives the goods of a paid order, once per order id (a store may report the same order twice).</summary>
        public static string Grant(string orderId, ShopProduct p)
        {
            var orders = PlayerPrefs.GetString(OrdersKey, "");
            if (!string.IsNullOrEmpty(orderId) && orders.Contains("|" + orderId + "|")) return "Already delivered";
            string result;
            switch (p.kind)
            {
                case ProductKind.Crystals:
                    GameState.Crystals += p.amount;
                    result = $"+{p.amount} abyss crystals";
                    break;
                case ProductKind.Gold:
                    int g = p.GoldAmount(HeroProgress.Level);
                    GameState.Gold += g;
                    result = $"+{g:N0} ¤";
                    break;
                default:
                    // Owned first: if the bag filled up while paying, Re-attune hands the relic over later.
                    var item = MakeRelic(p);
                    if (item == null) return "This relic is not in the catalog";
                    PlayerPrefs.SetInt(OwnedPrefix + p.id, 1);
                    result = Inventory.Add(item) ? $"{item.name} is yours" : "Bag is full - make room, then Re-attune to take the relic";
                    break;
            }
            PlayerPrefs.SetString(OrdersKey, (orders.Length == 0 ? "|" : orders) + orderId + "|");
            PlayerPrefs.Save();
            Changed?.Invoke();
            return result;
        }

        /// <summary>
        /// The relic at the hero's level (bought at level 5, it would be useless at 40: see Reattune).
        /// The roll is seeded by product and level, so the shop card shows exactly what you get and does not
        /// reroll each time the shop redraws (after any purchase).
        /// </summary>
        public static Item MakeRelic(ShopProduct p)
        {
            var def = ItemCatalog.Relic(p.relic);
            int level = Mathf.Max(1, HeroProgress.Level);
            return def == null ? null : ItemGen.MakeUnique(def, level, new System.Random(Seed(p.id, level)));
        }

        // FNV-1a: string.GetHashCode is not guaranteed stable between runs.
        static int Seed(string id, int level)
        {
            unchecked
            {
                uint h = 2166136261;
                foreach (char c in id) h = (h ^ c) * 16777619;
                h = (h ^ (uint)level) * 16777619;
                return (int)(h & 0x7fffffff);
            }
        }

        /// <summary>
        /// An owned relic is remade at the hero's current level, for free: the old copy (wherever it is, worn,
        /// in the bag or the stash) gives way, keeping its forge level and gems.
        /// </summary>
        public static string Reattune(ShopProduct p)
        {
            if (!Owns(p)) return "Not owned";
            var fresh = MakeRelic(p);
            var old = Inventory.FindByName(p.relic);
            if (old != null)
            {
                if (old.level >= fresh.level) return $"Already at level {old.level}";
                old.level = fresh.level;
                old.tier = fresh.tier;
                old.stats = fresh.stats;
                Inventory.Touched();
                Changed?.Invoke();
                return $"{old.name} re-attuned to level {old.level}";
            }
            if (!Inventory.Add(fresh)) return "Bag is full";
            Changed?.Invoke();
            return $"{fresh.name} restored at level {fresh.level}";
        }
    }
}
