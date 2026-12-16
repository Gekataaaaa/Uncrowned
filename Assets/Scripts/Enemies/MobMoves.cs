using System.Collections.Generic;

namespace Uncrowned.Enemies
{
    /// <summary>
    /// The redrawn mobs' own attacks (frames from Tools/ArtGen/mob_art.py), beside the plain wind-up and hit every mob
    /// has (Enemy, playing BossAnimator.Strike): a second attack used from a distance, and extra hits of a swing that
    /// strikes more than once. Played by Enemy.
    /// </summary>
    public static class MobMoves
    {
        public enum Kind
        {
            /// <summary>A spring at the hero: the body flies to him in `air` seconds, the hit lands with it.</summary>
            Leap,
            /// <summary>A long-reach strike from where it stands (a chain, a spear): hits if the hero is within `max`.</summary>
            Reach,
            /// <summary>A flyer's swoop: it drops straight at the hero in `air` seconds, hits on contact, flies back up.</summary>
            Dive,
            /// <summary>Both fists into the floor: hits whoever is next to it and sends a low wave along the floor
            /// each way (BossWave with the mob's fx frames), jumped or rolled through.</summary>
            Quake,
            /// <summary>A missile flying level at the hero's head (BossWave with the mob's fx frames): too high to
            /// jump, dodged by a roll.</summary>
            Shot,
            /// <summary>A flyer's dust cloud sinking onto the hero (MobCloud), hurting him while he stays in it.</summary>
            Cloud,
            /// <summary>A flyer's volley of three balls flying at the hero in a wave (FlyerShot.WavyVolley).</summary>
            WavyShot,
            /// <summary>A scream from where it stands: a ring of sound (MobRing) out to `max`; the hero inside is
            /// hurt for half and rooted for a moment (HeroStatus.Root).</summary>
            Scream,
            /// <summary>A flyer's pass: it shoots in a straight line through the hero and out beyond him in `air`
            /// seconds, biting as it passes.</summary>
            Swoop,
            /// <summary>A noose thrown from where it stands (MobLasso): catches the hero within `max` and hauls him in to
            /// its reach; dodged by a roll.</summary>
            Lasso,
            /// <summary>Something thrown on an arc onto where the hero stands (MobLob): hurts if it lands on him.</summary>
            Lob,
            /// <summary>A dive along the floor through the hero and 1.5 units past him in `air` seconds: hits him once
            /// if he is on the ground as it passes (jumped over).</summary>
            Charge,
            /// <summary>A flyer's spill: coals thrown from where it hangs onto the floor round the hero (MobCoals),
            /// burning there a while.</summary>
            Coals,
            /// <summary>A cage dropped from above onto the hero (MobCageDrop), told by its growing shadow: hurts and
            /// shuts him in for a moment.</summary>
            CageDrop,
            /// <summary>Eyes tipped off a platter rolling along the floor at the hero one after another (MobRoll):
            /// each hurts once if it rolls into him on the ground (jumped over).</summary>
            Roll,
            /// <summary>A flyer's gaze: a ring flying straight at the hero (MobGaze); hurts and slows him (rolled
            /// through).</summary>
            Gaze,
            /// <summary>Acid tears flung in an arc onto the floor where the hero stands (MobPuddle): hurt once if they
            /// land on him, then the puddle slows him while he stands in it.</summary>
            Splash,
            /// <summary>A gaze beam (MobBeam) from the great eye to the floor, swept along it away from the mob out to
            /// `max` in `air` seconds: hits once, rolled through.</summary>
            Beam,
            /// <summary>A breath of hot ash (MobCloud.Puff): the cloud rolls out ahead of the mob and hangs there, hurting
            /// the hero while he stays in it.</summary>
            Puff,
            /// <summary>Roots out of the ground under the hero (MobRoots): the floor cracks where he stands, a moment later
            /// they burst up and hurt whoever is still there.</summary>
            Roots,
        }

        public class Move
        {
            public string anim;       // its animation (hold frames looped through the wind-up)
            public string name;       // what the death screen calls it
            public Kind kind;
            public float min, max;    // used when the hero is this far away (units, sideways)
            public float cooldown;    // seconds before it can be used again
            public float windup;      // the telegraph, seconds
            public float air;         // Leap, Dive, Swoop: seconds in the air
            public bool slow;         // Scream: slows the hero instead of rooting him
            public float push;        // Scream: shoves the hero away at this speed instead of rooting him
            public bool fireTrail;    // Charge: leaves a strip of fire on the floor behind it (MobFireTrail); Lob: bursts into flames where it lands
            public float burn;        // Reach, Swoop: sets the hero on fire for this many seconds when it hits
        }

        static readonly Dictionary<string, Move[]> Table = new()
        {
            // Pounce: from 2.2-5 units it crouches 0.55 s, springs and comes down on the hero with its claws.
            ["gloomling"] = new[] { new Move { anim = "leap", name = "Pounce", kind = Kind.Leap, min = 2.2f, max = 5f, cooldown = 3.5f, windup = 0.55f, air = 0.35f } },
            // Chain Lash: from 1.8-3.2 units the chain cracks straight out at the hero after a 0.6 s draw-back.
            // Dive: from 2.5-6 units it rears up 0.5 s and drops on the hero.
            ["despair_wisp"] = new[] { new Move { anim = "dive", name = "Dive", kind = Kind.Dive, min = 2.5f, max = 6f, cooldown = 4f, windup = 0.5f, air = 0.3f } },
            // Quake: at any range up to 7 units, both fists raised 0.9 s, then two waves of stone along the floor.
            ["abyssal_hulk"] = new[] { new Move { anim = "quake", name = "Quake", kind = Kind.Quake, min = 0f, max = 7f, cooldown = 6f, windup = 0.9f } },
            // Tear of Light: from 3-9 units it bows its head 0.45 s and throws a tear of light at the hero's head.
            ["weeping_sentinel"] = new[] { new Move { anim = "tear", name = "Tear of Light", kind = Kind.Shot, min = 3f, max = 9f, cooldown = 4f, windup = 0.45f } },
            // Puddle Spring: from 2-4.5 units it slips into a puddle 0.6 s and springs out at the hero.
            ["tear_leech"] = new[] { new Move { anim = "leap", name = "Puddle Spring", kind = Kind.Leap, min = 2f, max = 4.5f, cooldown = 3.5f, windup = 0.6f, air = 0.35f } },
            // Dive: from 2.5-6 units the moth rears up 0.5 s and drops on the hero, wings swept back.
            // Murmur Moth (its own attacks, not the flyers' plain volley): a Wavy Volley from 3.5-10 units, a Pollen
            // Cloud from 0.5-5; its close attack is the Wing Gust (Strike + Shove).
            ["murmur_moth"] = new[]
            {
                new Move { anim = "volley", name = "Wavy Volley", kind = Kind.WavyShot, min = 3.5f, max = 10f, cooldown = 3f, windup = 0.35f },
                new Move { anim = "cloud", name = "Pollen Cloud", kind = Kind.Cloud, min = 0.5f, max = 5f, cooldown = 4f, windup = 0.5f },
            },
            // Wail: up to 6 units she throws her head back 0.7 s and screams: a ring of sound runs out along the floor
            // each way (the Quake's waves with her fx), jumped.
            ["drowned_mourner"] = new[] { new Move { anim = "wail", name = "Wail", kind = Kind.Quake, min = 0f, max = 6f, cooldown = 5f, windup = 0.7f } },
            // Pounce: from 2.5-6 units the Mother's brood sinks low 0.7 s and springs onto the hero.
            ["mother_brood"] = new[] { new Move { anim = "leap", name = "Pounce", kind = Kind.Leap, min = 2.5f, max = 6f, cooldown = 4.5f, windup = 0.7f, air = 0.45f } },
            // Stunning Scream: up to 3.5 units it throws its head back 0.6 s and screams; the hero is rooted 0.6 s.
            ["shrieker"] = new[] { new Move { anim = "scream", name = "Stunning Scream", kind = Kind.Scream, min = 0f, max = 3.5f, cooldown = 5f, windup = 0.6f } },
            // Echo Bat (no plain volley, no dive): a Swoop Bite from 2-6 units, an Echo Screech up to 4 that slows.
            ["echo_bat"] = new[]
            {
                new Move { anim = "swoop", name = "Swoop Bite", kind = Kind.Swoop, min = 2f, max = 6f, cooldown = 3.5f, windup = 0.5f, air = 0.45f },
                new Move { anim = "screech", name = "Echo Screech", kind = Kind.Scream, min = 0f, max = 4f, cooldown = 5f, windup = 0.5f, slow = true },
            },
            // Living Cage (heavy): its plain swing is the Cage Slam (reach 2.4); from 1.5-7 units it raises an arm 0.8 s,
            // the prisoner screaming, and Drops a cage on the hero: a growing shadow, then the cage shuts him in 1.2 s.
            ["living_cage"] = new[] { new Move { anim = "drop", name = "Falling Cage", kind = Kind.CageDrop, min = 1.5f, max = 7f, cooldown = 6f, windup = 0.8f } },
            // Brazier Imp (no plain volley): its plain swing is the Brazier Bash; up to 6 units it tips the brazier 0.6 s
            // and Spills the coals onto the floor round the hero, where they burn 3 s.
            ["brazier_imp"] = new[] { new Move { anim = "spill", name = "Spilled Coals", kind = Kind.Coals, min = 0f, max = 6f, cooldown = 5f, windup = 0.6f } },
            // Escaped Prisoner: its plain swing is the Shackle Flail, twice; from 2-5 units it crouches 0.6 s and dives
            // along the floor through the hero.
            ["escaped_prisoner"] = new[] { new Move { anim = "lunge", name = "Shackle Dive", kind = Kind.Charge, min = 2f, max = 5f, cooldown = 4.5f, windup = 0.6f, air = 0.32f } },
            // Brander: its plain swing is the Iron Thrust (reach 1.8); from 0.5-2.2 units it raises the white-hot iron 0.8 s
            // and Brands the hero: a blow that sets him burning for 3 s.
            ["brander"] = new[] { new Move { anim = "brand", name = "Brand", kind = Kind.Reach, min = 0.5f, max = 2.2f, cooldown = 6f, windup = 0.8f, burn = 3f } },
            // Turnkey: its plain swing is the Cudgel; from 2.5-6 units it draws back a bundle of keys 0.6 s and throws it
            // in an arc onto where the hero stands.
            ["turnkey"] = new[] { new Move { anim = "throw", name = "Thrown Keys", kind = Kind.Lob, min = 2.5f, max = 6f, cooldown = 4.5f, windup = 0.6f } },
            // Abyss Bellringer (heavy): its plain swing is the Bell Slam; up to 4.5 units it lifts and shakes the bell 0.9 s
            // and Tolls: a ring of sound hurts the hero for half and shoves him away.
            ["abyss_bellringer"] = new[] { new Move { anim = "toll", name = "Toll", kind = Kind.Scream, min = 0f, max = 4.5f, cooldown = 6f, windup = 0.9f, push = 14f } },
            // Bridge Hanged: its plain swing is the Rope Lash (reach 2.2); from 2.8-5.5 units it twirls a noose over its
            // head 0.7 s and throws the Lasso, hauling the hero in.
            ["bridge_hanged"] = new[] { new Move { anim = "lasso", name = "Lasso", kind = Kind.Lasso, min = 2.8f, max = 5.5f, cooldown = 5f, windup = 0.7f } },
            // Eye Courtier: its plain swing is the Platter Swipe; from 2-7 units every eye of its mask opens wide 0.6 s and
            // it tips the platter: three eyes roll along the floor at the hero, jumped over.
            ["eye_courtier"] = new[] { new Move { anim = "offer", name = "Rolling Eyes", kind = Kind.Roll, min = 2f, max = 7f, cooldown = 5f, windup = 0.6f } },
            // Lidless Eye (no plain volley): its plain swing is the Ram; from 2-8 units its pupil opens wide 0.5 s and
            // its Stare flies at the hero as a ring that slows him.
            ["lidless_eye"] = new[] { new Move { anim = "stare", name = "Stare", kind = Kind.Gaze, min = 2f, max = 8f, cooldown = 3.5f, windup = 0.5f, slow = true } },
            // Spine Crawler: its plain swing is the Tail Lash (reach 1.8); from 2-5.5 units it curls into a wheel 0.6 s and
            // Rolls along the floor through the hero, jumped over.
            ["spine_crawler"] = new[] { new Move { anim = "roll", name = "Spine Wheel", kind = Kind.Charge, min = 2f, max = 5.5f, cooldown = 4.5f, windup = 0.6f, air = 0.36f } },
            // Tear Bearer: its plain swing is the Basin Bash; from 1.6-5.5 units it swings the basin back 0.6 s and flings
            // the acid tears in an arc onto the floor; the puddle slows the hero for 3 s.
            ["tear_bearer"] = new[] { new Move { anim = "splash", name = "Acid Tears", kind = Kind.Splash, min = 1.6f, max = 5.5f, cooldown = 5f, windup = 0.6f } },
            // Eye Hoarder (heavy): its plain swing is the Palm Slam (reach 2); up to 7 units every eye on its hide opens
            // 0.9 s and the great one's beam sweeps along the floor for 1 s.
            ["eye_hoarder"] = new[] { new Move { anim = "gaze", name = "Sweeping Gaze", kind = Kind.Beam, min = 0f, max = 7f, cooldown = 6f, windup = 0.9f, air = 1f } },
            // Cinder Wolf: its plain swing is the Bite; from 2-5.5 units it crouches 0.55 s, its tail flaring, and Dashes
            // through the hero and 3 units on (jumped over), leaving a strip of fire that burns 2 s.
            ["cinder_wolf"] = new[] { new Move { anim = "dash", name = "Burning Dash", kind = Kind.Charge, min = 2f, max = 5.5f, cooldown = 5f, windup = 0.55f, air = 0.42f, fireTrail = true } },
            // Ash Wraith (no plain volley): its plain swing is the Ashen Touch; from 2-6 units it rears back 0.55 s, its hem
            // blazing up, and streams through the hero: he burns 3 s, and sparks rain from its path (MobSparks).
            ["ash_wraith"] = new[] { new Move { anim = "pass", name = "Cinder Pass", kind = Kind.Swoop, min = 2f, max = 6f, cooldown = 4.5f, windup = 0.55f, air = 0.45f, burn = 3f } },
            // Scorched Deserter: its plain swing is the Broken Blade, twice; from 2.5-6 units it lights a flask of oil on its
            // own hem 0.6 s and throws it in an arc: it bursts into a patch of fire that burns 2 s.
            ["scorched_deserter"] = new[] { new Move { anim = "throw", name = "Burning Flask", kind = Kind.Lob, min = 2.5f, max = 6f, cooldown = 5f, windup = 0.6f, fireTrail = true } },
            // Smouldering Sporeling: its plain swing is the Cap Butt; up to 2.8 units it swells up 0.6 s and breathes out a
            // cloud of hot ash. Dead, it swells for a second and bursts (MobBurst): run.
            ["smoulder_spore"] = new[] { new Move { anim = "puff", name = "Ash Breath", kind = Kind.Puff, min = 0f, max = 2.8f, cooldown = 6f, windup = 0.6f } },
            // Ember Treant (heavy): its plain swing is the Branch Sweep (reach 2.2); from 1.5-8 units it pushes its hands into
            // the ground 0.8 s and its Roots burst up where the hero stands, the floor cracking 0.6 s before.
            ["ember_treant"] = new[] { new Move { anim = "roots", name = "Burning Roots", kind = Kind.Roots, min = 1.5f, max = 8f, cooldown = 6f, windup = 0.8f } },
            ["chainbound_ghoul"] = new[] { new Move { anim = "lash", name = "Chain Lash", kind = Kind.Reach, min = 1.8f, max = 3.2f, cooldown = 3f, windup = 0.6f } },
        };

        /// <summary>Seconds after the first hit of the plain swing when it hits again (the Gloomling's second paw).</summary>
        static readonly Dictionary<string, float[]> Extra = new()
        {
            ["gloomling"] = new[] { 0.18f },
            ["escaped_prisoner"] = new[] { 0.25f },
            ["scorched_deserter"] = new[] { 0.22f },
        };

        /// <summary>Mobs whose plain swing reaches further than a grunt's (the Sentinel's spear).</summary>
        static readonly Dictionary<string, float> Reaches = new()
        {
            ["weeping_sentinel"] = 2f,
            ["bridge_hanged"] = 2.2f,
            ["brander"] = 1.8f,
            ["living_cage"] = 2.4f,
            ["spine_crawler"] = 1.8f,
            ["eye_hoarder"] = 2f,
            ["ember_treant"] = 2.2f,
        };

        /// <summary>What the death screen calls a mob's plain swing; "Strike" for the rest.</summary>
        static readonly Dictionary<string, string> Swings = new()
        {
            ["weeping_sentinel"] = "Spear Thrust", ["murmur_moth"] = "Wing Gust", ["living_cage"] = "Cage Slam",
            ["brazier_imp"] = "Brazier Bash", ["escaped_prisoner"] = "Shackle Flail", ["brander"] = "Iron Thrust",
            ["turnkey"] = "Cudgel", ["abyss_bellringer"] = "Bell Slam", ["bridge_hanged"] = "Rope Lash",
            ["eye_courtier"] = "Platter Swipe", ["lidless_eye"] = "Ram", ["spine_crawler"] = "Tail Lash",
            ["tear_bearer"] = "Basin Bash", ["cinder_wolf"] = "Bite", ["ember_treant"] = "Branch Sweep", ["smoulder_spore"] = "Cap Butt", ["scorched_deserter"] = "Broken Blade", ["ash_wraith"] = "Ashen Touch", ["eye_hoarder"] = "Palm Slam",
            ["hollow_legionnaire"] = "Buckler Bash", ["trench_rat"] = "Gnaw", ["carrion_crow"] = "Peck", ["rampart_brute"] = "Gate Slam",
            ["royal_halberdier"] = "Halberd Sweep", ["eye_zealot"] = "Censer Swing", ["gilded_hound"] = "Golden Bite",
            ["watcher_sigil"] = "Seal Ram", ["bastion_knight"] = "Shield Bash",
        };
        public static string SwingOf(string look) => look != null && Swings.TryGetValue(look, out var s) ? s : "Strike";

        /// <summary>What kind of move `name` is for this mob, null for a plain swing (DodgeTips).</summary>
        public static Kind? KindOf(string look, string name)
        {
            if (look != null && Table.TryGetValue(look, out var moves))
                foreach (var m in moves) if (m.name == name) return m.kind;
            return null;
        }

        /// <summary>The animation of the move called `name`, null for a plain swing (the death screen).</summary>
        public static string AnimOf(string look, string name)
        {
            if (look != null && Table.TryGetValue(look, out var moves))
                foreach (var m in moves) if (m.name == name) return m.anim;
            return null;
        }

        /// <summary>"weeping_sentinel" as the player reads it.</summary>
        public static string NameOf(string look) => look == "mother_brood" ? "Mother's Brood"
            : System.Globalization.CultureInfo.InvariantCulture.TextInfo.ToTitleCase(look.Replace('_', ' '));

        /// <summary>Mobs whose body bursts after death (MobBurst).</summary>
        public static bool Bursts(string look) => look == "smoulder_spore";

        /// <summary>Flyers that do not spit the plain FlyerShot volley (they have their own).</summary>
        public static bool NoPlainVolley(string look) => look is "murmur_moth" or "echo_bat" or "brazier_imp" or "lidless_eye" or "ash_wraith";

        /// <summary>Mobs whose plain swing is echoed 0.5 s later by a faint copy of them where they struck (MobEcho):
        /// the anim it replays.</summary>
        public static string EchoOf(string look) => look == "echo_shade" ? "claw" : null;

        /// <summary>Hit-and-run flyers: while their moves cool down they hang this far from the hero (units), then come
        /// in again; 0 = close in as usual. The Echo Bat swoops through him and waits out of reach.</summary>
        public static float KeepAway(string look) => look == "echo_bat" ? 3.5f : 0f;

        /// <summary>How hard a mob's plain swing shoves the hero back (units per second at the start), 0 = not at all.</summary>
        public static float ShoveOf(string look) => look == "murmur_moth" ? 7f : 0f;

        public static float? ReachOf(string look) => look != null && Reaches.TryGetValue(look, out var r) ? r : null;

        public static Move[] For(string look) => look != null && Table.TryGetValue(look, out var m) ? m : null;
        public static float[] ExtraHits(string look) => look != null && Extra.TryGetValue(look, out var h) ? h : null;
    }
}
