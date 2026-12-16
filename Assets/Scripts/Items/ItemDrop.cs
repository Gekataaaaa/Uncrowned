using Uncrowned.Core;
using Uncrowned.Player;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Uncrowned.Items
{
    /// <summary>
    /// An item lying in the level: its icon on the floor and a beam of its quality's colour (taller for better
    /// items). Walking over it picks it up when it passes the auto-pickup filter; otherwise E picks it up.
    /// </summary>
    public class ItemDrop : MonoBehaviour
    {
        public Item item;
        SpriteRenderer icon, beam;
        UnityEngine.Rendering.Universal.Light2D glow;
        float sparkTimer;
        Vector2 vel;
        float age;
        bool landed;
        // E goes to one drop in reach: resources and gems first, then the rarest item, then the closest.
        // Every drop bids each frame; last frame's winner shows the prompt and takes E.
        static ItemDrop bidNow, bidPrev;
        static float bidNowKey;
        static int bidFrame = -1;
        /// <summary>A drop by the hero's feet takes E this frame (gates leave it to the drop).</summary>
        public static bool TakesE => bidPrev != null && Time.frameCount - bidFrame <= 1;

        static void Tick()
        {
            if (Time.frameCount == bidFrame) return;
            bidFrame = Time.frameCount;
            bidPrev = bidNow;
            bidNow = null;
            bidNowKey = float.MinValue;
        }

        void Bid(float key)
        {
            if (key > bidNowKey) { bidNow = this; bidNowKey = key; }
        }

        static readonly System.Random Rng = new();

        // Soft glow (Common .. Unique): gentle for plain items, stronger for better ones, never harsh.
        static float BeamAlpha(int r) => r == 0 ? 0f : 0.12f + r * 0.035f;
        static float LightIntensity(int r) => 0.12f + r * 0.07f;

        static Sprite softGlow, softBeam;

        /// <summary>Round glow that fades smoothly to nothing at the edge (filtered, unlike the pixel art).</summary>
        public static Sprite SoftGlow => softGlow != null ? softGlow : softGlow = MakeSoft(64, 64, (u, v) =>
        {
            float d = Mathf.Clamp01(Mathf.Sqrt(u * u + v * v));
            return Mathf.Pow(1f - d, 2.2f);
        });

        /// <summary>Column of light: soft at the sides, strongest at the bottom, fading out towards the top.</summary>
        static Sprite SoftBeam => softBeam != null ? softBeam : softBeam = MakeSoft(32, 128, (u, v) =>
        {
            float side = Mathf.Exp(-u * u * 7f);
            float up = (v + 1f) / 2f;                 // 0 at the bottom, 1 at the top
            return side * Mathf.Pow(1f - up, 1.6f) * Mathf.Clamp01(up * 12f);
        }, pivotBottom: false);

        static Sprite MakeSoft(int w, int h, System.Func<float, float, float> alpha, bool pivotBottom = false)
        {
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
            var px = new Color32[w * h];
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    float u = (x + 0.5f) / w * 2f - 1f, v = (y + 0.5f) / h * 2f - 1f;
                    px[y * w + x] = new Color(1, 1, 1, alpha(u, v));
                }
            tex.SetPixels32(px);
            tex.Apply();
            // Kept across scene loads: unloading unused assets destroyed them under the cached reference ("??=" can't
            // see that), and every glow then drew as a flat coloured box (the inventory pedestal, item halos).
            tex.hideFlags = HideFlags.HideAndDontSave;
            var sprite = Sprite.Create(tex, new Rect(0, 0, w, h), new Vector2(0.5f, pivotBottom ? 0f : 0.5f), Mathf.Max(w, h));
            sprite.hideFlags = HideFlags.HideAndDontSave;
            return sprite;
        }

        /// <summary>A gem on the floor: it always goes straight into the pouch when the hero walks over it.</summary>
        public static ItemDrop SpawnGem(GemStone g, Vector2 pos)
        {
            var it = new Item { name = Gems.Name(g), rarity = (Rarity)Mathf.Min(g.tier - 1, 4), level = 1 };
            var d = Create(it, pos, Random.Range(-0.8f, 0.8f));
            d.gem = g;
            d.icon.sprite = ArtKit.Sprite(Gems.Icon(g));
            return d;
        }

        /// <summary>Gem drops of a monster that just died (see Gems.GemDropChance).</summary>
        public static void MaybeGem(Enemies.EnemyKind kind, bool elite, Vector2 pos)
        {
            if (Rng.NextDouble() > Gems.GemDropChance(kind, elite)) return;
            int lvl = LootTable.DropLevel(WorldMapData.PowerTier(GameState.CurrentStageId, GameState.CurrentLocation));
            SpawnGem(Gems.Roll(lvl, Rng), pos);
        }

        GemStone? gem;
        string resource;
        int count = 1;    // a thrown stack of gems or materials lies as one drop
        bool thrown;      // the hero threw it away himself: auto-collect leaves it, only E takes it back

        /// <summary>The hero can throw things here: he stands in a location or a town (the world map has no floor).</summary>
        public static bool CanThrowHere => LevelHero.Player != null && !LevelHero.Player.IsDead;

        static void MarkThrown(ItemDrop d, int n) { d.thrown = true; d.count = n; }
        static Vector2 ThrowFrom => LevelHero.Pos + Vector2.up * 0.5f;
        static float ThrowSide => Random.value < 0.5f ? -2.5f : 2.5f;

        /// <summary>Puts a thing from the inventory on the floor by the hero.</summary>
        public static void Throw(Item it) => MarkThrown(Create(it, ThrowFrom, ThrowSide), 1);
        public static void Throw(GemStone g, int n) => MarkThrown(SpawnGem(g, ThrowFrom), n);
        public static void Throw(string id, int n) => MarkThrown(SpawnResource(id, ThrowFrom), n);

        /// <summary>A piece of gear, not a gem, material or tome.</summary>
        public bool IsGear => gem == null && resource == null;

        /// <summary>A crafting material, relic or tome on the floor: always picked up by walking over it.</summary>
        public static ItemDrop SpawnResource(string id, Vector2 pos)
        {
            var rarity = id.StartsWith("relic_") ? Rarity.Unique : id.StartsWith("tome_") ? Rarity.Epic : Rarity.Common;
            var it = new Item { name = Crafting.Name(id), rarity = rarity, level = 1 };
            var d = Create(it, pos, Random.Range(-0.8f, 0.8f));
            d.resource = id;
            d.icon.sprite = ArtKit.Sprite(Crafting.Icon(id));
            return d;
        }

        const string CrownKey = "uncrowned.crown";
        /// <summary>The hero has picked up Aurelian's Crown in this save: the king never drops it again.</summary>
        public static bool CrownTaken
        {
            get => PlayerPrefs.GetInt(SaveSlots.K(CrownKey), 0) == 1;
            set { PlayerPrefs.SetInt(SaveSlots.K(CrownKey), value ? 1 : 0); PlayerPrefs.Save(); }
        }
        public static void ForgetCrown() => PlayerPrefs.DeleteKey(SaveSlots.K(CrownKey));

        /// <summary>The final boss's only drop: Aurelian's Crown, until the hero picks it up once.</summary>
        public static void SpawnCrown(Vector2 pos)
        {
            if (!CrownTaken) Create(ItemGen.MakeCrown(), pos, 0f);
        }

        /// <summary>Rolls the loot of a source at a spot and throws whatever drops on the floor.</summary>
        public static void Spawn(DropSource source, Vector2 pos)
        {
            var items = LootTable.Roll(source, GameState.CurrentStageId, GameState.CurrentLocation, HeroStats.Current.magicFind, Rng);
            for (int i = 0; i < items.Count; i++)
                Create(items[i], pos, (i - (items.Count - 1) / 2f) * 1.6f);
        }

        public static ItemDrop Create(Item it, Vector2 pos, float side)
        {
            var go = new GameObject("Drop " + it.name);
            go.transform.position = pos;
            var d = go.AddComponent<ItemDrop>();
            d.item = it;

            // The glow follows the quality: a real light of its colour on the floor and on everything near it,
            // a beam from Magic up (taller and brighter the better the item), sparks for Legendary and Unique.
            var c = it.Color;
            int r = (int)it.rarity;

            var b = new GameObject("Beam");
            b.transform.SetParent(go.transform, false);
            float h = r == 0 ? 0f : 1.4f + r * 1.1f;
            b.transform.localPosition = new Vector3(0, h / 2f, 0);
            b.transform.localScale = new Vector3(2f + r * 0.3f, h, 1);   // the beam sprite is 0.25 units wide
            d.beam = SpriteFactory.AddRenderer(b, SoftBeam, new Color(c.r, c.g, c.b, BeamAlpha(r)), 14);

            var light = go.AddComponent<UnityEngine.Rendering.Universal.Light2D>();
            light.lightType = UnityEngine.Rendering.Universal.Light2D.LightType.Point;
            light.color = c;
            light.intensity = LightIntensity(r);
            light.pointLightOuterRadius = 1.8f + r * 0.4f;
            light.pointLightInnerRadius = 0f;
            light.falloffIntensity = 0.85f;
            d.glow = light;

            var i = new GameObject("Icon");
            i.transform.SetParent(go.transform, false);
            d.icon = i.AddComponent<SpriteRenderer>();
            d.icon.sprite = ArtKit.Sprite(it.IconPath);
            d.icon.sortingOrder = 16;

            d.vel = new Vector2(side + Random.Range(-1f, 1f), Random.Range(7f, 10f));
            return d;
        }

        void Update()
        {
            age += Time.deltaTime;
            Vector2 p = transform.position;
            // Lands on the floor under where it flies now: the floor under the spot it was thrown from left drops
            // that flew off a ledge hanging in the air at the ledge's height.
            if (!landed)
            {
                landed = Grounding.Fall(ref p, ref vel, Time.deltaTime);
                transform.position = p;
                if (landed) Grounding.Track(transform, p);
            }
            // Its bottom edge on the floor whatever the sprite's pivot: potion icons come from UI/ and pivot at their centre,
            // which sank them halfway into the ground.
            float lift = icon.sprite != null ? icon.sprite.pivot.y / icon.sprite.pixelsPerUnit : 0f;
            icon.transform.localPosition = new Vector3(0, 0.1f + lift + Mathf.Sin(age * 3f) * 0.08f, 0);
            // Pulse: beam and light breathe together.
            float pulse = 1f + Mathf.Sin(age * 2.5f) * 0.15f;
            var c = item.Color;
            int r = (int)item.rarity;
            beam.color = new Color(c.r, c.g, c.b, BeamAlpha(r) * pulse);
            glow.intensity = LightIntensity(r) * pulse;
            if (item.rarity >= Rarity.Legendary && (sparkTimer -= Time.deltaTime) <= 0)
            {
                sparkTimer = 0.12f;
                var sp = (Vector2)transform.position + new Vector2(Random.Range(-0.5f, 0.5f), Random.Range(0.1f, 1.2f));
                FadeAndDie.Spawn(SoftGlow, new Color(c.r, c.g, c.b, 0.7f), sp, 0f, 0.18f, 0.6f, 0.05f, 17);
            }

            Tick();
            if (age < 0.6f) return;
            var d = LevelHero.Pos - (p + Vector2.up * 0.9f);
            float dist = d.magnitude / (1f + HeroStats.Current.pickup);   // pickup radius

            // Walking over it: auto-collect, by the filter in the inventory.
            bool auto = !thrown && (gem.HasValue ? Inventory.PassesGem(gem.Value)
                : resource != null ? Inventory.PassesResource(resource)
                : Inventory.PassesFilter(item));
            if (dist < 0.9f && auto) { TryPick(); return; }

            // Within reach: bid for E.
            if (dist >= 1.4f) return;
            Bid((gem.HasValue || resource != null ? 100f : 0f) + (int)item.rarity * 10f - dist);
            if (bidPrev != this) return;
            string name = gem.HasValue ? item.name : item.DisplayName;
            if (count > 1) name += "  x" + count;
            // Equipment shows its level (red while the hero is too low to wear it); gems and resources have none.
            if (!gem.HasValue && resource == null)
                name += Player.HeroProgress.Level >= item.RequiredLevel ? $"  <color=#bccdd4>lv {item.level}</color>" : $"  <color=#ff6a6a>lv {item.level}</color>";
            InteractPrompt.Show(transform.position + Vector3.up * 2.1f, $"Pick up <color={Item.Hex(item.rarity)}>{name}</color>", false);
            var kb = Keyboard.current;
            if (kb != null && kb.eKey.wasPressedThisFrame) TryPick();
        }

        static float fullSaid = -9f;

        void TryPick()
        {
            if (gem.HasValue)
            {
                Inventory.AddGem(gem.Value, n: count);
                HudLoot.Add("gem " + item.name, Gems.Icon(gem.Value), $"<color={Gems.Hex(gem.Value)}>{Gems.Name(gem.Value)}</color>", Gems.Color(gem.Value), count);
                Destroy(gameObject);
                return;
            }
            if (Player.PotionBelt.IsDrop(resource, out var potion))
            {
                if (!Player.PotionBelt.Add(potion)) { if (age > 1f && Time.frameCount % 120 == 0) Hud.Toast("The belt holds no more of these"); return; }
                HudLoot.Add(resource, Crafting.Icon(resource), $"<color=#9be89b>{item.name}</color>", new Color(0.61f, 0.91f, 0.61f));
                Destroy(gameObject);
                return;
            }
            if (resource != null)
            {
                Inventory.AddRes(resource, count);
                HudLoot.Add(resource, Crafting.Icon(resource), $"<color={Item.Hex(item.rarity)}>{item.name}</color>", item.Color, count);
                Destroy(gameObject);
                return;
            }
            if (!Inventory.Add(item))   // the feed compares it with what is worn, after it is in the bag
            {
                // Left on the floor; said over the hero's head, now and then while he stands on it.
                if (Time.time - fullSaid > 1.5f)
                {
                    fullSaid = Time.time;
                    DamageNumber.SpawnText(LevelHero.Pos + Vector2.up * 2.3f, "Bag is full!", new Color(1f, 0.55f, 0.45f));
                }
                return;
            }
            if (ItemCatalog.IsCrown(item)) CrownTaken = true;
            HudLoot.Gear(item);
            Destroy(gameObject);
        }
    }
}
