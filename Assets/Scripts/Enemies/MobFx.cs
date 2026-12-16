using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Uncrowned.Enemies
{
    /// <summary>
    /// The Murmur Moth's Pollen Cloud (MobMoves.Kind.Cloud): a patch of glowing dust (the mob's fx frames) that sinks
    /// onto the floor where the hero stood, hangs there 2 s and hurts him every half second while he is inside it.
    /// </summary>
    public class MobCloud : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        const float Sink = 0.6f, Hang = 2f, Fade = 0.4f, Tick = 0.5f, HalfWidth = 1.0f, Height = 1.3f;

        Sprite[] frames;
        SpriteRenderer sr;
        Health target;
        float damage, startY, floorY, startX, endX, age, tick;

        /// <summary>The same cloud breathed out along the floor: from the mob's feet to 2 units ahead of it.</summary>
        public static void Puff(string look, Vector2 feet, float dir, Health target, float damage)
        {
            Spawn(look, feet.x + dir * 0.7f, target, damage, "Ash Cloud", feet.y, feet.x + dir * 2f);
        }

        public static void Spawn(string look, float x, Health target, float damage) => Spawn(look, x, target, damage, "Pollen Cloud", null, x);

        static void Spawn(string look, float x, Health target, float damage, string title, float? along, float toX)
        {
            var frames = new Sprite[3];
            for (int k = 0; k < 3; k++) frames[k] = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_{k}", warnIfMissing: false);
            if (frames[0] == null || target == null) return;
            var hit = Physics2D.Raycast(target.transform.position, Vector2.down, 12f, 1 << 0);
            float floor = along ?? (hit.collider != null ? hit.point.y : Arena.GroundY);
            float top = along ?? floor + 3f;
            var go = new GameObject(title);
            go.transform.position = new Vector3(x, top, 0);
            var c = go.AddComponent<MobCloud>();
            c.frames = frames;
            c.sr = SpriteFactory.AddRenderer(go, frames[0], new Color(1, 1, 1, 0), 18);
            c.target = target;
            c.damage = damage;
            c.startY = top;
            c.startX = x;
            c.endX = toX;
            c.floorY = floor;
            c.tick = 0.25f;
        }

        void Update()
        {
            age += Time.deltaTime;
            float y = Mathf.Lerp(startY, floorY, Mathf.SmoothStep(0, 1, age / Sink));
            transform.position = new Vector3(Mathf.Lerp(startX, endX, 1f - Mathf.Pow(1f - Mathf.Clamp01(age / Sink), 2f)), y, 0);
            sr.sprite = frames[(int)(age * 8) % frames.Length];
            float a = age < 0.2f ? age / 0.2f : age > Sink + Hang ? 1f - (age - Sink - Hang) / Fade : 1f;
            sr.color = new Color(1, 1, 1, Mathf.Clamp01(a) * (startY > floorY ? 0.9f : 0.6f));   // breathed ash is thin: the fight shows through
            if (age > Sink + Hang + Fade) { Destroy(gameObject); return; }
            if (target == null || target.IsDead || age > Sink + Hang) return;
            if ((tick -= Time.deltaTime) > 0) return;
            tick = Tick;
            var p = target.transform.position;
            float feet = p.y - 0.9f;
            if (Mathf.Abs(p.x - transform.position.x) < HalfWidth && feet < y + Height && feet > y - 0.3f) target.TakeDamage(damage, by: by);
        }
    }

    /// <summary>A ring of sound (the mob's fx frame 0) swelling out from a point and fading: the Shrieker's scream.</summary>
    public class MobRing : MonoBehaviour
    {
        const float Life = 0.4f;
        SpriteRenderer sr;
        Vector2 centre;
        float radius, age;

        public static void Spawn(string look, Vector2 centre, float radius)
        {
            var sprite = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_0", warnIfMissing: false);
            if (sprite == null) return;
            var go = new GameObject("Sound Ring");
            var r = go.AddComponent<MobRing>();
            r.sr = SpriteFactory.AddRenderer(go, sprite, Color.white, 18);
            r.centre = centre;
            r.radius = radius;
            r.Place(0.15f);
        }

        void Place(float k)
        {
            // the sprite stands on its bottom row (Mobs importer): lift it by its scaled half height to centre it
            float units = sr.sprite.rect.height / ArtKit.PPU;
            float scale = Mathf.Max(0.05f, k * radius * 2f / units);
            transform.localScale = Vector3.one * scale;
            transform.position = new Vector3(centre.x, centre.y - units * scale / 2f, 0);
        }

        void Update()
        {
            age += Time.deltaTime;
            float k = Mathf.Clamp01(age / Life);
            Place(Mathf.Lerp(0.15f, 1f, 1f - (1f - k) * (1f - k)));
            sr.color = new Color(1, 1, 1, 1f - k);
            if (age >= Life) Destroy(gameObject);
        }
    }

    /// <summary>Shoves the hero sideways for a moment (the Moth's Wing Gust), through PlayerController.Push, then lets go.</summary>
    public class HeroShove : MonoBehaviour
    {
        const float Time0 = 0.3f;
        Player.PlayerController pc;
        float v, t;

        public static void Apply(Health hero, float velocity)
        {
            if (hero == null) return;
            var pc = hero.GetComponent<Player.PlayerController>();
            if (pc == null) return;
            var s = hero.gameObject.AddComponent<HeroShove>();
            s.pc = pc;
            s.v = velocity;
        }

        void Update()
        {
            t += Time.deltaTime;
            pc.Push = v * Mathf.Max(0, 1 - t / Time0);
            if (t >= Time0) { pc.Push = 0; Destroy(this); }
        }

        void OnDestroy()
        {
            if (pc != null) pc.Push = 0;
        }
    }

    /// <summary>
    /// The Echo's echo strike: a faint teal copy of the mob left where it struck. It holds the claw's raised frame,
    /// then 0.5 s after the first hit plays the rake again and hits the hero if he is still within reach of it.
    /// </summary>
    public class MobEcho : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        const float Delay = 0.5f, Hold = 0.35f, Fade = 0.3f;
        static readonly Color Tint = new(0.55f, 0.95f, 1f, 0.5f);

        Sprite[] frames;
        SpriteRenderer sr;
        Health target;
        float damage, reach, age;
        bool hit;

        /// <summary>`anim` is the mob's claw: frame 1 the raised hold, then the rake (frame 3 is the blow).</summary>
        public static void Spawn(string look, string anim, SpriteRenderer body, Health target, float damage, float reach)
        {
            if (body == null || target == null) return;
            var list = new System.Collections.Generic.List<Sprite>();
            for (int k = 0; k < 12; k++)
            {
                var f = ArtKit.Sprite($"Mobs/Anim/{look}/{anim}/{anim}_{k}", warnIfMissing: false);
                if (f == null) break;
                list.Add(f);
            }
            if (list.Count < 4) return;
            var go = new GameObject("Echo Strike");
            go.transform.position = body.transform.position;
            var e = go.AddComponent<MobEcho>();
            e.frames = list.ToArray();
            e.sr = SpriteFactory.AddRenderer(go, e.frames[1], Tint, body.sortingOrder - 1);
            e.sr.flipX = body.flipX;
            e.target = target;
            e.damage = damage;
            e.reach = reach;
        }

        void Update()
        {
            age += Time.deltaTime;
            // raised (frame 1) until the rake: frames 2, 3 (the blow, at Delay), 4, 5, then it fades
            int f = age < Hold ? 1 : age < Delay ? 2 : age < Delay + 0.2f ? 3 : age < Delay + 0.33f ? 4 : 5;
            sr.sprite = frames[Mathf.Min(f, frames.Length - 1)];
            float end = Delay + 0.45f;
            float a = age < 0.1f ? age / 0.1f : age > end ? 1f - (age - end) / Fade : 1f;
            sr.color = new Color(Tint.r, Tint.g, Tint.b, Tint.a * Mathf.Clamp01(a));
            if (!hit && age >= Delay)
            {
                hit = true;
                if (target != null && !target.IsDead)
                {
                    var d = target.transform.position - transform.position;
                    float dir = sr.flipX ? 1f : -1f;   // sprites face left
                    if (d.x * dir > -0.4f && Mathf.Abs(d.x) <= reach + 0.4f && Mathf.Abs(d.y) < 2f) target.TakeDamage(damage, by: by);
                }
            }
            if (age > end + Fade) Destroy(gameObject);
        }
    }

    /// <summary>
    /// The Bridge Hanged's Lasso (MobMoves.Kind.Lasso): a noose (the mob's fx frame 0) flies from his hand at the hero
    /// on a taut 1 px rope; if it catches him (he did not roll or dodge) it hurts a little and hauls him in to the
    /// hanged man's reach (HeroShove), then lets go. A missed noose drops and is drawn back.
    /// </summary>
    public class MobLasso : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        const float Fly = 0.22f, Pull = 0.3f, Back = 0.25f, Catch = 0.8f;
        static readonly Color Hemp = new(0.58f, 0.48f, 0.31f);

        Transform mob, rope, noose;
        Health target;
        float dir, damage, age;
        Vector2 from, end;
        int phase;                // 0 flying, 1 pulling, 2 dropped / drawn back

        Vector2? miss;            // he got behind the thrower: the noose flies here, ahead of it, and catches nothing

        public static void Spawn(string look, Transform mob, float dir, Vector2? miss, Health target, float damage)
        {
            var sprite = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_0", warnIfMissing: false);
            if (sprite == null || target == null) return;
            var go = new GameObject("Lasso");
            var l = go.AddComponent<MobLasso>();
            l.mob = mob;
            l.dir = dir;
            l.miss = miss;
            l.target = target;
            l.damage = damage;
            var r = new GameObject("Rope");
            r.transform.SetParent(go.transform, false);
            SpriteFactory.AddRenderer(r, SpriteFactory.Square, Hemp, 16);
            l.rope = r.transform;
            var n = new GameObject("Noose");
            n.transform.SetParent(go.transform, false);
            SpriteFactory.AddRenderer(n, sprite, Color.white, 17);
            l.noose = n.transform;
            l.from = l.Hand();
            l.end = l.from;
            l.Place();
        }

        // the hand at his chest, a little ahead of him (frames: 9 px ahead, 21 px over the feet)
        Vector2 Hand() => mob == null ? from : (Vector2)mob.position + new Vector2(dir * 0.55f, 1.3f);   // `mob` is the body sprite, its pivot at the feet
        Vector2 Chest() => (Vector2)target.transform.position + new Vector2(0, 0.2f);

        void Update()
        {
            age += Time.deltaTime;
            if (mob == null || target == null) { Destroy(gameObject); return; }
            from = Hand();
            if (phase == 0)
            {
                end = Vector2.Lerp(from, miss ?? Chest(), Mathf.Clamp01(age / Fly));
                if (age >= Fly)
                {
                    bool caught = false;
                    if (miss == null && !target.IsDead && Vector2.Distance(end, Chest()) < Catch && CombatUtil.Clear(from, end))
                    {
                        float before = target.Current;
                        target.TakeDamage(damage, by: by);
                        caught = before > target.Current;
                    }
                    if (caught)
                    {
                        // pulled to just in front of him: the shove fades to 0 over its 0.3 s, so it covers v0 * 0.15
                        float dist = Mathf.Abs(target.transform.position.x - mob.position.x) - 1.3f;
                        if (dist > 0) HeroShove.Apply(target, Mathf.Clamp(-dir * dist / 0.15f, -40f, 40f));
                        phase = 1;
                    }
                    else phase = 2;
                    age = 0;
                }
            }
            else if (phase == 1)
            {
                end = Chest();
                if (age >= Pull) { phase = 2; age = 0; }
            }
            else
            {
                // drops to the floor and slides back into his hand
                var floor = new Vector2(end.x, Mathf.Min(end.y, mob.position.y + 0.1f));
                end = Vector2.Lerp(Vector2.Lerp(end, floor, 0.3f), from, Mathf.Clamp01(age / Back));
                if (age >= Back) { Destroy(gameObject); return; }
            }
            Place();
        }

        void Place()
        {
            var d = end - from;
            rope.position = (from + end) / 2f;
            rope.rotation = Quaternion.Euler(0, 0, Mathf.Atan2(d.y, d.x) * Mathf.Rad2Deg);
            rope.localScale = new Vector3(Mathf.Max(d.magnitude, 0.01f), 1f / ArtKit.PPU, 1);
            // the noose sprite stands on its bottom row: lift it by half its height to centre it on the rope's end
            noose.position = end - new Vector2(0, 4.5f / ArtKit.PPU);
        }
    }

    /// <summary>
    /// A thrown thing on an arc (MobMoves.Kind.Lob, the Turnkey's keys): the mob's fx frame 0 flies spinning from its
    /// hand to where the hero stood, a shadow growing on the floor there until it lands; it hurts only if it lands on
    /// him (stepped out of, rolled through).
    /// </summary>
    public class MobLob : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        const float Flight = 0.6f, Arc = 2.4f, Half = 0.6f;

        Transform pic, mark;
        SpriteRenderer markSr;
        Health target;
        Vector2 from, to;
        float damage, age, spin;

        string look;
        float fire;   // what the flames it bursts into do a tick, 0 = it does not burst

        /// <summary>`fire` over 0: a flask of burning oil (the mob's fx 3; its fx 0-2 are the flames).</summary>
        public static void Spawn(string look, Transform body, float dir, Vector2 at, Health target, float damage, float fire = 0f)
        {
            var sprite = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_{(fire > 0 ? 3 : 0)}", warnIfMissing: false);
            if (sprite == null || target == null || body == null) return;
            var go = new GameObject("Thrown");
            var l = go.AddComponent<MobLob>();
            l.look = look;
            l.fire = fire;
            l.target = target;
            l.damage = damage;
            l.spin = -dir * 720f;
            // the floor where the hero is, which may be higher or lower than the mob's (the body sprite's pivot is at its feet)
            float floor = Grounding.Floor(at, 12f, out var under) ? under.y : body.position.y;
            l.from = (Vector2)body.position + new Vector2(dir * 0.3f, 2.2f);
            l.to = new Vector2(at.x, floor + 0.1f);
            go.transform.position = l.from;
            var p = new GameObject("Picture");   // the sprite stands on its bottom row: centre it to spin
            p.transform.SetParent(go.transform, false);
            p.transform.localPosition = new Vector3(0, -sprite.rect.height / 2f / ArtKit.PPU, 0);
            SpriteFactory.AddRenderer(p, sprite, Color.white, 19);
            l.pic = go.transform;
            var m = new GameObject("Mark");
            m.transform.position = new Vector3(l.to.x, floor + 0.04f, 0);
            l.markSr = SpriteFactory.AddRenderer(m, SpriteFactory.Circle, new Color(0.05f, 0.03f, 0.08f, 0f), 4);
            l.mark = m.transform;
            l.mark.localScale = new Vector3(0.3f, 0.08f, 1);
        }

        void Update()
        {
            age += Time.deltaTime;
            float u = Mathf.Clamp01(age / Flight);
            pic.position = Vector2.Lerp(from, to, u) + Vector2.up * (Arc * 4f * u * (1 - u));
            pic.rotation = Quaternion.Euler(0, 0, spin * u);
            mark.localScale = new Vector3(Mathf.Lerp(0.3f, 2f * Half, u), Mathf.Lerp(0.08f, 0.22f, u), 1);
            markSr.color = new Color(0.05f, 0.03f, 0.08f, 0.55f * u);
            if (u < 1) return;
            if (target != null && !target.IsDead && !target.Invulnerable)
            {
                var h = target.transform.position;
                if (Mathf.Abs(h.x - to.x) < Half + 0.3f && h.y - to.y < 1.8f && h.y - to.y > 0.5f) target.TakeDamage(damage, by: by);
            }
            GameFeel.Shake(0.05f, 0.08f);
            if (fire > 0)
            {
                var acting = Blow.Acting;
                Blow.Acting = by;   // the fire keeps the thrower's name
                MobFireTrail.Lay(look, to, target, fire);
                Blow.Acting = acting;
            }
            Destroy(mark.gameObject);
            Destroy(gameObject);
        }
    }

    /// <summary>
    /// The Brazier Imp's Spill: three coals (the mob's fx 0) thrown from the brazier in short arcs onto the floor round
    /// the hero; where they land a patch of fire (fx 1-3) burns 3 s and hurts the hero standing in it every 0.5 s.
    /// </summary>
    public class MobCoals : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        const float Flight = 0.5f, Burn = 3f, Fade = 0.4f, Tick = 0.5f, HalfWidth = 1.0f;

        Sprite[] fire;
        Transform[] coals;
        Vector2 from;
        float[] toX;
        SpriteRenderer patch;
        Health target;
        float damage, floorY, age, tick, centreX;

        public static void Spawn(string look, Vector2 brazier, Vector2 at, Health target, float damage)
        {
            var coal = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_0", warnIfMissing: false);
            if (coal == null || target == null) return;
            var hit = Physics2D.Raycast(at, Vector2.down, 12f, 1 << 0);
            float floor = hit.collider != null ? hit.point.y : Arena.GroundY;
            var go = new GameObject("Spilled Coals");
            var c = go.AddComponent<MobCoals>();
            c.fire = new Sprite[3];
            for (int k = 0; k < 3; k++) c.fire[k] = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_{k + 1}", warnIfMissing: false);
            c.target = target;
            c.damage = damage;
            c.floorY = floor;
            c.from = brazier;
            c.centreX = Grounding.FitX(at.x, floor, 0.8f);
            c.toX = new[] { c.centreX - 0.6f, c.centreX, c.centreX + 0.6f };
            c.coals = new Transform[3];
            for (int k = 0; k < 3; k++)
            {
                var o = new GameObject("Coal");
                o.transform.SetParent(go.transform, false);
                var pic = new GameObject("Picture");   // the sprite stands on its bottom row: centre it to spin
                pic.transform.SetParent(o.transform, false);
                pic.transform.localPosition = new Vector3(0, -coal.rect.height / 2f / ArtKit.PPU, 0);
                SpriteFactory.AddRenderer(pic, coal, Color.white, 19);
                o.transform.position = brazier;
                c.coals[k] = o.transform;
            }
        }

        void Update()
        {
            age += Time.deltaTime;
            if (age < Flight)
            {
                float u = age / Flight;
                for (int k = 0; k < coals.Length; k++)
                {
                    var to = new Vector2(toX[k], floorY + 0.15f);
                    coals[k].position = Vector2.Lerp(from, to, u) + Vector2.up * (0.8f * 4f * u * (1 - u));
                    coals[k].rotation = Quaternion.Euler(0, 0, 540f * u * (k - 1 + 0.5f));
                }
                return;
            }
            if (patch == null)
            {
                foreach (var t in coals) Destroy(t.gameObject);
                if (fire[0] == null) { Destroy(gameObject); return; }
                var p = new GameObject("Fire Patch");
                p.transform.SetParent(transform, false);
                p.transform.position = new Vector3(centreX, floorY - 0.05f, 0);
                patch = SpriteFactory.AddRenderer(p, fire[0], Color.white, 17);
                tick = 0.1f;
            }
            float t2 = age - Flight;
            patch.sprite = fire[(int)(t2 * 10) % fire.Length];
            float a = t2 > Burn ? 1f - (t2 - Burn) / Fade : 1f;
            patch.color = new Color(1, 1, 1, Mathf.Clamp01(a));
            if (t2 > Burn + Fade) { Destroy(gameObject); return; }
            if (target == null || target.IsDead || t2 > Burn) return;
            if ((tick -= Time.deltaTime) > 0) return;
            tick = Tick;
            var h = target.transform.position;
            if (Mathf.Abs(h.x - centreX) < HalfWidth && h.y - floorY < 1.4f && h.y - floorY > 0.6f) target.TakeDamage(damage, by: by);
        }
    }

    /// <summary>
    /// The Living Cage's Cage Drop: a shadow grows on the floor under the hero for `Warn` seconds, then a cage (the
    /// mob's fx 0) drops onto it from above. The hero under it (not rolling) is hurt and shut in: rooted `Trap` seconds
    /// while the cage stands round him; then it fades.
    /// </summary>
    public class MobCageDrop : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        const float Warn = 0.7f, Fall = 0.15f, Trap = 1.2f, Fade = 0.3f, Half = 0.75f, Height = 6f;

        Transform cage, mark;
        SpriteRenderer cageSr, markSr;
        Health target;
        float damage, floorY, age, x;
        bool landed;

        public static void Spawn(string look, Health target, float damage)
        {
            var sprite = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_0", warnIfMissing: false);
            if (sprite == null || target == null) return;
            var hit = Physics2D.Raycast(target.transform.position, Vector2.down, 12f, 1 << 0);
            float floor = hit.collider != null ? hit.point.y : Arena.GroundY;
            var go = new GameObject("Cage Drop");
            var d = go.AddComponent<MobCageDrop>();
            d.target = target;
            d.damage = damage;
            d.floorY = floor;
            d.x = target.transform.position.x;
            var c = new GameObject("Cage");
            c.transform.SetParent(go.transform, false);
            c.transform.position = new Vector3(d.x, floor + Height, 0);
            d.cageSr = SpriteFactory.AddRenderer(c, sprite, new Color(1, 1, 1, 0), 17);   // the sprite stands on its bottom row
            d.cage = c.transform;
            var m = new GameObject("Shadow");
            m.transform.SetParent(go.transform, false);
            m.transform.position = new Vector3(d.x, floor + 0.04f, 0);
            d.markSr = SpriteFactory.AddRenderer(m, SpriteFactory.Circle, new Color(0.05f, 0.03f, 0.08f, 0f), 4);
            d.mark = m.transform;
            d.mark.localScale = new Vector3(0.3f, 0.08f, 1);
        }

        void Update()
        {
            age += Time.deltaTime;
            if (age < Warn + Fall)
            {
                float u = Mathf.Clamp01(age / Warn);
                mark.localScale = new Vector3(Mathf.Lerp(0.3f, 2f * Half + 0.2f, u), Mathf.Lerp(0.08f, 0.24f, u), 1);
                markSr.color = new Color(0.05f, 0.03f, 0.08f, 0.6f * u);
                float f = Mathf.Clamp01((age - Warn) / Fall);
                cage.position = new Vector3(x, floorY + Height * (1 - f * f), 0);
                cageSr.color = new Color(1, 1, 1, age > Warn - 0.15f ? 1f : 0f);
                return;
            }
            if (!landed)
            {
                landed = true;
                cage.position = new Vector3(x, floorY, 0);
                cageSr.color = Color.white;
                GameFeel.Shake(0.08f, 0.12f);
                if (target != null && !target.IsDead && !target.Invulnerable)
                {
                    var h = target.transform.position;
                    if (Mathf.Abs(h.x - x) < Half && h.y - floorY < 2f && h.y - floorY > 0.6f)
                    {
                        target.TakeDamage(damage, by: by);
                        target.GetComponent<Player.HeroStatus>()?.Root(Trap);
                    }
                }
            }
            float t = age - Warn - Fall;
            markSr.color = new Color(0.05f, 0.03f, 0.08f, Mathf.Clamp01(0.6f * (1 - t / Trap)));
            if (t > Trap) cageSr.color = new Color(1, 1, 1, Mathf.Clamp01(1 - (t - Trap) / Fade));
            if (t > Trap + Fade) Destroy(gameObject);
        }
    }

    /// <summary>A burst of dust on the floor (the mob's fx frames `first`..`first+count-1`), played once: the Living
    /// Cage's slam.</summary>
    public class MobDust : MonoBehaviour
    {
        const float Frame = 0.08f;
        Sprite[] frames;
        SpriteRenderer sr;
        float age;

        public static void Spawn(string look, Vector2 at, int first, int count)
        {
            var frames = new Sprite[count];
            for (int k = 0; k < count; k++) frames[k] = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_{first + k}", warnIfMissing: false);
            if (frames[0] == null || !Grounding.Floor(at + Vector2.up * 0.4f, 0.9f, out at)) return;   // none over an edge
            var go = new GameObject("Dust");
            go.transform.position = at;   // the sprite stands on its bottom row
            var d = go.AddComponent<MobDust>();
            d.frames = frames;
            d.sr = SpriteFactory.AddRenderer(go, frames[0], Color.white, 18);
        }

        void Update()
        {
            age += Time.deltaTime;
            int i = (int)(age / Frame);
            if (i >= frames.Length) { Destroy(gameObject); return; }
            sr.sprite = frames[i];
        }
    }

    /// <summary>
    /// The Eye Courtier's Offering (MobMoves.Kind.Roll): three eyes (the mob's fx 0-3, a ball rolling) tipped off its
    /// platter roll along the floor at the hero one after another; each hurts him once if it rolls into him while he
    /// is on the ground (jumped over), and rolls on along the floor until it fades, its floor ends or it meets a wall.
    /// </summary>
    public class MobRoll : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        const float Speed = 5f, Range = 8f, Gap = 0.22f, Half = 0.35f;

        Sprite[] frames;
        SpriteRenderer[] eyes;
        bool[] spent, gone;
        Vector2[] feet;
        Health target;
        float damage, dir, age;

        public static void Spawn(string look, Transform body, float dir, Health target, float damage)
        {
            var f0 = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_0", warnIfMissing: false);
            // the body sprite's pivot is at its feet
            if (f0 == null || target == null || body == null || !Grounding.Floor(body.position + Vector3.up * 0.8f, 1.6f, out var start)) return;
            Grounding.Along(ref start, dir * 0.6f);
            var go = new GameObject("Rolling Eyes");
            var r = go.AddComponent<MobRoll>();
            r.frames = new Sprite[4];
            for (int k = 0; k < 4; k++) r.frames[k] = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_{k}", warnIfMissing: false) ?? f0;
            r.target = target;
            r.damage = damage;
            r.dir = dir;
            r.eyes = new SpriteRenderer[3];
            r.spent = new bool[3];
            r.gone = new bool[3];
            r.feet = new[] { start, start, start };
            for (int k = 0; k < 3; k++)
            {
                var o = new GameObject("Eye");
                o.transform.SetParent(go.transform, false);
                o.transform.position = start;
                r.eyes[k] = SpriteFactory.AddRenderer(o, f0, Color.white, 17);
                r.eyes[k].flipX = dir > 0;   // drawn rolling left
                r.eyes[k].enabled = false;
            }
        }

        void Update()
        {
            age += Time.deltaTime;
            bool alive = false;
            for (int k = 0; k < eyes.Length; k++)
            {
                float t = age - k * Gap;
                if (t < 0) { alive = true; continue; }
                float d = t * Speed;
                if (!gone[k]) gone[k] = d > Range || !Grounding.Along(ref feet[k], dir * Mathf.Min(t, Time.deltaTime) * Speed);
                if (gone[k]) { eyes[k].enabled = false; continue; }
                alive = true;
                var sr = eyes[k];
                sr.enabled = true;
                float x = feet[k].x, floorY = feet[k].y;
                sr.transform.position = feet[k];
                sr.sprite = frames[(int)(d / 0.3f) % frames.Length];   // one frame per 0.3 units rolled
                sr.color = new Color(1, 1, 1, Mathf.Clamp01((Range - d) / 0.6f));
                if (spent[k] || target == null || target.IsDead || target.Invulnerable) continue;
                // the hero's feet: his transform is the middle of his body
                var col = target.GetComponent<Collider2D>();
                float up = (col != null ? col.bounds.min.y : target.transform.position.y - 0.9f) - floorY;
                if (Mathf.Abs(target.transform.position.x - x) < Half && up < 0.35f && up > -1.5f) { target.TakeDamage(damage, by: by); spent[k] = true; }
            }
            if (!alive) Destroy(gameObject);
        }
    }

    /// <summary>
    /// The Lidless Eye's Stare (MobMoves.Kind.Gaze): a ring the colour of its iris (the mob's fx 0-2) flies straight
    /// at where the hero was; if it touches him he is hurt and slowed. Rolled through; a wall stops it.
    /// </summary>
    public class MobGaze : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        const float Speed = 6.5f, Range = 10f, Half = 0.45f;

        Sprite[] frames;
        SpriteRenderer sr;
        Health target;
        Vector2 vel;
        float damage, travelled, age;

        public static void Spawn(string look, Vector2 eye, Vector2 at, Health target, float damage)
        {
            var f0 = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_0", warnIfMissing: false);
            if (f0 == null || target == null) return;
            var go = new GameObject("Gaze");
            go.transform.position = eye;
            var g = go.AddComponent<MobGaze>();
            g.frames = new Sprite[3];
            for (int k = 0; k < 3; k++) g.frames[k] = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_{k}", warnIfMissing: false) ?? f0;
            g.target = target;
            g.damage = damage;
            g.vel = (at - eye).normalized * Speed;
            var pic = new GameObject("Picture");   // the sprite stands on its bottom row: centre it on the ring
            pic.transform.SetParent(go.transform, false);
            pic.transform.localPosition = new Vector3(0, -f0.rect.height / 2f / ArtKit.PPU, 0);
            g.sr = SpriteFactory.AddRenderer(pic, f0, Color.white, 19);
            g.sr.flipX = g.vel.x > 0;   // drawn flying left
            var lg = new GameObject("Light");
            lg.transform.SetParent(go.transform, false);
            var l = lg.AddComponent<Light2D>();
            l.lightType = Light2D.LightType.Point;
            l.color = new Color(1f, 0.3f, 0.35f);
            l.intensity = 0.8f;
            l.pointLightOuterRadius = 1.3f;
            l.falloffIntensity = 0.7f;
        }

        void Update()
        {
            age += Time.deltaTime;
            var step = vel * Time.deltaTime;
            if (!CombatUtil.Clear(transform.position, (Vector2)transform.position + step)) { Destroy(gameObject); return; }
            transform.position += (Vector3)step;
            travelled += step.magnitude;
            sr.sprite = frames[(int)(age * 12f) % frames.Length];
            if (travelled > Range) { Destroy(gameObject); return; }
            if (target == null || target.IsDead || target.Invulnerable) return;
            var d = (Vector2)target.transform.position - (Vector2)transform.position;
            if (Mathf.Abs(d.x) < Half && Mathf.Abs(d.y) < 0.9f)
            {
                float before = target.Current;
                target.TakeDamage(damage, by: by);
                if (before > target.Current) target.GetComponent<Player.HeroStatus>()?.Slow(0.5f, 1.5f);
                Destroy(gameObject);
            }
        }
    }

    /// <summary>
    /// The Tear Bearer's Splash (MobMoves.Kind.Splash): five drops of acid (the mob's fx 0) fly from the basin in arcs
    /// onto the floor where the hero stood and hurt him once if they land on him; the puddle they leave (fx 1-3) lies
    /// `Lasts` seconds and slows him while his feet are in it.
    /// </summary>
    public class MobPuddle : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        const float Flight = 0.5f, Lasts = 3f, Fade = 0.4f, HalfWidth = 1.1f;
        // each drop's own landing place, start and height (every other one is a small one, fx 4): a loose splash, not a row of beads
        static readonly float[] Spread = { -0.7f, 0.15f, 0.8f, -0.25f, 0.5f }, Late = { 0f, 0.03f, 0.07f, 0.11f, 0.14f },
            Rise = { 0.7f, 1.2f, 0.95f, 1.35f, 0.6f };

        Sprite[] pool;
        Transform[] drops;
        Vector2 from;
        SpriteRenderer patch;
        Light2D glow;
        Health target;
        Collider2D body;
        float damage, floorY, centreX, age;

        public static void Spawn(string look, Vector2 basin, Vector2 at, Health target, float damage)
        {
            var drop = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_0", warnIfMissing: false);
            if (drop == null || target == null) return;
            var hit = Physics2D.Raycast(at, Vector2.down, 12f, 1 << 0);
            var small = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_4", warnIfMissing: false) ?? drop;
            var go = new GameObject("Acid Tears");
            var p = go.AddComponent<MobPuddle>();
            p.pool = new Sprite[3];
            for (int k = 0; k < 3; k++) p.pool[k] = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_{k + 1}", warnIfMissing: false);
            p.target = target;
            p.body = target.GetComponent<Collider2D>();
            p.damage = damage;
            p.floorY = hit.collider != null ? hit.point.y : Arena.GroundY;
            p.from = basin;
            p.centreX = Grounding.FitX(at.x, p.floorY, 0.9f);
            p.drops = new Transform[5];
            for (int k = 0; k < p.drops.Length; k++)
            {
                var o = new GameObject("Drop");
                o.transform.SetParent(go.transform, false);
                o.transform.position = basin;
                SpriteFactory.AddRenderer(o, k % 2 == 1 ? small : drop, Color.white, 19);
                p.drops[k] = o.transform;
            }
        }

        bool InIt()
        {
            if (target == null || target.IsDead || target.Invulnerable) return false;
            float feet = body != null ? body.bounds.min.y : target.transform.position.y - 0.9f;
            return Mathf.Abs(target.transform.position.x - centreX) < HalfWidth && Mathf.Abs(feet - floorY) < 0.35f;
        }

        void Update()
        {
            age += Time.deltaTime;
            if (age < Flight)
            {
                float u = age / Flight;
                for (int k = 0; k < drops.Length; k++)
                {
                    var to = new Vector2(centreX + Spread[k], floorY);
                    float v = Mathf.Clamp01((age - Late[k]) / (Flight - Late[k]));   // flung one after another, landing together
                    drops[k].gameObject.SetActive(v > 0f);
                    drops[k].position = Vector2.Lerp(from, to, v) + Vector2.up * (Rise[k] * 4f * v * (1 - v));
                }
                return;
            }
            if (patch == null)
            {
                foreach (var d in drops) Destroy(d.gameObject);
                if (pool[0] == null) { Destroy(gameObject); return; }
                var o = new GameObject("Puddle");
                o.transform.SetParent(transform, false);
                o.transform.position = new Vector3(centreX, floorY - 0.06f, 0);
                patch = SpriteFactory.AddRenderer(o, pool[0], Color.white, 17);
                glow = o.AddComponent<Light2D>();
                glow.lightType = Light2D.LightType.Point;
                glow.color = new Color(0.75f, 0.95f, 0.35f);
                glow.pointLightOuterRadius = 1.8f;
                glow.falloffIntensity = 0.7f;
                if (InIt()) target.TakeDamage(damage, by: by);
            }
            float t = age - Flight;
            float a = t > Lasts ? 1f - (t - Lasts) / Fade : 1f;
            patch.sprite = pool[(int)(t * 5f) % pool.Length];
            patch.color = new Color(1, 1, 1, Mathf.Clamp01(a));
            glow.intensity = 0.45f * Mathf.Clamp01(a);
            if (t > Lasts + Fade) { Destroy(gameObject); return; }
            if (t <= Lasts && InIt()) target.GetComponent<Player.HeroStatus>()?.Slow(0.5f, 0.3f);   // lets go soon after he steps out
        }
    }

    /// <summary>
    /// The Eye Hoarder's Gaze (MobMoves.Kind.Beam): a beam (the mob's fx 0-1, stretched and turned) from the great eye
    /// in its belly to the floor, its burning spot (fx 2-3) sweeping away from the mob out to its range. It hits the
    /// hero once; rolled through it is spent on him. The spot follows the floor and stops where it ends; walls stop the
    /// beam; it goes out when the mob dies.
    /// </summary>
    public class MobBeam : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        const float Near = 1.4f, Thin = 0.12f;   // the sweep starts this far ahead; the beam thins out in its last seconds

        Sprite[] ray, spot;
        Transform mob, pic;
        SpriteRenderer raySr, spotSr;
        Light2D glow;
        Health owner, target;
        Collider2D body;
        float dir, range, time, damage, age, swept;   // swept: how far ahead of the mob the spot is to be
        Vector2 foot;                                 // the spot on the floor
        bool spent, stopped;

        public static void Spawn(string look, Transform mob, Health owner, float dir, float range, float time, Health target, float damage)
        {
            Sprite Fx(int k) => ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_{k}", warnIfMissing: false);
            if (Fx(0) == null || Fx(2) == null || target == null) return;
            var go = new GameObject("Gaze Beam");
            var b = go.AddComponent<MobBeam>();
            b.ray = new[] { Fx(0), Fx(1) };
            b.spot = new[] { Fx(2), Fx(3) };
            b.mob = mob;
            b.owner = owner;
            b.dir = dir;
            b.range = range;
            b.time = time;
            b.target = target;
            b.body = target.GetComponent<Collider2D>();
            b.damage = damage;
            // the body sprite's pivot is at its feet
            if (!Grounding.Floor(mob.position + Vector3.up * 0.8f, 1.6f, out b.foot)) b.foot = mob.position;
            var axis = new GameObject("Ray");   // turned and stretched; its sprite stands on its bottom row: centred on the axis
            axis.transform.SetParent(go.transform, false);
            b.pic = axis.transform;
            var r = new GameObject("Picture");
            r.transform.SetParent(axis.transform, false);
            r.transform.localPosition = new Vector3(0, -b.ray[0].rect.height / 2f / ArtKit.PPU, 0);
            b.raySr = SpriteFactory.AddRenderer(r, b.ray[0], Color.white, 18);
            var s = new GameObject("Spot");
            s.transform.SetParent(go.transform, false);
            b.spotSr = SpriteFactory.AddRenderer(s, b.spot[0], Color.white, 19);
            b.glow = s.AddComponent<Light2D>();
            b.glow.lightType = Light2D.LightType.Point;
            b.glow.color = new Color(1f, 0.3f, 0.35f);
            b.glow.pointLightOuterRadius = 2.4f;
            b.glow.falloffIntensity = 0.7f;
            b.Update();
        }

        void Update()
        {
            age += Time.deltaTime;
            if (mob == null || owner == null || owner.IsDead || age >= time) { Destroy(gameObject); return; }
            var eye = (Vector2)mob.position + new Vector2(dir * 0.95f, 1.1f);
            float far = Mathf.Lerp(Near, range, age / time);
            if (!stopped) stopped = !Grounding.Along(ref foot, dir * (far - swept));
            swept = far;
            var end = foot;
            var wall = Physics2D.Linecast(eye, end + Vector2.up * 0.1f, Grounding.ShotMask);
            if (wall.collider != null) end = wall.point;

            var d = end - eye;
            int f = (int)(age * 16f) % 2;
            raySr.sprite = ray[f];
            pic.position = (eye + end) / 2f;
            pic.rotation = Quaternion.Euler(0, 0, Mathf.Atan2(d.y, d.x) * Mathf.Rad2Deg);
            float a = Mathf.Clamp01((time - age) / Thin);
            pic.localScale = new Vector3(d.magnitude / (ray[0].rect.width / ArtKit.PPU), a, 1);
            spotSr.sprite = spot[f];
            spotSr.transform.position = end;
            glow.intensity = a;

            if (spent || target == null || target.IsDead || body == null) return;
            // the beam crosses his body: from the eye to its spot on the floor
            var box = body.bounds;
            box.center = new Vector3(box.center.x, box.center.y, 0);
            if (!box.IntersectRay(new Ray(eye, d.normalized), out float at) || at > d.magnitude) return;
            spent = true;   // once; a roll through it counts as got away
            if (!target.Invulnerable) target.TakeDamage(damage, by: by);
        }
    }

    /// <summary>
    /// The strip of fire a burning mob's dash leaves (MobMoves.Move.fireTrail): while it runs, a patch of flames (the mob's
    /// fx 0-2) is lit on the floor every `Step` units behind it; each burns `Burn` seconds and goes out in the order it was
    /// lit. The hero standing in any of them is hurt every `Tick` seconds, once however many he touches.
    /// </summary>
    public class MobFireTrail : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        const float Step = 0.7f, Burn = 2f, Fade = 0.35f, Tick = 0.5f, HalfWidth = 0.5f;

        class Patch { public SpriteRenderer sr; public Light2D glow; public Vector2 at; public float age; public int phase; }

        readonly List<Patch> patches = new();
        Sprite[] fire;
        Transform mob;
        Health target;
        Collider2D body;
        float damage, runLeft, lastX, tick = 0.35f;   // the dash itself has just hit him: the fire waits a moment

        public static void Spawn(string look, Transform feet, float seconds, Health target, float damage)
        {
            var first = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_0", warnIfMissing: false);
            if (first == null || target == null) return;
            var t = new GameObject("Fire Trail").AddComponent<MobFireTrail>();
            t.fire = new[] { first, ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_1"), ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_2") };
            t.mob = feet;
            t.target = target;
            t.body = target.GetComponent<Collider2D>();
            t.damage = damage;
            t.runLeft = seconds;
            t.lastX = feet.position.x;
        }

        /// <summary>A patch of the same fire round one spot: oil from a burst flask, catching from the middle out.</summary>
        public static void Lay(string look, Vector2 at, Health target, float damage)
        {
            var first = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_0", warnIfMissing: false);
            if (first == null || target == null) return;
            var t = new GameObject("Burning Oil").AddComponent<MobFireTrail>();
            t.fire = new[] { first, ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_1"), ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_2") };
            t.target = target;
            t.body = target.GetComponent<Collider2D>();
            t.damage = damage;
            foreach (float off in new[] { 0f, -0.7f, 0.7f }) t.Light(at.x + off, at.y);
        }

        void Light(float x, float feetY)
        {
            // on the floor under the runner; none over a gap he flies across
            var hit = Physics2D.Raycast(new Vector2(x, feetY + 0.5f), Vector2.down, 1.2f, 1 << 0);
            if (hit.collider == null) return;
            var go = new GameObject("Flames");
            go.transform.SetParent(transform, false);
            go.transform.position = new Vector3(x, hit.point.y - 0.05f, 0);
            var p = new Patch { at = hit.point, phase = patches.Count, sr = SpriteFactory.AddRenderer(go, fire[0], Color.white, 17) };
            p.glow = go.AddComponent<Light2D>();
            p.glow.lightType = Light2D.LightType.Point;
            p.glow.color = new Color(1f, 0.55f, 0.25f);
            p.glow.pointLightOuterRadius = 1.5f;
            p.glow.falloffIntensity = 0.7f;
            patches.Add(p);
        }

        void Update()
        {
            if (runLeft > 0)
            {
                runLeft -= Time.deltaTime;
                if (mob == null) runLeft = 0;
                else
                    while (Mathf.Abs(mob.position.x - lastX) >= Step)
                    {
                        lastX += Mathf.Sign(mob.position.x - lastX) * Step;
                        Light(lastX, mob.position.y);
                    }
            }
            tick -= Time.deltaTime;
            bool burning = false, alive = runLeft > 0;
            float feet = body != null ? body.bounds.min.y : 0f;
            foreach (var p in patches)
            {
                if (p.sr == null) continue;
                p.age += Time.deltaTime;
                if (p.age > Burn + Fade) { Destroy(p.sr.gameObject); p.sr = null; continue; }
                alive = true;
                float a = p.age > Burn ? 1f - (p.age - Burn) / Fade : 1f;
                p.sr.sprite = fire[((int)(p.age * 10f) + p.phase) % fire.Length];
                p.sr.transform.localScale = new Vector3(1, p.age < 0.1f ? 0.5f : 1f, 1);   // catches, then stands up
                p.sr.color = new Color(1, 1, 1, a);
                p.glow.intensity = 0.4f * a * (0.85f + 0.15f * Mathf.Sin(p.age * 17f + p.phase));
                if (p.age <= Burn && target != null && Mathf.Abs(target.transform.position.x - p.at.x) < HalfWidth
                    && Mathf.Abs(feet - p.at.y) < 0.35f) burning = true;
            }
            if (!alive) { Destroy(gameObject); return; }
            if (burning && tick <= 0 && !target.IsDead) { tick = Tick; target.TakeDamage(damage, by: by); }
        }
    }

    /// <summary>
    /// The sparks a burning flyer sheds as it streams through the hero (MobMoves.Kind.Swoop with burn): the mob's fx 0-2
    /// dropped along its path, drifting down in a sway and dying on the floor (fx 3). One that touches the hero sets him
    /// burning for `Burns` seconds; sparks add no hit of their own.
    /// </summary>
    public class MobSparks : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        const float Step = 0.45f, Burns = 2f, FallSpeed = 2.6f, Dying = 0.35f;

        class Spark { public SpriteRenderer sr; public Vector2 at; public float age, floorY, landed = -1f, seed; }

        readonly List<Spark> sparks = new();
        Sprite[] pics;
        Transform mob;
        Health target;
        Collider2D body;
        float dps, runLeft, walked;
        Vector2 last;

        public static void Spawn(string look, Transform feet, float seconds, Health target, float dps)
        {
            var first = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_0", warnIfMissing: false);
            if (first == null || target == null) return;
            var s = new GameObject("Sparks").AddComponent<MobSparks>();
            s.pics = new Sprite[4];
            for (int k = 0; k < 4; k++) s.pics[k] = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_{k}", warnIfMissing: false) ?? first;
            s.mob = feet;
            s.target = target;
            s.body = target.GetComponent<Collider2D>();
            s.dps = dps;
            s.runLeft = seconds;
            s.last = feet.position;
        }

        void Shed(Vector2 p)
        {
            float seed = sparks.Count * 1.7f;
            p.y += 0.5f + 0.45f * Mathf.Sin(seed * 2.3f);   // from the whole of its trail, not one line
            var hit = Physics2D.Raycast(p, Vector2.down, 12f, 1 << 0);
            var go = new GameObject("Spark");
            go.transform.SetParent(transform, false);
            go.transform.position = p;
            sparks.Add(new Spark { sr = SpriteFactory.AddRenderer(go, pics[0], Color.white, 18), at = p, seed = seed,
                floorY = hit.collider != null ? hit.point.y : Arena.GroundY });
        }

        void Update()
        {
            if (runLeft > 0)
            {
                runLeft -= Time.deltaTime;
                if (mob == null) runLeft = 0;
                else
                {
                    Vector2 now = mob.position;
                    float d = Vector2.Distance(last, now);
                    for (float next = Step - walked; next <= d; next += Step) Shed(Vector2.Lerp(last, now, next / d));
                    walked = (walked + d) % Step;
                    last = now;
                }
            }
            bool alive = runLeft > 0;
            foreach (var s in sparks)
            {
                if (s.sr == null) continue;
                alive = true;
                s.age += Time.deltaTime;
                if (s.landed < 0)
                {
                    s.at.y -= FallSpeed * (0.8f + 0.3f * Mathf.Sin(s.seed)) * Time.deltaTime;
                    if (s.at.y <= s.floorY) { s.at.y = s.floorY; s.landed = s.age; }
                    s.sr.sprite = pics[((int)(s.age * 12f) + (int)(s.seed * 3f)) % 3];
                    s.sr.transform.position = new Vector3(s.at.x + 0.12f * Mathf.Sin(s.age * 6f + s.seed), s.at.y, 0);
                    if (target != null && !target.IsDead && !target.Invulnerable && body != null && body.bounds.Contains(new Vector3(s.at.x, s.at.y, body.bounds.center.z)))
                    {
                        var acting = Blow.Acting;
                        Blow.Acting = by;   // the burn is signed by whoever acts (HeroStatus.Burn)
                        target.GetComponent<Player.HeroStatus>()?.Burn(dps, Burns);
                        Blow.Acting = acting;
                        Destroy(s.sr.gameObject);
                        s.sr = null;
                    }
                    continue;
                }
                s.sr.sprite = pics[3];
                float a = 1f - (s.age - s.landed) / Dying;
                s.sr.color = new Color(1, 1, 1, Mathf.Clamp01(a));
                if (a <= 0) { Destroy(s.sr.gameObject); s.sr = null; }
            }
            if (!alive) Destroy(gameObject);
        }
    }

    /// <summary>
    /// A dead Sporeling's burst (MobMoves.Bursts): its death frames swell for `Fuse` seconds where it fell, then the cap
    /// goes off (the mob's fx 3-6) and hurts the hero once if he is within `Radius`.
    /// </summary>
    public class MobBurst : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        const float Fuse = 0.98f, Radius = 2f, Frame = 0.08f;   // Fuse: the length of the death animation

        Sprite[] frames;
        SpriteRenderer sr;
        Light2D glow;
        Health target;
        float damage, age;

        public static void Spawn(string look, Vector2 feet, Health target, float damage)
        {
            var frames = new Sprite[4];
            for (int k = 0; k < 4; k++) frames[k] = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_{3 + k}", warnIfMissing: false);
            if (frames[0] == null) return;
            var go = new GameObject("Spore Burst");
            go.transform.position = feet;
            var b = go.AddComponent<MobBurst>();
            b.frames = frames;
            b.target = target;
            b.damage = damage;
            b.glow = go.AddComponent<Light2D>();   // the fire in the cap growing: the warning
            b.glow.lightType = Light2D.LightType.Point;
            b.glow.color = new Color(1f, 0.5f, 0.2f);
            b.glow.pointLightOuterRadius = Radius;
            b.glow.falloffIntensity = 0.6f;
            b.glow.intensity = 0f;
        }

        void Update()
        {
            age += Time.deltaTime;
            if (age < Fuse)
            {
                float u = age / Fuse;
                glow.intensity = u * (0.7f + 0.5f * Mathf.Abs(Mathf.Sin(u * u * 22f)));   // beats faster and faster
                return;
            }
            if (sr == null)
            {
                sr = SpriteFactory.AddRenderer(gameObject, frames[0], Color.white, 18);
                GameFeel.Shake(0.15f, 0.15f);
                if (target != null && !target.IsDead && !target.Invulnerable
                    && Vector2.Distance(target.transform.position, (Vector2)transform.position + Vector2.up * 0.8f) < Radius)
                    target.TakeDamage(damage, by: by);
            }
            int i = (int)((age - Fuse) / Frame);
            if (i >= frames.Length) { Destroy(gameObject); return; }
            sr.sprite = frames[i];
            glow.intensity = 2.2f * (1f - i / (float)frames.Length);
        }
    }

    /// <summary>
    /// The Ember Treant's Burning Roots (MobMoves.Kind.Roots): the floor cracks under the hero for `Warn` seconds (the mob's
    /// fx 0-1, embers glowing in the cracks), then three roots burst out of it (fx 2-5) and hurt him once if he is still
    /// standing there; they hold a moment and sink back.
    /// </summary>
    public class MobRoots : MonoBehaviour
    {
        readonly Blow by = Blow.Acting;   // who threw it
        const float Warn = 0.6f, Rise = 0.06f, Hold = 0.45f, Sink = 0.12f, HalfWidth = 1f, Height = 1.7f;

        Sprite[] pics;
        SpriteRenderer sr;
        Light2D glow;
        Health target;
        Collider2D body;
        float damage, age;
        bool burst;

        public static void Spawn(string look, Health target, float damage)
        {
            if (target == null || !Grounding.Floor(target.transform.position, 12f, out var floor)) return;
            var pics = new Sprite[6];
            for (int k = 0; k < 6; k++) pics[k] = ArtKit.Sprite($"Mobs/Anim/{look}/fx/{look}_fx_{k}", warnIfMissing: false);
            if (pics[0] == null) return;
            var go = new GameObject("Roots");
            go.transform.position = new Vector3(Grounding.FitX(floor.x, floor.y, 0.9f), floor.y - 0.06f, 0);
            var r = go.AddComponent<MobRoots>();
            r.pics = pics;
            r.sr = SpriteFactory.AddRenderer(go, pics[0], Color.white, 17);
            r.target = target;
            r.body = target.GetComponent<Collider2D>();
            r.damage = damage;
            r.glow = go.AddComponent<Light2D>();
            r.glow.lightType = Light2D.LightType.Point;
            r.glow.color = new Color(1f, 0.5f, 0.2f);
            r.glow.pointLightOuterRadius = 1.8f;
            r.glow.falloffIntensity = 0.6f;
        }

        void Update()
        {
            age += Time.deltaTime;
            if (age < Warn)
            {
                sr.sprite = pics[age < Warn * 0.4f ? 0 : 1];
                glow.intensity = 1.1f * age / Warn;
                return;
            }
            float t = age - Warn;
            if (!burst)
            {
                burst = true;
                GameFeel.Shake(0.12f, 0.14f);
                if (target != null && !target.IsDead && !target.Invulnerable)
                {
                    float up = (body != null ? body.bounds.min.y : target.transform.position.y - 0.9f) - transform.position.y;
                    if (Mathf.Abs(target.transform.position.x - transform.position.x) < HalfWidth && up > -0.4f && up < Height) target.TakeDamage(damage, by: by);
                }
            }
            if (t > Rise + Hold + Sink) { Destroy(gameObject); return; }
            sr.sprite = pics[t < Rise ? 2 : t < Rise + 0.12f ? 3 : t < Rise + Hold ? 4 : 5];
            glow.intensity = 1.1f * (1f - t / (Rise + Hold + Sink));
        }
    }
}
