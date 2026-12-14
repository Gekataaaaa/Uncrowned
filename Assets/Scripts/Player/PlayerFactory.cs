using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Player
{
    /// <summary>Builds the hero GameObject for locations and towns (with combat) or without it.</summary>
    public static class PlayerFactory
    {
        /// <summary>Half the collider height; the knight is ~29 px (~1.8 units) tall at 16 PPU.</summary>
        public const float HalfHeight = 0.9f;

        public static GameObject Create(Vector2 position, bool withCombat)
        {
            var go = new GameObject("Hero");
            go.layer = Arena.CharacterLayer;
            go.transform.position = position;

            GroundShadow.Add(go.transform, new Vector2(0, -HalfHeight), 1f);   // stays on the ground under jumps
            LevelHero.Body = go.transform;

            // Visual root sits at the feet (sprites pivot at the bottom) and is flipped to face the mouse.
            var visual = new GameObject("Visual");
            visual.transform.SetParent(go.transform, false);
            visual.transform.localPosition = new Vector3(0, -HalfHeight, 0);

            var rb = go.AddComponent<Rigidbody2D>();
            rb.gravityScale = 3f;
            rb.freezeRotation = true;
            rb.interpolation = RigidbodyInterpolation2D.Interpolate;
            rb.collisionDetectionMode = CollisionDetectionMode2D.Continuous;
            var col = go.AddComponent<BoxCollider2D>();
            // Rounded corners, same outer size: a sharp corner caught on the seam where two colliders meet at the
            // same height (a slab against a rock block) and stopped the hero dead; a round one slides over it.
            const float round = 0.1f;
            col.size = new Vector2(0.9f - 2f * round, HalfHeight * 2f - 2f * round);
            col.edgeRadius = round;
            col.sharedMaterial = LevelKit.Slippery;

            var hp = go.AddComponent<Health>();
            hp.SetMax(150f);
            hp.numberColor = new Color(1f, 0.4f, 0.4f);
            hp.Damaged += _ => GameFeel.Shake(0.12f, 0.12f);

            go.AddComponent<PlayerController>();
            go.AddComponent<HeroFx>();   // dust, splashes
            go.AddComponent<HeroStatus>();
            var look = go.AddComponent<PlayerAppearance>();
            look.Build(visual.transform, 10);
            hp.body = look.BodyRenderer;

            if (withCombat)
            {
                go.AddComponent<Mana>();
                go.AddComponent<WarriorCombat>();
                go.AddComponent<PotionBelt>();
            }
            return go;
        }
    }
}
