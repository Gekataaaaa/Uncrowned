using System.Collections.Generic;
using static Uncrowned.Enemies.MobMoves;

namespace Uncrowned.Enemies
{
    /// <summary>
    /// How to get away from the blow that killed him, one line on the death screen. Monsters' moves go by their kind,
    /// bosses' by name (names are unique among bosses). The lines follow the hit tests in Enemy, MobFx, BossMoves and
    /// KingBoss: change one and the other goes with it. A roll clears everything that is not a lasting fire or poison.
    /// </summary>
    public static class DodgeTips
    {
        static readonly Dictionary<Kind, string> Mobs = new()
        {
            [Kind.Leap] = "Roll as it springs: it comes down where you stand",
            [Kind.Dive] = "Roll as it drops on you",
            [Kind.Reach] = "Back off as it winds up, or roll through the blow",
            [Kind.Quake] = "Jump the waves running along the floor",
            [Kind.Shot] = "It flies at head height: roll under it, do not jump",
            [Kind.Cloud] = "Walk out of the cloud, it hurts all the while",
            [Kind.WavyShot] = "Roll through the volley, or fight it up close",
            [Kind.Scream] = "Keep away as it draws breath, or roll as it screams",
            [Kind.Swoop] = "Roll as it shoots through you",
            [Kind.Lasso] = "Roll as the noose flies",
            [Kind.Lob] = "Step off the shadow growing on the floor",
            [Kind.Charge] = "Jump over it as it rushes along the floor",
            [Kind.Coals] = "Step off the burning floor",
            [Kind.CageDrop] = "Step off the shadow growing on the floor",
            [Kind.Roll] = "Jump over the eyes rolling along the floor",
            [Kind.Gaze] = "Roll through the ring as it reaches you",
            [Kind.Splash] = "Step aside as the tears fly, keep out of the puddle",
            [Kind.Beam] = "Roll through the beam as it sweeps the floor",
            [Kind.Puff] = "Step back out of the ash",
            [Kind.Roots] = "Step off the cracks glowing in the floor",
        };

        static readonly Dictionary<string, string> Named = new()
        {
            // anyone's
            ["Burning"] = "Fire goes on after the blow: keep a potion for it",
            ["Poison"] = "Poison goes on after the blow: keep a potion for it",
            ["Thorns"] = "Thorns return your own blows: mind your health as you strike",
            ["Death Blast"] = "Get away from its body: it blows up a second later",
            ["Spore Burst"] = "Get away from its body: it bursts a second later",
            ["Volley"] = "Roll through the volley, or fight it up close",
            ["Ash Cloud"] = "Step back out of the ash",
            // 1-1 .. 1-5
            ["Bone Spit"] = "Step off the shadows growing on the floor",
            ["Burrow"] = "Run once the mound stops under you",
            ["Gnawing Maw"] = "Run against the pull, or roll as the maw shuts",
            ["Grave Quake"] = "Jump as it strikes the floor",
            ["Weeping Rain"] = "Step out of the circles on the floor",
            ["Silk Snare"] = "The web is too tall to jump: roll through it",
            ["Leg Flurry"] = "She strikes twice: back off and stay back",
            ["Embrace of Sorrow"] = "Jump or back off as she opens her arms",
            ["Call the Lost"] = "Cut down what she calls before going for her",
            ["Sound Lance"] = "Jump over the ring of sound",
            ["Cave-in"] = "Keep moving: the rocks fall where you have stood",
            ["Coil Strike"] = "An echo strikes the same spot a second later: stay out",
            ["Deafening Shriek"] = "Jump as it shrieks, or get out of its reach",
            ["Hook and Chain"] = "The hook is too high to jump: roll through it",
            ["Falling Grates"] = "Stand in the gaps between the shadows",
            ["Hook Flail"] = "The hook goes round twice: get out of its reach",
            ["Shackle Quake"] = "Jump as he strikes the floor",
            ["Release the Prisoners"] = "Cut down the prisoners before going for him",
            ["Stolen Gaze"] = "Step out of the circles on the floor",
            ["Gaze of the Blind"] = "Step out of the circles on the floor",
            ["Grasp of the Blind"] = "Jump or back off as he reaches for you",
            ["Crown of Whispers"] = "Get out of the circle around him",
            ["Open Eyes"] = "Cut down the eyes before going for him",
            // 2-1, 2-2
            ["Antler Charge"] = "Roll through him, and keep off the fire he leaves",
            ["Falling Embers"] = "Step off the shadows growing on the floor",
            ["Antler Toss"] = "Back off as he lowers his head",
            ["Ash Stomp"] = "Jump as he strikes the floor",
            ["Garrison Volley"] = "Step off the shadows growing on the floor",
            ["Cavalry Charge"] = "Roll through him as he charges",
            ["Banner Lunge"] = "Jump the lunge, or get behind him",
            ["Planted Standard"] = "Jump as the standard strikes the floor",
            ["Form Ranks"] = "Cut down his soldiers before going for him",
            // 3-1, 3-2
            ["Oathbound Lunge"] = "Roll through him as he lunges",
            ["Kingsguard Sweep"] = "Jump over the blade of light",
            ["Executioner's Arc"] = "A long wind-up: back off, or get behind him",
            ["Guard Stance"] = "Do not strike his guard: wait, or get behind him",
            ["Stained Glass Storm"] = "Step out of the circles on the floor",
            ["Prophecy"] = "It strikes where you were heading: turn back",
            ["Radiant Halo"] = "Get out of the circle around him",
            ["Blink"] = "He casts again as soon as he appears: be ready to roll",
            ["Visions"] = "Cut down the visions before going for him",
            // the king
            ["Mirror Dome"] = "The dome returns every blow: do not strike until it falls",
            ["Sceptre Smash"] = "Get behind him as he raises the sceptre",
            ["Royal Edict"] = "Step off the eye that opens on the floor",
            ["Crimson Sweep"] = "The wave flies high: roll through it",
            ["Charge"] = "Roll through him as he charges",
            // a boss without moves of its own (BossMoves.KitOf)
            ["Quake"] = "Jump as it strikes the floor",
            ["Rush"] = "Roll through it as it charges",
            ["Downpour"] = "Step off the shadows growing on the floor",
        };

        /// <summary>The line for this blow; a plain swing if the move is not known.</summary>
        public static string For(string look, string move, bool boss)
        {
            if (!boss && KindOf(look, move) is { } kind && Mobs.TryGetValue(kind, out var tip)) return tip;
            if (move != null && Named.TryGetValue(move, out tip)) return tip;
            return boss ? "It strikes only ahead: get behind it as it winds up" : "Back off as it winds up, or roll through the blow";
        }
    }
}
