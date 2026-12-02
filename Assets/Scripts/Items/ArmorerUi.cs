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
        protected override string PurseExtra => $"      Scrap {GameState.Scrap:N0}";
        protected override string BagHint => "Crafted items land here.";
        protected override string DollHint => "What you wear now, to compare.";
        protected override void OnBagItem(Item it) => Say(it.DisplayName);
        protected override void OnWornItem(Item it) => Say(it.DisplayName);

        string zone;
        Slot slot = Slot.Weapon;

        protected override void OnMaterial(string id)
        {
            int i = System.Array.IndexOf(Crafting.Zones, id.Substring(id.IndexOf('_') + 1));
            if (i >= 0 && (id.StartsWith("mat_") || id.StartsWith("relic_"))) { zone = Crafting.Zones[i]; Say(""); Rebuild(); }
            else base.OnMaterial(id);
        }

        protected override void BuildLeft(Transform t)
        {
            Title(t, "RECIPES");
            for (int i = 0; i < Crafting.Zones.Length; i++)
            {
                string z = Crafting.Zones[i];
                bool open = WorldMapData.Get(z) is { } node && WorldMapData.IsUnlocked(node);
                float y = -92 - i * 46;
                var row = UiKit.Sliced(UiKit.Image(t, "Recipe " + z, z == zone ? Color.white : new Color(0.55f, 0.5f, 0.65f),
                    new Vector2(0.5f, 1), new Vector2(0, y), new Vector2(570, 42)), "slot_9s4");
                UiKit.Image(row.transform, "Mat", Color.white, new Vector2(0, 0.5f), new Vector2(26, 0), new Vector2(30, 30), ArtKit.Sprite(Crafting.Icon(Crafting.Mat(z)))).raycastTarget = false;
                UiKit.Text(row.transform, $"{Crafting.Name(Crafting.Mat(z))}  x{Inventory.ResCount(Crafting.Mat(z))}", 18, new Vector2(0, 0.5f), new Vector2(180, 0), new Vector2(270, 36),
                    TextAnchor.MiddleLeft, open ? Color.white : UiKit.Muted);
                UiKit.Image(row.transform, "Relic", Color.white, new Vector2(0, 0.5f), new Vector2(340, 0), new Vector2(30, 30), ArtKit.Sprite(Crafting.Icon(Crafting.Relic(z)))).raycastTarget = false;
                UiKit.Text(row.transform, $"x{Inventory.ResCount(Crafting.Relic(z))}", 18, new Vector2(0, 0.5f), new Vector2(390, 0), new Vector2(60, 36), TextAnchor.MiddleLeft, UiKit.Muted);
                UiKit.Text(row.transform, $"lv {Crafting.ZoneLevel(z)}", 17, new Vector2(1, 0.5f), new Vector2(-50, 0), new Vector2(80, 36), TextAnchor.MiddleRight, UiKit.Muted);
                row.gameObject.AddComponent<UnityEngine.UI.Button>().onClick.AddListener(() => { zone = z; Say(""); Rebuild(); });
            }

            // The slot to craft for: one cell per slot with its icon, the picked one framed white.
            var slots = (Slot[])System.Enum.GetValues(typeof(Slot));
            for (int i = 0; i < slots.Length; i++)
            {
                var s = slots[i];
                var cell = UiKit.Sliced(UiKit.Image(t, "Slot " + s, s == slot ? Color.white : Dim, new Vector2(0.5f, 1), new Vector2(-234 + i * 78, -580), new Vector2(68, 68)), "slot_9s4");
                if (s == slot) UiKit.CellFill(cell.transform, Teal, 68);
                var icon = UiKit.Image(cell.transform, "Icon", s == slot ? Color.white : new Color(1, 1, 1, 0.55f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(52, 52),
                    ArtKit.Sprite($"Items/{s.ToString().ToLowerInvariant()}_0_1"));
                icon.raycastTarget = false;
                cell.gameObject.AddComponent<UnityEngine.UI.Button>().onClick.AddListener(() => { slot = s; Rebuild(); });
            }

            if (zone == null)
            {
                UiKit.Text(t, "<color=#a09ab8>Pick a zone's recipe (or its material on the right) and a slot.\nFive of the material, scrap (from the Altar of Salvage) and gold craft an Epic or better item of that zone's level. A boss's relic crafts its unique.</color>",
                    18, new Vector2(0.5f, 1), new Vector2(0, -680), new Vector2(560, 100), TextAnchor.UpperLeft);
            }
            else
            {
                string z = zone;
                string Need(bool ok, string s) => ok ? $"<color=#9fe09f>{s}</color>" : $"<color=#ff8a8a>{s}</color>";
                var u = ItemCatalog.BossUnique(z);
                var req = UiKit.Text(t,
                    $"<b>{Item.SlotName(slot)}</b> of {Crafting.Name(Crafting.Mat(z))}, level {Crafting.ZoneLevel(z)}:  " +
                    $"{Need(Inventory.ResCount(Crafting.Mat(z)) >= Crafting.CraftMats, $"{Crafting.CraftMats} material")}, " +
                    $"{Need(GameState.Scrap >= Crafting.CraftScrap(z), $"{Crafting.CraftScrap(z)} scrap")}, {Need(GameState.Gold >= Crafting.CraftGold(z), $"{Crafting.CraftGold(z):N0} ¤")}" +
                    (u == null ? "" :
                    $"\n<color={Item.Hex(Rarity.Unique)}>{u.name}</color> ({Item.SlotName(u.slot)}):  " +
                    $"{Need(Inventory.ResCount(Crafting.Relic(z)) >= 1, "the relic")}, {Need(Inventory.ResCount(Crafting.Mat(z)) >= Crafting.UniqueMats, $"{Crafting.UniqueMats} material")}, " +
                    $"{Need(GameState.Scrap >= Crafting.UniqueScrap(z), $"{Crafting.UniqueScrap(z)} scrap")}, {Need(GameState.Crystals >= Crafting.UniqueCrystals, $"{Crafting.UniqueCrystals} crystals")}"),
                    18, new Vector2(0.5f, 1), new Vector2(0, -680), new Vector2(560, 100), TextAnchor.UpperLeft);
                req.resizeTextForBestFit = true; req.resizeTextMinSize = 13; req.resizeTextMaxSize = 18;
            }
            Action(t, "Craft", -140, () => Run(() => Crafting.Craft(zone, slot)), zone != null && Crafting.CanCraft(zone), 250);
            Action(t, "Craft unique", 140, () => Run(() => Crafting.CraftUnique(zone)), zone != null && Crafting.CanCraftUnique(zone), 250);
        }
    }
}
