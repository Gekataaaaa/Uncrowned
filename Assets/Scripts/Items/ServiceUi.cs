using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.Player;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.Items
{
    /// <summary>
    /// The window of a town service (talk to the NPC with E): the bag on the left, the service on the right.
    /// Forge and Enchanter work on the picked item (bag or worn), Salvage breaks bag items into crystals,
    /// Shop sells eight items and buys from the bag, Stash moves items between bag and chest.
    /// </summary>
    public class ServiceUi : MonoBehaviour
    {
        static ServiceUi open;
        public static bool IsOpen => open != null;

        public static void Open(Service s)
        {
            Close();
            InventoryUi.Close();
            SkillTreeUi.Close();
            SkillsUi.Close();
            open = new GameObject("Service UI").AddComponent<ServiceUi>();
            open.service = s;
        }

        public static void Close()
        {
            if (open != null) Destroy(open.gameObject);
            open = null;
        }

        public static string Title(Service s) => s switch
        {
            Service.Forge => "THE FORGE",
            Service.Enchanter => "THE ENCHANTER",
            Service.Salvage => "ALTAR OF SALVAGE",
            Service.Shop => "THE MERCHANT",
            Service.Artisan => "THE ARTISAN",
            Service.Craft => "THE ARMORER",
            _ => "THE STASH",
        };

        Service service;
        Transform root, bagCells, rightCells, actions;
        Text info, status, purse;
        Item selected;
        bool selectedWorn, selectedRight;
        GemStone? gemPick;
        string craftZone;
        Slot craftSlot = Slot.Weapon;

        void Start()
        {
            root = UiKit.Canvas("Service Canvas", 505);
            root.SetParent(transform, false);
            UiKit.Fill(root, "Dim", new Color(0.02f, 0.01f, 0.04f, 0.95f)).raycastTarget = true;
            UiKit.Banner(root, Title(service), new Vector2(0.5f, 1), new Vector2(0, -52), 560);
            UiKit.CloseButton(root, new Vector2(1, 1), new Vector2(-60, -50), Close);
            purse = UiKit.Text(root, "", 24, new Vector2(0, 1), new Vector2(260, -50), new Vector2(460, 40), TextAnchor.MiddleLeft, new Color(0.93f, 0.85f, 0.47f));

            var left = UiKit.Frame(root, "Bag", new Vector2(0.5f, 0.5f), new Vector2(-470, -40), new Vector2(700, 900)).transform;
            UiKit.Text(left, "BAG", 22, new Vector2(0.5f, 1), new Vector2(-220, -30), new Vector2(200, 30), TextAnchor.MiddleLeft, UiKit.Muted);
            InventoryUi.SortButtons(left, false);
            UiKit.Inset(left, "Bag Inset", new Vector2(0.5f, 1), new Vector2(0, -300), new Vector2(648, 492));
            bagCells = UiKit.Rect(left, "Bag Cells", new Vector2(0.5f, 1), new Vector2(0, -300), new Vector2(624, 468));
            if (service is Service.Forge or Service.Enchanter or Service.Artisan)
            {
                UiKit.Text(left, "WORN", 22, new Vector2(0.5f, 0), new Vector2(0, 300), new Vector2(600, 30), color: UiKit.Muted);
            }

            var right = UiKit.Frame(root, "Service", new Vector2(0.5f, 0.5f), new Vector2(420, -40), new Vector2(860, 900)).transform;
            if (service == Service.Stash) InventoryUi.SortButtons(right, true);
            rightCells = UiKit.Rect(right, "Right Cells", new Vector2(0.5f, 1), new Vector2(0, -300), new Vector2(624, 468));
            float infoY = service switch { Service.Shop => -465, Service.Stash => -600, Service.Artisan => -520, Service.Craft => -655, _ => -260 };
            info = UiKit.Text(right, "", 21, new Vector2(0.5f, 1), new Vector2(0, infoY), new Vector2(780, service == Service.Stash ? 260 : service == Service.Craft ? 150 : service == Service.Shop ? 310 : 380), TextAnchor.UpperLeft);
            status = UiKit.Text(right, "", 24, new Vector2(0.5f, 0), new Vector2(0, service is Service.Craft or Service.Artisan ? 235 : 160), new Vector2(780, 40), color: new Color(0.85f, 0.75f, 1f));
            status.font = UiKit.TitleFont;
            actions = UiKit.Rect(right, "Actions", new Vector2(0.5f, 0), new Vector2(0, 80), new Vector2(800, 80));

            Inventory.Changed += Rebuild;
            Rebuild();
        }

        int openedFrame = -1;

        /// <summary>E (the key that opened it) closes the window, as Esc and the cross do.</summary>
        void Update()
        {
            if (openedFrame < 0) openedFrame = Time.frameCount;
            var kb = UnityEngine.InputSystem.Keyboard.current;
            if (kb == null || Time.frameCount == openedFrame || !kb.eKey.wasPressedThisFrame) return;
            GameMenus.ConsumedFrame = Time.frameCount;
            Close();
        }

        void OnDestroy()
        {
            Inventory.Changed -= Rebuild;
            if (open == this) open = null;
        }

        void Rebuild()
        {
            if (root == null) return;
            purse.text = $"¤ {GameState.Gold:N0}     Crystals {GameState.Crystals:N0}" + (service == Service.Artisan ? $"     Dust {GameState.Dust:N0}" : "")
                         + (service is Service.Craft or Service.Salvage ? $"     Scrap {GameState.Scrap:N0}" : "");
            Clear(bagCells); Clear(rightCells); Clear(actions);

            Grid(bagCells, Inventory.Bag, Inventory.BagSize, 8, it => Pick(it, false, false));
            if (service == Service.Artisan) GemGrid();
            if (service == Service.Craft) RecipeList();
            if (service is Service.Forge or Service.Enchanter or Service.Artisan)
            {
                // The worn gear, a row under the bag.
                int i = 0;
                foreach (Slot s in System.Enum.GetValues(typeof(Slot)))
                {
                    var it = Inventory.Equipped(s);
                    Cell(bagCells, new Vector2(-273 + i * 78, -330), 72, it, it != null ? () => Pick(it, true, false) : null);
                    i++;
                }
            }
            if (service == Service.Shop)
            {
                Grid(rightCells, TownServices.Stock, 8, 8, it => Pick(it, false, true));
                PotionShelf();
            }
            if (service == Service.Stash) Grid(rightCells, Inventory.Stash, Inventory.StashSize, 8, it => Pick(it, false, true), 60f, 64f);

            // Keep the selection while the item still exists where it was.
            if (selected != null)
            {
                bool still = selectedRight
                    ? (service == Service.Shop ? TownServices.Stock.Contains(selected) : Contains(Inventory.Stash, selected))
                    : selectedWorn ? Inventory.Equipped(selected.slot) == selected : Contains(Inventory.Bag, selected);
                if (!still) selected = null;
            }
            ShowInfo();
            BuildActions();
        }

        static bool Contains(IReadOnlyList<Item> list, Item it) { foreach (var x in list) if (x == it) return true; return false; }

        void Pick(Item it, bool worn, bool right)
        {
            selected = it;
            selectedWorn = worn;
            selectedRight = right;
            status.text = "";
            Rebuild();
        }

        void ShowInfo()
        {
            int lvl = HeroProgress.Level;
            string help = service switch
            {
                Service.Forge => "Pick an item to make it stronger: +8% to every stat per level, up to +10. Past +5 the forge can fail (you keep the item).",
                Service.Enchanter => "Pick a Magic, Rare, Epic or Legendary item to re-roll its random stats. Its main stat stays.",
                Service.Salvage => "Lay gear on the altar: it breaks into scrap (for the Armorer), abyss crystals and a little gold; set gems come back. Bulk salvage never takes uniques.",
                Service.Shop => "Click my wares to look, then buy. Click your own items to sell them.",
                Service.Artisan => "Gems: three alike make one of the next tier; any gem shatters into dust; 30 dust cuts a new chipped gem.\nSockets: pick an item to open a socket, set the picked gem, or take its gems out.\nRuby, Bloodstone, Sunstone: weapons. Onyx, Jade: armor pieces. Sapphire, Emerald, Amethyst: rings and amulets. Diamond: anything.",
                _ => "Click a bag item to put it in the chest, a chest item to take it back. The chest is shared by every town.",
            };
            if (service == Service.Craft)
            {
                if (craftZone == null) { info.text = "<color=#a09ab8>Pick a zone's material. Five of it, scrap (salvage gear at the Scrapper) and gold craft a Rare or better item of that zone's level in the slot you choose. A boss's relic crafts its unique.</color>"; return; }
                string z = craftZone;
                string Need(bool ok, string s) => ok ? $"<color=#9fe09f>{s}</color>" : $"<color=#ff8a8a>{s}</color>";
                var u = ItemCatalog.BossUnique(z);
                info.text = $"<b>{Crafting.Name(Crafting.Mat(z))}</b>  ·  item level {Crafting.ZoneLevel(z)}  ·  slot: <b>{Item.SlotName(craftSlot)}</b>\n" +
                            $"Craft: {Need(Inventory.ResCount(Crafting.Mat(z)) >= Crafting.CraftMats, $"{Crafting.CraftMats} {Crafting.Name(Crafting.Mat(z))}")}, " +
                            $"{Need(GameState.Scrap >= Crafting.CraftScrap(z), $"{Crafting.CraftScrap(z)} scrap")}, {Need(GameState.Gold >= Crafting.CraftGold(z), $"{Crafting.CraftGold(z)} ¤")}\n\n" +
                            (u == null ? "" :
                            $"<color={Item.Hex(Rarity.Unique)}>Unique: {u.name}</color> ({Item.SlotName(u.slot)})\n" +
                            $"{Need(Inventory.ResCount(Crafting.Relic(z)) >= 1, Crafting.Name(Crafting.Relic(z)))}, {Need(Inventory.ResCount(Crafting.Mat(z)) >= Crafting.UniqueMats, $"{Crafting.UniqueMats} {Crafting.Name(Crafting.Mat(z))}")}, " +
                            $"{Need(GameState.Scrap >= Crafting.UniqueScrap(z), $"{Crafting.UniqueScrap(z)} scrap")}, {Need(GameState.Crystals >= Crafting.UniqueCrystals, $"{Crafting.UniqueCrystals} crystals")}");
                return;
            }
            if (service == Service.Artisan)
            {
                string g = gemPick.HasValue
                    ? $"<color=#d0a8ff><b>{Gems.Name(gemPick.Value)}</b></color> x{Inventory.GemCount(gemPick.Value)}\n{Gems.Bonus(gemPick.Value)}  ·  {Gems.FitName(Gems.Info(gemPick.Value.kind).fit)}\n" +
                      $"<color=#a09ab8>Combine 3: {Gems.CombineGold(gemPick.Value.tier)} ¤  ·  Shatter: +{Gems.DustFrom(gemPick.Value.tier)} dust</color>\n\n"
                    : "";
                string it = selected != null
                    ? $"<b>{selected.DisplayName}</b>  ·  sockets {selected.gems.Count}/{selected.sockets}\n<color=#a09ab8>New socket: {Gems.SocketGold(selected)} ¤, {Gems.SocketCrystals(selected)} crystals  ·  Take gems out: {Gems.UnsetGold(selected)} ¤</color>"
                    : "";
                info.text = g.Length + it.Length == 0 ? $"<color=#a09ab8>{help}</color>" : g + it;
                return;
            }
            if (selected == null) { info.text = $"<color=#a09ab8>{help}</color>"; return; }
            string cost = service switch
            {
                Service.Forge => selected.upgrade >= TownServices.MaxUpgrade ? "\n\n<color=#eed878>Fully forged.</color>"
                    : $"\n\n<color=#eed878>+{selected.upgrade} -> +{selected.upgrade + 1}:  {TownServices.ForgeGold(selected)} ¤" +
                      (TownServices.ForgeCrystals(selected) > 0 ? $", {TownServices.ForgeCrystals(selected)} crystals" : "") +
                      $"  ·  chance {TownServices.ForgeChance(selected) * 100:0}%</color>",
                Service.Enchanter => TownServices.CanEnchant(selected)
                    ? $"\n\n<color=#eed878>Re-roll: {TownServices.EnchantGold(selected)} ¤, {TownServices.EnchantCrystals(selected)} crystals</color>"
                    : "\n\n<color=#ff8a8a>This item cannot be enchanted.</color>",
                Service.Salvage => $"\n\n<color=#eed878>Gives {TownServices.SalvageCrystals(selected)} crystals and {TownServices.SalvageGold(selected)} ¤</color>",
                Service.Shop => selectedRight ? $"\n\n<color=#eed878>Price: {TownServices.BuyPrice(selected)} ¤</color>" : $"\n\n<color=#eed878>Sells for {selected.SellPrice} ¤</color>",
                _ => "",
            };
            info.text = selected.Tooltip(lvl) + cost;
        }

        void BuildActions()
        {
            void Act(string label, float x, System.Func<string> run, bool enabled = true)
            {
                var b = UiKit.Button(actions, label, new Vector2(0.5f, 0.5f), new Vector2(x, 0), new Vector2(250, 64), () =>
                {
                    status.text = run();
                    Rebuild();
                }, 22);
                b.interactable = enabled;
            }

            bool has = selected != null;
            switch (service)
            {
                case Service.Forge:
                    Act("Forge", 0, () => TownServices.Forge(selected), has && selected.upgrade < TownServices.MaxUpgrade);
                    break;
                case Service.Enchanter:
                    Act("Enchant", 0, () => TownServices.Enchant(selected), has && TownServices.CanEnchant(selected));
                    break;
                case Service.Salvage:
                    Act("Salvage", -270, () => TownServices.Salvage(selected), has && !selectedWorn);
                    Act("All Common", 0, () => TownServices.SalvageUpTo(Rarity.Common));
                    Act("Magic and lower", 270, () => TownServices.SalvageUpTo(Rarity.Magic));
                    break;
                case Service.Shop:
                    if (has && selectedRight) Act("Buy", -270, () => TownServices.Buy(selected));
                    else Act("Sell", -270, () => $"Sold for {Inventory.Sell(selected)} ¤", has && !selectedRight);
                    Act($"New wares ({TownServices.RefreshPrice} ¤)", 0, TownServices.PaidRestock);
                    Act("Sell all Common", 270, () => { int g = Inventory.SellUpTo(Rarity.Common); return g > 0 ? $"Sold for {g} ¤" : "Nothing to sell"; });
                    var bulk = UiKit.Button(actions, "Sell Magic and lower", new Vector2(0.5f, 0.5f), new Vector2(270, 80), new Vector2(250, 64), () =>
                    {
                        int g = Inventory.SellUpTo(Rarity.Magic);
                        status.text = g > 0 ? $"Sold for {g} ¤" : "Nothing to sell";
                        Rebuild();
                    }, 20);
                    break;
                case Service.Artisan:
                {
                    bool g = gemPick.HasValue && Inventory.GemCount(gemPick.Value) > 0;
                    Act("Combine 3", -300, () => Gems.Combine(gemPick.Value), g && gemPick.Value.tier < Gems.MaxTier);
                    Act("Shatter", -30, () => Gems.Shatter(gemPick.Value), g);
                    Act("Cut new (30 dust)", 240, () => Gems.CraftNew(gemPick.HasValue ? gemPick.Value.kind : (GemKind)Random.Range(0, 9)));
                    // Second row: sockets.
                    var row = actions.localPosition;
                    void Act2(string label, float x, System.Func<string> run, bool enabled)
                    {
                        var b = UiKit.Button(actions, label, new Vector2(0.5f, 0.5f), new Vector2(x, 80), new Vector2(250, 64), () => { status.text = run(); Rebuild(); }, 22);
                        b.interactable = enabled;
                    }
                    bool it = selected != null;
                    Act2("Add socket", -300, () => Gems.AddSocket(selected), it && selected.sockets < Gems.MaxSockets);
                    Act2("Set gem", -30, () => Gems.Insert(selected, gemPick.Value), it && g && selected.gems.Count < selected.sockets);
                    Act2("Take gems out", 240, () => Gems.Unset(selected), it && selected.gems.Count > 0);
                    break;
                }
                case Service.Craft:
                {
                    bool z = craftZone != null;
                    // Slot picker, then the two crafts.
                    var slots = (Slot[])System.Enum.GetValues(typeof(Slot));
                    for (int i = 0; i < slots.Length; i++)
                    {
                        var s = slots[i];
                        var b = UiKit.Button(actions, s.ToString(), new Vector2(0.5f, 0.5f), new Vector2(-342 + i * 114, 80), new Vector2(108, 56), () => { craftSlot = s; Rebuild(); }, 18);
                        b.GetComponentInChildren<Text>().color = s == craftSlot ? Color.white : UiKit.Muted;
                    }
                    Act("Craft", -140, () => Crafting.Craft(craftZone, craftSlot), z && Crafting.CanCraft(craftZone));
                    Act("Craft unique", 140, () => Crafting.CraftUnique(craftZone), z && Crafting.CanCraftUnique(craftZone));
                    break;
                }
                case Service.Stash:
                    Act(selectedRight ? "Take" : "Store", 0, () =>
                        selectedRight ? (Inventory.FromStash(selected) ? "Taken" : "Bag is full")
                                      : (Inventory.ToStash(selected) ? "Stored" : "Stash is full"), has);
                    break;
            }
        }

        // ---------------------------------------------------------------- cells

        void Grid(Transform parent, IReadOnlyList<Item> items, int size, int cols, System.Action<Item> onClick, float cell = 72f, float step = 78f)
        {
            float x0 = -(cols - 1) * step / 2f;
            for (int i = 0; i < size; i++)
            {
                var it = i < items.Count ? items[i] : null;
                var pos = new Vector2(x0 + (i % cols) * step, 234 - cell / 2f - (i / cols) * step);
                Cell(parent, pos, cell, it, it != null ? () => onClick(it) : null);
            }
        }

        void Cell(Transform parent, Vector2 pos, float size, Item it, System.Action onClick)
        {
            var border = it != null ? it.Color : new Color(0.38f, 0.34f, 0.44f);
            if (it != null && it == selected) border = Color.white;
            var frame = UiKit.Sliced(UiKit.Image(parent, "Cell", border, new Vector2(0.5f, 0.5f), pos, new Vector2(size, size)), "slot_9s4");
            if (it != null)
            {
                UiKit.CellFill(frame.transform, it.Color, size);
                UiKit.Image(frame.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(size - 16, size - 16), ArtKit.Sprite(it.IconPath)).raycastTarget = false;
                if (it.upgrade > 0)
                    UiKit.Text(frame.transform, "+" + it.upgrade, 16, new Vector2(1, 1), new Vector2(-16, -12), new Vector2(40, 22), TextAnchor.MiddleRight, UiKit.Gold);
            }
            if (onClick != null) frame.gameObject.AddComponent<Button>().onClick.AddListener(() => onClick());
        }

        /// <summary>The Merchant's potions under the wares: a click buys one onto the belt.</summary>
        void PotionShelf()
        {
            UiKit.Text(rightCells, "POTIONS  ·  click to buy one for the belt (keys 1-6)", 18, new Vector2(0.5f, 0.5f), new Vector2(0, 140), new Vector2(620, 26), color: UiKit.Muted);
            for (int i = 0; i < PotionBelt.Count; i++)
            {
                var p = (Potion)i;
                var pi = PotionBelt.All[i];
                var pos = new Vector2(-(PotionBelt.Count - 1) * 104 / 2f + i * 104, 84);
                var frame = UiKit.Sliced(UiKit.Image(rightCells, "Potion", PotionBelt.Full(p) ? new Color(0.38f, 0.34f, 0.44f) : PotionBelt.Tint(p), new Vector2(0.5f, 0.5f), pos, new Vector2(72, 72)), "slot_9s4");
                UiKit.CellFill(frame.transform, PotionBelt.Tint(p), 72);
                UiKit.Image(frame.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(52, 52), UiKit.Skin(pi.icon)).raycastTarget = false;
                UiKit.Text(frame.transform, $"{PotionBelt.Have(p)}/{pi.stack}", 15, new Vector2(1, 0), new Vector2(-20, 12), new Vector2(50, 20), TextAnchor.MiddleRight);
                UiKit.Text(rightCells, $"{PotionBelt.Price(p)} ¤", 17, new Vector2(0.5f, 0.5f), pos + new Vector2(0, -50), new Vector2(100, 24), color: new Color(0.93f, 0.85f, 0.47f));
                frame.gameObject.AddComponent<Button>().onClick.AddListener(() =>
                {
                    status.text = PotionBelt.Buy(p);
                    selected = null;
                    Rebuild();
                    info.text = $"<b>{pi.name}</b>  ·  {PotionBelt.Price(p)} ¤\n{pi.desc}\n<color=#a09ab8>Cooldown {pi.cooldown:0} s  ·  the belt holds {pi.stack}</color>";
                });
            }
        }

        static void Clear(Transform t) { foreach (Transform c in t) Destroy(c.gameObject); }

        /// <summary>The ten zones' materials and relics, what the hero holds of each; click to pick that recipe.</summary>
        void RecipeList()
        {
            for (int i = 0; i < Crafting.Zones.Length; i++)
            {
                string z = Crafting.Zones[i];
                bool open = WorldMapData.Get(z) is { } node && WorldMapData.IsUnlocked(node);
                float y = 250 - i * 50;
                var row = UiKit.Sliced(UiKit.Image(rightCells, "Recipe " + z, z == craftZone ? Color.white : new Color(0.55f, 0.5f, 0.65f),
                    new Vector2(0.5f, 0.5f), new Vector2(0, y), new Vector2(760, 46)), "slot_9s4");
                UiKit.Image(row.transform, "Mat", Color.white, new Vector2(0, 0.5f), new Vector2(30, 0), new Vector2(34, 34), ArtKit.Sprite(Crafting.Icon(Crafting.Mat(z)))).raycastTarget = false;
                UiKit.Text(row.transform, $"{Crafting.Name(Crafting.Mat(z))}  x{Inventory.ResCount(Crafting.Mat(z))}", 19, new Vector2(0, 0.5f), new Vector2(200, 0), new Vector2(300, 40), TextAnchor.MiddleLeft,
                    open ? Color.white : UiKit.Muted);
                UiKit.Image(row.transform, "Relic", Color.white, new Vector2(0, 0.5f), new Vector2(390, 0), new Vector2(34, 34), ArtKit.Sprite(Crafting.Icon(Crafting.Relic(z)))).raycastTarget = false;
                UiKit.Text(row.transform, $"{Crafting.Name(Crafting.Relic(z))}  x{Inventory.ResCount(Crafting.Relic(z))}", 17, new Vector2(0, 0.5f), new Vector2(565, 0), new Vector2(320, 40), TextAnchor.MiddleLeft, UiKit.Muted);
                row.gameObject.AddComponent<Button>().onClick.AddListener(() => { craftZone = z; status.text = ""; Rebuild(); });
            }
        }

        /// <summary>The gem pouch: one cell per kind and tier, with the count.</summary>
        void GemGrid()
        {
            var pouch = Inventory.GemPouch;
            UiKit.Text(rightCells, pouch.Count == 0 ? "The pouch is empty. Gems drop from monsters, elites and bosses." : "GEM POUCH", 20,
                new Vector2(0.5f, 0.5f), new Vector2(0, 262), new Vector2(700, 30), color: UiKit.Muted);
            for (int i = 0; i < Mathf.Min(pouch.Count, 40); i++)
            {
                var c = pouch[i];
                var g = new GemStone(c.kind, c.tier);
                var pos = new Vector2(-273 + (i % 8) * 78, 195 - (i / 8) * 78);
                bool sel = gemPick.HasValue && gemPick.Value.kind == g.kind && gemPick.Value.tier == g.tier;
                var frame = UiKit.Sliced(UiKit.Image(rightCells, "Gem", sel ? Color.white : new Color(0.75f, 0.6f, 0.95f), new Vector2(0.5f, 0.5f), pos, new Vector2(72, 72)), "slot_9s4");
                UiKit.Image(frame.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), new Vector2(0, 4), new Vector2(48, 48), ArtKit.Sprite(Gems.Icon(g))).raycastTarget = false;
                UiKit.Text(frame.transform, "x" + c.count, 16, new Vector2(1, 0), new Vector2(-16, 12), new Vector2(40, 22), TextAnchor.MiddleRight);
                frame.gameObject.AddComponent<Button>().onClick.AddListener(() => { gemPick = g; status.text = ""; Rebuild(); });
            }
        }
    }
}
