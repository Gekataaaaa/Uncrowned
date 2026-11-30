using System.Collections.Generic;

namespace Uncrowned.Player
{
    /// <summary>One effect on the hero as the HUD shows it by the portrait: icon, time left and its full length.</summary>
    public struct StatusEntry
    {
        public string icon;      // UI sprite (Resources/Art/UI/<icon>)
        public string name;
        public float left, total;
        public bool debuff;
    }

    /// <summary>A component on the hero that has timed effects to show (HeroStatus, WarriorCombat, PotionBelt).</summary>
    public interface IStatusSource
    {
        void CollectStatus(List<StatusEntry> into);
    }
}
