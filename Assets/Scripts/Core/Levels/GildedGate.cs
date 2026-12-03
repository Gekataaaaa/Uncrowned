namespace Uncrowned.Core.Levels
{
    /// <summary>3-1: marble terraces, gate towers and balconies before the city.</summary>
    public static class GildedGate
    {
        public static void Draw(LevelPlan p, int location)
        {
            switch (location)
            {
                case 1: p   // the grand stair
                    .Field(18, 13).Stairs(3, 1.45f, 8, 36, 4, 20, 3, true, 1).Field(22, 14, 1).Islands(4, 8, 2.6f, 16, 4).Arena(26, 3, 9).Hollow(18, 2.2f, 6, 9, 11).Field(16, 11); break;
                case 2: p   // gatehouses: wall, court, wall, court
                    .Wall(6, 6, 12).Field(26, 17, 1, false, 0, 0.5f, 0).Wall(6, 5, 13, true).Mesa(26, 2f, 12, 2, 4).Wall(6, 5, 12).FakeWall(13).Arena(26, 3, 10).Storeys(2, 12, 14, 6, 4); break;
                case 3: p   // the balconies
                    .Storeys(5, 10, 30, 5, 4, true).Field(16, 12, 1).Storeys(4, 8, 20, 4, 3).Ladder(4, 14, 5, 7).Portal(20, 8, 7).Vault(11, 7, 12).Arena(26, 3, 10).Field(14, 10, 1); break;
                case 4: p   // the aqueduct
                    .Field(14, 12).Piers("======", 4, 10, 4.4f, 7, 5, true, 1).Hill(26, -1, 14).Piers("=.=.", 4, 11, 2.2f, 8, 5).FalseBank(6, 14, 2.2f, 8, 11).Arena(26, 3, 10).Field(16, 12, 1); break;
                case 5: p   // hanging gardens: mesas under slabs
                    .Mesa(30, 1.6f, 13, 3, 3).Mesa(40, 2.2f, 17, 4, 4, true, 1).Hill(28, 1.5f, 14).Mesa(26, 1.2f, 12, 2, 5).Hollow(18, 3.8f, 6, 9, 12).Arena(26, 3, 10).Islands(5, 7, 2.6f, 20, 4); break;
                case 6: p   // the long terrace: three heights, no road below
                    .Stairs(1, 2f, 22, 22, 9, 12, 2, true).Field(16, 12, 1).Stairs(2, 1.6f, 16, 20, 7, 11, 1, false, 1).Trench(28, 14, 6).Vault(10, 7, 12).Arena(26, 3, 10).Wall(5, 5, 13); break;
                case 7: p   // the statues' walk: pillars to hop, crowds between
                    .Piers(".....", 3, 8, 2.2f, 7, 0, true, 1).Field(18, 13).Piers("-.-.", 3, 13, 4.4f, 9, 5).Hill(30, 2, 16, 1).FakeWall(13).Portal(22, 8, 8).Arena(28, 2, 14).Piers("===", 3, 10, 2.2f, 8, 5); break;
                case 8: p   // parade ground
                    .Field(46, 34, 2, true).Arena(28, 3, 11).Stairs(2, 2f, 6, 26, 4, 15, 2).Field(38, 28, 1).Portal(34, 10, 10).FalseBank(6, 16, 2.2f, 9, 12).Arena(28, 3, 11).Field(16, 12); break;
                case 9: p   // the gate itself
                    .Wall(7, 6, 13, true).Piers("==.==", 4, 10, 4.4f, 8, 5, false, 1).Arena(26, 3, 10).Storeys(4, 9, 22, 5, 4, true).Stairs(3, 1.45f, 5, 18, 3, 12, 0, false, 1).Hollow(18, 2.2f, 6, 9, 12).Arena(28, 2, 14).Wall(7, 6, 14); break;
                default: p   // the lair: the kingsguard's stair
                    .Stairs(2, 1.8f, 6, 18, 4, 12, 2, true, 1).Field(22, 15, 1).Piers("==", 4, 12, 2.2f, 10, 5).Field(14, 9); break;
            }
        }
    }
}
