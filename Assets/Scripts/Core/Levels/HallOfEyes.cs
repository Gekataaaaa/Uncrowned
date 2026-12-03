namespace Uncrowned.Core.Levels
{
    /// <summary>1-5: processional halls - daises, colonnades and balconies, all of it watched.</summary>
    public static class HallOfEyes
    {
        public static void Draw(LevelPlan p, int location)
        {
            switch (location)
            {
                case 1: p   // three daises in a row, each taller
                    .Field(16, 10).Stairs(0, 1.4f, 4, 14, 0, 8, 0).Stairs(1, 1.5f, 4, 14, 3, 8, 1).Stairs(2, 1.5f, 4, 16, 2, 9, 2, true, 1).Field(18, 10, 1)
                    .Islands(4, 7, 2.6f, 13, 3).Arena(24, 2, 8).Hollow(16, 2.2f, 5, 7, 8).Field(14, 9); break;
                case 2: p   // the colonnade
                    .Field(14, 10, 1).Piers("=====", 2, 7, 2.2f, 5, 3, true).Field(20, 11, 0, false, 0, 0.5f, 0).Piers("=-=", 3, 12, 4.4f, 8, 4, false, 1)
                    .Vault(9, 5, 9).Arena(24, 3, 7).Storeys(2, 12, 11, 5, 3); break;
                case 3: p   // balconies over a packed floor
                    .Storeys(5, 8, 24, 4, 3, true).Hill(24, 1.5f, 12, 1).Storeys(3, 10, 15, 4, 3).FakeWall(10).Portal(16, 5, 5).Arena(24, 3, 7).Mesa(28, 2f, 11, 3, 3).Field(14, 9, 1); break;
                case 4: p   // the pilgrim's stair: up, over the top, down
                    .Field(14, 10).Stairs(3, 1.45f, 6, 28, 3, 13, 3, true, 1).Hill(26, -1, 13).Ladder(4, 12, 4, 6).Field(18, 10, 1).FalseBank(5, 14, 2.2f, 7, 9).Arena(24, 3, 7).Field(16, 10); break;
                case 5: p   // choir and crypt: high spans, vaults under them
                    .Piers("==.=", 5, 12, 4.4f, 8, 5, true).Vault(12, 6, 10).Piers(".==", 5, 13, 2.2f, 9, 5, false, 1).Hollow(18, 4.2f, 6, 8, 9).Arena(24, 3, 8).Islands(4, 7, 2.6f, 15, 4).Field(14, 9, 1); break;
                case 6: p   // a mirrored hall: the second half undoes the first
                    .Wall(4, 5, 10).Stairs(2, 2f, 6, 14, 3, 8, 0).Storeys(3, 9, 15, 4, 3, true).Arena(24, 3, 8).Storeys(3, 9, 15, 4, 3).Stairs(0, 2.2f, 6, 14, 0, 8, 2, false, 1).FakeWall(10).Wall(4, 5, 10); break;
                case 7: p   // eyes on the ledges: islands and ladders, flyers' ground
                    .Field(14, 10, 1).Islands(6, 7, 2.8f, 26, 4, true, true).Ladder(4, 12, 4, 7).Islands(4, 9, 3, 18, 5).Portal(14, 24, 6).Hill(24, 1, 12, 1).Arena(24, 3, 8).Hollow(15, 2.2f, 5, 7, 9); break;
                case 8: p   // the sunken nave
                    .Trench(40, 18, 7, 1).Mesa(32, 2.2f, 13, 3, 3, true).Trench(30, 14, 5).Piers("=-", 4, 14, 4.4f, 9, 5).FalseBank(6, 14, 2.2f, 7, 10).Arena(24, 3, 8, 0, -0.5f, -1f, -0.5f, 0).Field(18, 11, 1); break;
                case 9: p   // the last procession
                    .Field(18, 13, 1).Piers("=====", 3, 9, 2.2f, 6, 4, true).Arena(24, 3, 8).Stairs(3, 1.45f, 5, 18, 3, 10, 2, false, 1).Storeys(3, 10, 16, 5, 3).Vault(10, 6, 10).Arena(24, 2, 11).Islands(4, 7, 2.6f, 14, 4, true, true).Field(16, 11, 1); break;
                default: p   // the lair: before the throne
                    .Stairs(1, 1.6f, 5, 14, 3, 8, 1, true).Piers("==", 3, 12, 2.2f, 10, 5, false, 1).Hill(22, 1, 12).Field(14, 9); break;
            }
        }
    }
}
