namespace Uncrowned.Core.Levels
{
    /// <summary>1-3: bridges and tall piers over the chasm, ladders to ledges nobody sees from the road.</summary>
    public static class ChasmOfEchoes
    {
        public static void Draw(LevelPlan p, int location)
        {
            switch (location)
            {
                case 1: p   // the first bridge, two piers high
                    .Field(16, 9).Piers("==", 5, 14, 2.2f, 7, 4).Hill(22, 1, 10, 1).Piers("=.=", 4, 11, 2.2f, 6, 3, true).Ladder(3, 9, 3)
                    .Field(20, 9, 1, false, 0, -0.5f, 0).Arena(22, 2, 7).Hollow(15, 2.2f, 5, 6, 7).Field(16, 8); break;
                case 2: p   // the high bridge: a whole road at 4.4
                    .Field(14, 8, 1).Piers("====", 4, 11, 4.4f, 5, 4, true, 1).Field(22, 10, 0, false, 0, 0.5f, 0, -0.5f, 0).Islands(4, 5, 2.6f, 12, 3).Portal(18, 10, 5)
                    .FakeWall(9).Piers("-=-", 5, 13, 4.4f, 6, 3).Arena(22, 3, 5).Field(16, 9); break;
                case 3: p   // broken spans: each gap another answer
                    .Field(14, 8).Piers(".=.-", 5, 11, 2.2f, 6, 3, false, 1).Wall(4, 4, 9).Piers("-.=", 4, 14, 4.4f, 8, 3, true).Hill(24, 1.5f, 11)
                    .Vault(10, 5, 8).Arena(24, 2, 8).Islands(3, 8, 2.4f, 10, 4); break;
                case 4: p   // the echo ladders: two climbs back to back
                    .Field(16, 9, 1).Ladder(4, 10, 3, 6).Field(12, 8).Ladder(3, 9, 4, 7).Piers("==", 6, 12, 2.2f, 8, 4, true).Hill(26, -1, 12, 1)
                    .Arena(22, 3, 6).FalseBank(5, 12, 2.2f, 6, 7).Field(16, 9); break;
                case 5: p   // shelves in the dark: three storeys and a hollow rock
                    .Storeys(4, 8, 16, 3, 3, true).Field(20, 10, 1).Hollow(20, 4.2f, 6, 8, 8).Piers("=.", 4, 15, 2.2f, 8, 5).Portal(20, 10, 4).Hill(22, 1, 10)
                    .Arena(24, 3, 6).Islands(4, 7, 2.5f, 13, 3); break;
                case 6: p   // the chasm floor: hills below, spans above
                    .Hill(36, 2, 14, 1).Piers("=-=", 5, 12, 4.4f, 7, 4).Hill(30, -1, 13, 0, true).Piers("==", 3, 16, 2.2f, 9, 5, false, 1)
                    .FakeWall(10).Arena(24, 2, 9, 0, 0.5f, 0, -0.5f, 0).Ladder(3, 10, 3).Field(14, 8); break;
                case 7: p   // a fallen tower: stairs, a sheer edge, its hollow foot
                    .Field(14, 9).Stairs(3, 1.45f, 5, 16, 2, 8, 0, true, 1).Field(18, 10).Hollow(14, 2.2f, 5, 6, 8).Mesa(34, 2f, 12, 4, 2).Piers("=.=", 4, 10, 2.2f, 6, 4)
                    .Arena(22, 3, 6).Vault(8, 4, 8).Field(16, 9, 1); break;
                case 8: p   // islands and nothing under the feet but the horde
                    .Islands(7, 5, 2.6f, 26, 3, true, true).Wall(5, 4, 10).Islands(5, 7, 3, 18, 4).Field(18, 10, 1).Ladder(4, 11, 4, 5)
                    .Arena(24, 3, 7).Piers("--", 4, 14, 4.4f, 8, 4).Field(14, 9); break;
                case 9: p   // the wyrm's road: bridges, towers, two locked fights
                    .Field(16, 11, 1).Piers("=-.=", 5, 12, 4.4f, 7, 4, true, 1).Arena(22, 3, 6).Storeys(3, 9, 12, 4, 3).Hill(28, 2, 13).FalseBank(4, 14, 2.2f, 7, 8)
                    .Piers("==", 4, 15, 2.2f, 9, 5).Arena(24, 2, 9).Ladder(3, 10, 4).Field(16, 10, 1); break;
                default: p   // the lair: one long span to the ledge
                    .Field(14, 8, 1).Piers("==", 5, 13, 4.4f, 8, 4, true).Hill(24, -1, 11).Islands(3, 7, 2.6f, 10, 3).Field(14, 7); break;
            }
        }
    }
}
