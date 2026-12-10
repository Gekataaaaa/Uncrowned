using System.Collections.Generic;

namespace Uncrowned.Items
{
    /// <summary>
    /// A kind of item: 8 per slot, opening at item levels 1, 4, 8, 14, 20, 28, 36, 44. Each has its own icon
    /// (Items/&lt;slot&gt;_&lt;variant&gt;_&lt;material&gt;), its own strength of the slot's main stat, and most carry
    /// an extra stat of their own (an implicit), so a Bone Cleaver and an Echo Falchion play differently.
    /// </summary>
    public class ItemBase
    {
        public Slot slot;
        public int variant;
        public string name;
        public int minLevel;
        public float mainMult = 1f;
        public bool hasImplicit;
        public Stat implicitStat;
        public float implicitMult;
    }

    /// <summary>A named unique item: fixed stats (scaled by item level) and a line of lore.</summary>
    public class UniqueDef
    {
        public string name;
        public Slot slot;
        public int variant;
        public int minLevel;
        public string lore;
        public (Stat stat, float mult)[] stats;
        /// <summary>Set for a boss's own unique: it only drops from that zone's boss.</summary>
        public string bossZone;
    }

    public static class ItemCatalog
    {
        public static readonly int[] BaseLevels = { 1, 4, 8, 14, 20, 28, 36, 44 };

        public static readonly List<ItemBase> Bases = new();
        public static readonly List<UniqueDef> Uniques = new();

        static void B(Slot s, string name, float main = 1f) => Add(s, name, main, false, Stat.Damage, 0);
        static void B(Slot s, string name, Stat imp, float impMult, float main = 1f) => Add(s, name, main, true, imp, impMult);

        static void Add(Slot s, string name, float main, bool has, Stat imp, float m)
        {
            int v = Bases.FindAll(b => b.slot == s).Count;
            Bases.Add(new ItemBase { slot = s, variant = v, name = name, minLevel = BaseLevels[v], mainMult = main, hasImplicit = has, implicitStat = imp, implicitMult = m });
        }

        static void U(Slot s, int variant, int lvl, string name, string lore, params (Stat, float)[] stats) =>
            Uniques.Add(new UniqueDef { slot = s, variant = variant, minLevel = lvl, name = name, lore = lore, stats = stats });

        static void Boss(string zone, Slot s, int variant, string name, string lore, params (Stat, float)[] stats) =>
            Uniques.Add(new UniqueDef { slot = s, variant = variant, minLevel = 1, name = name, lore = lore, stats = stats, bossZone = zone });

        public static List<ItemBase> BasesFor(Slot s) => Bases.FindAll(b => b.slot == s);
        public static UniqueDef BossUnique(string zone) => Uniques.Find(u => u.bossZone == zone);

        /// <summary>The Crown Shop's relics: uniques that never drop, each with a stat no other item has.</summary>
        public static UniqueDef Relic(string name) => Uniques.Find(u => u.bossZone == ShopZone && u.name == name);
        public const string ShopZone = "shop";

        static void R(Slot s, int variant, string name, string lore, params (Stat, float)[] stats) =>
            Uniques.Add(new UniqueDef { slot = s, variant = variant, minLevel = 1, name = name, lore = lore, stats = stats, bossZone = ShopZone });

        // ---------------------------------------------------------------- Aurelian's Crown
        /// <summary>The final boss's zone: the king drops this crown once and nothing else (Enemy.Die, ItemDrop.SpawnCrown).</summary>
        public const string CrownZone = "etheraion";
        public const int CrownLevel = -100;
        public const string CrownIcon = "Items/crown_aurelian";

        /// <summary>
        /// The cursed crown: item level -100, so every stat comes out of the item formulas below zero. Kept out of
        /// <see cref="Uniques"/>: it never rolls, is never crafted, and its level never changes (TownServices).
        /// </summary>
        public static readonly UniqueDef Crown = new()
        {
            name = "Aurelian's Crown", slot = Slot.Helmet, variant = 7, minLevel = CrownLevel,
            lore = "It grew into your father's skull and held him upright long after he was gone. " +
                   "The Eye in its centre is still open. Every king who wore it grew smaller.",
            stats = new[] { (Stat.DamagePct, 3f), (Stat.HealthPct, 2f), (Stat.CritChance, 1.5f) },
        };

        public static bool IsCrown(Item it) => it != null && it.rarity == Rarity.Unique && it.name == Crown.name;

        static ItemCatalog()
        {
            // ---------------------------------------------------------------- Crown Shop relics (ShopCatalog)
            R(Slot.Weapon, 3, "Echo of the First Crown", "The blade remembers every cut and makes it twice.",
                (Stat.EchoStrike, 1f), (Stat.DamagePct, 1.2f), (Stat.AttackSpeed, 1.0f), (Stat.CritDamage, 1.0f));
            R(Slot.Armor, 2, "Aegis of the Fallen King", "What breaks against it feeds the one who wears it.",
                (Stat.AbyssalWard, 1f), (Stat.HealthPct, 1.2f), (Stat.DamageReduction, 1.0f), (Stat.Health, 1.0f));
            R(Slot.Amulet, 1, "Ember of Rebirth", "A coal from the pyre the Abyss could not put out.",
                (Stat.Rebirth, 1f), (Stat.HealthPct, 1.0f), (Stat.HealthRegen, 1.2f), (Stat.DamagePct, 0.8f));
            R(Slot.Ring, 2, "Signet of the Gilded Deep", "Crystals in the dark answer to its seal.",
                (Stat.CrystalFind, 1f), (Stat.GoldFind, 1.2f), (Stat.CritChance, 1.0f), (Stat.MagicFind, 0.8f));

            // ---------------------------------------------------------------- bases (main stat: weapon damage,
            // helmet health, armor armor, gloves armor, boots speed, ring crit, amulet health)
            B(Slot.Weapon, "Rusted Blade");
            B(Slot.Weapon, "Exile's Greatsword", Stat.CritChance, 0.5f, 1.05f);
            B(Slot.Weapon, "Bone Cleaver", Stat.CritDamage, 0.6f, 1.15f);
            B(Slot.Weapon, "Echo Falchion", Stat.AttackSpeed, 0.8f, 0.95f);
            B(Slot.Weapon, "Ashen Flamberge", Stat.Lifesteal, 0.6f, 1.05f);
            B(Slot.Weapon, "Warden's Executioner", Stat.CritDamage, 0.8f, 1.25f);
            B(Slot.Weapon, "March Zweihander", Stat.DamagePct, 0.6f, 1.15f);
            B(Slot.Weapon, "Royal Claymore", Stat.CritChance, 0.7f, 1.2f);

            B(Slot.Helmet, "Exile's Hood");
            B(Slot.Helmet, "Iron Cap", Stat.Armor, 0.5f);
            B(Slot.Helmet, "Bone Mask", Stat.CritChance, 0.5f, 0.9f);
            B(Slot.Helmet, "Visored Helm", Stat.Armor, 0.8f);
            B(Slot.Helmet, "Horned Helm", Stat.DamagePct, 0.5f);
            B(Slot.Helmet, "Warden's Greathelm", Stat.HealthPct, 0.6f, 1.1f);
            B(Slot.Helmet, "Crested Helm", Stat.CooldownReduction, 0.5f);
            B(Slot.Helmet, "Crowned Helm", Stat.MagicFind, 0.6f, 1.15f);

            B(Slot.Armor, "Ragged Tunic");
            B(Slot.Armor, "Leather Jerkin", Stat.MoveSpeed, 0.4f, 0.9f);
            B(Slot.Armor, "Chain Shirt", Stat.Health, 0.5f);
            B(Slot.Armor, "Scale Hauberk", Stat.HealthPct, 0.5f, 1.1f);
            B(Slot.Armor, "Ashen Mail", Stat.Lifesteal, 0.4f);
            B(Slot.Armor, "Bastion Breastplate", Stat.Health, 0.6f, 1.3f);
            B(Slot.Armor, "Banner Coat", Stat.DamagePct, 0.5f, 0.95f);
            B(Slot.Armor, "Gilded Plate", Stat.HealthPct, 0.8f, 1.2f);

            B(Slot.Gloves, "Bound Wraps");
            B(Slot.Gloves, "Leather Gloves", Stat.AttackSpeed, 0.4f, 0.9f);
            B(Slot.Gloves, "Iron Gauntlets", 1.25f);
            B(Slot.Gloves, "Spiked Gauntlets", Stat.Damage, 0.5f);
            B(Slot.Gloves, "Claw Grips", Stat.CritChance, 0.6f, 0.9f);
            B(Slot.Gloves, "Ember Bracers", Stat.AttackSpeed, 0.7f);
            B(Slot.Gloves, "Chain Gloves", Stat.Lifesteal, 0.5f, 1.1f);
            B(Slot.Gloves, "Gilded Gauntlets", Stat.CritDamage, 0.7f, 1.15f);

            B(Slot.Boots, "Worn Wraps");
            B(Slot.Boots, "Leather Boots", Stat.Armor, 0.4f);
            B(Slot.Boots, "Bone Greaves", Stat.Health, 0.5f);
            B(Slot.Boots, "Spiked Boots", Stat.Damage, 0.4f);
            B(Slot.Boots, "Ash-Walkers", 1.35f);
            B(Slot.Boots, "March Greaves", Stat.Armor, 0.8f);
            B(Slot.Boots, "Fur-lined Boots", Stat.HealthPct, 0.5f);
            B(Slot.Boots, "Royal Sabatons", Stat.CooldownReduction, 0.6f, 1.1f);

            B(Slot.Ring, "Bone Ring");
            B(Slot.Ring, "Iron Band", Stat.Armor, 0.4f);
            B(Slot.Ring, "Crystal Ring", Stat.ManaRegen, 0.6f);
            B(Slot.Ring, "Twin Band", Stat.AttackSpeed, 0.5f);
            B(Slot.Ring, "Skull Ring", Stat.Lifesteal, 0.5f);
            B(Slot.Ring, "Ember Band", Stat.DamagePct, 0.5f);
            B(Slot.Ring, "Coil of Thorns", Stat.CritDamage, 0.6f);
            B(Slot.Ring, "Eye Signet", Stat.MagicFind, 0.7f, 1.1f);

            B(Slot.Amulet, "Crystal Shard");
            B(Slot.Amulet, "Bone Talisman", Stat.ManaRegen, 0.5f);
            B(Slot.Amulet, "Wolf Fang", Stat.Damage, 0.5f);
            B(Slot.Amulet, "Weeping Locket", Stat.HealthPct, 0.5f);
            B(Slot.Amulet, "Ashen Talisman", Stat.CooldownReduction, 0.5f);
            B(Slot.Amulet, "Crescent Pendant", Stat.CritChance, 0.6f);
            B(Slot.Amulet, "Sigil of the March", Stat.Armor, 0.8f);
            B(Slot.Amulet, "Eye of the Law", Stat.GoldFind, 0.8f, 1.15f);

            // ---------------------------------------------------------------- uniques, 8 per slot
            U(Slot.Weapon, 0, 3, "Pitborn Edge", "Forged from the chains of the first exile.", (Stat.Damage, 1.5f), (Stat.Lifesteal, 1.2f));
            U(Slot.Weapon, 1, 6, "The Exile's Due", "Paid in blood, collected in gold.", (Stat.Damage, 1.2f), (Stat.GoldFind, 2f));
            U(Slot.Weapon, 2, 10, "Gravebiter", "It remembers every bone it broke.", (Stat.CritDamage, 2f), (Stat.Damage, 1f));
            U(Slot.Weapon, 3, 16, "Weeping Steel", "Wet with someone else's tears.", (Stat.AttackSpeed, 2f), (Stat.ManaRegen, 1.5f));
            U(Slot.Weapon, 4, 22, "Cinderheart", "The forest burned. The blade kept the fire.", (Stat.DamagePct, 2f), (Stat.Lifesteal, 1.5f));
            U(Slot.Weapon, 5, 26, "Last Word of the Jailer", "Sentence: death.", (Stat.Damage, 2f), (Stat.CritChance, 1.5f));
            U(Slot.Weapon, 6, 34, "Banner-Breaker", "The march fell. This did not.", (Stat.DamagePct, 1.5f), (Stat.Armor, 1.5f));
            U(Slot.Weapon, 7, 42, "Oathkeeper", "Sworn to the crown. Any crown.", (Stat.CritChance, 2f), (Stat.CritDamage, 1.5f));

            U(Slot.Helmet, 0, 3, "Hood of the Nameless", "No face, no name, no law.", (Stat.MoveSpeed, 1.5f), (Stat.MagicFind, 1.5f));
            U(Slot.Helmet, 1, 6, "Ironbrow", "Headbutts were never forbidden.", (Stat.Armor, 1.5f), (Stat.Health, 1.5f));
            U(Slot.Helmet, 2, 12, "Mask of Murmurs", "It tells you when. Never why.", (Stat.CooldownReduction, 2f), (Stat.ManaRegen, 1.5f));
            U(Slot.Helmet, 3, 18, "Gaoler's Cage", "Locked from the inside.", (Stat.Armor, 2f), (Stat.HealthPct, 1.5f));
            U(Slot.Helmet, 4, 22, "Horns of the Ashen Hart", "Still warm.", (Stat.DamagePct, 1.5f), (Stat.AttackSpeed, 1.2f));
            U(Slot.Helmet, 5, 30, "Helm of the Hollow Watch", "The garrison never left its post.", (Stat.HealthPct, 2f), (Stat.Armor, 1.2f));
            U(Slot.Helmet, 6, 38, "Second Sight", "Close your eyes. Now look.", (Stat.CritChance, 1.5f), (Stat.MagicFind, 2f));
            U(Slot.Helmet, 7, 46, "Crown of Thorns", "Every king bleeds for it eventually.", (Stat.DamagePct, 2f), (Stat.Lifesteal, 1.2f));

            U(Slot.Armor, 0, 2, "Rags of the Firstborn", "What you wore when they threw you down.", (Stat.Health, 2f), (Stat.GoldFind, 1.5f));
            U(Slot.Armor, 1, 8, "Shroud of the Weeping Mother", "Soft as a lullaby, cold as a grave.", (Stat.ManaRegen, 2f), (Stat.CooldownReduction, 1.2f));
            U(Slot.Armor, 2, 10, "Chainmail of the Damned", "Every link a prisoner.", (Stat.Armor, 1.5f), (Stat.Lifesteal, 1.2f));
            U(Slot.Armor, 3, 16, "Hide of the Hulk", "It took six exiles to skin it.", (Stat.HealthPct, 2f), (Stat.Damage, 1f));
            U(Slot.Armor, 4, 24, "Embersteel Mail", "It never cools.", (Stat.Armor, 1.5f), (Stat.AttackSpeed, 1.2f));
            U(Slot.Armor, 5, 32, "Wall of the Kingsguard", "None shall pass. Some did.", (Stat.Armor, 2f), (Stat.HealthPct, 1.5f));
            U(Slot.Armor, 6, 38, "Tabard of the Eye", "The law watches from your chest.", (Stat.DamagePct, 1.5f), (Stat.MagicFind, 1.5f));
            U(Slot.Armor, 7, 46, "Aurelian's Mantle", "He shed it to fight you.", (Stat.HealthPct, 2f), (Stat.DamagePct, 1.5f));

            U(Slot.Gloves, 0, 3, "Shackle-Breakers", "The chains came off. The scars did not.", (Stat.Damage, 1.5f), (Stat.AttackSpeed, 1f));
            U(Slot.Gloves, 1, 6, "Bonewrapped Fists", "Knuckles of other knuckles.", (Stat.CritChance, 1.2f), (Stat.Health, 1f));
            U(Slot.Gloves, 2, 10, "Keyholder's Hands", "Nothing stays locked for long.", (Stat.GoldFind, 2.5f), (Stat.Armor, 1f));
            U(Slot.Gloves, 4, 14, "Grip of the Gnawer", "It never lets go.", (Stat.CritChance, 1.5f), (Stat.Lifesteal, 1.5f));
            U(Slot.Gloves, 3, 18, "Echo Gauntlets", "Every blow lands twice in the dark.", (Stat.AttackSpeed, 2f), (Stat.CritDamage, 1f));
            U(Slot.Gloves, 5, 26, "Ember Grasp", "Hold the fire. Do not let go.", (Stat.DamagePct, 1.5f), (Stat.AttackSpeed, 1.2f));
            U(Slot.Gloves, 6, 34, "Legion Grips", "Forty hands held this line.", (Stat.Armor, 1.5f), (Stat.Health, 1.5f));
            U(Slot.Gloves, 7, 44, "Hands of the Kingslayer", "Not yet. Soon.", (Stat.CritDamage, 2f), (Stat.DamagePct, 1.5f));

            U(Slot.Boots, 0, 2, "Barefoot Pilgrim", "You woke without shoes. You learned to run.", (Stat.MoveSpeed, 2f), (Stat.HealthPct, 1f));
            U(Slot.Boots, 1, 6, "Jailbreak", "Out before the bell.", (Stat.MoveSpeed, 1.5f), (Stat.GoldFind, 1.5f));
            U(Slot.Boots, 2, 10, "Bone Treads", "The Abyss paves its own roads.", (Stat.Armor, 1.5f), (Stat.Health, 1.5f));
            U(Slot.Boots, 4, 18, "Striders of the Chasm", "Never look down.", (Stat.MoveSpeed, 1.5f), (Stat.CooldownReduction, 1.5f));
            U(Slot.Boots, 3, 22, "Spurs of the Deserter", "They ran from the fire. Then they came back.", (Stat.Damage, 1.5f), (Stat.MoveSpeed, 1f));
            U(Slot.Boots, 5, 30, "Marching Iron", "Left. Right. Left. Forever.", (Stat.Armor, 2f), (Stat.HealthPct, 1f));
            U(Slot.Boots, 6, 36, "Pelts of the Cinder Wolf", "The pack still hunts in them.", (Stat.AttackSpeed, 1.5f), (Stat.Lifesteal, 1f));
            U(Slot.Boots, 7, 44, "Sabatons of the Throne", "Twenty steps to the crown.", (Stat.HealthPct, 1.5f), (Stat.CooldownReduction, 1.5f));

            U(Slot.Ring, 0, 2, "Exile's Promise", "One day you will go back up.", (Stat.Damage, 1f), (Stat.Health, 1f), (Stat.CritChance, 1f));
            U(Slot.Ring, 1, 6, "Iron Vow", "Bend, never break.", (Stat.Armor, 1.5f), (Stat.HealthPct, 1f));
            U(Slot.Ring, 2, 12, "Ring of Borrowed Voices", "Put it on and someone else screams.", (Stat.ManaRegen, 2f), (Stat.CooldownReduction, 1.5f));
            U(Slot.Ring, 3, 16, "Shard of the Abyss", "A piece of the dark, worn on a finger.", (Stat.CritDamage, 2f), (Stat.CritChance, 1f));
            U(Slot.Ring, 4, 22, "Hollow Skull Band", "It hungers on your behalf.", (Stat.Lifesteal, 2f), (Stat.DamagePct, 1f));
            U(Slot.Ring, 5, 28, "Ember Oath", "Sworn on a burning tree.", (Stat.AttackSpeed, 1.5f), (Stat.DamagePct, 1.5f));
            U(Slot.Ring, 6, 36, "Thornloop", "It draws blood every time. Yours too.", (Stat.CritDamage, 2f), (Stat.Armor, 1f));
            U(Slot.Ring, 7, 44, "Signet of Etheraion", "Your father's seal. Your seal.", (Stat.MagicFind, 2f), (Stat.GoldFind, 2f));

            U(Slot.Amulet, 0, 2, "Last Light", "The fire of Lastlight, carried in glass.", (Stat.Health, 1.5f), (Stat.ManaRegen, 1.5f));
            U(Slot.Amulet, 1, 6, "Talisman of Whispers", "It hums the way out.", (Stat.CooldownReduction, 1.5f), (Stat.MoveSpeed, 1f));
            U(Slot.Amulet, 2, 10, "Fang of the Pit", "Pulled from something that is still down there.", (Stat.Damage, 1.5f), (Stat.CritChance, 1f));
            U(Slot.Amulet, 3, 14, "Tearvial", "A mother's tears, bottled.", (Stat.HealthPct, 2f), (Stat.Lifesteal, 1f));
            U(Slot.Amulet, 4, 22, "Ash Rosary", "A prayer for every burned tree.", (Stat.CooldownReduction, 2f), (Stat.ManaRegen, 1f));
            U(Slot.Amulet, 5, 28, "Crescent of the Deep", "A moon that never rose.", (Stat.CritChance, 1.5f), (Stat.CritDamage, 1.5f));
            U(Slot.Amulet, 6, 34, "Warden's Medal", "For twenty years of service at the edge of nothing.", (Stat.Armor, 2f), (Stat.HealthPct, 1f));
            U(Slot.Amulet, 7, 44, "The Law's Gaze", "It sees what you are. It does not care.", (Stat.DamagePct, 2f), (Stat.MagicFind, 1.5f));

            // ---------------------------------------------------------------- the bosses' own uniques
            Boss("1-1", Slot.Amulet, 2, "Gnawer's Maw", "A hunger that never ends.", (Stat.Lifesteal, 3f), (Stat.Health, 1.5f));
            Boss("1-2", Slot.Helmet, 2, "Murmuring Veil", "It whispers when to strike.", (Stat.CooldownReduction, 3f), (Stat.ManaRegen, 2f));
            Boss("1-3", Slot.Weapon, 3, "Echo Wyrm Fang", "Every cut is heard twice.", (Stat.CritChance, 3f), (Stat.AttackSpeed, 1.5f));
            Boss("1-4", Slot.Ring, 1, "Jailer's Keyring", "Every lock in the Abyss, and then some.", (Stat.GoldFind, 4f), (Stat.Armor, 1.5f));
            Boss("1-5", Slot.Ring, 7, "Sovereign's Stolen Eye", "It still sees what is precious.", (Stat.MagicFind, 4f), (Stat.CritDamage, 1.5f));
            Boss("2-1", Slot.Weapon, 4, "Antler of the Ashen Stag", "Still burning.", (Stat.AttackSpeed, 3f), (Stat.DamagePct, 1.5f));
            Boss("2-2", Slot.Armor, 6, "Marshal's Last Banner", "The line holds.", (Stat.HealthPct, 3f), (Stat.Armor, 1.5f));
            Boss("3-1", Slot.Gloves, 7, "Halvard's Oath", "The hands that carried you out.", (Stat.DamagePct, 2.5f), (Stat.Armor, 1.5f));
            Boss("3-2", Slot.Helmet, 6, "Seer's Blindfold", "The law sees. I need not.", (Stat.CritDamage, 3f), (Stat.CritChance, 1.5f));
            // (etheraion has no boss unique: the king drops Aurelian's Crown and nothing else, see Crown above)
        }
    }
}
