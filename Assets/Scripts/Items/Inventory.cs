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
        static string Key => Core.SaveSlots.K("uncrowned.inventory");

        [Serializable]
        class Save
        {
            public List<Item> bag = new();
            public List<Item> equipped = new();
            // Old filter (one quality for all, slots on/off): read once, moved into slotMin.
            public int autoPickupMin;
            public bool[] slotFilter = new bool[7];
            /// <summary>Per Slot: lowest Rarity auto-collected, PickupOff = never.</summary>
            public int[] slotMin;
            /// <summary>Lowest gem tier auto-collected (0 or 1 = all), GemOff = never.</summary>
            public int gemMinTier;
            // Stored inverted so older saves (where the fields are missing) load as "on".
            public bool autoCollectOff, skipGems, skipResources, skipEquipment, skipTomes, skipPotions;
            public List<Item> stash = new();
            public List<GemStack> gemPouch = new();
            public List<ResStack> resources = new();
            // The stash keeps gems and materials too (missing in older saves: empty).
            public List<GemStack> stashGems = new();
            public List<ResStack> stashRes = new();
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

        public static void AddGem(GemStone g, bool save = true, int n = 1)
        {
            var list = D.gemPouch ??= new List<GemStack>();
            var c = list.Find(x => x.kind == g.kind && x.tier == g.tier);
            if (c == null) list.Add(new GemStack { kind = g.kind, tier = g.tier, count = n });
            else c.count += n;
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

        public static IReadOnlyList<GemStack> StashGems => D.stashGems ??= new List<GemStack>();
        public static IReadOnlyList<ResStack> StashRes => D.stashRes ??= new List<ResStack>();

        /// <summary>Moves the whole stack of this gem between the pouch and the stash (no limit: stacks take no cells).</summary>
        public static bool MoveGem(GemStone g, bool toStash)
        {
            var from = toStash ? (D.gemPouch ??= new List<GemStack>()) : (D.stashGems ??= new List<GemStack>());
            var to = toStash ? D.stashGems ??= new List<GemStack>() : D.gemPouch;
            var c = from.Find(x => x.kind == g.kind && x.tier == g.tier);
            if (c == null) return false;
            from.Remove(c);
            var d = to.Find(x => x.kind == g.kind && x.tier == g.tier);
            if (d == null) to.Add(c); else d.count += c.count;
            to.Sort((a, b) => a.kind != b.kind ? a.kind.CompareTo(b.kind) : b.tier.CompareTo(a.tier));
            Commit();
            return true;
        }

        /// <summary>Moves the whole stack of this material between the inventory and the stash.</summary>
        public static bool MoveRes(string id, bool toStash)
        {
            var from = toStash ? (D.resources ??= new List<ResStack>()) : (D.stashRes ??= new List<ResStack>());
            var to = toStash ? D.stashRes ??= new List<ResStack>() : D.resources;
            var r = from.Find(x => x.id == id);
            if (r == null) return false;
            from.Remove(r);
            var d = to.Find(x => x.id == id);
            if (d == null) to.Add(r); else d.count += r.count;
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
                if (data.slotMin == null || data.slotMin.Length != 7)
                {
                    // Older save: its one quality goes to every slot that was on; slots that were off, never.
                    data.slotMin = new int[7];
                    bool wasOff = data.autoPickupMin >= PickupOff;
                    if (wasOff) data.autoCollectOff = true;
                    for (int i = 0; i < 7; i++)
                        data.slotMin[i] = !data.slotFilter[i] || data.skipEquipment ? PickupOff : wasOff ? 0 : data.autoPickupMin;
                    if (data.skipGems) data.gemMinTier = GemOff;
                    data.skipGems = data.skipEquipment = false;
                }
                // Removed elixirs (potion_2..5) never belong in the bag or the stash.
                bool OldElixir(ResStack r) => r.id != null && r.id.StartsWith(Player.PotionBelt.DropPrefix) && !Player.PotionBelt.IsDrop(r.id, out _);
                data.resources?.RemoveAll(OldElixir);
                data.stashRes?.RemoveAll(OldElixir);
                return data;
            }
        }

        public static IReadOnlyList<Item> Bag => D.bag;
        public static bool BagFull => D.bag.Count >= BagSize;

        public static Item Equipped(Slot s) => D.equipped.Find(i => i.slot == s);
        public static IEnumerable<Item> AllEquipped => D.equipped;

        // ---------------------------------------------------------------- auto-pickup filter

        /// <summary>Slider position past Unique: never auto-collect this slot.</summary>
        public const int PickupOff = 6;
        /// <summary>Slider position past Perfect: never auto-collect gems.</summary>
        public const int GemOff = Gems.MaxTier + 1;

        /// <summary>Lowest quality of this slot picked up by walking over it; PickupOff = never (only E).</summary>
        public static int SlotMin(Slot s) => D.slotMin[(int)s];
        public static void SetSlotMin(Slot s, int min) { D.slotMin[(int)s] = Mathf.Clamp(min, 0, PickupOff); Commit(); }

        /// <summary>Lowest gem tier picked up by walking over it (1..5); GemOff = never.</summary>
        public static int GemMinTier
        {
            get => Mathf.Clamp(D.gemMinTier, 1, GemOff);
            set { D.gemMinTier = Mathf.Clamp(value, 1, GemOff); Commit(); }
        }

        /// <summary>The Auto-collect switch (top-left of the inventory, and in its tab): off, everything waits for E.</summary>
        public static bool AutoCollect
        {
            get => !D.autoCollectOff;
            set { D.autoCollectOff = !value; Commit(); }
        }

        /// <summary>Crafting materials (scrap, essences, relic shards...).</summary>
        public static bool CollectResources { get => !D.skipResources; set { D.skipResources = !value; Commit(); } }
        public static bool CollectTomes { get => !D.skipTomes; set { D.skipTomes = !value; Commit(); } }
        public static bool CollectPotions { get => !D.skipPotions; set { D.skipPotions = !value; Commit(); } }

        /// <summary>Does walking over this item pick it up? (its slot's own quality slider)</summary>
        public static bool PassesFilter(Item it) => AutoCollect && (int)it.rarity >= D.slotMin[(int)it.slot];

        public static bool PassesGem(GemStone g) => AutoCollect && g.tier >= GemMinTier;

        /// <summary>Tomes, potions and materials each have their own switch.</summary>
        public static bool PassesResource(string id) => AutoCollect && (
            id.StartsWith("tome_") ? CollectTomes
            : id.StartsWith(Player.PotionBelt.DropPrefix) ? CollectPotions
            : CollectResources);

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

        /// <summary>Moves a bag item onto another cell: swaps with the item there, or goes to the end from an empty cell.</summary>
        public static void MoveInBag(Item it, int cell)
        {
            int from = D.bag.IndexOf(it);
            if (from < 0 || from == cell) return;
            if (cell < D.bag.Count) (D.bag[from], D.bag[cell]) = (D.bag[cell], it);
            else { D.bag.RemoveAt(from); D.bag.Add(it); }
            Commit();
        }

        /// <summary>Crown Shop relics (Re-attune would copy them) and the king's crown (it never drops again) cannot be thrown away.</summary>
        public static bool CanThrow(Item it) => it != null && !IsShopRelic(it) && !ItemCatalog.IsCrown(it);

        /// <summary>Takes an item out of the bag or off the hero, gems and all; the caller puts it on the floor (ItemDrop.Throw).</summary>
        public static bool Remove(Item it)
        {
            if (!CanThrow(it) || !(D.bag.Remove(it) || D.equipped.Remove(it))) return false;
            Commit();
            return true;
        }

        /// <summary>A Crown Shop relic: never sold or salvaged, since Store.Claim would give it back for free.</summary>
        public static bool IsShopRelic(Item it) => it != null && ItemCatalog.Relic(it.name) != null;

        public static int Sell(Item it)
        {
            if (it == null || IsShopRelic(it) || ItemCatalog.IsCrown(it) || !D.bag.Remove(it)) return 0;
            foreach (var g in it.gems) AddGem(g, save: false);   // set gems come back, as at the Altar
            Core.GameState.Gold += it.SellPrice;
            Commit();
            return it.SellPrice;
        }

        /// <summary>Sells every bag item of this quality or lower (worn items and items forged to +5 or more are safe).</summary>
        public static int SellUpTo(Rarity r)
        {
            int gold = 0;
            for (int i = D.bag.Count - 1; i >= 0; i--)
                if (D.bag[i].rarity <= r && D.bag[i].upgrade < 5 && !ItemCatalog.IsCrown(D.bag[i]))   // forged +5 and up: only one by one
                {
                    gold += D.bag[i].SellPrice;
                    foreach (var g in D.bag[i].gems) AddGem(g, save: false);
                    D.bag.RemoveAt(i);
                }
            Core.GameState.Gold += gold;
            Commit();
            return gold;
        }

        /// <summary>Drops the cached bag so the next read loads it from the current save slot.</summary>
        public static void Forget() { data = null; Changed?.Invoke(); }

        public static void Reset()
        {
            data = new Save { slotMin = new int[7] };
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
            Changed?.Invoke();
        }
    }
}
