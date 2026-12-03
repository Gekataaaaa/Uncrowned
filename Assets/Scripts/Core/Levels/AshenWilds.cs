namespace Uncrowned.Core.Levels
{
    /// <summary>2-1: open burnt country - long hills, hollows, knolls, few walls.</summary>
    public static class AshenWilds
    {
        public static void Draw(LevelPlan p, int location)
        {
            switch (location)
            {
                case 1: p   // the treeline: hill, dell, hill
                    .Hill(40, 2.5f, 16, 1).Hill(26, -1, 12).Hill(32, 1.5f, 14, 0, true).Field(22, 11, 1, false, 0, 0.25f, 0.5f, 0.25f, 0).Islands(3, 7, 3, 12, 3).Arena(26, 2, 9, 0, 0.5f, 0).Hollow(16, 2.2f, 5, 7, 8).Hill(24, 1, 11); break;
                case 2: p   // one huge ridge
                    .Field(16, 11).Hill(64, 4, 30, 2, true).Hill(28, -1, 13).Wall(5, 4, 10).Hill(30, 2, 13, 1).Arena(26, 3, 7).FakeWall(10).Field(16, 10); break;
                case 3: p   // foxholes
                    .Field(14, 9, 1).Trench(28, 12, 5).Hill(26, 1, 12).Trench(36, 15, 7, 1, true).Hill(34, 2.5f, 15).Trench(24, 10, 4).Portal(22, 10, 6).Arena(26, 3, 7, 0, -0.5f, -1f, -0.5f, 0).FalseBank(5, 12, 2f, 6, 9).Field(14, 9); break;
                case 4: p   // the knolls: rocks with a hollow one among them
                    .Hill(24, 1, 11).Stairs(1, 1.8f, 4, 10, 3, 6, 1).Hollow(14, 2.2f, 5, 6, 9).Stairs(1, 2.1f, 4, 8, 3, 5, 0, true).Hill(30, -1, 14, 1).Hollow(20, 3.8f, 6, 9, 9).Arena(26, 3, 8).Hill(30, 2, 14, 1); break;
                case 5: p   // fallen trunks: long low slabs over the road
                    .Storeys(3, 14, 22, 5, 0, false).Hill(30, 1.5f, 14, 1).Storeys(2, 16, 16, 6, 4, true).Hill(26, -1, 13).Ladder(3, 11, 4, 8).Arena(26, 3, 8).Islands(4, 9, 3, 16, 4).Field(16, 11, 1); break;
                case 6: p   // rising country: each crest above the last
                    .Hill(28, 1, 12).Hill(36, 2, 15, 1).Hill(48, 3, 20, 0, true).Field(18, 11, 1).Hill(56, 4, 26, 1).Vault(9, 6, 10).Arena(26, 2, 11).Hill(24, -1, 12); break;
                case 7: p   // the gorge between cliffs
                    .Field(14, 10).Stairs(2, 2.2f, 6, 20, 3, 10, 0, true).Hill(30, -1, 15, 1).Piers("=..=", 6, 13, 4.4f, 9, 5).Hill(26, 1, 12).FakeWall(11).Arena(26, 3, 8).Stairs(2, 2f, 5, 14, 3, 8, 2, false, 1).Field(14, 10); break;
                case 8: p   // the burning field: flat, wide, packed
                    .Field(40, 24, 1, false, 0, 0.25f, 0, -0.25f, 0).Arena(28, 3, 9).Field(44, 28, 2, true, 0, 0.5f, 0.5f, 0, -0.5f, 0).Portal(40, 14, 8).Mesa(28, 1.6f, 12, 2, 4).Arena(28, 2, 12).Hollow(18, 2.2f, 6, 8, 10).Field(24, 14, 1); break;
                case 9: p   // the stag's range
                    .Hill(50, 3.5f, 24, 1, true).Trench(34, 15, 6, 1).Arena(26, 3, 8, 0, 0.5f, 0, -0.5f, 0).Hill(34, 2, 16).Islands(4, 8, 3, 16, 4, true, true).FalseBank(6, 14, 2.2f, 7, 10).Hill(30, -1, 15, 1).Arena(26, 3, 8).Hill(28, 1.5f, 14, 1); break;
                default: p   // the lair: one hill, one dell, the grove
                    .Hill(40, 3, 18, 1, true).Hill(28, -1, 13).Islands(3, 8, 3, 12, 3).Hill(22, 1, 11, 1).Field(12, 7); break;
            }
        }
    }
}
