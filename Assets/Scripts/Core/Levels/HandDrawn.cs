namespace Uncrowned.Core.Levels
{
    /// <summary>Every location of the world, drawn by hand: ten zones of ten, in WorldMapData order.</summary>
    public static class HandDrawn
    {
        public static LocationLayout Plan(int tier, float screenW)
        {
            int zone = tier / 10, loc = tier % 10 + 1;
            if (zone == 0) return PitOfExiles.Plan(loc, screenW);
            var p = new LevelPlan(loc == 10, screenW);
            switch (zone)
            {
                case 1: WeepingHollows.Draw(p, loc); break;
                case 2: ChasmOfEchoes.Draw(p, loc); break;
                case 3: JailersDescent.Draw(p, loc); break;
                case 4: HallOfEyes.Draw(p, loc); break;
                case 5: AshenWilds.Draw(p, loc); break;
                case 6: ShatteredMarch.Draw(p, loc); break;
                case 7: GildedGate.Draw(p, loc); break;
                case 8: CathedralOfTheEye.Draw(p, loc); break;
                default: RoyalHalls.Draw(p, loc); break;
            }
            return p.End();
        }
    }
}
