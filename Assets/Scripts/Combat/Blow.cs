namespace Uncrowned.Combat
{
    /// <summary>
    /// Whose blow it was: the monster's look (Resources/Art/Mobs sprite), its power tier and the attack's name. The death
    /// screen shows it. An Enemy puts itself in <see cref="Acting"/> while it runs; what it throws keeps a copy taken as it
    /// is made. A blow nobody signed (a boss's scripted move) is the boss's: DeathScreen asks the StageDirector.
    /// </summary>
    public readonly struct Blow
    {
        public readonly string look, move;
        public readonly int tier;

        public Blow(string look, int tier, string move) { this.look = look; this.tier = tier; this.move = move; }

        public bool Signed => !string.IsNullOrEmpty(look);
        public Blow With(string name) => new(look, tier, name);

        /// <summary>The monster acting right now.</summary>
        public static Blow Acting;
    }
}
