using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Uncrowned.Player
{
    /// <summary>
    /// Side-view movement: A/D to walk, Space (or W) to jump, S to drop through a one-way platform (Ctrl rolls, see WarriorCombat). The warrior always faces the mouse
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
        /// <summary>When set, overrides input movement (used by dash).</summary>
        public Vector2? ForcedVelocity { get; set; }
        /// <summary>Added to the walk speed (a boss pulling the hero in), 0 = none.</summary>
        public float Push { get; set; }
        /// <summary>While set, replaces the walk speed (the roll); gravity, ramps and jumps' height work as usual.</summary>
        public float? RollSpeed { get; set; }
        /// <summary>A/D held this frame: -1, 0 or +1.</summary>
        public float MoveInput => moveX;

        Rigidbody2D rb;
        Health health;
        Transform visual;
        float moveX;
        bool jumpQueued, dropQueued;
        Collider2D ownCollider, standingOn, droppedThrough;
        float dropTimer, sinceJump = 99f, airTime, gravity = 3f;
        bool jumped;

        void Awake()
        {
            rb = GetComponent<Rigidbody2D>();
            gravity = rb.gravityScale;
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
                if ((kb.spaceKey.wasPressedThisFrame || kb.wKey.wasPressedThisFrame || kb.upArrowKey.wasPressedThisFrame) && Grounded && !RollSpeed.HasValue && SpeedMultiplier > 0 && StatusSlow > 0) jumpQueued = true;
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

        /// <summary>Turns the warrior to `side` (+1 right, -1 left) right now, ignoring the lock.</summary>
        public void Face(int side)
        {
            Facing = side >= 0 ? 1 : -1;
            if (visual != null) visual.localScale = new Vector3(Facing, 1, 1);
        }

        /// <summary>Turns the warrior toward the cursor right now, ignoring the lock.</summary>
        public void FaceAim()
        {
            if (Mathf.Abs(Aim.x) > 0.02f) Facing = Aim.x > 0 ? 1 : -1;
            if (visual != null) visual.localScale = new Vector3(Facing, 1, 1);
        }

        void FixedUpdate()
        {
            // A thin box as wide as the feet, not one ray from the middle: on a ramp the body rests on its lower
            // corner, the middle hangs ~0.4 above the slope, and a ray missed it - the hero counted as falling
            // and slid down every slope.
            var hit = Physics2D.BoxCast(rb.position, new Vector2(0.8f, 0.1f), 0f, Vector2.down, PlayerFactory.HalfHeight + 0.05f, 1 << 0);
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
                rb.linearVelocity = ForcedVelocity.Value;   // (gravity is the dash's business meanwhile)
            }
            else
            {
                float vy = rb.linearVelocity.y;
                if (jumpQueued) { vy = jumpSpeed * Arena.LaunchScale; jumpQueued = false; jumped = true; sinceJump = 0f; Grounded = false; }   // same height under the heavier gravity
                float vx = (RollSpeed ?? moveX * speed * SpeedMultiplier * StatusSlow) + Push;
                // On a ramp: walk along it and stand still on it (no gravity pulling him down the slope, no hop off
                // its top when walking down).
                var n = hit.normal;
                if (Grounded && sinceJump > 0.15f && n.y > 0.3f && n.y < 0.98f)
                {
                    rb.gravityScale = 0f;
                    rb.linearVelocity = new Vector2(n.y, -n.x) * vx;
                }
                else
                {
                    rb.gravityScale = gravity;
                    rb.linearVelocity = new Vector2(vx, vy);
                }
            }

            var p = rb.position;
            float cx = Arena.ClampX(p.x);
            if (cx != p.x) rb.position = new Vector2(cx, p.y);
        }
    }
}
