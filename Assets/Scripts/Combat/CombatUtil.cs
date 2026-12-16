using System.Collections.Generic;
using Uncrowned.Enemies;
using UnityEngine;

namespace Uncrowned.Combat
{
    public static class CombatUtil
    {
        static readonly List<Collider2D> Hits = new();
        static readonly List<Enemy> Result = new();
        static readonly RaycastHit2D[] Line = new RaycastHit2D[8];
        static ContactFilter2D wallFilter;
        static bool wallFilterSet;

        /// <summary>Living enemies inside a circle, optionally limited to an arc around a direction; never through a wall.</summary>
        public static List<Enemy> EnemiesInArc(Vector2 origin, Vector2 dir, float radius, float arcDegrees)
        {
            Result.Clear();
            Hits.Clear();
            var filter = new ContactFilter2D().NoFilter();
            Physics2D.OverlapCircle(origin, radius, filter, Hits);
            foreach (var col in Hits)
            {
                var e = col.GetComponentInParent<Enemy>();
                if (e == null || e.Health.IsDead || Result.Contains(e)) continue;
                if (arcDegrees < 360f)
                {
                    Vector2 to = (Vector2)e.transform.position - origin;
                    if (to.sqrMagnitude > 0.0001f && Vector2.Angle(dir, to) > arcDegrees * 0.5f) continue;
                }
                if (!CanSee(origin, e)) continue;
                Result.Add(e);
            }
            return Result;
        }

        /// <summary>The enemy's middle or its top can be seen from `origin` (a mob half behind a corner still gets hit).</summary>
        static bool CanSee(Vector2 origin, Enemy e)
        {
            Vector2 mid = e.transform.position;
            if (Clear(origin, mid)) return true;
            var col = e.GetComponent<Collider2D>();
            return col != null && Clear(origin, new Vector2(mid.x, col.bounds.max.y - 0.1f));
        }

        /// <summary>
        /// Nothing solid between the two points: walls, ledges, the ground and the wall of a secret room not found yet
        /// (Grounding.ShotMask) stop a blow or a shot; one-way platforms and triggers do not.
        /// </summary>
        public static bool Clear(Vector2 from, Vector2 to)
        {
            if (!wallFilterSet)
            {
                wallFilter = new ContactFilter2D { useTriggers = false };
                wallFilter.SetLayerMask(Core.Grounding.ShotMask);
                wallFilterSet = true;
            }
            int n = Physics2D.Linecast(from, to, wallFilter, Line);
            for (int i = 0; i < n; i++)
                if (!Line[i].collider.usedByEffector && Line[i].collider.GetComponentInParent<Enemy>() == null) return false;
            return true;
        }
    }
}
