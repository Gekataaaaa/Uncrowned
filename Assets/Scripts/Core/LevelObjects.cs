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

    /// <summary>Opens when the hero touches it: a burst of gold; a hidden one also heals.</summary>
    public class Chest : MonoBehaviour
    {
        bool secret, opened;
        SpriteRenderer sr;

        public static Chest Create(Transform parent, Vector2 feet, bool secret)
        {
            var sr = ArtKit.Place(parent, "Backgrounds/Props/chest_closed", feet, secret ? -14 : 3);
            var c = sr.gameObject.AddComponent<Chest>();
            c.sr = sr;
            c.secret = secret;
            return c;
        }

        void Update()
        {
            if (opened) return;
            var d = LevelHero.Pos - ((Vector2)transform.position + Vector2.up * 0.9f);
            if (Mathf.Abs(d.x) > 0.9f || Mathf.Abs(d.y) > 1f) return;
            opened = true;
            sr.sprite = ArtKit.Sprite("Backgrounds/Props/chest_open");
            Coin.Burst((Vector2)transform.position + Vector2.up * 0.6f, secret ? 16 : 8, value: 1 + WorldMapData.PowerTier(GameState.CurrentStageId, GameState.CurrentLocation) / 6);
            if (secret || Random.value < 0.3f) Coin.Burst((Vector2)transform.position + Vector2.up * 0.6f, secret ? 3 : 1, crystals: true);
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
            if (inside && !revealed) { revealed = true; Hud.Toast("A hidden passage!"); }
            float goal = inside ? 0.25f : revealed ? 0.6f : 1f;
            alpha = Mathf.MoveTowards(alpha, goal, Time.deltaTime * 3f);
            foreach (var sr in parts) sr.color = new Color(1, 1, 1, alpha);
        }
    }

    /// <summary>Gold (or an abyss crystal) that pops out, lands on the floor below and flies to the hero when he is near.</summary>
    public class Coin : MonoBehaviour
    {
        Vector2 vel;
        float floor, age;
        bool crystal;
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
                var hit = Physics2D.Raycast(pos, Vector2.down, 30f, 1 << 0);
                c.floor = hit.collider != null ? hit.point.y : Arena.GroundY;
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
                if ((hero - p).sqrMagnitude < 0.2f)
                {
                    if (crystal)
                    {
                        // Signet of the Gilded Deep: each crystal can be worth one more.
                        float cf = Player.HeroStats.Current.crystalFind;
                        GameState.Crystals += 1 + (int)cf + (Random.value < cf % 1f ? 1 : 0);
                        Destroy(gameObject);
                        return;
                    }
                    // Gold find multiplies the coin's worth; the fraction is rolled.
                    float g = value * (1f + Player.HeroStats.Current.goldFind / 100f);
                    GameState.Gold += (int)g + (Random.value < g % 1f ? 1 : 0);
                    Destroy(gameObject);
                    return;
                }
            }
            else if (p.y > floor || vel.y > 0)
            {
                vel.y -= 25f * Time.deltaTime;
                p += vel * Time.deltaTime;
                if (p.y < floor) { p.y = floor; vel = Vector2.zero; }
            }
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
