namespace Uncrowned.Core.Levels
{
    /// <summary>2-2: a battlefield - trenches, ramparts, broken towers, redoubts.</summary>
    public static class ShatteredMarch
    {
        public static void Draw(LevelPlan p, int location)
        {
            switch (location)
            {
                case 1: p   // the forward trench
                    .Field(16, 12).Trench(38, 17, 7, 1).Wall(4, 5, 11).Trench(28, 13, 5, 0, true).Stairs(1, 2f, 5, 16, 3, 9, 1).Field(20, 12, 1).Arena(26, 3, 8).FakeWall(11).Field(14, 10); break;
                case 2: p   // ramparts in depth
                    .Wall(6, 5, 12).Wall(3, 4, 12, true).Stairs(2, 2f, 4, 18, 3, 11, 0, false, 1).Field(16, 11).Wall(8, 4, 12).Vault(12, 7, 10).Arena(26, 3, 8).Trench(30, 14, 6).Wall(4, 5, 11); break;
                case 3: p   // the broken bridge of the march
                    .Field(14, 11, 1).Piers("=.=-=", 5, 11, 4.4f, 8, 5, true, 1).Hill(26, -1, 14).Piers("=.=", 6, 12, 2.2f, 8, 5).Portal(20, 10, 7).Hollow(18, 3.6f, 6, 9, 10).Arena(26, 3, 9).Field(16, 11, 1); break;
                case 4: p   // towers: climb one, storm the next
                    .Field(14, 11).Ladder(4, 13, 5, 6).Wall(3, 4, 11).Stairs(3, 1.45f, 4, 10, 3, 7, 0, true).Ladder(3, 12, 5, 8).Field(16, 11, 1).FalseBank(5, 12, 2.2f, 7, 10).Arena(26, 3, 9).Storeys(2, 11, 13, 5, 3); break;
                case 5: p   // no man's land
                    .Field(48, 32, 1, false, 0, -0.5f, 0, 0.5f, 0, -0.5f, 0).Trench(30, 15, 6, 1).Field(40, 26, 1, true, 0, 0.5f, 0, -0.5f, -0.5f, 0).Portal(36, 12, 9).Wall(5, 5, 12).Vault(9, 6, 11).Arena(28, 2, 13).Field(18, 12); break;
                case 6: p   // the redoubt: a hill fort in three rings
                    .Hill(34, 2, 16).Stairs(2, 1.8f, 6, 30, 3, 16, 2, true, 1).Trench(26, 13, 5).Mesa(36, 2.2f, 15, 4, 3, false, 1).Hollow(16, 2.2f, 5, 7, 10).Arena(26, 3, 9).Wall(4, 5, 12); break;
                case 7: p   // mine galleries
                    .Field(14, 11).Storeys(5, 9, 26, 5, 3, true).FalseBank(8, 12, 2.2f, 7, 11).Vault(14, 8, 11).Piers("-.-", 4, 14, 4.4f, 9, 5, false, 1).Arena(26, 3, 9).Trench(34, 16, 6).Field(14, 10, 1); break;
                case 8: p   // siege lines: wall, trench, wall, trench
                    .Wall(4, 5, 12).Trench(26, 13, 5).Wall(4, 4, 12, true).Trench(32, 15, 7, 1).FakeWall(12).Trench(26, 13, 5).Arena(26, 3, 9, 0, -0.5f, -1f, -0.5f, 0).Wall(7, 5, 13).Islands(4, 8, 2.8f, 16, 4); break;
                case 9: p   // the last stand
                    .Field(20, 15, 1).Stairs(2, 2f, 6, 24, 3, 14, 1, true, 1).Arena(26, 3, 9).Trench(38, 18, 8, 1).Piers("==-=", 5, 11, 4.4f, 8, 5).Wall(5, 5, 13).Hollow(20, 4.2f, 6, 9, 11).Arena(28, 2, 13).Field(24, 16, 1, true); break;
                default: p   // the lair: the fort's outworks
                    .Trench(30, 15, 6, 1).Wall(5, 5, 12, true).Stairs(1, 2f, 5, 14, 3, 9, 1).Field(16, 11, 1); break;
            }
        }
    }
}
