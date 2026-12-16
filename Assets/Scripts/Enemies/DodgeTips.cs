using System.Collections.Generic;
using static Uncrowned.Enemies.MobMoves;

namespace Uncrowned.Enemies
{
    /// <summary>
    /// How to get away from the blow that killed him: the way the hero acts it out on the death screen (UI/DodgeScene)
    /// and the words for it in its tip. Monsters' moves go by their kind,
    /// bosses' by name (names are unique among bosses). The lines follow the hit tests in Enemy, MobFx, BossMoves and
    /// KingBoss: change one and the other goes with it. A roll clears everything that is not a lasting fire or poison.
    /// </summary>
    public static class DodgeTips
    {
        const string Jump = "jump", Roll = "roll", Away = "away", Behind = "behind", Hold = "hold", Minions = "minions", Potion = "potion";

        static readonly Dictionary<Kind, (string picture, string words)> Mobs = new()
        {
            [Kind.Leap] = (Roll, "Roll as it springs: it comes down where you stand"),
            [Kind.Dive] = (Roll, "Roll as it drops on you"),
            [Kind.Reach] = (Behind, "It strikes only ahead: back off or get behind it"),
            [Kind.Quake] = (Jump, "Jump the waves running along the floor"),
            [Kind.Shot] = (Roll, "It flies at head height: roll under it, do not jump"),
            [Kind.Cloud] = (Away, "Walk out of the cloud, it hurts all the while"),
            [Kind.WavyShot] = (Roll, "Roll through the volley, or fight it up close"),
            [Kind.Scream] = (Roll, "Keep away as it draws breath, or roll as it screams"),
            [Kind.Swoop] = (Roll, "Roll as it shoots through you"),
            [Kind.Lasso] = (Roll, "Roll as the noose flies"),
            [Kind.Lob] = (Away, "Step off the shadow growing on the floor"),
            [Kind.Charge] = (Jump, "Jump over it as it rushes along the floor"),
            [Kind.Coals] = (Away, "Step off the burning floor"),
            [Kind.CageDrop] = (Away, "Step off the shadow growing on the floor"),
            [Kind.Roll] = (Jump, "Jump over the eyes rolling along the floor"),
            [Kind.Gaze] = (Roll, "Roll through the ring as it reaches you"),
            [Kind.Splash] = (Away, "Step aside as the tears fly, keep out of the puddle"),
            [Kind.Beam] = (Roll, "Roll through the beam as it sweeps the floor"),
            [Kind.Puff] = (Away, "Step back out of the ash"),
            [Kind.Roots] = (Away, "Step off the cracks glowing in the floor"),
        };

        static readonly Dictionary<string, (string picture, string words)> Named = new()
        {
            // anyone's
            ["Burning"] = (Potion, "Fire goes on after the blow: keep a potion for it"),
            ["Poison"] = (Potion, "Poison goes on after the blow: keep a potion for it"),
            ["Thorns"] = (Hold, "Thorns return your own blows: mind your health as you strike"),
            ["Death Blast"] = (Away, "Get away from its body: it blows up a second later"),
            ["Spore Burst"] = (Away, "Get away from its body: it bursts a second later"),
            ["Volley"] = (Roll, "Roll through the volley, or fight it up close"),
            ["Ash Cloud"] = (Away, "Step back out of the ash"),
            // 1-1 .. 1-5
            ["Bone Spit"] = (Away, "Step off the shadows growing on the floor"),
            ["Burrow"] = (Away, "Run once the mound stops under you"),
            ["Gnawing Maw"] = (Roll, "Run against the pull, or roll as the maw shuts"),
            ["Grave Quake"] = (Jump, "Jump as it strikes the floor"),
            ["Weeping Rain"] = (Away, "Step out of the circles on the floor"),
            ["Silk Snare"] = (Roll, "The web is too tall to jump: roll through it"),
            ["Leg Flurry"] = (Away, "She strikes twice: back off and stay back"),
            ["Embrace of Sorrow"] = (Jump, "Jump or back off as she opens her arms"),
            ["Call the Lost"] = (Minions, "Cut down what she calls before going for her"),
            ["Sound Lance"] = (Jump, "Jump over the ring of sound"),
            ["Cave-in"] = (Away, "Keep moving: the rocks fall where you have stood"),
            ["Coil Strike"] = (Away, "An echo strikes the same spot a second later: stay out"),
            ["Deafening Shriek"] = (Jump, "Jump as it shrieks, or get out of its reach"),
            ["Hook and Chain"] = (Roll, "The hook is too high to jump: roll through it"),
            ["Falling Grates"] = (Away, "Stand in the gaps between the shadows"),
            ["Hook Flail"] = (Away, "The hook goes round twice: get out of its reach"),
            ["Shackle Quake"] = (Jump, "Jump as he strikes the floor"),
            ["Release the Prisoners"] = (Minions, "Cut down the prisoners before going for him"),
            ["Stolen Gaze"] = (Away, "Step out of the circles on the floor"),
            ["Gaze of the Blind"] = (Away, "Step out of the circles on the floor"),
            ["Grasp of the Blind"] = (Jump, "Jump or back off as he reaches for you"),
            ["Crown of Whispers"] = (Away, "Get out of the circle around him"),
            ["Open Eyes"] = (Minions, "Cut down the eyes before going for him"),
            // 2-1, 2-2
            ["Antler Charge"] = (Roll, "Roll through him, and keep off the fire he leaves"),
            ["Falling Embers"] = (Away, "Step off the shadows growing on the floor"),
            ["Antler Toss"] = (Away, "Back off as he lowers his head"),
            ["Ash Stomp"] = (Jump, "Jump as he strikes the floor"),
            ["Garrison Volley"] = (Away, "Step off the shadows growing on the floor"),
            ["Cavalry Charge"] = (Roll, "Roll through him as he charges"),
            ["Banner Lunge"] = (Jump, "Jump the lunge, or get behind him"),
            ["Planted Standard"] = (Jump, "Jump as the standard strikes the floor"),
            ["Form Ranks"] = (Minions, "Cut down his soldiers before going for him"),
            // 3-1, 3-2
            ["Oathbound Lunge"] = (Roll, "Roll through him as he lunges"),
            ["Kingsguard Sweep"] = (Jump, "Jump over the blade of light"),
            ["Executioner's Arc"] = (Behind, "A long wind-up: back off, or get behind him"),
            ["Guard Stance"] = (Hold, "Do not strike his guard: wait, or get behind him"),
            ["Stained Glass Storm"] = (Away, "Step out of the circles on the floor"),
            ["Prophecy"] = (Away, "It strikes where you were heading: turn back"),
            ["Radiant Halo"] = (Away, "Get out of the circle around him"),
            ["Blink"] = (Roll, "He casts again as soon as he appears: be ready to roll"),
            ["Visions"] = (Minions, "Cut down the visions before going for him"),
            // the king
            ["Mirror Dome"] = (Hold, "The dome returns every blow: do not strike until it falls"),
            ["Sceptre Smash"] = (Behind, "Get behind him as he raises the sceptre"),
            ["Royal Edict"] = (Away, "Step off the eye that opens on the floor"),
            ["Crimson Sweep"] = (Roll, "The wave flies high: roll through it"),
            ["Charge"] = (Roll, "Roll through him as he charges"),
            // a boss without moves of its own (BossMoves.KitOf)
            ["Quake"] = (Jump, "Jump as it strikes the floor"),
            ["Rush"] = (Roll, "Roll through it as it charges"),
            ["Downpour"] = (Away, "Step off the shadows growing on the floor"),
        };

        /// <summary>The scene and the line for this blow; a plain swing if the move is not known.</summary>
        public static (string picture, string words) For(string look, string move, bool boss)
        {
            if (!boss && KindOf(look, move) is { } kind && Mobs.TryGetValue(kind, out var tip)) return tip;
            if (move != null && Named.TryGetValue(move, out tip)) return tip;
            return (Behind, "It strikes only ahead: get behind it as it winds up");
        }
    }
}
