using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Uncrowned.Player
{
    /// <summary>
    /// Side-view movement: A/D to walk, Space to jump, S to drop through a one-way platform. The warrior always faces the mouse
    /// and skills are aimed at the cursor; walking never turns him around.
    /// </summary>
    [RequireComponent(typeof(Rigidbody2D), typeof(Health))]
    public class PlayerController : MonoBehaviour
    {
        public float speed = 5.5f;
        public float jumpSpeed = 13f;

        /// <summary>+1 when the mouse is to the right, -1 when to the left.</summary>
        public int Facing { get; private set; } = 1;
        /// <summary>Normalized direction from the warrior to the mouse cursor.</summary>
        public Vector2 Aim { get; private set; } = Vector2.right;
        public bool Grounded { get; private set; }
        /// <summary>
        /// In the air for the animation: after a jump, or after a real fall (longer than a step down). Walking up a
        /// ramp or stepping off a low step keeps the walk cycle instead of flashing the jump and fall frames.
        /// </summary>
        public bool Airborne => !Grounded && (jumped || airTime > 0.2f);

        /// <summary>Multiplier set by combat (slower while swinging, 0 while rooted).</summary>
        public float SpeedMultiplier { get; set; } = 1f;
        /// <summary>Walk speed from status effects (frost from empowered monsters), 1 = normal.</summary>
        public float StatusSlow { get; set; } = 1f;
        /// <summary>Walk speed from a potion (Quicksilver), 1 = normal.</summary>
        public float PotionSpeed { get; set; } = 1f;
        /// <summary>When set, overrides input movement (used by dash).</summary>
        public Vector2? ForcedVelocity { get; set; }

        Rigidbody2D rb;
        Health health;
        Transform visual;
        float moveX;
        bool jumpQueued, dropQueued;
        Collider2D ownCollider, standingOn, droppedThrough;
        float dropTimer, sinceJump = 99f, airTime;
        bool jumped;

        void Awake()
        {
            rb = GetComponent<Rigidbody2D>();
            health = GetComponent<Health>();
            ownCollider = GetComponent<Collider2D>();
        }

        void Start()
        {
            visual = transform.Find("Visual");
        }

        void Update()
        {
            moveX = 0;
            if (health.IsDead) return;

            var kb = Keyboard.current;
            if (kb != null)
            {
                if (kb.aKey.isPressed || kb.leftArrowKey.isPressed) moveX -= 1;
                if (kb.dKey.isPressed || kb.rightArrowKey.isPressed) moveX += 1;
                if ((kb.spaceKey.wasPressedThisFrame || kb.wKey.wasPressedThisFrame) && Grounded && SpeedMultiplier > 0) jumpQueued = true;
                if ((kb.sKey.wasPressedThisFrame || kb.downArrowKey.wasPressedThisFrame) && Grounded) dropQueued = true;
            }

            var mouse = Mouse.current;
            var cam = Camera.main;
            if (mouse != null && cam != null)
            {
                Vector2 world = cam.ScreenToWorldPoint(mouse.position.ReadValue());
                Vector2 dir = world - (Vector2)transform.position;
                if (dir.sqrMagnitude > 0.01f) Aim = dir.normalized;
            }

            if (!FacingLocked) FaceAim();
        }

        /// <summary>While true the warrior keeps his current facing (set by combat for the length of an action animation).</summary>
        public bool FacingLocked { get; set; }

        /// <summary>Turns the warrior toward the cursor right now, ignoring the lock.</summary>
        public void FaceAim()
        {
            if (Mathf.Abs(Aim.x) > 0.02f) Facing = Aim.x > 0 ? 1 : -1;
            if (visual != null) visual.localScale = new Vector3(Facing, 1, 1);
        }

        void FixedUpdate()
        {
            var hit = Physics2D.Raycast(rb.position, Vector2.down, PlayerFactory.HalfHeight + 0.1f, 1 << 0);
            // Moving up only counts as leaving the ground right after a jump: walking up a ramp lifts the body too.
            sinceJump += Time.fixedDeltaTime;
            // (Not on one-way platforms: rising through one, the ray finds it under the feet mid-jump.)
            Grounded = hit.collider != null && (rb.linearVelocity.y <= 0.1f || sinceJump > 0.15f && !hit.collider.usedByEffector);
            standingOn = Grounded ? hit.collider : null;

            // Drop through: ignore that one platform for a moment.
            if (dropQueued)
            {
                dropQueued = false;
                if (standingOn != null && standingOn.usedByEffector)
                {
                    droppedThrough = standingOn;
                    Physics2D.IgnoreCollision(ownCollider, droppedThrough, true);
                    dropTimer = 0.35f;
                    Grounded = false;
                }
            }
            if (Grounded && sinceJump > 0.15f) { jumped = false; airTime = 0f; }
            else airTime += Time.fixedDeltaTime;

            if (droppedThrough != null && (dropTimer -= Time.fixedDeltaTime) <= 0)
            {
                Physics2D.IgnoreCollision(ownCollider, droppedThrough, false);
                droppedThrough = null;
            }

            if (ForcedVelocity.HasValue)
            {
                rb.linearVelocity = ForcedVelocity.Value;
            }
            else
            {
                float vy = rb.linearVelocity.y;
                if (jumpQueued) { vy = jumpSpeed * Arena.LaunchScale; jumpQueued = false; jumped = true; sinceJump = 0f; Grounded = false; }   // same height under the heavier gravity
                rb.linearVelocity = new Vector2(moveX * speed * SpeedMultiplier * StatusSlow * PotionSpeed, vy);
            }

            var p = rb.position;
            float cx = Arena.ClampX(p.x);
            if (cx != p.x) rb.position = new Vector2(cx, p.y);
        }
    }
}
