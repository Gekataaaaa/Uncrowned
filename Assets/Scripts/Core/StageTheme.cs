using UnityEngine;

namespace Uncrowned.Core
{
    /// <summary>A decoration placed along a stage: sprite path and its pivot in pixels from the top-left (null = feet).</summary>
    public readonly struct PropArt
    {
        public readonly string path;
        public readonly Vector2? pivot;
        public PropArt(string path, Vector2? pivot = null) { this.path = path; this.pivot = pivot; }
    }

    /// <summary>
    /// How a stage looks and who lives there: backdrop folder in Resources/Art/Backgrounds, props and the
    /// enemy sprites (Resources/Art/Mobs). Every stage ends in its boss's own arena (Tools/ArtGen/arenas.py):
    /// a 1_back laid per screen and one big prop near the end (the throne field).
    /// </summary>
    public class StageTheme
    {
        public const string BossArena = "Backgrounds/1-5_BossArena";
        public const string KingdomArena = "Backgrounds/3-3_ThroneRoom";

        /// <summary>Mobs that hover instead of walking.</summary>
        public static bool Flies(string look) => look is "despair_wisp" or "murmur_moth" or "watcher_sigil" or "ash_wraith" or "carrion_crow" or "echo_bat" or "lidless_eye" or "brazier_imp";

        public string folder;
        public PropArt[] groundProps;
        public PropArt ceilingProp;
        public PropArt wallProp;
        public string[] grunts;
        public string brute;
        public string boss;
        public string bossName;
        /// <summary>Boss arena layers (1_back, ground_tile) and the throne at its far end (no path = none); its lights are PrototypeBootstrap.ThroneLights.</summary>
        public string arena = BossArena;
        public PropArt throne = new("Backgrounds/Props/bone_throne");

        static readonly PropArt VioletSmall = new("Backgrounds/Props/crystal_violet_small", new Vector2(13, 16));
        static readonly PropArt VioletLarge = new("Backgrounds/Props/crystal_violet_large", new Vector2(17, 22));
        static readonly PropArt TealSmall = new("Backgrounds/Props/crystal_teal_small", new Vector2(14, 18));
        static readonly PropArt TealLarge = new("Backgrounds/Props/crystal_teal_large", new Vector2(17, 22));

        public static StageTheme For(string stageId) => stageId switch
        {
            "1-2" => new StageTheme
            {
                folder = "Backgrounds/1-2_WeepingHollows",
                groundProps = new[] { TealSmall, TealLarge, new PropArt("Backgrounds/Props/puddle", new Vector2(22, 0)) },
                wallProp = new PropArt("Backgrounds/Props/weeping_face"),
                // its own five (the user, 2026-12-14: no mob shared between biomes; Tools/ArtGen/mob_art.py)
                grunts = new[] { "weeping_sentinel", "tear_leech", "murmur_moth", "drowned_mourner" },
                brute = "mother_brood",
                boss = "mother_of_murmurs",
                bossName = "The Mother of Murmurs",
                arena = "Backgrounds/1-2_TearLake",   // her lake of tears (Tools/ArtGen/arenas.py)
                throne = default,
            },
            // Act I, the rest of the Abyss. See Docs/Act1.md.
            "1-3" => new StageTheme
            {
                folder = "Backgrounds/1-3_ChasmOfEchoes",
                groundProps = new[] { new PropArt("Backgrounds/Props/stalagmite"), new PropArt("Backgrounds/Props/echo_stone") },
                ceilingProp = new PropArt("Backgrounds/Props/hanging_rope", new Vector2(5, 0)),
                grunts = new[] { "shrieker", "echo_bat", "echo_shade", "bridge_hanged" },
                brute = "abyss_bellringer",
                boss = "echo_wyrm",
                bossName = "The Echo Wyrm",
                arena = "Backgrounds/1-3_EchoLedge",
                throne = default,
            },
            "1-4" => new StageTheme
            {
                folder = "Backgrounds/1-4_JailersDescent",
                groundProps = new[] { new PropArt("Backgrounds/Props/iron_brazier") },
                ceilingProp = new PropArt("Backgrounds/Props/hanging_keys", new Vector2(7, 0)),
                wallProp = new PropArt("Backgrounds/Props/cell_bars"),
                grunts = new[] { "turnkey", "brander", "escaped_prisoner", "brazier_imp" },
                brute = "living_cage",
                boss = "the_jailer",
                bossName = "The Jailer",
                arena = "Backgrounds/1-4_WardensHall",
                throne = new PropArt("Backgrounds/Props/cell_winch"),   // the winch that lifts every cell gate
            },
            "1-5" => new StageTheme
            {
                folder = "Backgrounds/1-5_HallOfEyes",
                groundProps = new[] { new PropArt("Backgrounds/Props/candle_skulls") },
                ceilingProp = new PropArt("Backgrounds/Props/eye_chandelier", new Vector2(15, 0)),
                wallProp = new PropArt("Backgrounds/Props/eye_wall"),
                grunts = new[] { "eye_courtier", "lidless_eye", "spine_crawler", "tear_bearer" },
                brute = "eye_hoarder",
                boss = "eyeless_sovereign",
                bossName = "The Eyeless Sovereign",
            },
            // Act II - the Burned Border. See Docs/Act2.md.
            "2-1" => new StageTheme
            {
                folder = "Backgrounds/2-1_AshenWilds",
                groundProps = new[] { new PropArt("Backgrounds/Props/charred_stump"), new PropArt("Backgrounds/Props/ember_pile") },
                wallProp = new PropArt("Backgrounds/Props/burnt_tree"),
                grunts = new[] { "cinder_wolf", "ash_wraith", "scorched_deserter", "smoulder_spore" },
                brute = "ember_treant",
                boss = "ashen_stag",
                bossName = "The Ashen Stag",
                arena = "Backgrounds/2-1_BurningGrove",
                throne = new PropArt("Backgrounds/Props/sacred_oak"),   // the dead oak hung with antlers
            },
            "2-2" => new StageTheme
            {
                folder = "Backgrounds/2-2_ShatteredMarch",
                groundProps = new[] { new PropArt("Backgrounds/Props/stake_fence"), new PropArt("Backgrounds/Props/march_banner") },
                wallProp = new PropArt("Backgrounds/Props/ruined_tower"),
                grunts = new[] { "hollow_legionnaire", "trench_rat", "carrion_crow" },
                brute = "rampart_brute",
                boss = "iron_marshal",
                bossName = "The Iron Marshal",
                arena = "Backgrounds/2-2_FortCourtyard",
                throne = new PropArt("Backgrounds/Props/wall_tower"),   // the garrison comes up out of its door
            },
            // Act III - the Kingdom of Etheraion. See Docs/Kingdom.md.
            "3-1" => new StageTheme
            {
                folder = "Backgrounds/3-1_GildedGate",
                groundProps = new[] { new PropArt("Backgrounds/Props/lamp_post"), new PropArt("Backgrounds/Props/lamp_post"), new PropArt("Backgrounds/Props/banner_post") },   // open sky: banners stand on posts
                wallProp = new PropArt("Backgrounds/Props/king_statue"),
                grunts = new[] { "royal_halberdier", "gilded_hound", "watcher_sigil" },
                brute = "bastion_knight",
                boss = "ser_halvard",
                bossName = "Ser Halvard, Captain of the Kingsguard",
                arena = "Backgrounds/3-1_GuardYard",
                throne = new PropArt("Backgrounds/Props/training_rack"),
            },
            "3-2" => new StageTheme
            {
                folder = "Backgrounds/3-2_CathedralOfTheEye",
                groundProps = new[] { new PropArt("Backgrounds/Props/candelabra") },
                ceilingProp = new PropArt("Backgrounds/Props/hanging_censer", new Vector2(8, 0)),
                grunts = new[] { "eye_zealot", "royal_halberdier", "watcher_sigil" },
                brute = "bastion_knight",
                boss = "high_seer",
                bossName = "The High Seer",
                arena = "Backgrounds/3-2_Apse",
                throne = new PropArt("Backgrounds/Props/altar_screen"),
            },
            "etheraion" => new StageTheme
            {
                folder = "Backgrounds/3-3_RoyalHalls",
                groundProps = new[] { new PropArt("Backgrounds/Props/suit_of_armor") },
                wallProp = new PropArt("Backgrounds/Props/royal_portrait"),
                grunts = new[] { "royal_halberdier", "gilded_hound", "eye_zealot", "watcher_sigil" },
                brute = "bastion_knight",
                boss = "king_aurelian",
                bossName = "King Aurelian, Your Father",
                arena = KingdomArena,
                throne = new PropArt("Backgrounds/Props/golden_throne"),
            },
            _ => new StageTheme
            {
                folder = "Backgrounds/1-1_PitOfExiles",
                groundProps = new[] { VioletSmall, VioletLarge, new PropArt("Backgrounds/Props/skull_pile") },
                ceilingProp = new PropArt("Backgrounds/Props/hanging_cage", new Vector2(12, 0)),
                grunts = new[] { "hollow_crawler", "gloomling", "chainbound_ghoul", "despair_wisp" },
                brute = "abyssal_hulk",
                boss = "grave_gnawer",
                bossName = "The Grave Gnawer",
                arena = "Backgrounds/1-1_CageGraveyard",
                throne = new PropArt("Backgrounds/Props/cage_heap"),   // where it feeds
            },
        };
    }
}
