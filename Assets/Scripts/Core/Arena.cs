using UnityEngine;

namespace Uncrowned.Core
{
    /// <summary>
    /// Horizontal limits of where characters may walk. A combat zone narrows them
    /// to lock the player in until the wave is cleared.
    /// </summary>
    public static class Arena
    {
        public const int CharacterLayer = 8;
        public const float GroundY = 0f;

        public static float MinX;
        public static float MaxX;

        public static float ClampX(float x, float margin = 0.5f) => Mathf.Clamp(x, MinX + margin, MaxX - margin);

        /// <summary>World gravity as a multiple of Unity's 9.81: heavier, so the hero and the monsters don't float.</summary>
        public const float GravityMult = 1.5f;
        /// <summary>
        /// Every upward launch (the hero's jump, knock-ups) is multiplied by this, so it keeps its height under the
        /// heavier gravity (height = v^2 / 2g) and the levels stay passable: it just rises and lands faster.
        /// </summary>
        public static readonly float LaunchScale = Mathf.Sqrt(GravityMult);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ApplyGravity() => Physics2D.gravity = new Vector2(0f, -9.81f * GravityMult);
    }
}
