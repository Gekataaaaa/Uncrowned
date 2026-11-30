// Written by Tools/ArtGen/mob_attacks.py - do not edit by hand.
using System.Collections.Generic;

namespace Uncrowned.Enemies
{
    /// <summary>Mobs with attack frames in Resources/Art/Mobs/Attacks/<mob>/<mob>_attack1..4
    /// (windup, strike, impact, recover), and how many px of each frame hang below the feet.</summary>
    public static class MobAttackFrames
    {
        public static readonly Dictionary<string, int> BelowFeet = new()
        {
            ["weeping_sentinel"] = 0,
            ["chainbound_ghoul"] = 0,
            ["despair_wisp"] = 6,
            ["gloomling"] = 0,
            ["hollow_crawler"] = 0,
            ["abyssal_hulk"] = 0,
            ["the_jailer"] = 0,
            ["grave_gnawer"] = 0,
            ["mother_of_murmurs"] = 0,
            ["echo_wyrm"] = 0,
            ["echo_bat"] = 8,
            ["shrieker"] = 0,
            ["turnkey"] = 4,
            ["eye_courtier"] = 0,
            ["lidless_eye"] = 8,
            ["cinder_wolf"] = 0,
            ["ash_wraith"] = 8,
            ["scorched_deserter"] = 0,
            ["ember_treant"] = 0,
            ["ashen_stag"] = 0,
            ["hollow_legionnaire"] = 0,
            ["carrion_crow"] = 8,
            ["trench_rat"] = 0,
            ["rampart_brute"] = 0,
            ["iron_marshal"] = 3,
            ["royal_halberdier"] = 0,
            ["eye_zealot"] = 0,
            ["gilded_hound"] = 0,
            ["watcher_sigil"] = 8,
            ["bastion_knight"] = 0,
            ["ser_halvard"] = 0,
            ["high_seer"] = 0,
        };
    }
}
