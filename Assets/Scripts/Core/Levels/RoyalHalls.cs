namespace Uncrowned.Core.Levels
{
    /// <summary>Etheraion: the palace - grand stairs, double galleries, secret passages of the court.</summary>
    public static class RoyalHalls
    {
        public static void Draw(LevelPlan p, int location)
        {
            switch (location)
            {
                case 1: p   // the vestibule
                    .Field(22, 17, 1).Stairs(2, 2f, 7, 26, 4, 16, 2, true).Mesa(34, 1.8f, 15, 3, 4, false, 1).FakeWall(14).Storeys(3, 11, 20, 6, 4).Arena(28, 3, 12).Field(20, 15, 1); break;
                case 2: p   // the servants' ways: false walls everywhere
                    .FakeWall(14).Vault(14, 9, 13).FalseBank(8, 16, 2.2f, 9, 13).Hollow(18, 2.2f, 6, 10, 13).Wall(5, 5, 14, true).Vault(10, 8, 13).Arena(28, 3, 12).FakeWall(14).Field(16, 13, 2); break;
                case 3: p   // the double gallery
                    .Field(14, 13, 1).Piers("======", 4, 11, 4.4f, 9, 6, true, 1).Storeys(5, 9, 32, 6, 4).Portal(30, 12, 9).Hollow(18, 4.2f, 6, 10, 13).Arena(28, 3, 12).Field(16, 13, 1); break;
                case 4: p   // ballroom
                    .Field(52, 40, 2, true).Arena(30, 3, 13).Islands(6, 8, 2.6f, 32, 5, true, true).Field(40, 30, 1).Portal(36, 8, 10).Vault(10, 8, 13).Arena(30, 2, 16).Wall(5, 6, 14); break;
                case 5: p   // up to the solar: five climbs
                    .Stairs(3, 1.45f, 5, 14, 4, 11, 0, true, 1).Ladder(4, 16, 6, 7).Stairs(1, 2.2f, 8, 20, 5, 13, 0).Ladder(3, 15, 6, 8).Stairs(2, 2.1f, 6, 18, 4, 12, 2, false, 1).FalseBank(6, 14, 2.2f, 9, 13).Arena(28, 3, 13).Field(14, 13); break;
                case 6: p   // the royal court: daises and crowds
                    .Stairs(0, 1.6f, 4, 22, 0, 13, 0).Field(22, 17, 1).Stairs(1, 1.6f, 6, 24, 5, 15, 1, true).Field(24, 18, 1).Stairs(2, 1.6f, 6, 28, 4, 17, 2, false, 1).Hollow(16, 2.2f, 5, 9, 13).Arena(30, 3, 13).Islands(4, 8, 2.6f, 18, 5); break;
                case 7: p   // the undercroft
                    .Trench(44, 23, 9, 2).Vault(14, 10, 13).Trench(34, 18, 7, 1, true).Piers("-.-.-", 4, 14, 4.4f, 10, 6).FakeWall(14).Arena(28, 3, 13, 0, -0.5f, -1f, -0.5f, 0).Trench(30, 16, 7, 1); break;
                case 8: p   // the kingsguard's line: wall, crowd, wall, crowd
                    .Wall(6, 6, 15, true).Wall(4, 5, 15).Arena(28, 3, 13).Wall(8, 5, 15).Piers("=..=", 4, 12, 4.4f, 11, 6, true, 1).Vault(12, 9, 14).Wall(4, 5, 15).Arena(30, 2, 17).Field(18, 14, 2); break;
                case 9: p   // the way to the throne
                    .Field(30, 24, 2, true).Stairs(3, 1.45f, 8, 30, 5, 19, 3, false, 1).Arena(30, 3, 14).Storeys(5, 10, 36, 6, 5, true).Piers("==-==", 5, 12, 4.4f, 10, 6, false, 1).FalseBank(8, 16, 2.2f, 10, 14).Arena(30, 3, 14).Field(26, 20, 2); break;
                default: p   // the lair: the throne room's stair
                    .Field(22, 18, 1).Stairs(2, 1.8f, 7, 20, 5, 14, 2, true, 1).Mesa(26, 1.8f, 12, 2, 5).Field(16, 12, 1); break;
            }
        }
    }
}
