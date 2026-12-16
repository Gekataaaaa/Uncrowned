using System.Collections.Generic;
using UnityEngine;

namespace Uncrowned.Core.Levels
{
    /// <summary>
    /// Zones whose every location has its own backdrop (its own walls and floor art) and its own scenery: big pieces
    /// that stand once in the whole game, and small things that belong to one location and lie in it a few times.
    /// Etheraion: Tools/ArtGen/halls_rooms.py, halls_scenes.py. The Pit of Exiles: pit_rooms.py, pit_scenes.py. The Weeping Hollows: hollows_rooms.py, hollows_scenes.py. The Throne of the Eyeless: eyes_rooms.py, eyes_scenes.py.
    /// </summary>
    public static class ZoneScenery
    {
        sealed class Zone
        {
            public string rooms, art;
            public System.Func<int, Piece[]> pieces;
            public System.Func<int, string[]> small;
            public System.Func<int, Color> wash;
        }

        static readonly Dictionary<string, Zone> Zones = new()
        {
            ["etheraion"] = new Zone { rooms = "Backgrounds/3-3_RoyalHalls/room", art = "Backgrounds/Scenes/Etheraion/", pieces = HallsPieces, small = HallsSmall, wash = HallsWash },
            ["1-1"] = new Zone { rooms = "Backgrounds/1-1_PitOfExiles/cave", art = "Backgrounds/Scenes/Pit/", pieces = PitPieces, small = PitSmall, wash = PitWash },
            ["1-2"] = new Zone { rooms = "Backgrounds/1-2_WeepingHollows/cave", art = "Backgrounds/Scenes/Hollows/", pieces = HollowsPieces, small = HollowsSmall, wash = HollowsWash },
            ["1-3"] = new Zone { rooms = "Backgrounds/1-3_ChasmOfEchoes/cave", art = "Backgrounds/Scenes/Chasm/", pieces = ChasmPieces, small = ChasmSmall, wash = ChasmWash },
            ["1-4"] = new Zone { rooms = "Backgrounds/1-4_JailersDescent/cave", art = "Backgrounds/Scenes/Jail/", pieces = JailPieces, small = JailSmall, wash = JailWash },
            ["2-1"] = new Zone { rooms = "Backgrounds/2-1_AshenWilds/cave", art = "Backgrounds/Scenes/Ashen/", pieces = AshenPieces, small = AshenSmall, wash = AshenWash },
            ["2-2"] = new Zone { rooms = "Backgrounds/2-2_ShatteredMarch/cave", art = "Backgrounds/Scenes/March/", pieces = MarchPieces, small = MarchSmall, wash = MarchWash },
            ["3-1"] = new Zone { rooms = "Backgrounds/3-1_GildedGate/cave", art = "Backgrounds/Scenes/Gate/", pieces = GatePieces, small = GateSmall, wash = GateWash },
            ["3-2"] = new Zone { rooms = "Backgrounds/3-2_CathedralOfTheEye/cave", art = "Backgrounds/Scenes/Cathedral/", pieces = CathedralPieces, small = CathedralSmall, wash = CathedralWash },
            ["1-5"] = new Zone { rooms = "Backgrounds/1-5_HallOfEyes/cave", art = "Backgrounds/Scenes/Eyes/", pieces = EyesPieces, small = EyesSmall, wash = EyesWash },
        };

        public static bool Has(string zone) => Zones.ContainsKey(zone);

        public static string Folder(string zone, int location) => Zones[zone].rooms + Mathf.Clamp(location, 1, 10);

        /// <summary>Art paths of the location's own big pieces that stand on the floor (the map card's picture).</summary>
        public static List<string> Standing(string zone, int location)
        {
            var list = new List<string>();
            foreach (var p in Zones[zone].pieces(Mathf.Clamp(location, 1, 10))) if (p.on == On.Floor) list.Add(Zones[zone].art + p.name);
            return list;
        }

        static string Art;   // the zone being built

        enum On { Floor, Wall, Hook }

        /// <summary>One big piece and where along the road (0..1) it would like to be. Wall: fixed to the face of a stone block. Hook: under a slab. Nothing hangs in the air.</summary>
        readonly struct Piece
        {
            public readonly string name; public readonly float at; public readonly On on;
            public Piece(string name, float at, On on = On.Floor) { this.name = name; this.at = at; this.on = on; }
        }

        static Piece F(string name, float at) => new(name, at);
        static Piece W(string name, float at) => new(name, at, On.Wall);
        static Piece H(string name, float at) => new(name, at, On.Hook);

        static Piece[] HallsPieces(int location) => location switch
        {
            1 => new[] { F("guest_desk", 0.06f), F("luggage_pile", 0.16f), F("sedan_chair", 0.38f), F("tall_clock", 0.55f), F("cloak_stand", 0.74f), F("toppled_king", 0.88f) },
            2 => new[] { F("flour_sacks", 0.07f), F("great_oven", 0.2f), F("dumbwaiter", 0.3f), F("butcher_block", 0.42f), W("pot_rack", 0.55f), F("laundry_line", 0.83f) },
            3 => new[] { F("unfinished_portrait", 0.06f), F("painters_ladder", 0.2f), F("sheeted_statue", 0.4f), W("cut_portrait", 0.52f), F("leaning_frames", 0.64f), F("horseman_statue", 0.86f) },
            4 => new[] { F("grand_piano", 0.1f), F("orchestra_chairs", 0.2f), F("harp", 0.28f), F("fallen_chandelier", 0.45f), F("glass_tower", 0.66f), F("wax_dancers", 0.85f) },
            5 => new[] { F("telescope", 0.05f), F("toy_soldiers", 0.2f), H("star_mobile", 0.42f), F("cradle", 0.44f), F("rocking_horse", 0.55f), F("toy_palace", 0.73f), F("canopy_bed", 0.9f) },
            6 => new[] { F("high_chair", 0.05f), F("banquet_table", 0.14f), F("puppet_booth", 0.34f), W("stag_trophy", 0.45f), F("great_hearth", 0.6f), F("wine_fountain", 0.86f) },
            7 => new[] { F("burst_cask", 0.05f), F("tun_stack", 0.25f), W("chained_bones", 0.36f), F("alchemy_still", 0.5f), F("open_tomb", 0.68f), F("coffin_stack", 0.9f) },
            8 => new[] { F("dice_table", 0.05f), F("bunk_beds", 0.14f), F("weapon_rack", 0.3f), F("training_dummy", 0.46f), F("war_table", 0.6f), F("kneeling_armor", 0.75f), F("ballista", 0.9f) },
            9 => new[] { F("offerings", 0.06f), F("faceless_king", 0.16f), F("broken_coach", 0.36f), W("torn_tapestry", 0.5f), F("crown_case", 0.66f), F("stone_hand", 0.88f) },
            _ => new[] { F("petitions", 0.08f), F("black_standard", 0.24f), F("heirs_chairs", 0.45f), F("lion_bones", 0.68f), F("headsmans_block", 0.9f) },
        };

        static string[] HallsSmall(int location) => location switch
        {
            1 => new[] { "potted_palm", "hat_boxes", "umbrella_stand" },
            2 => new[] { "onion_crate", "pumpkins", "broom_bucket" },
            3 => new[] { "cracked_bust", "rolled_canvases", "paint_stool" },
            4 => new[] { "masks", "toppled_chair", "bottles" },
            5 => new[] { "toy_blocks", "book_pile", "globe" },
            6 => new[] { "bread_basket", "tipped_bench", "ale_keg" },
            7 => new[] { "cellar_crates", "bone_heap", "urns" },
            8 => new[] { "boots_helm", "arrow_barrel", "grindstone" },
            9 => new[] { "marble_chunks", "wreath", "prayer_candles" },
            _ => new[] { "flag_heap", "broken_crowns", "black_candles" },
        };

        /// <summary>The room's light on its furniture: a faint wash of the colour its windows let in.</summary>
        static Color HallsWash(int location) => location switch
        {
            1 => new Color(1f, 0.88f, 0.84f),
            2 => new Color(1f, 0.9f, 0.78f),
            3 => new Color(0.92f, 1f, 0.9f),
            4 => new Color(0.95f, 0.9f, 1f),
            5 => new Color(0.86f, 0.92f, 1f),
            6 => new Color(1f, 0.86f, 0.76f),
            7 => new Color(0.82f, 0.96f, 0.96f),
            8 => new Color(0.9f, 0.94f, 1f),
            9 => new Color(1f, 0.94f, 0.82f),
            _ => new Color(1f, 0.82f, 0.78f),
        };


        // The Pit of Exiles: the fall, the broken stair, cage bridges, bone hollows, twin roads, the scree, wall row, the climb, terraces, the lair.
        static Piece[] PitPieces(int location) => location switch
        {
            1 => new[] { F("broken_lift_cage", 0.08f), F("rubbish_heap", 0.22f), W("exile_edict", 0.36f), F("first_grave", 0.5f), F("dropped_cart", 0.7f), F("torn_rope_heap", 0.88f) },
            2 => new[] { F("stone_sentry", 0.08f), F("lantern_post", 0.24f), F("stair_chunk", 0.4f), W("chain_ring", 0.55f), F("broken_balustrade", 0.72f), F("lantern_post", 0.9f) },
            3 => new[] { F("winch", 0.07f), H("hanging_cage", 0.3f), F("rope_coil_crate", 0.42f), H("cage_with_bones", 0.6f), F("fallen_cage", 0.84f) },
            4 => new[] { F("ossuary_shelf", 0.1f), F("gravedigger_spade", 0.26f), W("skull_rack", 0.42f), F("bone_cart", 0.6f), F("bone_pyramid", 0.85f) },
            5 => new[] { F("signpost", 0.06f), F("roadside_shrine", 0.22f), F("exile_tent", 0.44f), F("cookfire", 0.56f), F("water_trough", 0.8f) },
            6 => new[] { F("timber_prop", 0.08f), F("minecart", 0.24f), F("ore_pile", 0.4f), F("pick_rack", 0.6f), F("broken_wheelbarrow", 0.82f) },
            7 => new[] { W("cell_door", 0.08f), F("stocks", 0.2f), F("straw_pallet", 0.34f), W("tally_marks", 0.5f), F("shackle_post", 0.66f), F("slop_bucket", 0.86f) },
            8 => new[] { F("pulley_crane", 0.08f), F("climbing_packs", 0.24f), W("rope_ladder", 0.42f), F("fallen_climber", 0.6f), F("piton_crate", 0.84f) },
            9 => new[] { F("mushroom_bed", 0.08f), F("scarecrow", 0.24f), F("drying_rack", 0.42f), F("rain_barrel", 0.6f), F("seed_sacks", 0.78f), F("mushroom_bed", 0.92f) },
            _ => new[] { F("warning_stakes", 0.08f), F("broken_shields", 0.26f), F("gnawed_carcass", 0.46f), F("offering_altar", 0.66f), F("egg_clutch", 0.88f) },
        };

        static string[] PitSmall(int location) => location switch
        {
            1 => new[] { "lost_boot", "cracked_crate", "broken_chair" },
            2 => new[] { "stair_rubble", "toppled_urn", "dented_helm" },
            3 => new[] { "chain_coil", "cage_door", "iron_ball" },
            4 => new[] { "loose_skulls", "rib_bundle", "grave_candles" },
            5 => new[] { "bedroll", "cooking_pot", "firewood" },
            6 => new[] { "ore_chunks", "broken_pick", "lamp_oil" },
            7 => new[] { "tin_plates", "rat_bones", "straw_tufts" },
            8 => new[] { "rope_coil", "pitons", "waterskin" },
            9 => new[] { "mushroom_tufts", "clay_pots", "hoe" },
            _ => new[] { "picked_bones", "torn_banner", "broken_spear" },
        };

        static Color PitWash(int location) => location switch
        {
            1 => new Color(0.92f, 0.9f, 1f),
            3 => new Color(0.86f, 0.86f, 0.96f),
            4 => new Color(0.95f, 0.93f, 0.9f),
            5 => new Color(1f, 0.9f, 0.84f),
            9 => new Color(0.94f, 0.88f, 1f),
            10 => new Color(1f, 0.84f, 0.86f),
            _ => new Color(0.9f, 0.88f, 0.96f),
        };

        // The Weeping Hollows, caves under the Pit: weeping rock, crystal, water and what the lost brought down.
        // Shallow hollows, plank trenches, the mourners' hill, the well, the camp of the lost, the bank, weirs, the flooded
        // floor, everything the Mother has drowned, her lair.
        static Piece[] HollowsPieces(int location) => location switch
        {
            1 => new[] { F("weeping_boulder", 0.1f), F("crystal_druse", 0.28f), F("tear_pool", 0.46f), F("exile_bundle", 0.66f), F("drip_bowl", 0.86f) },
            2 => new[] { F("wet_boardwalk", 0.08f), F("stone_channel", 0.3f), F("rope_windlass", 0.54f), F("silt_bones", 0.8f) },
            3 => new[] { F("name_cairn", 0.1f), F("candle_rock", 0.3f), W("stone_ear", 0.52f), F("petrified_exile", 0.76f) },
            4 => new[] { F("sinkhole_rim", 0.1f), H("rope_bucket", 0.3f), F("coin_puddle", 0.48f), F("crystal_pillar", 0.66f), F("moss_stone", 0.86f) },
            5 => new[] { F("rag_bed", 0.08f), F("lantern_pole", 0.3f), F("pot_on_stones", 0.52f), F("tally_board", 0.76f) },
            6 => new[] { F("fallen_stalactite", 0.1f), F("reaching_skeleton", 0.34f), F("tear_mushrooms", 0.58f), F("water_mark_stone", 0.82f) },
            7 => new[] { F("stone_weir", 0.08f), W("crystal_vein", 0.3f), F("drain_grate", 0.52f), F("broken_mourner", 0.78f) },
            8 => new[] { F("crystal_islet", 0.1f), F("sunken_chest", 0.32f), F("stepping_stones", 0.56f), H("weeping_stalactite", 0.8f) },
            9 => new[] { F("lost_belongings", 0.08f), F("standing_cocoon", 0.3f), F("mirror_pool", 0.54f), F("broken_lantern", 0.78f) },
            _ => new[] { H("cocoon_cluster", 0.12f), W("web_corner", 0.3f), F("wrapped_victim", 0.48f), F("egg_clutch", 0.66f), F("mother_mirror", 0.86f) },
        };

        static string[] HollowsSmall(int location) => location switch
        {
            1 => new[] { "crystal_shards", "wet_pebbles", "snail_shells" },
            2 => new[] { "rope_knot", "plank_bits", "fish_bones" },
            3 => new[] { "tallow_stubs", "scratched_pebbles", "prayer_beads" },
            4 => new[] { "coin_scatter", "moss_tuft", "chain_bit" },
            5 => new[] { "rag_scraps", "tin_cup", "wet_firewood" },
            6 => new[] { "tear_caps", "rat_skull", "drip_puddle" },
            7 => new[] { "stone_hand", "rusty_bolts", "crystal_shards" },
            8 => new[] { "blue_pebbles", "waterskin", "worn_shoe" },
            9 => new[] { "threaded_hat", "flask", "rag_scraps" },
            _ => new[] { "silk_strands", "husk", "tiny_eggs" },
        };

        static Color HollowsWash(int location) => location switch
        {
            3 => new Color(0.92f, 0.92f, 0.96f),
            5 => new Color(0.96f, 0.92f, 0.86f),
            10 => new Color(0.88f, 0.92f, 0.96f),
            _ => new Color(0.86f, 0.94f, 0.96f),
        };

        // The Chasm of Echoes, a ledge road over the deep: bridge crews' anchors and planks, climbers' signs, the bat roost,
        // what fell off the spans, the fallen tower, the shriekers' islands, the wyrm's road, the ring at the ledge's end.
        static Piece[] ChasmPieces(int location) => location switch
        {
            1 => new[] { F("bridge_anchor", 0.08f), F("plank_pile", 0.3f), F("echo_stone", 0.52f), F("marker_post", 0.76f) },
            2 => new[] { F("snapped_anchor", 0.1f), F("bone_chimes", 0.32f), F("rolled_bridge", 0.54f), F("stalagmite_ring", 0.8f) },
            3 => new[] { F("bridge_stub", 0.08f), F("climbers_pack", 0.3f), F("echo_horn", 0.54f), F("split_echo_stone", 0.78f) },
            4 => new[] { F("chalk_slab", 0.1f), F("signal_bell", 0.32f), F("fallen_ladder", 0.56f), F("rope_coils", 0.8f) },
            5 => new[] { H("roost_stalactite", 0.12f), F("guano_heap", 0.34f), F("hollow_rock", 0.56f), F("dropped_torch", 0.8f) },
            6 => new[] { F("bridge_wreck", 0.08f), F("split_barrel", 0.3f), F("stalagmite_cluster", 0.54f), F("fallen_bones", 0.8f) },
            7 => new[] { F("tower_chunk", 0.1f), F("watch_bell", 0.34f), F("rubble_arch", 0.58f), F("stair_stones", 0.82f) },
            8 => new[] { F("shrieker_nest", 0.1f), F("clawed_boulder", 0.32f), F("gnawed_rope", 0.56f), F("bone_totem", 0.68f) },
            9 => new[] { F("shed_skin", 0.08f), F("scored_rock", 0.32f), F("scale_pile", 0.56f), F("crushed_post", 0.8f) },
            _ => new[] { F("ring_of_stones", 0.12f), F("prey_bones", 0.36f), F("last_lamp", 0.6f), F("broken_horn", 0.84f) },
        };

        static string[] ChasmSmall(int location) => location switch
        {
            1 => new[] { "plank_ends", "rope_scrap", "pebble_cairn" },
            2 => new[] { "iron_spikes", "bone_bits", "ringing_pebbles" },
            3 => new[] { "frayed_knot", "tin_lamp", "echo_shards" },
            4 => new[] { "chalk_stub", "rung_bits", "iron_spikes" },
            5 => new[] { "bat_bones", "guano_spots", "soot_mark" },
            6 => new[] { "splinters", "barrel_hoop", "lost_glove" },
            7 => new[] { "tower_rubble", "arrow_head", "slate_shards" },
            8 => new[] { "rag_tatters", "gnawed_bone", "teeth" },
            9 => new[] { "loose_scales", "wyrm_tooth", "splinters" },
            _ => new[] { "echo_shards", "lamp_oil", "gnawed_bone" },
        };

        static Color ChasmWash(int location) => location switch
        {
            5 => new Color(0.86f, 0.86f, 0.94f),
            10 => new Color(0.9f, 0.94f, 1f),
            _ => new Color(0.9f, 0.92f, 1f),
        };

        // The Jailer's Descent, a prison cut into the Abyss wall: block A, the gallery, the stair well, the gaol break, the
        // pits, the tower of cells, the long hall, two rows of cells, the whole prison, the last row before the Warden.
        static Piece[] JailPieces(int location) => location switch
        {
            1 => new[] { F("standing_brazier", 0.08f), F("turnkey_desk", 0.28f), W("key_board", 0.5f), F("floor_grate", 0.74f) },
            2 => new[] { F("soup_cauldron", 0.1f), F("fallen_walkway", 0.34f), F("ration_cart", 0.6f) },
            3 => new[] { F("landing_post", 0.1f), F("broken_banister", 0.36f), F("spear_rack", 0.62f) },
            4 => new[] { F("battered_door", 0.08f), F("escape_hole", 0.3f), H("knotted_sheets", 0.52f), F("overturned_table", 0.76f) },
            5 => new[] { F("lowering_hook", 0.1f), F("bone_bucket", 0.36f), W("whip_hook", 0.62f) },
            6 => new[] { F("gibbet", 0.1f), F("chain_winch", 0.38f), F("branding_irons", 0.66f) },
            7 => new[] { F("guards_table", 0.1f), F("jailers_chair", 0.38f), F("weapon_rack", 0.66f) },
            8 => new[] { F("plank_bunks", 0.1f), F("chained_skeleton", 0.38f), F("rat_nest", 0.66f) },
            9 => new[] { W("great_keyring", 0.08f), F("great_lock", 0.3f), F("warden_lectern", 0.54f), F("chain_pile", 0.78f) },
            _ => new[] { H("chain_curtain", 0.12f), F("great_brazier", 0.36f), F("shackle_ring", 0.6f), F("keyed_bones", 0.84f) },
        };

        static string[] JailSmall(int location) => location switch
        {
            1 => new[] { "iron_bowl", "dropped_key", "coal_lumps" },
            2 => new[] { "bread_crust", "tin_spoon", "iron_bowl" },
            3 => new[] { "candle_end", "dropped_key", "rubble_bits" },
            4 => new[] { "broken_cuff", "rubble_bits", "rag_strip" },
            5 => new[] { "rat_bones_small", "leather_strap", "chain_links" },
            6 => new[] { "coal_lumps", "ash_heap", "chain_links" },
            7 => new[] { "tankard", "dice", "candle_end" },
            8 => new[] { "straw_wisps", "chamber_pot", "rat_bones_small" },
            9 => new[] { "ink_pot", "ledger_pages", "broken_cuff" },
            _ => new[] { "ash_heap", "chain_links", "dropped_key" },
        };

        static Color JailWash(int location) => location switch
        {
            6 => new Color(1f, 0.88f, 0.84f),
            10 => new Color(1f, 0.86f, 0.82f),
            _ => new Color(0.96f, 0.9f, 0.9f),
        };

        // The Throne of the Eyeless, the hall grown out of the rock up to the Sovereign: the threshold, the gallery of
        // watchers, the spine colonnade, the chandeliers, the courtiers' antechamber, the vats, the ossuary, the rib
        // passage, the processional, the last hall before the throne.
        static Piece[] EyesPieces(int location) => location switch
        {
            1 => new[] { F("flesh_boulder", 0.1f), F("blinded_statue", 0.36f), F("eye_basket", 0.62f) },
            2 => new[] { F("jar_shelf", 0.1f), F("gouging_chair", 0.38f), F("specimen_table", 0.64f) },
            3 => new[] { F("fallen_vertebrae", 0.1f), F("skull_candelabra", 0.38f), F("mask_rack", 0.66f) },
            4 => new[] { F("chandelier_winch", 0.1f), H("eye_lantern", 0.4f), F("eye_cage", 0.66f) },
            5 => new[] { F("tray_sideboard", 0.1f), F("kneeling_husk", 0.38f), F("mask_pedestal", 0.66f) },
            6 => new[] { F("eye_vat", 0.12f), F("sorting_trough", 0.4f), F("brine_barrels", 0.68f) },
            7 => new[] { F("skull_altar", 0.1f), F("wax_mound", 0.38f), F("skull_niches", 0.64f) },
            8 => new[] { F("beast_ribcage", 0.2f), F("heart_shrine", 0.5f), F("vein_pillar", 0.76f) },
            9 => new[] { F("eye_banner", 0.1f), F("eye_censer", 0.38f), F("offering_cloth", 0.66f) },
            _ => new[] { F("gouged_crowns", 0.12f), F("sovereign_footstool", 0.4f), F("blindfold_heap", 0.68f) },
        };

        static string[] EyesSmall(int location) => location switch
        {
            1 => new[] { "loose_eye", "flesh_lump", "bone_shard" },
            2 => new[] { "broken_jar", "brass_tongs", "loose_eye" },
            3 => new[] { "skull_candle", "rib_bit", "wax_stub" },
            4 => new[] { "eye_pair", "wax_drips", "bone_shard" },
            5 => new[] { "dropped_tray", "mask_shard", "eye_pair" },
            6 => new[] { "broken_jar", "flesh_lump", "loose_eye" },
            7 => new[] { "skull_small", "wax_stub", "wax_drips" },
            8 => new[] { "rib_bit", "finger_bones", "flesh_lump" },
            9 => new[] { "teeth", "wax_stub", "eye_pair" },
            _ => new[] { "blindfold", "skull_small", "finger_bones" },
        };

        static Color EyesWash(int location) => location switch
        {
            10 => new Color(1f, 0.86f, 0.9f),
            _ => new Color(0.96f, 0.9f, 0.94f),
        };

        // The Ashen Wilds, the border forest the king had burnt: the lip of the Abyss, the woodcutters' clearing, the
        // hunters' wood, the firebreak, the deserters' camp, the wayside shrine, the animals' wood, the wardens' post,
        // where it still burns, the edge of the Burning Grove.
        static Piece[] AshenPieces(int location) => location switch
        {
            1 => new[] { F("charred_signpost", 0.1f), F("torch_barrel", 0.36f), F("burnt_cart", 0.62f) },
            2 => new[] { F("burnt_woodpile", 0.1f), F("axe_in_stump", 0.38f), F("sawhorse", 0.64f) },
            3 => new[] { F("hide_rack", 0.1f), F("hunter_blind", 0.38f), F("iron_trap", 0.66f) },
            4 => new[] { F("felled_trunk", 0.14f), F("pitch_cauldron", 0.42f), F("firebreak_stakes", 0.7f) },
            5 => new[] { F("lean_to", 0.1f), F("cold_campfire", 0.38f), F("dropped_shield", 0.64f) },
            6 => new[] { F("forest_shrine", 0.1f), F("offering_stones", 0.38f), F("scorched_bucket_well", 0.66f) },
            7 => new[] { F("stag_bones", 0.1f), F("fox_den", 0.38f), F("hollow_hive", 0.66f) },
            8 => new[] { F("burnt_watchtower", 0.14f), F("arrow_bundle", 0.44f), F("ash_buried_helm", 0.7f) },
            9 => new[] { F("burning_stump", 0.1f), F("ember_log", 0.38f), F("collapsed_tree", 0.66f) },
            _ => new[] { F("shed_antler", 0.12f), F("ring_of_cinders", 0.4f), F("cinder_heap", 0.68f) },
        };

        static string[] AshenSmall(int location) => location switch
        {
            1 => new[] { "ash_pile", "charred_twig", "ember_coals" },
            2 => new[] { "charred_twig", "pinecone_burnt", "rusted_buckle" },
            3 => new[] { "small_bones", "singed_feather", "broken_arrow" },
            4 => new[] { "ember_coals", "pinecone_burnt", "ash_pile" },
            5 => new[] { "burnt_rag", "cracked_flask", "rusted_buckle" },
            6 => new[] { "soot_rock", "scorched_leaves", "ash_pile" },
            7 => new[] { "small_bones", "singed_feather", "scorched_leaves" },
            8 => new[] { "broken_arrow", "horseshoe", "soot_rock" },
            9 => new[] { "ember_coals", "charred_twig", "soot_rock" },
            _ => new[] { "ash_pile", "ember_coals", "small_bones" },
        };

        static Color AshenWash(int location) => location switch
        {
            9 => new Color(1f, 0.88f, 0.82f),
            10 => new Color(1f, 0.86f, 0.8f),
            _ => new Color(0.95f, 0.9f, 0.9f),
        };

        // The Shattered March, the dead border at dusk: the marker, the trenches, the palisade, the siege line, the
        // dead garrison's camp, the wardens' graves, the crow fields, the fort's approach, the walls, the last fort.
        static Piece[] MarchPieces(int location) => location switch
        {
            1 => new[] { F("border_marker", 0.1f), F("propped_sentry", 0.36f), F("horse_skeleton", 0.62f) },
            2 => new[] { F("gabion_row", 0.1f), F("trench_ladder", 0.38f), F("spade_heap", 0.64f) },
            3 => new[] { F("stake_bundle", 0.1f), F("spiked_barricade", 0.38f), F("broken_palisade_gate", 0.66f) },
            4 => new[] { F("trebuchet_wreck", 0.14f), F("stone_shot_pile", 0.42f), F("siege_ladder", 0.7f) },
            5 => new[] { F("ghost_campfire", 0.1f), F("torn_tent", 0.38f), F("shield_stack", 0.66f) },
            6 => new[] { F("sword_graves", 0.1f), F("helm_cairn", 0.38f), F("fallen_bearer", 0.66f) },
            7 => new[] { F("crow_stump", 0.1f), F("barded_horse", 0.38f), F("picked_armour", 0.66f) },
            8 => new[] { F("fallen_portcullis", 0.12f), F("drawbridge_wreck", 0.4f), F("murder_stones", 0.68f) },
            9 => new[] { F("rampart_chunk", 0.12f), F("wall_stair", 0.4f), F("ghost_brazier", 0.68f) },
            _ => new[] { F("march_banner", 0.12f), F("war_drum", 0.4f), F("spear_line", 0.68f) },
        };

        static string[] MarchSmall(int location) => location switch
        {
            1 => new[] { "arrowheads", "crow_feathers", "old_boot" },
            2 => new[] { "ration_tin", "broken_spear", "rat_bones" },
            3 => new[] { "broken_spear", "arrowheads", "torn_pennant" },
            4 => new[] { "sling_stones", "dented_helm", "arrowheads" },
            5 => new[] { "ration_tin", "shield_boss", "torn_pennant" },
            6 => new[] { "grave_flowers", "dented_helm", "lost_gauntlet" },
            7 => new[] { "crow_feathers", "rat_bones", "mail_scrap" },
            8 => new[] { "sling_stones", "shield_boss", "old_boot" },
            9 => new[] { "mail_scrap", "lost_gauntlet", "arrowheads" },
            _ => new[] { "torn_pennant", "broken_spear", "crow_feathers" },
        };

        static Color MarchWash(int location) => location switch
        {
            10 => new Color(1f, 0.92f, 0.9f),
            _ => new Color(0.95f, 0.92f, 0.96f),
        };

        // The Gilded Gate, dawn at the walls of Etheraion: the road and its toll, the inspection of eyes, the market, the
        // gilding of the king's image, the guard and its hounds, the proclamations, the wall-works, the old postern, the
        // barracks yard, the captain's ground.
        static Piece[] GatePieces(int location) => location switch
        {
            1 => new[] { F("toll_booth", 0.1f), F("pilgrim_handcart", 0.36f), F("eye_waystone", 0.62f) },
            2 => new[] { F("inspection_desk", 0.1f), F("eye_chart", 0.38f), F("confiscation_chest", 0.64f) },
            3 => new[] { F("shuttered_stall", 0.1f), F("lily_cart", 0.38f), F("eye_fountain", 0.66f) },
            4 => new[] { F("gilding_scaffold", 0.14f), F("marble_blocks", 0.42f), F("sculptors_bench", 0.7f) },
            5 => new[] { F("sentry_box", 0.1f), F("hound_kennel", 0.38f), F("feeding_trough", 0.66f) },
            6 => new[] { F("proclamation_pillar", 0.1f), F("herald_stand", 0.38f), F("torn_notices", 0.66f) },
            7 => new[] { F("wall_crane", 0.14f), F("mortar_tub", 0.42f), F("stone_pallet", 0.7f) },
            8 => new[] { F("postern_door", 0.12f), F("mounting_block", 0.4f), F("hitching_rail", 0.68f) },
            9 => new[] { F("polishing_bench", 0.1f), F("boots_row", 0.38f), F("wash_trough", 0.66f) },
            _ => new[] { F("oath_stone", 0.12f), F("shield_rack", 0.4f), F("gate_lion", 0.68f) },
        };

        static string[] GateSmall(int location) => location switch
        {
            1 => new[] { "toll_token", "apple", "bread_loaf" },
            2 => new[] { "glass_eye", "quill", "dropped_seal" },
            3 => new[] { "lily_petals", "apple", "eye_coin" },
            4 => new[] { "chisel_chips", "gold_leaf", "chisel_chips" },
            5 => new[] { "hound_bone", "azure_ribbon", "eye_coin" },
            6 => new[] { "notice_scrap", "dropped_seal", "quill" },
            7 => new[] { "chisel_chips", "bread_loaf", "toll_token" },
            8 => new[] { "lily_petals", "azure_ribbon", "glass_eye" },
            9 => new[] { "bread_loaf", "azure_ribbon", "eye_coin" },
            _ => new[] { "gold_leaf", "lily_petals", "notice_scrap" },
        };

        static Color GateWash(int location) => new Color(1f, 0.95f, 0.9f);

        // The Cathedral of the Eye by day: the narthex, the nave, the chapel of the saints, the confessionals, the zealots'
        // vestry, the choir, the baptistery, the hall of the law, the crypt stair, the high altar.
        static Piece[] CathedralPieces(int location) => location switch
        {
            1 => new[] { F("holy_water_font", 0.1f), F("alms_box", 0.36f), F("eye_icon", 0.62f) },
            2 => new[] { F("toppled_pews", 0.12f), F("kneeler_row", 0.4f), F("hymn_books", 0.66f) },
            3 => new[] { F("blindfold_saint", 0.1f), F("reliquary", 0.38f), F("chapel_kneeler", 0.64f) },
            4 => new[] { F("confessional", 0.12f), F("sin_ledger", 0.4f), F("penitent_candle", 0.66f) },
            5 => new[] { F("censer_rack", 0.1f), F("incense_sacks", 0.38f), F("fallen_thurible", 0.66f) },
            6 => new[] { F("choir_stalls", 0.12f), F("organ_console", 0.42f), F("music_stand", 0.7f) },
            7 => new[] { F("font_of_seeing", 0.14f), F("infant_register", 0.42f), F("swaddling_cloths", 0.68f) },
            8 => new[] { F("tablets_of_law", 0.1f), F("judgement_bench", 0.38f), F("sealed_scrolls", 0.66f) },
            9 => new[] { F("tomb_effigy", 0.12f), F("funeral_bier", 0.4f), F("crypt_gate", 0.68f) },
            _ => new[] { F("altar_candlestick", 0.1f), F("great_altar", 0.4f), F("offering_plate", 0.7f) },
        };

        static string[] CathedralSmall(int location) => location switch
        {
            1 => new[] { "offering_coin", "prayer_card", "lily_stems" },
            2 => new[] { "hymn_page", "kneeler_cushion", "candle_stub" },
            3 => new[] { "eye_beads", "candle_stub", "prayer_card" },
            4 => new[] { "wax_seal", "hymn_page", "eye_beads" },
            5 => new[] { "incense_cone", "spilled_ash", "gold_thread" },
            6 => new[] { "hymn_page", "candle_stub", "gold_thread" },
            7 => new[] { "lily_stems", "gold_thread", "offering_coin" },
            8 => new[] { "wax_seal", "hymn_page", "glass_shards" },
            9 => new[] { "candle_stub", "glass_shards", "spilled_ash" },
            _ => new[] { "offering_coin", "lily_stems", "incense_cone" },
        };

        static Color CathedralWash(int location) => new Color(0.96f, 0.94f, 1f);

        public static void Build(Transform level, LocationLayout layout, string zone, int location, float roadStart, float roadEnd)
        {
            var z = Zones[zone];
            Art = z.art;
            location = Mathf.Clamp(location, 1, 10);
            var wash = z.wash(location);
            var taken = new List<(float a, float b)>();
            float x0 = Mathf.Max(roadStart, 5f), x1 = roadEnd - 4f;
            float At(float k) => Mathf.Lerp(x0, x1, k);

            foreach (var p in z.pieces(location))
            {
                var s = ArtKit.Sprite(Art + p.name);
                if (s == null) continue;
                float half = s.rect.width / ArtKit.PPU / 2f, tall = s.rect.height / ArtKit.PPU;
                if (p.on == On.Wall)
                {
                    if (Face(layout, At(p.at), half, tall) is Vector2 on) { Place(level, p.name, on, -11, wash); continue; }
                    // No wall here (only steps and terraces, which are walked on): it stands on the floor, on a post or an easel.
                    var st = ArtKit.Sprite(Art + p.name + "_stand", false);
                    if (st != null && Spot(layout, taken, At(p.at), st.rect.width / ArtKit.PPU / 2f, st.rect.height / ArtKit.PPU, x0, x1, 0.8f, true) is Vector2 floor)
                        Place(level, p.name + "_stand", floor, -24, wash);
                    continue;
                }
                if (p.on == On.Hook)
                {
                    HangUnder(level, layout, p.name, At(p.at), half, tall, wash);
                    continue;
                }
                if (Spot(layout, taken, At(p.at), half, tall, x0, x1, 0.8f) is Vector2 pos) Place(level, p.name, pos, -24, wash);
            }

            // Small things: each three or four times, at uneven steps, one kind never twice running.
            var small = z.small(location);
            var rng = new System.Random(location * 101);
            int n = 0;
            for (float x = x0 + 6f + (float)rng.NextDouble() * 10f; x < x1 && n < 11; x += 13f + (float)rng.NextDouble() * 18f, n++)
            {
                string name = small[(n * 2 + location) % 3];
                var s = ArtKit.Sprite(Art + name);
                if (s == null || Spot(layout, taken, x, s.rect.width / ArtKit.PPU / 2f, s.rect.height / ArtKit.PPU, x0, x1, 0.3f) is not Vector2 pos) continue;
                Place(level, name, pos, -22, wash).flipX = rng.Next(2) == 0;
            }
        }

        /// <summary>
        /// Where a picture's foot goes on a wall: a stone block that rises above the hero's head (3.4 and more) with open floor
        /// in front of at least one side, not a step or a terrace that is walked on. Hung from just under its top band,
        /// on the open side, clear of slabs in front.
        /// </summary>
        const float UnderBand = 0.85f, WallH = 3.4f;   // the top band of a block (cloth and trim) is ~13 px

        static Vector2? Face(LocationLayout L, float want, float half, float tall)
        {
            Vector2? best = null;
            float bestCost = float.MaxValue;
            foreach (var b in L.blocks)
            {
                if (b.kind != BlockKind.Solid || b.x1 - b.x0 < half * 2f + 0.5f) continue;
                float baseY = L.FloorAt((b.x0 + b.x1) / 2f);
                bool openL = b.y - Top(L, b.x0 - 0.3f, true) >= 3f, openR = b.y - Top(L, b.x1 + 0.3f, true) >= 3f;
                if (b.y - baseY < WallH || !openL && !openR) continue;
                for (float x = b.x0 + half + 0.25f; x <= b.x1 - half - 0.25f + 0.01f; x += 0.5f)
                {
                    float floor = Mathf.Max(L.FloorAt(x - half), L.FloorAt(x + half));
                    float room = b.y - floor - tall;
                    if (room < 0.7f) continue;   // a hand at least between its foot and the floor
                    float side = openL && openR ? (b.x0 + b.x1) / 2f : openL ? b.x0 : b.x1;
                    float cost = Mathf.Abs(x - want) + Mathf.Abs(x - side) * 2f;
                    foreach (var o in L.blocks)
                        if (o.kind != BlockKind.Ceiling && (o.x0 != b.x0 || o.y != b.y) && x + half > o.x0 && x - half < o.x1 && o.y > floor && (o.kind != BlockKind.Platform || o.y < b.y)) cost += 60f;
                    if (cost >= bestCost) continue;
                    bestCost = cost;
                    best = new Vector2(x, b.y - Mathf.Min(UnderBand, room - 0.1f) - tall);   // hung from just under the block's top band
                }
            }
            return best;
        }

        /// <summary>Hangs a thing from the underside of the nearest slab high enough to walk under it; it swings a little.</summary>
        static void HangUnder(Transform level, LocationLayout L, string name, float want, float half, float tall, Color wash)
        {
            Block? best = null;
            foreach (var b in L.blocks)
                if (b.kind == BlockKind.Platform && b.x1 - b.x0 > half * 2f + 0.4f && b.y - L.FloorAt((b.x0 + b.x1) / 2f) > tall + 2f
                    && (best is not Block o || Mathf.Abs((b.x0 + b.x1) / 2f - want) < Mathf.Abs((o.x0 + o.x1) / 2f - want))) best = b;
            if (best is not Block slab) return;
            var top = new Vector2((slab.x0 + slab.x1) / 2f, slab.y - 8f / ArtKit.PPU);
            var hook = new GameObject("Hook " + name).transform;
            hook.SetParent(level, false);
            hook.position = top;
            var sr = Place(hook, name, top - new Vector2(0, tall), -13, wash);
            sr.transform.position = top - new Vector2(0, tall);
            var sw = hook.gameObject.AddComponent<Sway>();
            sw.degrees = 3f; sw.speed = 0.7f;
        }

        /// <summary>The free place nearest to `want`: level ground or the top of a ledge, clear of everything put down before, preferably with no slab across it.</summary>
        static Vector2? Spot(LocationLayout L, List<(float a, float b)> taken, float want, float half, float tall, float x0, float x1, float gap, bool low = false)
        {
            Vector2? best = null;
            float bestCost = 40f;
            for (int i = 0; i < 240; i++)
            {
                float d = (i + 1) / 2 * 0.25f;
                float x = want + (i % 2 == 0 ? d : -d);
                if (d >= bestCost) break;
                if (x - half < x0 || x + half > x1) continue;
                bool hit = false;
                foreach (var (a, b) in taken) hit |= x + half + gap > a && x - half - gap < b;
                if (hit) continue;
                float y = Top(L, x);
                // Level ground under all of it and a little past both ends: a step's collider ramps 0.3-0.6 before its edge, and
                // a 0.4 stride that never looked at the far end let small things stand over that ramp, hanging off the step.
                const float Clear = 0.7f;
                for (float q = -half - Clear; q < half + Clear + 0.1f && !hit; q += 0.2f) hit = !Mathf.Approximately(Top(L, x + Mathf.Min(q, half + Clear)), y);
                if (hit) continue;
                float cost = d + (low && y > L.FloorAt(x) + 0.1f ? 14f : 0f);   // a tall thing on a post: down on the floor, not up a terrace into the wall's hangings
                foreach (var b in L.blocks)
                {
                    if (x + half < b.x0 || x - half > b.x1) continue;
                    if (b.kind == BlockKind.Ceiling && b.y < y + tall + 1f) cost += 100f;
                    if (b.kind == BlockKind.Platform && b.y > y && b.y - 0.6f < y + tall + ArtKit.RoadDepth) cost += 18f;
                }
                if (cost < bestCost) { bestCost = cost; best = new Vector2(x, y + ArtKit.FarEdge); }
            }
            if (best is Vector2 v) taken.Add((v.x - half, v.x + half));
            return best;
        }

        /// <summary>The height one would stand at: the ground or the ledge over it. A false wall counts as a step nothing fits across.</summary>
        static float Top(LocationLayout L, float x, bool slabs = false)
        {
            float y = L.FloorAt(x);
            foreach (var b in L.blocks)
                if ((b.kind is BlockKind.Solid or BlockKind.FalseWall || slabs && b.kind == BlockKind.Platform) && x >= b.x0 && x < b.x1) y = Mathf.Max(y, b.y);
            return y;
        }

        /// <summary>Every piece and small thing 1.3x darker than its art (the user's call): scenery sits behind the play, not on it.</summary>
        static readonly Color Dim = new(1f / 1.3f, 1f / 1.3f, 1f / 1.3f, 1f);

        static SpriteRenderer Place(Transform level, string name, Vector2 foot, int order, Color wash)
        {
            var sr = ArtKit.Place(level, Art + name, foot, order);
            if (order is -24 or -22) Grounding.Track(sr.transform, foot, ArtKit.FarEdge + 0.01f);   // set into the far edge of the road, not hanging over its dark kerb
            float k = order == -11 || name.EndsWith("_stand") ? 0.82f : name is "great_oven" or "great_hearth" ? 0.72f : Depth.Prop;
            Depth.Push(sr, k);
            sr.color *= wash * Dim;
            Live(level, sr, name);
            return sr;
        }

        /// <summary>What burns, bubbles, drips or rocks.</summary>
        static void Live(Transform level, SpriteRenderer sr, string name)
        {
            var b = sr.bounds;
            Vector2 P(float u, float v) => new(b.min.x + b.size.x * u, b.min.y + b.size.y * v);
            var fire = new Color(1f, 0.62f, 0.3f);
            var candle = new Color(1f, 0.76f, 0.45f);
            switch (name)
            {
                case "great_oven":
                    Ambience.FireLight(level, P(0.5f, 0.18f), fire, 5f, 1.1f);
                    Ambience.SparksAt(level, P(0.5f, 0.2f), new Color(1f, 0.65f, 0.25f));
                    Ambience.Smoke(level, P(0.5f, 1f), new Color(0.3f, 0.28f, 0.3f, 0.28f));
                    break;
                case "great_hearth":
                    Ambience.FireLight(level, P(0.5f, 0.2f), fire, 5.5f, 1.2f);
                    Ambience.SparksAt(level, P(0.5f, 0.22f), new Color(1f, 0.65f, 0.25f));
                    break;
                case "guest_desk": Ambience.FireLight(level, P(0.87f, 0.95f), candle, 2.2f, 0.5f); break;
                case "grand_piano": Ambience.FireLight(level, P(0.42f, 0.6f), candle, 2.4f, 0.5f); break;
                case "fallen_chandelier":
                    Ambience.FireLight(level, P(0.22f, 0.4f), candle, 2f, 0.45f);
                    Ambience.FireLight(level, P(0.82f, 0.4f), candle, 2f, 0.45f);
                    break;
                case "banquet_table":
                    Ambience.FireLight(level, P(0.56f, 1f), candle, 3f, 0.6f);
                    break;
                case "coffin_stack": Ambience.FireLight(level, P(0.65f, 0.98f), candle, 2f, 0.45f); break;
                case "offerings":
                case "prayer_candles":
                case "cellar_crates": Ambience.FireLight(level, P(0.45f, 0.85f), candle, 2f, 0.45f); break;
                case "black_candles": Ambience.FireLight(level, P(0.5f, 0.95f), new Color(1f, 0.42f, 0.3f), 2.2f, 0.5f); break;
                case "alchemy_still":
                    Ambience.Pulse(level, P(0.68f, 0.5f), new Color(0.5f, 1f, 0.5f), 2.6f, 0.6f, 1.6f);
                    Ambience.Smoke(level, P(0.66f, 0.8f), new Color(0.4f, 0.6f, 0.4f, 0.18f));
                    break;
                case "cut_portrait_stand": Ambience.FireLight(level, P(0.5f, 0.75f), new Color(1f, 0.8f, 0.55f), 2.2f, 0.45f); break;   // a lamp left by the easel: it reads apart from the pictures on the wall
                case "crown_case": Ambience.Pulse(level, P(0.5f, 0.6f), new Color(1f, 0.88f, 0.5f), 2.2f, 0.4f, 0.7f); break;
                case "wine_fountain": sr.gameObject.AddComponent<Drip>().Init(new Color(0.6f, 0.12f, 0.22f)); break;
                case "burst_cask": sr.gameObject.AddComponent<Drip>().Init(new Color(0.5f, 0.1f, 0.2f)); break;
                case "lantern_post": Ambience.FireLight(level, P(0.75f, 0.8f), fire, 3f, 0.7f); break;
                case "lantern_pole": Ambience.FireLight(level, P(0.7f, 0.85f), fire, 2.8f, 0.6f); break;
                case "standing_brazier":
                case "branding_irons": Ambience.FireLight(level, P(0.5f, 0.75f), fire, 2.8f, 0.7f); break;
                case "great_brazier": Ambience.FireLight(level, P(0.5f, 0.7f), fire, 3.6f, 0.8f); break;
                case "landing_post": Ambience.FireLight(level, P(0.82f, 0.8f), fire, 2.4f, 0.55f); break;
                case "turnkey_desk":
                case "guards_table":
                case "candle_end": Ambience.FireLight(level, P(0.8f, 0.85f), candle, 1.8f, 0.4f); break;
                case "skull_candelabra": Ambience.FireLight(level, P(0.5f, 0.85f), candle, 3f, 0.6f); break;
                case "skull_altar": Ambience.FireLight(level, P(0.5f, 0.85f), candle, 2.6f, 0.55f); break;
                case "wax_mound":
                case "specimen_table":
                case "skull_candle":
                case "wax_stub": Ambience.FireLight(level, P(0.6f, 0.9f), candle, 1.8f, 0.4f); break;
                case "eye_lantern":
                case "eye_cage": Ambience.Pulse(level, P(0.5f, 0.6f), new Color(1f, 0.25f, 0.35f), 1.8f, 0.35f, 0.6f); break;
                case "burning_stump": Ambience.FireLight(level, P(0.5f, 0.75f), fire, 3.2f, 0.8f); break;
                case "ember_log":
                case "cinder_heap":
                case "collapsed_tree": Ambience.FireLight(level, P(0.45f, 0.5f), new Color(1f, 0.45f, 0.25f), 2.2f, 0.45f); break;
                case "ring_of_cinders":
                case "shed_antler": Ambience.Pulse(level, P(0.5f, 0.5f), new Color(1f, 0.5f, 0.25f), 2.4f, 0.4f, 0.8f); break;
                case "ember_coals": Ambience.FireLight(level, P(0.5f, 0.5f), new Color(1f, 0.45f, 0.25f), 1.2f, 0.3f); break;
                case "ghost_campfire":
                case "ghost_brazier": Ambience.Pulse(level, P(0.5f, 0.7f), new Color(0.62f, 0.9f, 0.95f), 2.8f, 0.55f, 0.7f); break;
                case "inspection_desk": Ambience.FireLight(level, P(0.9f, 0.75f), candle, 2f, 0.45f); break;
                case "penitent_candle": Ambience.FireLight(level, P(0.5f, 0.95f), candle, 2f, 0.45f); break;
                case "altar_candlestick": Ambience.FireLight(level, P(0.5f, 0.97f), candle, 2.6f, 0.55f); break;
                case "great_altar":
                case "funeral_bier": Ambience.FireLight(level, P(0.5f, 0.7f), candle, 3f, 0.55f); break;
                case "reliquary":
                case "font_of_seeing": Ambience.Pulse(level, P(0.5f, 0.6f), new Color(1f, 0.92f, 0.6f), 2.2f, 0.35f, 0.5f); break;
                case "last_lamp": Ambience.FireLight(level, P(0.75f, 0.55f), fire, 2.6f, 0.6f); break;
                case "echo_stone":
                case "split_echo_stone":
                case "ring_of_stones": Ambience.Pulse(level, P(0.5f, 0.6f), new Color(0.4f, 0.85f, 0.95f), 2.4f, 0.35f, 0.5f); break;
                case "candle_rock":
                case "tallow_stubs": Ambience.FireLight(level, P(0.5f, 0.7f), candle, 2f, 0.45f); break;
                case "cookfire":
                    Ambience.FireLight(level, P(0.47f, 0.15f), fire, 4f, 1f);
                    Ambience.SparksAt(level, P(0.47f, 0.15f), new Color(1f, 0.65f, 0.25f));
                    Ambience.Smoke(level, P(0.5f, 0.6f), new Color(0.3f, 0.28f, 0.3f, 0.25f));
                    break;
                case "roadside_shrine":
                case "offering_altar":
                case "grave_candles": Ambience.FireLight(level, P(0.5f, 0.6f), candle, 2.2f, 0.5f); break;
                case "timber_prop": Ambience.FireLight(level, P(0.5f, 0.82f), candle, 2.6f, 0.55f); break;
                case "ore_pile":
                case "minecart": Ambience.Pulse(level, P(0.5f, 0.7f), new Color(0.7f, 0.45f, 1f), 2.2f, 0.4f, 1.1f); break;
                case "mushroom_bed":
                case "drying_rack": Ambience.Pulse(level, P(0.5f, 0.6f), new Color(0.75f, 0.55f, 1f), 2.6f, 0.4f, 0.6f); break;
                case "rocking_horse":
                    var sway = sr.gameObject.AddComponent<Sway>();   // pivot at its feet: it rocks
                    sway.degrees = 3.5f; sway.speed = 1.3f; sway.windFactor = 0f;
                    break;
            }
        }
    }

    /// <summary>Drops falling from a picture now and then.</summary>
    public class Drip : MonoBehaviour
    {
        Color color;
        Bounds b;
        float t;

        public void Init(Color c) { color = c; b = GetComponent<SpriteRenderer>().bounds; }

        void Update()
        {
            if ((t -= Time.deltaTime) > 0f || !Ambience.NearView(transform.position)) return;
            t = Random.Range(0.12f, 0.5f);
            Spark.Emit(new Vector2(Random.Range(b.min.x + b.size.x * 0.25f, b.max.x - b.size.x * 0.25f), b.min.y + b.size.y * 0.4f), new Vector2(0, -0.2f), color, 0.6f, 5f);
        }
    }
}
