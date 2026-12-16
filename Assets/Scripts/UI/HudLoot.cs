using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.Items;
using Uncrowned.Player;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>
    /// What was just picked up, bottom-left: the newest on top, older rows dimmer, each gone after a few seconds. The same
    /// thing picked up again adds to its row. Gear that beats what is worn says by how much.
    /// </summary>
    public class HudLoot : MonoBehaviour
    {
        const int Rows = 3;
        const float Life = 4.5f, Fade = 0.5f;

        class Entry { public string key, icon, name, note; public Color tint; public int count; public float at; }
        static readonly List<Entry> feed = new();

        /// <summary>Better gear than the worn went into the bag and the inventory has not been opened since.</summary>
        public static bool BagNews;

        class Row { public RectTransform rt; public CanvasGroup group; public Image slot, icon, arrow; public Text name, note; }
        readonly Row[] rows = new Row[Rows];

        public static void Add(string key, string icon, string name, Color tint, int count = 1, string note = null)
        {
            var e = key == null ? null : feed.Find(x => x.key == key);
            if (e == null) feed.Insert(0, e = new Entry { key = key });
            e.icon = icon; e.name = name; e.tint = tint; e.note = note;
            e.count += count;
            e.at = Time.time;
        }

        public static void Gold(int n) => Add("gold", "UI/i_gold", null, UiKit.Gold, n);
        public static void Crystals(int n) => Add("crystal", "UI/i_crystal", null, new Color(0.82f, 0.66f, 1f), n);

        public static void Gear(Item it)
        {
            string note = null;
            if (HeroProgress.Level >= it.RequiredLevel)
            {
                var now = HeroStats.Current;
                var then = HeroStats.Compute(wear: it);
                float power = then.PowerIndex / Mathf.Max(1e-4f, now.PowerIndex) - 1f;
                float tough = then.Toughness / Mathf.Max(1e-4f, now.Toughness) - 1f;
                if (power + tough > 0.005f)
                {
                    note = power >= tough ? $"+{power * 100:0.#}% power" : $"+{tough * 100:0.#}% toughness";
                    BagNews = true;
                }
            }
            Add(null, it.IconPath, $"<color={Item.Hex(it.rarity)}>{it.DisplayName}</color>", it.Color, 1, note);
        }

        public static void Build(Transform root)
        {
            feed.Clear();   // another scene's finds are old news
            UiKit.Rect(root, "Loot", Vector2.zero, Vector2.zero, Vector2.zero).gameObject.AddComponent<HudLoot>();
        }

        void Awake()
        {
            for (int i = 0; i < Rows; i++)
            {
                var plate = UiKit.Image(transform, "Row " + i, Color.white, Vector2.zero, new Vector2(14, 256 - i * 74), new Vector2(400, 64), UiKit.Skin("pill_9s7"));
                plate.type = Image.Type.Sliced;
                plate.pixelsPerUnitMultiplier = 100f / (ArtKit.PPU * 4f);
                plate.raycastTarget = false;
                var r = rows[i] = new Row { rt = plate.rectTransform, group = plate.gameObject.AddComponent<CanvasGroup>() };
                r.rt.pivot = new Vector2(0, 0.5f);
                r.group.blocksRaycasts = false;
                var left = new Vector2(0, 0.5f);
                r.slot = UiKit.Sliced(UiKit.Image(r.rt, "Slot", Color.white, left, new Vector2(42, 0), new Vector2(48, 48)), "slot_9s4");
                r.icon = UiKit.Image(r.rt, "Icon", Color.white, left, new Vector2(42, 0), new Vector2(32, 32));
                r.icon.preserveAspect = true;
                r.name = Line(r.rt, 32);
                r.note = Line(r.rt, 16);
                r.note.color = new Color(0.48f, 0.91f, 0.55f);
                r.arrow = UiKit.Image(r.rt, "Better", Color.white, left, new Vector2(84, -16), new Vector2(18, 18), UiKit.Skin("better"));
                r.slot.raycastTarget = r.icon.raycastTarget = r.arrow.raycastTarget = false;
                plate.gameObject.SetActive(false);
            }
        }

        static Text Line(Transform row, int size)
        {
            var t = UiKit.Text(row, "", size, new Vector2(0, 0.5f), Vector2.zero, new Vector2(430, size + 8), TextAnchor.MiddleLeft);
            t.rectTransform.pivot = new Vector2(0, 0.5f);
            t.horizontalOverflow = HorizontalWrapMode.Overflow;
            if (size > 16)   // a long name takes the smaller size
            {
                t.resizeTextForBestFit = true;
                t.resizeTextMaxSize = size;
                t.resizeTextMinSize = 16;
            }
            return t;
        }

        void Update()
        {
            feed.RemoveAll(e => Time.time - e.at > Life);
            if (feed.Count > Rows) feed.RemoveRange(Rows, feed.Count - Rows);
            for (int i = 0; i < Rows; i++)
            {
                var r = rows[i];
                bool on = i < feed.Count;
                if (r.rt.gameObject.activeSelf != on) r.rt.gameObject.SetActive(on);
                if (!on) continue;
                var e = feed[i];
                bool noted = e.note != null;
                r.icon.sprite = ArtKit.Sprite(e.icon);
                r.slot.color = e.tint;
                r.name.text = e.name == null ? $"+{e.count:N0}" : e.count > 1 ? $"{e.name}  x{e.count}" : e.name;
                r.name.color = e.name == null ? e.tint : Color.white;
                r.name.rectTransform.anchoredPosition = new Vector2(76, noted ? 12 : 1);
                r.note.gameObject.SetActive(noted);
                r.arrow.gameObject.SetActive(noted);
                if (noted) r.note.text = e.note;
                r.note.rectTransform.anchoredPosition = new Vector2(100, -16);
                float w = Mathf.Max(r.name.preferredWidth + 76, noted ? r.note.preferredWidth + 100 : 0) + 34;
                r.rt.sizeDelta = new Vector2(Mathf.Min(w, 540), 64);
                r.group.alpha = (i == 0 ? 1f : i == 1 ? 0.85f : 0.6f) * Mathf.Clamp01((Life - (Time.time - e.at)) / Fade);
            }
        }
    }
}
