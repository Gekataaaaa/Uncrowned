using Uncrowned.Core;
using Uncrowned.UI;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>
    /// The Armorer: crafting. The left panel lists the ten zones' recipes (their material and boss relic, with
    /// what the hero holds of each); pick a zone and a slot, then craft an Epic or better item of that zone's
    /// level, or the zone boss's unique from its relic. Materials come from the hero's inventory.
    /// </summary>
    public class ArmorerUi : TownWindow
    {
        protected override Service Kind => Service.Craft;
        protected override Tab[] Tabs => new[] { Tab.Materials, Tab.Bag };
        protected override bool ShowScrap => true;
        protected override void OnBagItem(Item it) { }
        protected override void OnWornItem(Item it) { }

        string zone;
        Slot slot = Slot.Weapon;

        static bool Open(string z) => WorldMapData.Get(z) is { } node && WorldMapData.IsUnlocked(node);

        protected override void OnMaterial(string id)
        {
            int i = System.Array.IndexOf(Crafting.Zones, id.Substring(id.IndexOf('_') + 1));
            if (i >= 0 && (id.StartsWith("mat_") || id.StartsWith("relic_"))) { zone = Crafting.Zones[i]; Say(""); Rebuild(); }
        }

        protected override void BuildLeft(Transform t)
        {
            if (zone == null) foreach (var z in Crafting.Zones) if (Open(z) && Inventory.ResCount(Crafting.Mat(z)) >= Crafting.CraftMats) zone = z;   // the furthest he can craft from
            zone ??= Crafting.Zones[0];
            var top = new Vector2(0.5f, 1);
            // A recipe per zone: its material with the count, the boss's relic if he holds one, the level it makes.
            for (int i = 0; i < Crafting.Zones.Length; i++)
            {
                string z = Crafting.Zones[i];
                var row = UiKit.Sliced(UiKit.Image(t, "Recipe " + z, z == zone ? Color.white : new Color(0.4f, 0.5f, 0.54f), top, new Vector2(-140 + i % 2 * 280, -62 - i / 2 * 72), new Vector2(268, 64)), "slot_9s4");
                var left = new Vector2(0, 0.5f);
                var ink = Open(z) ? Color.white : new Color(1, 1, 1, 0.4f);
                UiKit.Icon(row.transform, ArtKit.Sprite(Crafting.Icon(Crafting.Mat(z))), left, new Vector2(36, 0), 42).color = ink;
                UiKit.Text(row.transform, Inventory.ResCount(Crafting.Mat(z)).ToString(), 32, left, new Vector2(104, 0), new Vector2(80, 44), TextAnchor.MiddleLeft, ink);
                if (Inventory.ResCount(Crafting.Relic(z)) > 0) UiKit.Icon(row.transform, ArtKit.Sprite(Crafting.Icon(Crafting.Relic(z))), left, new Vector2(168, 0), 42);
                UiKit.Text(row.transform, Crafting.ZoneLevel(z).ToString(), 24, new Vector2(1, 0.5f), new Vector2(-38, 0), new Vector2(56, 36), TextAnchor.MiddleRight, UiKit.Muted);
                Tip.On(row.gameObject, $"{Crafting.Name(Crafting.Mat(z))}\n<color=#94aab4>Makes gear of level {Crafting.ZoneLevel(z)}</color>");
                ItemCard.Clickable(row, () => { zone = z; Say(""); Rebuild(); });
            }
            UiKit.Divider(t, top, new Vector2(0, -406), Inner);

            // The slot to craft for.
            var slots = (Slot[])System.Enum.GetValues(typeof(Slot));
            for (int i = 0; i < slots.Length; i++)
            {
                var s = slots[i];
                var cell = UiKit.Sliced(UiKit.Image(t, "Slot " + s, s == slot ? Color.white : Dim, top, new Vector2(-234 + i * 78, -458), new Vector2(70, 70)), "slot_9s4");
                if (s == slot) UiKit.CellFill(cell.transform, Teal, 70);
                UiKit.Icon(cell.transform, ArtKit.Sprite(ItemCard.SlotIcon(s)), new Vector2(0.5f, 0.5f), Vector2.zero, 56).color = new Color(1, 1, 1, s == slot ? 1f : 0.55f);
                Tip.On(cell.gameObject, Item.SlotName(s));
                ItemCard.Clickable(cell, () => { slot = s; Rebuild(); });
            }

            var mat = ArtKit.Sprite(Crafting.Icon(Crafting.Mat(zone)));
            var scrap = ArtKit.Sprite("Craft/scrap");
            int mats = Inventory.ResCount(Crafting.Mat(zone));
            Work(t, -572, ItemCard.SlotIcon(slot), Rarity.Rare, "Epic or better", "Craft", Crafting.CanCraft(zone), () => Crafting.Craft(zone, slot),
                (mat, mats, Crafting.CraftMats), (scrap, GameState.Scrap, Crafting.CraftScrap(zone)), (UiKit.Skin("i_gold"), GameState.Gold, Crafting.CraftGold(zone)));
            if (ItemCatalog.BossUnique(zone) is { } u)
                Work(t, -752, $"Items/{u.slot.ToString().ToLowerInvariant()}_{u.variant}_{ItemGen.TierFor(Crafting.ZoneLevel(zone))}", Rarity.Unique, u.name, "Craft", Crafting.CanCraftUnique(zone), () => Crafting.CraftUnique(zone),
                    (ArtKit.Sprite(Crafting.Icon(Crafting.Relic(zone))), Inventory.ResCount(Crafting.Relic(zone)), 1), (mat, mats, Crafting.UniqueMats),
                    (scrap, GameState.Scrap, Crafting.UniqueScrap(zone)), (UiKit.Skin("i_crystal"), GameState.Crystals, Crafting.UniqueCrystals));
        }

        /// <summary>One craft, y down from the top: the thing, its name, what it takes (short ones red) and the button.</summary>
        void Work(Transform t, float y, string icon, Rarity rarity, string name, string label, bool can, System.Func<string> act, params (Sprite icon, int have, int need)[] cost)
        {
            var top = new Vector2(0.5f, 1);
            var color = Item.RarityColor(rarity);
            var cell = UiKit.Sliced(UiKit.Image(t, "Result", color, top, new Vector2(-222, y), new Vector2(104, 104)), "slot_9s4");
            UiKit.CellFill(cell.transform, color, 104);
            UiKit.Icon(cell.transform, ArtKit.Sprite(icon), new Vector2(0.5f, 0.5f), Vector2.zero, 84);
            var n = UiKit.Text(t, name, 32, top, new Vector2(-30, y + 30), new Vector2(264, 44), TextAnchor.MiddleLeft, color);
            n.resizeTextForBestFit = true;
            n.resizeTextMaxSize = 32;
            n.resizeTextMinSize = 16;
            var b = UiKit.Button(t, label, top, new Vector2(192, y + 30), new Vector2(164, 60), () => Run(act), 32);
            b.interactable = can;
            if (!can) b.GetComponentInChildren<UnityEngine.UI.Text>().color = UiKit.Dim;
            float x = -146;
            foreach (var (pic, have, need) in cost)
            {
                string s = need.ToString("N0");
                UiKit.Icon(t, pic, top, new Vector2(x + 14, y - 32), 28);
                UiKit.Text(t, s, 24, top, new Vector2(x + 82, y - 32), new Vector2(100, 34), TextAnchor.MiddleLeft, have >= need ? Color.white : new Color(1f, 0.48f, 0.48f));
                x += 54 + s.Length * 15;
            }
        }
    }
}
