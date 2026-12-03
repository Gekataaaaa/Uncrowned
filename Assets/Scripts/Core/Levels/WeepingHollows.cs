namespace Uncrowned.Core.Levels
{
    /// <summary>1-2: wells, hollows and dripping shelves; low wet ground between banks.</summary>
    public static class WeepingHollows
    {
        public static void Draw(LevelPlan p, int location)
        {
            switch (location)
            {
                case 1: p   // a chain of shallow hollows, a shelf over the last
                    .Field(18, 9).Hill(30, -1, 12).Piers("..", 5, 12, 2.2f, 7, 0).Field(20, 8, 1, false, 0, -0.5f, -0.5f, 0).Islands(4, 6, 2.5f, 12, 2)
                    .Hill(26, -1, 10, 0, true).Hollow(16, 2.2f, 5, 7, 6).Arena(22, 2, 6, 0, -0.5f, 0).Field(20, 10, 1); break;
                case 2: p   // trenches of water roofed with planks
                    .Field(16, 8).Trench(30, 11, 4).Field(14, 7, 1).Trench(40, 14, 6, 1, true).Stairs(1, 2.2f, 6, 18, 3, 8, 0).Portal(26, 18, 4)
                    .Trench(26, 9, 3).FalseBank(4, 12, 2.2f, 5, 6).Arena(24, 2, 6, 0, -0.5f, -1f, -0.5f, 0).Field(18, 9); break;
                case 3: p   // one broad hill with a hollow behind it, then shelves up a wall
                    .Hill(44, 2.5f, 16, 1).Hill(30, -1, 12, 0, true).Ladder(3, 8, 3).Field(16, 9, 0, false, 0, 0.5f, 0)
                    .Mesa(30, 1.8f, 10, 3, 2, false, 1).Vault(9, 4, 8).Arena(24, 2, 7).Hill(24, 1, 10); break;
                case 4: p   // the well: deep gaps between tall piers, planks here and there
                    .Field(16, 9).Piers("=.-", 4, 12, 4.4f, 6, 3, true, 1).Field(22, 10, 1, false, 0, -0.5f, 0).Piers(".=", 6, 9, 2.2f, 5, 3).Portal(10, 16, 4)
                    .Hill(26, -1, 11).Hollow(18, 3.6f, 6, 7, 7).Arena(22, 3, 5).Field(18, 9); break;
                case 5: p   // three floors of wet planks
                    .Field(14, 8).Storeys(3, 9, 12, 3, 3, true).Hill(26, -1, 12, 1).Storeys(2, 12, 10, 4, 2).FakeWall(8)
                    .Field(20, 9, 1, false, 0, 0.5f, 1f, 0.5f, 0).Arena(24, 2, 7, 0, -0.5f, 0).Islands(3, 7, 3, 10, 3); break;
                case 6: p   // up a bank, along its crest, off a sheer drop, again
                    .Field(14, 8).Stairs(2, 1.5f, 5, 22, 2, 9, 0, true).Field(16, 9, 1).Stairs(1, 2f, 7, 24, 3, 10, 0).Hill(24, -1, 10).Portal(20, 8, 5)
                    .Stairs(3, 1.4f, 4, 14, 2, 6, 1).Arena(22, 3, 6).FalseBank(5, 10, 2f, 4, 8).Field(16, 9, 1); break;
                case 7: p   // walls and weirs
                    .Wall(3, 4, 8).Hill(24, -1, 11, 1).Wall(6, 3, 8, true).Trench(28, 10, 4).FakeWall(9).Piers("..=", 3, 8, 2.2f, 5, 3)
                    .Arena(24, 2, 8).Wall(2.5f, 5, 9).Field(18, 9, 1); break;
                case 8: p   // islands above a flooded road
                    .Field(14, 9).Islands(6, 6, 2.6f, 22, 3, true, true).Hill(24, -1, 10, 1).Islands(4, 8, 3, 16, 3).Ladder(4, 9, 3, 6)
                    .Arena(24, 3, 6, 0, -0.5f, 0).Vault(8, 4, 9).Field(16, 9); break;
                case 9: p   // everything the Mother has drowned: the longest, the fullest
                    .Field(18, 11).Hill(34, -1, 14, 1).Storeys(2, 10, 9, 3, 3).Stairs(2, 2f, 5, 18, 3, 8, 2, true).Trench(32, 12, 5, 1)
                    .Arena(24, 3, 6).Hollow(16, 2.2f, 5, 7, 7).Islands(4, 6, 2.6f, 12, 3).Arena(22, 2, 8).Field(20, 11, 1); break;
                default: p   // the lair: a drowned stair
                    .Hill(28, -1, 12, 1).Stairs(2, 1.6f, 5, 12, 3, 6, 2, true).Trench(26, 9, 4).Ladder(2, 8, 2).Field(14, 6); break;
            }
        }
    }
}
