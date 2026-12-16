using Uncrowned.Combat;
using Uncrowned.UI;
using UnityEngine;

namespace Uncrowned.Core
{
    /// <summary>Who the level objects react to. Set by the stage bootstrap.</summary>
    public static class LevelHero
    {
        public static Health Player;
        /// <summary>The hero's body in any scene with one (town too); set by PlayerFactory. Grass, dust and the air react to it.</summary>
        public static Transform Body;
        public static Vector2 Pos => Player != null ? (Vector2)Player.transform.position : new Vector2(-999, -999);
    }

    /// <summary>
    /// Broken by the hero's blows (any attack skill): every hit makes it jerk and flash white for a few
    /// frames; the third one bursts it open in a spray of wood chips. Gives a burst of gold; a hidden one also heals.
    /// </summary>
    public class Chest : MonoBehaviour
    {
        const int HitsToBreak = 3;
        const float FlashTime = 0.07f, ShakeTime = 0.16f;

        static readonly System.Collections.Generic.List<Chest> All = new();
        static Material whiteMat;

        /// <summary>Its place in the location's plan: the road strip (HudRoad) reads from it that it is open.</summary>
        [System.NonSerialized] public ChestPlan plan;

        bool secret, opened;
        int hits;
        float flash, shake;
        Vector3 basePos;
        SpriteRenderer sr, white;

        public static Chest Create(Transform parent, Vector2 feet, bool secret)
        {
            var sr = ArtKit.Place(parent, "Backgrounds/Props/chest_closed", feet, secret ? -14 : 3);
            var c = sr.gameObject.AddComponent<Chest>();
            Grounding.Track(sr.transform, feet);   // on the near edge, where the hero walks
            c.sr = sr;
            c.secret = secret;
            return c;
        }

        void OnEnable() => All.Add(this);
        void OnDisable() => All.Remove(this);

        void Start()
        {
            basePos = transform.localPosition;
            // A white silhouette of the chest over it, shown during the flash (the font shader draws a sprite's
            // shape in its vertex colour, so it is solid white whatever the sprite's colours).
            if (whiteMat == null) whiteMat = new Material(Shader.Find("GUI/Text Shader") ?? UiKit.Font.material.shader);
            var go = new GameObject("Hit Flash");
            go.transform.SetParent(transform, false);
            white = go.AddComponent<SpriteRenderer>();
            white.sprite = sr.sprite;
            white.sharedMaterial = whiteMat;
            white.color = Color.white;
            white.sortingLayerID = sr.sortingLayerID;
            white.sortingOrder = sr.sortingOrder + 1;
            white.enabled = false;
        }

        /// <summary>The hero swung at `range` around `origin`, within `arc` degrees of `dir`: chests in reach take the hit. True if any did.</summary>
        public static bool HitInArc(Vector2 origin, Vector2 dir, float range, float arc)
        {
            bool any = false;
            for (int i = All.Count - 1; i >= 0; i--)
            {
                var c = All[i];
                if (c.opened) continue;
                if (c.secret && FalseWall.Hides(c.transform.position)) continue;   // find the room first
                Vector2 to = (Vector2)c.transform.position + Vector2.up * 0.5f - origin;
                if (to.sqrMagnitude > (range + 0.6f) * (range + 0.6f)) continue;
                if (!CombatUtil.Clear(origin, origin + to)) continue;   // not through a wall
                if (arc < 360f && to.sqrMagnitude > 0.36f && Vector2.Angle(dir, to) > arc * 0.5f) continue;
                c.TakeHit(Mathf.Sign(to.x == 0 ? 1 : to.x));
                any = true;
            }
            return any;
        }

        float side = 1f;

        void TakeHit(float fromSide)
        {
            side = fromSide;
            flash = FlashTime;
            shake = ShakeTime;
            if (++hits >= HitsToBreak) Break();
            else GameFeel.Shake(0.03f, 0.05f);
        }

        void Update()
        {
            if (flash > 0) flash -= Time.deltaTime;
            if (white != null) { white.sprite = sr.sprite; white.enabled = flash > 0; }
            if (shake > 0)
            {
                // A jerk away from the blow that rocks back and settles.
                shake -= Time.deltaTime;
                float k = Mathf.Clamp01(shake / ShakeTime);
                float wob = Mathf.Sin((1f - k) * Mathf.PI * 3f) * k;
                transform.localPosition = basePos + new Vector3(side * 0.09f * wob, 0f);
                transform.localRotation = Quaternion.Euler(0, 0, -side * 6f * wob);
                if (shake <= 0) { transform.localPosition = basePos; transform.localRotation = Quaternion.identity; }
            }
        }

        void Break()
        {
            opened = true;
            if (plan != null) plan.done = true;
            sr.sprite = ArtKit.Sprite("Backgrounds/Props/chest_open");
            WoodChips((Vector2)transform.position + Vector2.up * 0.5f, side);
            Coin.Burst((Vector2)transform.position + Vector2.up * 0.6f, Mathf.RoundToInt((secret ? 16 : 8) * Balance.Reward), value: 1 + WorldMapData.PowerTier(GameState.CurrentStageId, GameState.CurrentLocation) / 6);
            if (secret || Random.value < 0.3f)
            {
                int n = Balance.Crystals(secret ? Balance.SecretChestCrystals : 1, WorldMapData.PowerTier(GameState.CurrentStageId, GameState.CurrentLocation));
                if (n > 0) Coin.Burst((Vector2)transform.position + Vector2.up * 0.6f, n, crystals: true);
            }
            Items.ItemDrop.Spawn(secret ? Items.DropSource.SecretChest : Items.DropSource.Chest, (Vector2)transform.position + Vector2.up * 0.6f);
            if (secret) Items.ItemDrop.MaybeGem(Enemies.EnemyKind.Boss, false, (Vector2)transform.position + Vector2.up * 0.6f);
            if (secret && Random.value < 0.3f) Items.ItemDrop.SpawnResource(Player.SkillBooks.TomeId(0), (Vector2)transform.position + Vector2.up * 0.6f);
            if (secret)
            {
                var hp = LevelHero.Player;
                if (hp != null) hp.Heal(hp.max * 0.3f);
                Hud.Toast("Hidden cache found!");
            }
            GameFeel.Shake(0.08f, 0.1f);
        }

        /// <summary>Splinters of the lid flying away from the blow, falling and fading.</summary>
        static void WoodChips(Vector2 at, float side)
        {
            var wood = new[] { new Color(0.55f, 0.36f, 0.2f), new Color(0.4f, 0.25f, 0.14f), new Color(0.72f, 0.55f, 0.3f) };
            for (int i = 0; i < 9; i++)
            {
                var go = new GameObject("Wood Chip");
                go.transform.position = at + new Vector2(Random.Range(-0.35f, 0.35f), Random.Range(-0.1f, 0.3f));
                go.transform.localScale = new Vector3(Random.Range(0.1f, 0.2f), Random.Range(0.06f, 0.1f), 1f);
                go.transform.rotation = Quaternion.Euler(0, 0, Random.Range(0f, 360f));
                SpriteFactory.AddRenderer(go, SpriteFactory.Square, wood[i % wood.Length], 16);
                go.AddComponent<WoodChip>().vel = new Vector2(side * Random.Range(1f, 4f) + Random.Range(-1.5f, 1.5f), Random.Range(3f, 7f));
            }
        }
    }

    /// <summary>A splinter from a broken chest: flies, spins, falls and fades out.</summary>
    public class WoodChip : MonoBehaviour
    {
        public Vector2 vel;
        float age, spin;
        SpriteRenderer sr;

        void Start() { sr = GetComponent<SpriteRenderer>(); spin = Random.Range(-720f, 720f); }

        void Update()
        {
            age += Time.deltaTime;
            vel.y -= 22f * Time.deltaTime;
            transform.position += (Vector3)(vel * Time.deltaTime);
            transform.Rotate(0, 0, spin * Time.deltaTime);
            const float life = 0.7f;
            var c = sr.color;
            sr.color = new Color(c.r, c.g, c.b, Mathf.Clamp01((life - age) / 0.25f));
            if (age >= life) Destroy(gameObject);
        }
    }

    /// <summary>Wall that only looks solid: when the hero walks into it, it fades and shows what is inside.</summary>
    public class FalseWall : MonoBehaviour
    {
        public Rect area;
        /// <summary>Blocks monsters; the hero's colliders are told to ignore it.</summary>
        public Collider2D body;
        SpriteRenderer[] parts;
        bool revealed, heroLetThrough;
        float alpha = 1f;

        static readonly System.Collections.Generic.List<FalseWall> All = new();
        void OnEnable() => All.Add(this);
        void OnDisable() => All.Remove(this);

        /// <summary>True if `p` is inside a fake wall the hero has not walked into yet (its chest can't be hit from outside).</summary>
        public static bool Hides(Vector2 p)
        {
            foreach (var w in All)
                if (!w.revealed && p.x >= w.area.xMin && p.x <= w.area.xMax && p.y < w.area.yMax) return true;
            return false;
        }

        /// <summary>True if the wall of a secret room the hero has not found yet stands between the two points.</summary>
        public static bool Between(Vector2 a, Vector2 b) => Physics2D.Linecast(a, b, 1 << 2).collider != null;

        void Start() => parts = GetComponentsInChildren<SpriteRenderer>();

        void Update()
        {
            if (!heroLetThrough && body != null && LevelHero.Player != null)
            {
                foreach (var c in LevelHero.Player.GetComponentsInChildren<Collider2D>()) Physics2D.IgnoreCollision(body, c, true);
                heroLetThrough = true;
            }
            var p = LevelHero.Pos;
            bool inside = p.x > area.xMin - 0.3f && p.x < area.xMax + 0.3f && p.y < area.yMax + 0.5f;
            if (inside && !revealed)
            {
                revealed = true;
                Hud.Toast("A hidden passage!");
                if (body != null) body.enabled = false;   // found: monsters may follow the hero in now
            }
            float goal = inside ? 0.25f : revealed ? 0.6f : 1f;
            alpha = Mathf.MoveTowards(alpha, goal, Time.deltaTime * 3f);
            foreach (var sr in parts) sr.color = new Color(1, 1, 1, alpha);
        }
    }

    /// <summary>Gold (or an abyss crystal) that pops out, lands on the floor below and flies to the hero when he is near.</summary>
    public class Coin : MonoBehaviour
    {
        Vector2 vel;
        float age;
        bool crystal, landed;
        int value = 1;

        /// <param name="value">Gold each coin is worth (coins grow with the monster's tier).</param>
        public static void Burst(Vector2 pos, int count, bool crystals = false, int value = 1)
        {
            for (int i = 0; i < count; i++)
            {
                var go = new GameObject(crystals ? "Crystal" : "Coin");
                go.transform.position = pos;
                var sr = go.AddComponent<SpriteRenderer>();
                sr.sprite = ArtKit.Sprite(crystals ? "UI/i_crystal" : "Backgrounds/Props/coin");
                sr.sortingOrder = 15;
                if (crystals) go.transform.localScale = Vector3.one * 0.75f;
                var c = go.AddComponent<Coin>();
                c.crystal = crystals;
                c.value = value;
                c.vel = new Vector2(Random.Range(-3f, 3f), Random.Range(5f, 9f));
            }
        }

        void Update()
        {
            age += Time.deltaTime;
            Vector2 p = transform.position;
            var hero = LevelHero.Pos + Vector2.down * 0.3f;
            float reach = 4f * (1f + Player.HeroStats.Current.pickup);
            if (age > 0.5f && (hero - p).sqrMagnitude < reach * reach)
            {
                p = Vector2.MoveTowards(p, hero, (6f + age * 6f) * Time.deltaTime);
                landed = false;   // let go mid-flight (the hero ran off), it falls again
                if ((hero - p).sqrMagnitude < 0.2f)
                {
                    if (crystal)
                    {
                        // Signet of the Gilded Deep: each crystal can be worth one more.
                        float cf = Player.HeroStats.Current.crystalFind;
                        int got = 1 + (int)cf + (Random.value < cf % 1f ? 1 : 0);
                        GameState.Crystals += got;
                        HudLoot.Crystals(got);
                        Destroy(gameObject);
                        return;
                    }
                    // Gold find multiplies the coin's worth; the fraction is rolled.
                    float g = value * (1f + Player.HeroStats.Current.goldFind / 100f);
                    int gold = (int)g + (Random.value < g % 1f ? 1 : 0);
                    GameState.Gold += gold;
                    HudLoot.Gold(gold);
                    Destroy(gameObject);
                    return;
                }
            }
            else if (!landed && (landed = Grounding.Fall(ref p, ref vel, Time.deltaTime)))
                Grounding.Track(transform, p);
            transform.position = p;
            if (age > 30f) Destroy(gameObject);
        }
    }

    /// <summary>Swirling portal (Backgrounds/Props/portal0..3): grows in, stays `life` seconds, shrinks away.</summary>
    public class PortalFx : MonoBehaviour
    {
        SpriteRenderer sr;
        Sprite[] frames;
        float age, life;
        UnityEngine.Rendering.Universal.Light2D light;

        /// <param name="feet">Bottom of the portal (sprites pivot at the bottom), usually on the floor.</param>
        public static PortalFx Open(Vector2 feet, float life)
        {
            var go = new GameObject("Portal");
            go.transform.position = feet;
            var p = go.AddComponent<PortalFx>();
            p.sr = go.AddComponent<SpriteRenderer>();
            p.sr.sortingOrder = 2;
            p.frames = new Sprite[4];
            for (int i = 0; i < 4; i++) p.frames[i] = ArtKit.Sprite("Backgrounds/Props/portal" + i);
            p.life = life;
            go.transform.localScale = Vector3.zero;
            var lg = new GameObject("Portal Light");
            lg.transform.SetParent(go.transform, false);
            lg.transform.localPosition = new Vector3(0, 1.2f, 0);
            p.light = lg.AddComponent<UnityEngine.Rendering.Universal.Light2D>();
            p.light.lightType = UnityEngine.Rendering.Universal.Light2D.LightType.Point;
            p.light.color = new Color(0.75f, 0.45f, 1f);
            p.light.pointLightOuterRadius = 3.5f;
            p.light.falloffIntensity = 0.8f;
            p.light.intensity = 0f;
            return p;
        }

        void Update()
        {
            age += Time.deltaTime;
            sr.sprite = frames[(int)(age * 10f) % 4];
            float s = Mathf.Min(Mathf.Clamp01(age * 4f), Mathf.Clamp01((life - age) * 3f));
            transform.localScale = new Vector3(s, s, 1);
            light.intensity = s * (0.7f + 0.15f * Mathf.Sin(age * 9f));
            if (age >= life) Destroy(gameObject);
        }
    }
}
