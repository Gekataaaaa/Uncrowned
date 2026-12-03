namespace Uncrowned.Core.Levels
{
    /// <summary>1-1, the Pit of Exiles: ten locations drawn by hand, each with its own lay of the land.</summary>
    public static class PitOfExiles
    {
        public static LocationLayout Plan(int location, float screenW)
        {
            var p = new LevelPlan(location == 10, screenW);
            switch (location)
            {
                case 1: TheFall(p); break;
                case 2: BrokenStair(p); break;
                case 3: CageBridges(p); break;
                case 4: BoneHollows(p); break;
                case 5: TwinRoads(p); break;
                case 6: RollingScree(p); break;
                case 7: WallRow(p); break;
                case 8: TheClimb(p); break;
                case 9: Terraces(p); break;
                default: LairApproach(p); break;
            }
            return p.End();
        }

        // 1. Open ground and low mounds: the first steps. One ledge, one easy upper shelf.
        static void TheFall(LevelPlan p) => p
            .Road(20, 0, 0.25f, 0.5f, 0.25f, 0).Mobs(8, 16, 3)
            .Road(22, 0, 0.5f, 1f, 1f, 0.5f, 0).Mobs(7, 16, 4)
            .Road(16, 0).Rock(5, 13, 1.5f).Mobs(6, 12, 2, floor: 1.5f)
            .Road(24, 0, -0.5f, -1f, -1f, -0.5f, 0).Mobs(6, 18, 4)
            .Road(22, 0).Slab(4, 9, 2.25f).Slab(11, 17, 2.25f).Mobs(5, 16, 4).Chest(14, 2.25f)
            .Road(26, 0, 0.5f, 1f, 1.5f, 1f, 0.5f, 0).Mobs(4, 10, 3).Mobs(15, 22, 3)
            .Road(18, 0, 0.25f, 0).Mobs(5, 15, 4)
            .Road(16, 0).Slab(1.5f, 4.5f, 2.25f).Secret(5, 10, 3.6f).Mobs(11, 15, 3)
            .Road(22, 0, 0.5f, 0, 0.5f, 0).Mobs(6, 18, 4, 1).Chest(20)
            .Road(20, 0, -0.5f, 0).Mobs(5, 15, 4);

        // 2. A great stair climbs to a high terrace, crosses it and comes down the far side; then a smaller one.
        static void BrokenStair(LevelPlan p) => p
            .Road(16, 0, 0.25f, 0).Mobs(6, 14, 7)
            .Road(56, 0).Rock(4, 52, 1.5f).Rock(10, 46, 3f).Rock(16, 40, 4.5f)
                .Mobs(5, 9, 2, floor: 1.5f).Mobs(11, 15, 2, floor: 3f).Mobs(20, 36, 9, 0, true, 4.5f).Mobs(41, 45, 2, floor: 3f).Mobs(47, 51, 4, floor: 1.5f)
            .Road(20, 0, -0.5f, 0).Mobs(4, 16, 8).Portal(18, 8, 2)
            .Road(40, 0).Rock(4, 36, 2f).Rock(12, 22, 4f).Slab(25, 32, 4.25f)
                .Mobs(5, 11, 5, floor: 2f).Mobs(13, 21, 4, floor: 4f).Mobs(24, 34, 7, floor: 2f).Chest(29, 4.25f)
            .Road(20, 0).Ambush(2, 4)
            .Road(34, 0).Rock(4, 8, 1.5f).Rock(8, 13, 3f).Rock(13, 18, 4.5f).Rock(18, 30, 1.5f)
                .Mobs(8.5f, 12.5f, 2, floor: 3f).Mobs(19, 29, 8, floor: 1.5f)
            .Road(16, 0).Slab(1.5f, 4.5f, 2.25f).Secret(5, 10, 3.6f).Mobs(11, 15, 4)
            .Road(20, 0, 0.5f, 0).Mobs(5, 16, 7, 1);

        // 3. Stone piers with slab bridges between them: monsters on the bridges and under them.
        static void CageBridges(LevelPlan p) => p
            .Road(16, 0, 0.5f, 0).Mobs(5, 13, 7)
            .Road(50, 0).Rock(4, 9, 2.2f).Slab(9, 20, 2.2f).Rock(20, 25, 2.2f).Slab(25, 36, 2.2f).Rock(36, 41, 2.2f)
                .Mobs(10, 19, 5).Mobs(10, 19, 4, floor: 2.2f).Mobs(26, 35, 7).Mobs(26, 35, 4, floor: 2.2f).Mobs(43, 49, 4)
            .Road(22, 0, -0.5f, -1f, -0.5f, 0).Mobs(5, 18, 8, 0, true)
            .Road(62, 0).Rock(4, 8, 2.2f).Rock(8, 12, 4.4f).Slab(12, 22, 4.4f).Rock(22, 26, 4.4f).Slab(26, 36, 4.4f).Rock(36, 40, 4.4f).Rock(40, 44, 2.2f)
                .Slab(19, 22, 2.25f).Slab(33, 36, 2.25f)
                .Mobs(13, 18, 5).Mobs(13, 20, 4, floor: 4.4f).Mobs(27, 32, 5).Mobs(27, 34, 4, floor: 4.4f).Chest(38, 4.4f).Mobs(47, 58, 7, 1)
            .Road(20, 0).Ambush(2, 4)
            .Road(34, 0).Slab(3, 6, 2.2f).Slab(8, 14, 4.2f).Slab(16, 22, 4.2f).Slab(24, 28, 2.2f).Mobs(5, 24, 9).Mobs(9, 13, 2, floor: 4.2f).Chest(19, 4.2f)
            .Road(16, 0).Slab(1.5f, 4.5f, 2.25f).Secret(5, 10, 3.6f).Mobs(11, 15, 5)
            .Road(18, 0, 0.25f, 0).Mobs(4, 14, 8);

        // 4. One pit after another between high banks: drop in, fight, jump out.
        static void BoneHollows(LevelPlan p) => p
            .Road(16, 0, -0.5f, 0).Mobs(5, 13, 7)
            .Road(52, 0).Rock(2, 8, 2.2f).Rock(20, 26, 2.2f).Rock(40, 46, 2.2f)
                .Mobs(3, 7, 2, floor: 2.2f).Mobs(10, 18, 8).Mobs(21, 25, 2, floor: 2.2f).Mobs(28, 38, 8, 1).Mobs(41, 45, 2, floor: 2.2f)
            .Road(24, 0, -0.5f, -1f, -1f, -0.5f, 0).Mobs(6, 18, 8, 0, true).Portal(22, 10, 3)
            .Road(60, 0).Rock(2, 6, 2.2f).Rock(6, 12, 4.2f).Slab(21, 25.6f, 2.25f).Rock(26, 32, 4.2f).Slab(32.5f, 36, 2.25f).Rock(44, 49, 2.2f).Rock(49, 55, 1.2f)
                .Mobs(7, 11, 2, floor: 4.2f).Mobs(13, 24, 9).Chest(29, 4.2f).Mobs(34, 43, 8, 1).Mobs(50, 54, 2, floor: 1.2f)
            .Road(22, 0, -0.5f, 0).Ambush(2, 4)
            .Road(40, 0).Rock(3, 7, 2.2f).Rock(16, 18, 2.2f).Rock(27, 33, 2.2f)
                .Mobs(8, 15, 7).Mobs(19, 26, 7).Mobs(28, 32, 2, floor: 2.2f)
            .Road(16, 0).Slab(1.5f, 4.5f, 2.25f).Secret(5, 10, 3.6f).Mobs(11, 15, 5)
            .Road(18, 0, 0.5f, 0).Mobs(4, 14, 8);

        // 5. Two roads at once: a high way of slabs with the chests, and the crowded ground below it.
        static void TwinRoads(LevelPlan p) => p
            .Road(14, 0).Mobs(5, 12, 7)
            .Road(80, 0).Rock(4, 8, 2.2f).Rock(8, 11, 4.4f)
                .Slab(13, 22, 4.6f).Slab(24, 32, 4.6f).Slab(34, 39, 4.6f).Slab(41, 50, 4.6f).Slab(52, 60, 4.6f).Slab(62, 66, 2.4f)
                .Mobs(14, 21, 4, floor: 4.6f).Mobs(25, 31, 4, floor: 4.6f).Chest(36.5f, 4.6f).Mobs(42, 49, 5, 0, true, 4.6f).Mobs(53, 59, 2, floor: 4.6f)
                .Mobs(14, 24, 8).Mobs(28, 38, 8, 1).Mobs(44, 56, 9).Mobs(68, 78, 7)
            .Road(20, 0, 0.5f, 1f, 0.5f, 0).Mobs(5, 15, 7).Portal(18, 6, 3)
            .Road(22, 0).Ambush(2, 4)
            .Road(66, 0).Slab(3, 6, 2.2f).Rock(7, 11, 4.2f).Slab(13, 21, 4.2f).Rock(23, 27, 4.2f).Slab(19, 22.5f, 2.25f).Slab(29, 38, 4.2f).Rock(40, 44, 4.2f).Slab(36, 39.5f, 2.25f).Slab(46, 54, 2.4f)
                .Mobs(12, 18, 5).Mobs(14, 20, 4, floor: 4.2f).Mobs(28, 35, 7).Mobs(30, 37, 4, floor: 4.2f).Chest(42, 4.2f).Mobs(46, 60, 9, 1)
            .Road(16, 0).Slab(1.5f, 4.5f, 2.25f).Secret(5, 10, 3.6f).Mobs(11, 15, 5)
            .Road(18, 0, -0.5f, 0).Mobs(4, 14, 8);

        // 6. Long hills of scree: three crests, deep dips, the fights are on the slopes.
        static void RollingScree(LevelPlan p) => p
            .Road(34, 0, 0.5f, 1f, 1.5f, 2f, 2f, 1.5f, 1f, 0.5f, 0).Mobs(8, 14, 4).Mobs(15, 26, 7)
            .Road(26, 0, -0.5f, -1f, -1f, -0.5f, 0).Mobs(5, 20, 9, 0, true)
            .Road(52, 0, 0.5f, 1f, 1.5f, 2f, 2.5f, 3f, 3f, 3f, 2.5f, 2f, 1.5f, 1f, 0.5f, 0).Mobs(8, 16, 5).Mobs(22, 32, 7, 1).Mobs(36, 46, 5).Chest(28)
            .Road(22, 0, -0.5f, -1f, -0.5f, 0).Ambush(2, 5)
            .Road(44, 0, 0.5f, 1f, 1.5f, 1.5f, 1f, 0.5f, 0.5f, 1f, 1.5f, 2f, 1.5f, 1f, 0.5f, 0).Mobs(8, 18, 8).Mobs(20, 28, 5).Mobs(30, 40, 7).Slab(19, 26, 3.2f).Chest(23, 3.2f)
            .Road(16, 0).Slab(1.5f, 4.5f, 2.25f).Secret(5, 10, 3.6f).Mobs(11, 15, 5)
            .Road(36, 0, 0.5f, 1f, 1.5f, 2f, 2.5f, 2.5f, 2f, 1.5f, 1f, 0.5f, 0).Mobs(12, 24, 8, 1).Portal(32, 18, 3)
            .Road(18, 0).Mobs(4, 14, 7);

        // 7. A row of broken walls. Each is crossed another way: over a slab, a stair, a gap between; one is false.
        static void WallRow(LevelPlan p) => p
            .Road(14, 0).Mobs(5, 12, 7)
            .Road(26, 0).Slab(2, 5, 2.25f).Rock(5.5f, 9, 3.6f).Mobs(11, 23, 9)
            .Road(30, 0).Rock(3, 7, 2.2f).Rock(7, 10, 4.4f).Rock(10, 13, 2.2f).Mobs(3.5f, 6.5f, 2, floor: 2.2f).Mobs(15, 27, 8, 1)
            .Road(16, 0).Slab(1.5f, 4.5f, 2.25f).Secret(5, 10, 3.6f).Mobs(11, 15, 5)
            .Road(34, 0).Slab(2, 5, 2.2f).Rock(6, 9, 4.2f).Slab(11, 16, 4.2f).Rock(18, 21, 4.2f).Slab(14, 17.5f, 2.2f)
                .Mobs(10, 13, 4).Mobs(12, 15, 2, floor: 4.2f).Chest(19.5f, 4.2f).Mobs(23, 32, 8, 0, true)
            .Road(22, 0, -0.5f, 0).Ambush(2, 5)
            .Road(40, 0).Rock(3, 6, 2.2f).Rock(10, 13, 2.2f).Rock(17, 20, 2.2f).Rock(24, 27, 2.2f).Slab(6, 10, 2.2f).Slab(20, 24, 2.2f)
                .Mobs(6.5f, 9.5f, 4).Mobs(13.5f, 16.5f, 4).Mobs(20.5f, 23.5f, 4).Mobs(7, 9, 2, floor: 2.2f).Mobs(21, 23, 2, floor: 2.2f).Mobs(29, 38, 7, 1)
            .Road(30, 0).Slab(2, 5, 2.25f).Rock(5.5f, 8, 3.6f).Rock(8, 16, 1.5f).Rock(16, 19, 3.6f).Mobs(9, 15, 7, floor: 1.5f).Mobs(21, 28, 5)
            .Road(18, 0, 0.5f, 0).Mobs(4, 14, 8);

        // 8. Two towers of ledges and slabs to climb, with a low valley in between.
        static void TheClimb(LevelPlan p) => p
            .Road(16, 0, 0.5f, 0).Mobs(5, 13, 8)
            .Road(58, 0).Rock(4, 10, 2f).Rock(10, 16, 4f).Rock(16, 34, 5.9f).Rock(34, 42, 4f).Rock(42, 48, 2f)
                .Mobs(5, 9, 2, floor: 2f).Mobs(11, 15, 2, floor: 4f).Mobs(18, 32, 9, 1, true, 5.9f).Mobs(35, 41, 4, floor: 4f).Mobs(43, 47, 2, floor: 2f).Mobs(50, 57, 5).Chest(33, 5.9f)
            .Road(28, 0, -0.5f, -1f, -1f, -1f, -0.5f, 0).Mobs(6, 22, 9).Portal(26, 10, 3)
            .Road(50, 0).Slab(3, 8, 2.3f).Slab(10, 16, 4.5f).Slab(3, 8, 6.7f).Slab(18, 26, 6.7f).Slab(28, 34, 4.5f).Slab(36, 41, 2.3f)
                .Mobs(6, 20, 8).Mobs(24, 40, 9, 1).Mobs(11, 15, 2, floor: 4.5f).Mobs(19, 25, 4, floor: 6.7f).Mobs(29, 33, 2, floor: 4.5f)
            .Road(22, 0).Ambush(2, 5)
            .Road(34, 0).Rock(3, 8, 2.2f).Rock(8, 12, 4.4f).Slab(12, 20, 4.4f).Rock(20, 24, 4.4f).Slab(16.5f, 19.5f, 2.25f).Rock(24, 29, 2.2f)
                .Mobs(12.5f, 16, 5).Mobs(13, 19, 4, floor: 4.4f).Chest(22, 4.4f)
            .Road(16, 0).Slab(1.5f, 4.5f, 2.25f).Secret(5, 10, 3.6f).Mobs(11, 15, 5)
            .Road(18, 0).Mobs(4, 14, 7, 1);

        // 9. Wide ruined terraces at three heights, joined by slabs; two ambushes.
        static void Terraces(LevelPlan p) => p
            .Road(14, 0, 0.25f, 0).Mobs(5, 12, 8)
            .Road(70, 0).Rock(3, 22, 1.5f).Rock(22, 40, 3.2f).Rock(40, 52, 1.2f).Rock(52, 64, 3.2f)
                .Mobs(5, 20, 8, floor: 1.5f).Mobs(24, 38, 8, 1, false, 3.2f).Mobs(41, 51, 7, floor: 1.2f).Mobs(54, 62, 7, 0, true, 3.2f).Slab(43, 49, 3.4f).Chest(46, 3.4f)
            .Road(22, 0, -0.5f, 0).Ambush(2, 5)
            .Road(62, 0).Rock(3, 14, 2f).Rock(14, 20, 4f).Slab(20, 30, 4f).Rock(30, 36, 4f).Slab(26.5f, 29.5f, 2.2f).Rock(36, 48, 2f).Rock(48, 56, 3.6f)
                .Mobs(4, 13, 7, floor: 2f).Mobs(21, 26, 5).Mobs(21, 29, 5, floor: 4f).Mobs(37, 47, 8, 1, false, 2f).Mobs(49, 55, 4, floor: 3.6f).Chest(33, 4f)
            .Road(20, 0, 0.5f, 1f, 0.5f, 0).Mobs(4, 16, 8).Portal(18, 8, 3)
            .Road(22, 0).Ambush(2, 5)
            .Road(16, 0).Slab(1.5f, 4.5f, 2.25f).Secret(5, 10, 3.6f).Mobs(11, 15, 5)
            .Road(24, 0, 0.5f, 1f, 1f, 0.5f, 0).Mobs(5, 19, 8, 1);

        // 10. The lair: down a ruined stair past the gnawer's leavings, then the arena.
        static void LairApproach(LevelPlan p) => p
            .Road(40, 0).Rock(3, 8, 1.6f).Rock(8, 13, 3.2f).Rock(13, 22, 4.8f).Rock(22, 28, 3.2f).Rock(28, 35, 1.6f)
                .Mobs(9, 12, 2, floor: 3.2f).Mobs(14, 21, 5, 0, true, 4.8f).Mobs(29, 34, 4, floor: 1.6f)
            .Road(26, 0, -0.5f, -1f, -1f, -0.5f, 0).Mobs(5, 20, 9, 1)
            .Road(24, 0).Slab(3, 8, 2.3f).Slab(10, 16, 4.4f).Slab(18, 22, 2.3f).Mobs(5, 20, 8).Chest(13, 4.4f)
            .Road(16, 0, 0.5f, 0);
    }
}
