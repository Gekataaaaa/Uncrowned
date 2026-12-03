namespace Uncrowned.Core.Levels
{
    /// <summary>3-2: naves, choirs and crypts - high galleries, vaulted cellars, hidden chapels.</summary>
    public static class CathedralOfTheEye
    {
        public static void Draw(LevelPlan p, int location)
        {
            switch (location)
            {
                case 1: p   // the narthex
                    .Field(18, 14).Storeys(3, 11, 20, 5, 4, true).Stairs(1, 1.6f, 6, 20, 4, 12, 1).Vault(12, 8, 12).Field(22, 15, 1).Arena(26, 3, 10).Ladder(3, 13, 5, 7).Field(14, 11, 1); break;
                case 2: p   // the choir: a floor at 4.4 from end to end
                    .Field(14, 12, 1).Piers("=====", 5, 12, 4.4f, 9, 6, true, 1).FakeWall(13).Piers("===", 4, 13, 4.4f, 10, 6).Portal(12, 22, 8).Hill(24, 1, 13).Arena(26, 3, 11).Field(16, 12); break;
                case 3: p   // crypts: vault after vault
                    .Vault(8, 6, 12).Trench(34, 17, 7, 1).Vault(14, 9, 12).Wall(4, 5, 13, true).FalseBank(8, 14, 2.2f, 8, 12).Trench(28, 14, 6).Arena(26, 3, 11, 0, -0.5f, -1f, -0.5f, 0).Vault(9, 7, 13); break;
                case 4: p   // the bell towers
                    .Field(14, 12).Ladder(4, 15, 6, 7).Stairs(3, 1.45f, 4, 12, 3, 9, 0, true, 1).Ladder(4, 15, 6, 6).Field(18, 13, 1).Stairs(2, 2.2f, 5, 14, 4, 10, 1).Arena(26, 3, 11).Hollow(18, 4.2f, 6, 9, 12); break;
                case 5: p   // side chapels, every other one false
                    .Piers("=.=.=", 3, 10, 2.2f, 8, 5, false, 1).FakeWall(12).Wall(4, 5, 12).FakeWall(13).Mesa(34, 2f, 15, 3, 4, true).Hollow(16, 2.2f, 5, 8, 12).Arena(28, 2, 14).Storeys(3, 10, 17, 5, 4); break;
                case 6: p   // the rose window: a great arc of slabs
                    .Field(16, 13, 1).Islands(7, 7, 2.4f, 34, 5, true, true).Hill(28, 2, 15).Islands(5, 9, 2.6f, 26, 5).Ladder(3, 13, 6, 8).Portal(16, 8, 8).Arena(28, 3, 11).Field(16, 12, 1); break;
                case 7: p   // the nave
                    .Field(50, 36, 2, true, 0, 0.25f, 0).Arena(28, 3, 12).Storeys(5, 9, 32, 5, 4).Vault(11, 8, 12).Field(34, 24, 1).Arena(28, 2, 15).Wall(5, 5, 13); break;
                case 8: p   // ambulatory: rise and fall without a flat step
                    .Hill(30, 1.5f, 16, 1).Stairs(2, 1.8f, 6, 20, 4, 13, 2, true).Hill(28, -1, 15).Mesa(34, 2.2f, 15, 4, 4, false, 1).Hill(36, 2.5f, 18).FalseBank(6, 14, 2.2f, 8, 12).Arena(26, 3, 12, 0, 0.5f, 0, -0.5f, 0).Trench(30, 16, 7); break;
                case 9: p   // the high altar
                    .Wall(5, 6, 14).Piers("==-==", 5, 12, 4.4f, 9, 6, true, 1).Arena(28, 3, 12).Stairs(3, 1.45f, 7, 24, 4, 15, 3, false, 1).Storeys(4, 10, 26, 5, 4, true).Hollow(20, 3.8f, 6, 10, 12).Arena(28, 3, 12).Field(20, 15, 1); break;
                default: p   // the lair: the altar steps
                    .Field(18, 14, 1).Stairs(2, 1.6f, 6, 16, 4, 12, 2, true).Storeys(2, 11, 16, 5, 3).Field(14, 10); break;
            }
        }
    }
}
