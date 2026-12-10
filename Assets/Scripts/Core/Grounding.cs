using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace Uncrowned.Core
{
    /// <summary>
    /// Things that must stand on something: thrown loot falls onto whatever is under it now (not under the spot it
    /// was thrown from), and Report() lists everything tracked that hangs in the air.
    /// Check a level from the editor: unity command eval "Uncrowned.Core.Grounding.Report()".
    /// </summary>
    public static class Grounding
    {
        const int Mask = 1 << 0;
        const float Gravity = 25f;

        /// <summary>
        /// One frame of a thrown thing: gravity, stops at walls, lands on the first floor its path crosses.
        /// True once it lies on the floor. Starting inside a collider (a one-way slab it flew up through) is not a landing.
        /// </summary>
        public static bool Fall(ref Vector2 p, ref Vector2 vel, float dt)
        {
            vel.y -= Gravity * dt;
            var step = vel * dt;
            if (step.x != 0f)
            {
                var dir = new Vector2(Mathf.Sign(step.x), 0f);
                var wall = Physics2D.Raycast(p + Vector2.up * 0.2f, dir, Mathf.Abs(step.x) + 0.15f, Mask);
                if (wall.collider != null && wall.distance > 0f && !wall.collider.usedByEffector) { step.x = 0f; vel.x = 0f; }
            }
            p.x += step.x;
            if (step.y <= 0f)
            {
                var hit = Physics2D.Raycast(p, Vector2.down, -step.y + 0.01f, Mask);
                if (hit.collider != null && hit.distance > 0f) { p.y = hit.point.y; vel = Vector2.zero; return true; }
            }
            p.y += step.y;
            if (p.y < Arena.GroundY - 40f) { p.y = Arena.GroundY - 40f; vel = Vector2.zero; return true; }   // fell out of the level
            return false;
        }

        readonly struct Entry
        {
            public readonly Transform t; public readonly Vector2 offset; public readonly float allow;
            public Entry(Transform t, Vector2 offset, float allow) { this.t = t; this.offset = offset; this.allow = allow; }
        }

        static readonly List<Entry> Tracked = new();

        /// <summary>Watch a thing whose foot (a point in the world) must touch a floor, within `allow` above it.</summary>
        public static void Track(Transform t, Vector2 foot, float allow = 0.06f)
        {
            Tracked.RemoveAll(e => e.t == null || e.t == t);
            Tracked.Add(new Entry(t, foot - (Vector2)t.position, allow));
        }

        static bool On(float? g, float allow) => g is float gap && gap <= allow && gap >= -0.3f;

        /// <summary>True if a tracked thing hangs in the air or sinks into the floor.</summary>
        public static bool Off(Transform t)
        {
            foreach (var e in Tracked) if (e.t == t) return !On(Gap((Vector2)t.position + e.offset), e.allow);
            return false;
        }

        /// <summary>Everything tracked and still alive, with the point in the world its foot is at.</summary>
        public static List<(Transform t, Vector2 foot)> All()
        {
            Tracked.RemoveAll(e => e.t == null);
            var list = new List<(Transform, Vector2)>();
            foreach (var e in Tracked) if (e.t.gameObject.activeInHierarchy) list.Add((e.t, (Vector2)e.t.position + e.offset));
            return list;
        }

        /// <summary>The gap between a foot and the floor under it (0 = standing on it; null = nothing below at all).</summary>
        public static float? Gap(Vector2 foot)
        {
            var hit = Physics2D.Raycast(foot + Vector2.up * 0.3f, Vector2.down, 60f, Mask);
            if (hit.collider == null) return null;
            return foot.y - hit.point.y;
        }

        /// <summary>Everything tracked that hangs in the air or sinks into the floor, one line each; also logged.</summary>
        public static string Report()
        {
            Tracked.RemoveAll(e => e.t == null);
            var sb = new StringBuilder();
            int bad = 0;
            foreach (var e in Tracked)
            {
                if (!e.t.gameObject.activeInHierarchy) continue;
                var foot = (Vector2)e.t.position + e.offset;
                var g = Gap(foot);
                if (On(g, e.allow)) continue;
                bad++;
                string what = g is float v ? (v > 0 ? $"floats {v:0.00} above the floor" : $"sinks {-v:0.00} into it") : "has no floor under it";
                sb.AppendLine($"{e.t.name} at ({foot.x:0.0}, {foot.y:0.0}) {what}");
            }
            string head = $"Grounding: {Tracked.Count} tracked, {bad} off the floor";
            string text = bad == 0 ? head : head + "\n" + sb;
            if (bad == 0) Debug.Log(text); else Debug.LogWarning(text);
            return text;
        }
    }

    /// <summary>
    /// Dev pass over every zone with scenery: loads each location, clears the monsters and the HUD, writes
    /// Grounding.Report() and a picture of every tracked thing to `folder` (one PNG each, report.txt). Play mode only:
    /// unity command eval "Uncrowned.Core.GroundingShots.Run(\"C:/shots\")".
    /// </summary>
    public class GroundingShots : MonoBehaviour
    {
        string folder;
        string[] zones;

        public static void Run(string folder, params string[] zones)
        {
            var go = new GameObject("Grounding Shots");
            DontDestroyOnLoad(go);
            var g = go.AddComponent<GroundingShots>();
            g.folder = folder;
            g.zones = zones.Length > 0 ? zones : new[] { "1-1", "1-2", "1-3", "1-4", "1-5", "2-1", "2-2", "3-1", "3-2", "etheraion" };
            g.StartCoroutine(g.Pass());
        }

        static void Clear()
        {
            foreach (var e in FindObjectsByType<Enemies.Enemy>(FindObjectsSortMode.None)) Destroy(e.gameObject);
            foreach (var c in FindObjectsByType<Canvas>(FindObjectsSortMode.None)) c.enabled = false;
        }

        System.Collections.IEnumerator Pass()
        {
            System.IO.Directory.CreateDirectory(folder);
            var log = new StringBuilder();
            foreach (var zone in zones)
                for (int loc = 1; loc <= WorldMapData.LocationsPerZone; loc++)
                {
                    GameState.CurrentStageId = zone;
                    GameState.CurrentLocation = loc;
                    UnityEngine.SceneManagement.SceneManager.LoadScene(GameState.StageScene);
                    for (float t = 0; t < 1.2f; t += Time.unscaledDeltaTime) { Clear(); yield return null; }
                    log.AppendLine($"== {zone}/{loc}: " + Grounding.Report());
                    var cam = Camera.main;
                    foreach (var m in cam.GetComponents<CameraFollow>()) m.enabled = false;
                    int i = 0;
                    foreach (var (t, foot) in Grounding.All())
                    {
                        var sr = t.GetComponent<SpriteRenderer>();
                        if (sr == null || t.GetComponent<Items.ItemDrop>() != null) continue;
                        var b = sr.bounds;
                        var p = cam.transform.position;
                        cam.transform.position = new Vector3(b.center.x, b.center.y + 1f, p.z);
                        Clear();
                        yield return null;
                        yield return new WaitForEndOfFrame();
                        var shot = ScreenCapture.CaptureScreenshotAsTexture();
                        // The thing and a margin round it, with the floor under it in view.
                        Vector2 lo = cam.WorldToScreenPoint(new Vector3(b.min.x - 1.2f, foot.y - 1.2f)), hi = cam.WorldToScreenPoint(new Vector3(b.max.x + 1.2f, b.max.y + 0.6f));
                        float k = shot.width / (float)cam.pixelWidth;
                        int x0 = Mathf.Clamp((int)(lo.x * k), 0, shot.width - 1), y0 = Mathf.Clamp((int)(lo.y * k), 0, shot.height - 1);
                        int x1 = Mathf.Clamp((int)(hi.x * k), x0 + 1, shot.width), y1 = Mathf.Clamp((int)(hi.y * k), y0 + 1, shot.height);
                        var crop = new Texture2D(x1 - x0, y1 - y0, TextureFormat.RGB24, false);
                        crop.SetPixels(shot.GetPixels(x0, y0, x1 - x0, y1 - y0));
                        crop.Apply();
                        System.IO.File.WriteAllBytes($"{folder}/{(Grounding.Off(t) ? "OFF_" : "")}{zone}_{loc:00}_{i++:00}_{t.name}.png", crop.EncodeToPNG());
                        Destroy(crop);
                        Destroy(shot);
                    }
                    System.IO.File.WriteAllText(folder + "/report.txt", log.ToString());
                }
            log.AppendLine("DONE");
            System.IO.File.WriteAllText(folder + "/report.txt", log.ToString());
            Destroy(gameObject);
        }
    }
}
