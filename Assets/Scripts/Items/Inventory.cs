using System;
using System.Collections.Generic;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>
    /// The hero's bag (48 cells), what he wears (one item per slot) and the auto-pickup filter.
    /// Saved as JSON in PlayerPrefs after every change.
    /// </summary>
    public static class Inventory
    {
        public const int BagSize = 48;
        const string Key = "uncrowned.inventory";

        [Serializable]
        class Save
        {
            public List<Item> bag = new();
            public List<Item> equipped = new();
            public int autoPickupMin;             // Rarity, or 6 = off
            public bool[] slotFilter = new bool[7];
            // Stored inverted so older saves (where the fields are missing) load as "on".
            public bool autoCollectOff, skipGems, skipResources, skipEquipment;
            public List<Item> stash = new();
            public List<GemStack> gemPouch = new();
            public List<ResStack> resources = new();
        }

        [Serializable]
        public class ResStack { public string id; public int count; }

        // ---------------------------------------------------------------- crafting resources and tomes

        public static IReadOnlyList<ResStack> Resources => D.resources ??= new List<ResStack>();

        public static int ResCount(string id)
        {
            foreach (var r in Resources) if (r.id == id) return r.count;
            return 0;
        }

        public static void AddRes(string id, int n = 1)
        {
            var list = D.resources ??= new List<ResStack>();
            var r = list.Find(x => x.id == id);
            if (r == null) list.Add(new ResStack { id = id, count = n });
            else r.count += n;
            Commit();
        }

        public static bool TakeRes(string id, int n)
        {
            var list = D.resources ??= new List<ResStack>();
            var r = list.Find(x => x.id == id);
            if (r == null || r.count < n) return false;
            r.count -= n;
            if (r.count == 0) list.Remove(r);
            Commit();
            return true;
        }

        [Serializable]
        public class GemStack { public GemKind kind; public int tier; public int count; }

        // ---------------------------------------------------------------- gem pouch

        public static IReadOnlyList<GemStack> GemPouch => D.gemPouch ??= new List<GemStack>();

        public static int GemCount(GemStone g)
        {
            foreach (var c in GemPouch) if (c.kind == g.kind && c.tier == g.tier) return c.count;
            return 0;
        }

        public static void AddGem(GemStone g, bool save = true)
        {
            var list = D.gemPouch ??= new List<GemStack>();
            var c = list.Find(x => x.kind == g.kind && x.tier == g.tier);
            if (c == null) list.Add(new GemStack { kind = g.kind, tier = g.tier, count = 1 });
            else c.count++;
            list.Sort((a, b) => a.kind != b.kind ? a.kind.CompareTo(b.kind) : b.tier.CompareTo(a.tier));
            if (save) Commit();
        }

        public static bool TakeGem(GemStone g, int n)
        {
            var list = D.gemPouch ??= new List<GemStack>();
            var c = list.Find(x => x.kind == g.kind && x.tier == g.tier);
            if (c == null || c.count < n) return false;
            c.count -= n;
            if (c.count == 0) list.Remove(c);
            Commit();
            return true;
        }

        public const int StashSize = 48;
        public static IReadOnlyList<Item> Stash => D.stash ??= new List<Item>();

        /// <summary>Bag -> stash (the town chest). False if the stash is full.</summary>
        public static bool ToStash(Item it)
        {
            if (!D.bag.Contains(it) || Stash.Count >= StashSize) return false;
            D.bag.Remove(it);
            D.stash.Add(it);
            Commit();
            return true;
        }

        public static bool FromStash(Item it)
        {
            if (D.stash == null || !D.stash.Contains(it) || BagFull) return false;
            D.stash.Remove(it);
            D.bag.Add(it);
            Commit();
            return true;
        }

        public enum SortMode { Type, Quality, Level, Newest }

        /// <summary>
        /// Orders the bag (or the stash): by type (slot order, then best quality, then highest level, then
        /// name), by quality, by level, or newest first. Groups stay together, so the bag reads at a glance.
        /// </summary>
        public static void Sort(SortMode mode, bool stash = false)
        {
            var list = stash ? (D.stash ??= new List<Item>()) : D.bag;
            var order = new Dictionary<Item, int>();
            for (int i = 0; i < list.Count; i++) order[list[i]] = i;
            int Cmp(Item a, Item b)
            {
                int c = mode switch
                {
                    SortMode.Type => a.slot.CompareTo(b.slot) is var s && s != 0 ? s : b.rarity.CompareTo(a.rarity) is var q && q != 0 ? q : b.level.CompareTo(a.level),
                    SortMode.Quality => b.rarity.CompareTo(a.rarity) is var q2 && q2 != 0 ? q2 : a.slot.CompareTo(b.slot) is var s2 && s2 != 0 ? s2 : b.level.CompareTo(a.level),
                    SortMode.Level => b.level.CompareTo(a.level) is var l && l != 0 ? l : b.rarity.CompareTo(a.rarity),
                    _ => order[b].CompareTo(order[a]),
                };
                if (c == 0 && mode != SortMode.Newest) c = b.upgrade.CompareTo(a.upgrade);
                if (c == 0 && mode != SortMode.Newest) c = string.CompareOrdinal(a.name, b.name);
                return c;
            }
            list.Sort(Cmp);
            Commit();
        }

        /// <summary>Removes an item from the bag without paying for it (salvage).</summary>
        public static bool Take(Item it)
        {
            if (!D.bag.Remove(it)) return false;
            Commit();
            return true;
        }

        /// <summary>The first item of this name worn, in the bag or in the stash (Crown Shop relics are one of a kind).</summary>
        public static Item FindByName(string name) =>
            D.equipped.Find(i => i.name == name) ?? D.bag.Find(i => i.name == name) ?? (D.stash ??= new List<Item>()).Find(i => i.name == name);

        /// <summary>Call after changing an item in place (forge, enchant) so it is saved and screens refresh.</summary>
        public static void Touched() => Commit();

        static Save data;

        /// <summary>Raised after any change: equip, pick up, sell, filter.</summary>
        public static event Action Changed;

        static Save D
        {
            get
            {
                if (data != null) return data;
                var json = PlayerPrefs.GetString(Key, "");
                data = string.IsNullOrEmpty(json) ? null : JsonUtility.FromJson<Save>(json);
                if (data == null) { data = new Save(); GiveStarter(); }
                if (data.slotFilter == null || data.slotFilter.Length != 7) data.slotFilter = new bool[7];
                for (int i = 0; i < 7; i++) if (!PlayerPrefs.HasKey(Key + ".init")) data.slotFilter[i] = true;
                PlayerPrefs.SetInt(Key + ".init", 1);
                return data;
            }
        }

        public static IReadOnlyList<Item> Bag => D.bag;
        public static bool BagFull => D.bag.Count >= BagSize;

        public static Item Equipped(Slot s) => D.equipped.Find(i => i.slot == s);
        public static IEnumerable<Item> AllEquipped => D.equipped;

        // ---------------------------------------------------------------- auto-pickup filter

        public const int PickupOff = 6;

        /// <summary>Lowest quality picked up by walking over it; PickupOff = auto-pickup off (only E picks up).</summary>
        public static int AutoPickupMin
        {
            get => D.autoPickupMin;
            set { D.autoPickupMin = Mathf.Clamp(value, 0, PickupOff); Commit(); }
        }

        public static bool SlotAllowed(Slot s) => D.slotFilter[(int)s];
        public static void ToggleSlot(Slot s) { D.slotFilter[(int)s] = !D.slotFilter[(int)s]; Commit(); }

        /// <summary>The Auto-collect switch (top-left of the inventory): off, everything waits for E.</summary>
        public static bool AutoCollect
        {
            get => !D.autoCollectOff && D.autoPickupMin < PickupOff;
            set
            {
                D.autoCollectOff = !value;
                if (value && D.autoPickupMin >= PickupOff) D.autoPickupMin = 0;
                Commit();
            }
        }

        public static bool CollectGems { get => !D.skipGems; set { D.skipGems = !value; Commit(); } }
        public static bool CollectResources { get => !D.skipResources; set { D.skipResources = !value; Commit(); } }
        public static bool CollectEquipment { get => !D.skipEquipment; set { D.skipEquipment = !value; Commit(); } }

        /// <summary>Does walking over this item pick it up?</summary>
        public static bool PassesFilter(Item it) => AutoCollect && CollectEquipment && (int)it.rarity >= D.autoPickupMin && D.slotFilter[(int)it.slot];

        // ---------------------------------------------------------------- changes

        public static bool Add(Item it)
        {
            if (BagFull) return false;
            D.bag.Add(it);
            Commit();
            return true;
        }

        /// <summary>Wears an item from the bag; what was in that slot goes back to the bag.</summary>
        public static bool Equip(Item it, int heroLevel)
        {
            if (it == null || heroLevel < it.RequiredLevel || !D.bag.Contains(it)) return false;
            var old = Equipped(it.slot);
            D.bag.Remove(it);
            if (old != null) { D.equipped.Remove(old); D.bag.Add(old); }
            D.equipped.Add(it);
            Commit();
            return true;
        }

        public static bool Unequip(Slot s)
        {
            var it = Equipped(s);
            if (it == null || BagFull) return false;
            D.equipped.Remove(it);
            D.bag.Add(it);
            Commit();
            return true;
        }

        public static int Sell(Item it)
        {
            if (it == null || !D.bag.Remove(it)) return 0;
            Core.GameState.Gold += it.SellPrice;
            Commit();
            return it.SellPrice;
        }

        /// <summary>Sells every bag item of this quality or lower (worn items are safe).</summary>
        public static int SellUpTo(Rarity r)
        {
            int gold = 0;
            for (int i = D.bag.Count - 1; i >= 0; i--)
                if (D.bag[i].rarity <= r) { gold += D.bag[i].SellPrice; D.bag.RemoveAt(i); }
            Core.GameState.Gold += gold;
            Commit();
            return gold;
        }

        public static void Reset()
        {
            data = new Save();
            for (int i = 0; i < 7; i++) data.slotFilter[i] = true;
            GiveStarter();
            Commit();
        }

        /// <summary>The rusted blade the exile wakes up with.</summary>
        static void GiveStarter()
        {
            var blade = ItemGen.Make(Slot.Weapon, Rarity.Common, 1, new System.Random(1));   // level 1: always the Rusted Blade
            data.equipped.Add(blade);
        }

        static void Commit()
        {
            PlayerPrefs.SetString(Key, JsonUtility.ToJson(D));
            PlayerPrefs.Save();
            Changed?.Invoke();
        }
    }
}
