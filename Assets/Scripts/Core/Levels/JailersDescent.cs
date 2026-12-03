namespace Uncrowned.Core.Levels
{
    /// <summary>1-4: cell blocks - walled cells in rows, galleries over them, walls that are not walls.</summary>
    public static class JailersDescent
    {
        public static void Draw(LevelPlan p, int location)
        {
            switch (location)
            {
                case 1: p   // block A: a row of open cells
                    .Field(16, 9).Piers("....", 2, 8, 2.2f, 6, 0, false, 1).Field(16, 9).Piers("=.=", 2, 9, 2.2f, 6, 3).FakeWall(8)
                    .Mesa(26, 1.6f, 9, 3, 2, true).Arena(22, 2, 7).Hollow(14, 2.2f, 5, 6, 8).Field(18, 9, 1); break;
                case 2: p   // the gallery: cells below, walkways above
                    .Field(14, 9, 1).Storeys(3, 10, 14, 4, 2).Wall(3, 4, 9).Piers("====", 2, 9, 2.2f, 6, 3, true).Field(18, 9, 0, false, 0, -0.5f, 0)
                    .Vault(10, 5, 8).Arena(24, 3, 6).Wall(3, 4, 9); break;
                case 3: p   // down the stair well: up once, down three times
                    .Stairs(2, 2f, 5, 14, 3, 7, 3, true).Field(18, 10, 1).Stairs(1, 2.2f, 6, 12, 3, 6, 2).Hill(24, -1, 12).Portal(22, 8, 5)
                    .FalseBank(5, 10, 2.2f, 5, 8).Arena(22, 3, 6).Piers("..=.", 2, 8, 2.2f, 6, 3).Field(14, 8, 1); break;
                case 4: p   // gaol break: wall after wall, each hiding a crowd
                    .Wall(2.5f, 5, 10).Wall(2.5f, 3, 10).FakeWall(9).Wall(5, 3, 11, true).Vault(8, 5, 9).Wall(2.5f, 4, 10).Arena(24, 2, 9).Piers("=..", 3, 9, 2.2f, 7, 4, false, 1).Field(14, 9); break;
                case 5: p   // the pits: hollows with planks, jailers on the planks
                    .Field(14, 9).Trench(34, 13, 6, 1).Piers("-.-", 4, 13, 4.4f, 7, 4, true).Trench(28, 11, 4).Ladder(3, 9, 4).Field(18, 10, 1)
                    .Arena(22, 3, 7, 0, -0.5f, -1f, -0.5f, 0).Hollow(18, 3.6f, 6, 8, 8); break;
                case 6: p   // the tower of cells
                    .Field(14, 9, 1).Stairs(3, 1.45f, 4, 10, 2, 6, 3).Storeys(4, 7, 16, 3, 2, true).Piers("=.=.", 2, 8, 2.2f, 6, 3).FakeWall(10)
                    .Arena(24, 3, 7).Ladder(4, 11, 4, 6).Field(16, 9, 1); break;
                case 7: p   // long hall with a raised floor down its middle
                    .Field(14, 10).Mesa(44, 2.2f, 16, 4, 3, true, 1).Field(16, 10).Mesa(24, 1.4f, 9, 2, 3).FalseBank(6, 12, 2.2f, 6, 9).Portal(20, 8, 5)
                    .Piers("...", 2, 10, 2.2f, 8, 0, false, 1).Arena(24, 2, 10).Wall(4, 4, 10); break;
                case 8: p   // two rows of cells one over the other
                    .Piers("====", 3, 10, 4.4f, 7, 4, true, 1).Field(18, 11).Storeys(3, 11, 15, 5, 3).Vault(12, 6, 9).Piers("=.=", 3, 9, 4.4f, 6, 3)
                    .Arena(24, 3, 7).Hill(22, 1, 11).Field(14, 9, 1); break;
                case 9: p   // the whole prison
                    .Wall(3, 5, 11, true).Piers("=...=", 2, 8, 2.2f, 7, 4, false, 1).Arena(22, 3, 7).Stairs(2, 2f, 5, 16, 3, 8, 2).Trench(30, 12, 5, 1).FakeWall(10)
                    .Storeys(3, 9, 13, 4, 3, true).Arena(24, 2, 10).Hollow(16, 2.2f, 5, 7, 9).Field(16, 10, 1); break;
                default: p   // the lair: the last row before the Warden's hall
                    .Field(14, 9, 1).Piers("=.=", 2, 10, 2.2f, 8, 4, true).Wall(3, 4, 11).Trench(26, 11, 5).Field(14, 8); break;
            }
        }
    }
}
