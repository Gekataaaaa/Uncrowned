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
            ["scorched_deserter"] = 0,
            ["ember_treant"] = 0,
            ["hollow_legionnaire"] = 0,
            ["carrion_crow"] = 8,
            ["trench_rat"] = 0,
            ["rampart_brute"] = 0,
            ["royal_halberdier"] = 0,
            ["eye_zealot"] = 0,
            ["gilded_hound"] = 0,
            ["watcher_sigil"] = 8,
            ["bastion_knight"] = 0,
        };
    }
}
