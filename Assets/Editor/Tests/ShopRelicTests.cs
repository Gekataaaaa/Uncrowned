using System.Collections.Generic;
using System.Reflection;
using NUnit.Framework;
using Uncrowned.Core;
using Uncrowned.Items;
using UnityEngine;

namespace Uncrowned.Tests
{
    /// <summary>
    /// Crown Shop relics are paid for with real money: they must never turn into free gold or crystals,
    /// and a paid one must never be lost. These tests use the real PlayerPrefs, so they put the save back after.
    /// </summary>
    public class ShopRelicTests
    {
        static readonly string[] IntKeys = { "uncrowned.gold", "uncrowned.crystals", "uncrowned.scrap", "uncrowned.shop.owned.relic_echo", "uncrowned.shop.owned.relic_aegis" };
        static readonly string[] StringKeys = { "uncrowned.inventory", "uncrowned.shop.orders" };

        readonly Dictionary<string, int?> ints = new();
        readonly Dictionary<string, string> strings = new();

        [SetUp]
        public void SetUp()
        {
            foreach (var k in IntKeys) ints[k] = PlayerPrefs.HasKey(k) ? PlayerPrefs.GetInt(k) : null;
            foreach (var k in StringKeys) strings[k] = PlayerPrefs.HasKey(k) ? PlayerPrefs.GetString(k) : null;
            foreach (var k in IntKeys) PlayerPrefs.DeleteKey(k);
            PlayerPrefs.DeleteKey("uncrowned.shop.orders");
            Inventory.Reset();
        }

        [TearDown]
        public void TearDown()
        {
            foreach (var (k, v) in ints) { if (v.HasValue) PlayerPrefs.SetInt(k, v.Value); else PlayerPrefs.DeleteKey(k); }
            foreach (var (k, v) in strings) { if (v != null) PlayerPrefs.SetString(k, v); else PlayerPrefs.DeleteKey(k); }
            PlayerPrefs.Save();
            // The bag is cached in memory: drop it so the next read loads the restored save.
            typeof(Inventory).GetField("data", BindingFlags.NonPublic | BindingFlags.Static).SetValue(null, null);
        }

        [Test]
        public void Relic_CannotBeSoldOrSalvaged_AndIsGrantedOncePerOrder()
        {
            var p = ShopCatalog.Get("relic_echo");
            Store.Grant("test-1", p);
            var relic = Inventory.FindByName(p.relic);
            Assert.NotNull(relic);

            int gold = GameState.Gold, crystals = GameState.Crystals;
            Assert.AreEqual(0, Inventory.Sell(relic));
            TownServices.Salvage(relic);
            Assert.That(Inventory.Bag, Does.Contain(relic));
            Assert.AreEqual(gold, GameState.Gold);
            Assert.AreEqual(crystals, GameState.Crystals);

            Assert.AreEqual("Already delivered", Store.Grant("test-1", p));
        }

        [Test]
        public void Relic_PaidWithFullBag_IsOwned_AndReattuneHandsItOver()
        {
            var p = ShopCatalog.Get("relic_aegis");
            while (!Inventory.BagFull) Inventory.Add(ItemGen.Make(Slot.Weapon, Rarity.Common, 1, new System.Random(1)));

            Store.Grant("test-2", p);
            Assert.IsTrue(Store.Owns(p));
            Assert.IsNull(Inventory.FindByName(p.relic));

            Inventory.Take(Inventory.Bag[0]);
            Store.Reattune(p);
            Assert.NotNull(Inventory.FindByName(p.relic));
        }
    }
}
