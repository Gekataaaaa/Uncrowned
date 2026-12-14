using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Enemies
{
    /// <summary>
    /// Frame animation of a zone boss drawn by Tools/ArtGen/boss_anims.py: Resources/Art/Bosses/&lt;folder&gt;/&lt;anim&gt;/&lt;anim&gt;_N
    /// with the frame times in &lt;folder&gt;/timings.txt. Bosses without frames keep their still sprite and the wind-up tint.
    ///
    /// Idle and walk loop on their own (walk while the boss moves). A swing or a move plays its frames up to the hold
    /// frames, loops those while the attack is telegraphed (Enemy's wind-up, BossMoves' glow), and plays the rest once
    /// <see cref="Release"/> is called at the hit. On death a separate object plays the death frames where the boss stood.
    /// </summary>
    [DefaultExecutionOrder(50)]   // after Enemy and BossMoves set the body's velocity, before BossMoves tints it
    public class BossAnimator : MonoBehaviour
    {
        /// <summary>Folder of each animated boss (look = Resources/Art/Mobs sprite).</summary>
        static readonly Dictionary<string, string> Folders = new()
        {
            ["grave_gnawer"] = "GraveGnawer", ["iron_marshal"] = "IronMarshal", ["mother_of_murmurs"] = "MotherOfMurmurs",
            ["echo_wyrm"] = "EchoWyrm", ["the_jailer"] = "TheJailer", ["eyeless_sovereign"] = "EyelessSovereign",
            ["ashen_stag"] = "AshenStag", ["ser_halvard"] = "SerHalvard", ["high_seer"] = "HighSeer",
        };

        /// <summary>Hold frames (first, last) of each swing and move: looped while it is telegraphed. A move with
        /// several telegraphs (Leg Flurry: two glows) has a hold for each, taken in turn by each Release.</summary>
        static readonly Dictionary<string, Vector2Int[]> Holds = new()
        {
            ["strike"] = new Vector2Int[] { new(2, 2) },
            // Grave Gnawer
            ["spit"] = new Vector2Int[] { new(2, 3) }, ["burrow"] = new Vector2Int[] { new(2, 2) },
            ["maw"] = new Vector2Int[] { new(2, 2) }, ["quake"] = new Vector2Int[] { new(2, 3) },
            // Iron Marshal
            ["lunge"] = new Vector2Int[] { new(2, 2) }, ["standard"] = new Vector2Int[] { new(2, 2) },
            ["volley"] = new Vector2Int[] { new(2, 3) }, ["charge_start"] = new Vector2Int[] { new(2, 2) },
            ["ranks"] = new Vector2Int[] { new(2, 4) },
            // Mother of Murmurs
            ["flurry"] = new Vector2Int[] { new(2, 2), new(6, 6) }, ["rain"] = new Vector2Int[] { new(2, 3) },
            ["snare"] = new Vector2Int[] { new(2, 2) }, ["embrace"] = new Vector2Int[] { new(2, 3) },
            ["call"] = new Vector2Int[] { new(2, 4) },
            // Echo Wyrm
            ["lance"] = new Vector2Int[] { new(2, 3) }, ["cave"] = new Vector2Int[] { new(2, 2) },
            ["coil"] = new Vector2Int[] { new(2, 2) }, ["shriek"] = new Vector2Int[] { new(2, 2) },
            // The Jailer
            ["hook"] = new Vector2Int[] { new(2, 3) }, ["grates"] = new Vector2Int[] { new(2, 2) },
            ["flail"] = new Vector2Int[] { new(2, 3) }, ["shackle"] = new Vector2Int[] { new(2, 2) },
            ["release"] = new Vector2Int[] { new(2, 3) },
            // Eyeless Sovereign
            ["gaze"] = new Vector2Int[] { new(2, 3) }, ["blind"] = new Vector2Int[] { new(2, 3) },
            ["grasp"] = new Vector2Int[] { new(2, 2) }, ["whispers"] = new Vector2Int[] { new(2, 3) },
            ["eyes"] = new Vector2Int[] { new(2, 4) },
            // Ashen Stag (charge_start shares the Marshal's hold)
            ["embers"] = new Vector2Int[] { new(2, 3) }, ["toss"] = new Vector2Int[] { new(2, 2) },
            ["stomp"] = new Vector2Int[] { new(2, 3) },
            // Ser Halvard (strike and charge_start share the Marshal's holds)
            ["sweep"] = new Vector2Int[] { new(2, 3) }, ["arc"] = new Vector2Int[] { new(2, 3) },
            ["guard"] = new Vector2Int[] { new(2, 3) },
            // High Seer
            ["storm"] = new Vector2Int[] { new(2, 3) }, ["prophecy"] = new Vector2Int[] { new(2, 3) },
            ["halo"] = new Vector2Int[] { new(2, 3) }, ["blink"] = new Vector2Int[] { new(2, 3) },
            ["visions"] = new Vector2Int[] { new(2, 4) },
        };

        /// <summary>The animation of each boss's moves (by folder); a move without one plays on the idle loop.</summary>
        static readonly Dictionary<string, Dictionary<BossMoves.Move, string>> Anims = new()
        {
            ["GraveGnawer"] = new()
            {
                [BossMoves.Move.BoneSpit] = "spit", [BossMoves.Move.Burrow] = "burrow", [BossMoves.Move.Maw] = "maw",
                [BossMoves.Move.Slam] = "quake",
            },
            ["IronMarshal"] = new()
            {
                [BossMoves.Move.Lunge] = "lunge", [BossMoves.Move.Standard] = "standard", [BossMoves.Move.Volley] = "volley",
                [BossMoves.Move.Charge] = "charge_start", [BossMoves.Move.Summon] = "ranks",
            },
            ["MotherOfMurmurs"] = new()
            {
                [BossMoves.Move.Rain] = "rain", [BossMoves.Move.Snare] = "snare", [BossMoves.Move.Flurry] = "flurry",
                [BossMoves.Move.Embrace] = "embrace", [BossMoves.Move.Summon] = "call",
            },
            ["EchoWyrm"] = new()
            {
                [BossMoves.Move.SoundLance] = "lance", [BossMoves.Move.CaveIn] = "cave", [BossMoves.Move.Coil] = "coil",
                [BossMoves.Move.Shriek] = "shriek",
            },
            ["AshenStag"] = new()
            {
                [BossMoves.Move.FireCharge] = "charge_start", [BossMoves.Move.Rain] = "embers", [BossMoves.Move.Toss] = "toss",
                [BossMoves.Move.Slam] = "stomp",
            },
            ["SerHalvard"] = new()
            {
                [BossMoves.Move.HalfLunge] = "charge_start", [BossMoves.Move.Wave] = "sweep", [BossMoves.Move.Arc] = "arc",
                [BossMoves.Move.Guard] = "guard",
            },
            ["HighSeer"] = new()
            {
                [BossMoves.Move.Rain] = "storm", [BossMoves.Move.Prophecy] = "prophecy", [BossMoves.Move.Halo] = "halo",
                [BossMoves.Move.Blink] = "blink", [BossMoves.Move.Summon] = "visions",
            },
            ["TheJailer"] = new()
            {
                [BossMoves.Move.Hook] = "hook", [BossMoves.Move.Grates] = "grates", [BossMoves.Move.Flail] = "flail",
                [BossMoves.Move.Shackle] = "shackle", [BossMoves.Move.Summon] = "release",
            },
            ["EyelessSovereign"] = new()
            {
                [BossMoves.Move.StolenGaze] = "gaze", [BossMoves.Move.Rain] = "blind", [BossMoves.Move.Grasp] = "grasp",
                [BossMoves.Move.Crown] = "whispers", [BossMoves.Move.Summon] = "eyes",
            },
        };

        string AnimOf(BossMoves.Move m) => Anims.TryGetValue(folder, out var a) && a.TryGetValue(m, out var n) ? n : null;

        /// <summary>Adds the animator if the boss has frames; null otherwise.</summary>
        public static BossAnimator Attach(GameObject go, string look)
        {
            if (look == null || !Folders.TryGetValue(look, out var folder)) return null;
            var times = Load(folder);
            if (times == null) return null;
            var a = go.AddComponent<BossAnimator>();
            a.folder = folder;
            a.times = times;
            return a;
        }

        static readonly Dictionary<string, Dictionary<string, Sprite[]>> cache = new();
        static readonly Dictionary<string, Dictionary<string, float[]>> timeCache = new();

        static Dictionary<string, float[]> Load(string folder)
        {
            if (timeCache.TryGetValue(folder, out var t)) return t;
            var txt = Resources.Load<TextAsset>($"Art/Bosses/{folder}/timings");
            if (txt == null) return null;
            t = new Dictionary<string, float[]>();
            foreach (var line in txt.text.Split('\n'))
            {
                int c = line.IndexOf(':');
                if (c <= 0 || line.StartsWith("Frame")) continue;
                var ms = line.Substring(c + 1).Split(new[] { ' ' }, System.StringSplitOptions.RemoveEmptyEntries);
                var s = new float[ms.Length];
                for (int i = 0; i < ms.Length; i++) s[i] = int.Parse(ms[i]) / 1000f;
                t[line.Substring(0, c).Trim()] = s;
            }
            timeCache[folder] = t;
            return t;
        }

        string folder;
        Dictionary<string, float[]> times;
        SpriteRenderer body;
        Rigidbody2D rb;

        string anim;              // what shows now
        bool loop;                // idle, walk, charge_loop
        int frame;
        float left;               // seconds left on this frame
        Vector2Int hold = new(-1, -1);
        Vector2Int[] holds;       // all hold ranges of the playing swing; hold is holds[next - 1]
        int next;
        bool held;                // looping the hold frames until Release
        bool locked;              // a looped move animation (charge_loop) the base loop must not replace

        public bool Has(string a) => times.ContainsKey(a);

        /// <summary>A swing or move is on screen: the boss stands still until its frames end, or it slides.</summary>
        public bool Busy => anim != null && !loop;

        void Start()
        {
            body = transform.Find("Body").GetComponent<SpriteRenderer>();
            rb = GetComponent<Rigidbody2D>();
            Base(force: true);
            GetComponent<Health>().Died += Die;
        }

        Sprite Frame(string a, int i)
        {
            if (!cache.TryGetValue(folder, out var byAnim)) cache[folder] = byAnim = new Dictionary<string, Sprite[]>();
            if (!byAnim.TryGetValue(a, out var s))
            {
                s = new Sprite[times[a].Length];
                for (int k = 0; k < s.Length; k++) s[k] = ArtKit.Sprite($"Bosses/{folder}/{a}/{a}_{k}");
                byAnim[a] = s;
            }
            return s[i];
        }

        void Show(string a, int i)
        {
            anim = a;
            frame = i;
            left = times[a][i];
            body.sprite = Frame(a, i);
        }

        /// <summary>Plays a swing or move from its first frame; it stops on its hold frames until Release.</summary>
        public void Play(string a)
        {
            if (a == null || !Has(a)) { if (locked) Stop(); return; }
            loop = false;
            locked = false;
            held = false;
            holds = Holds.TryGetValue(a, out var h) ? h : null;
            next = 0;
            NextHold();
            Show(a, 0);
        }

        /// <summary>The move's animation, if this boss has one.</summary>
        public void PlayMove(BossMoves.Move m) => Play(AnimOf(m));

        /// <summary>Loops an animation (the charge's run) until Play or Stop.</summary>
        public void Loop(string a)
        {
            if (!Has(a)) return;
            loop = true;
            locked = true;
            held = false;
            holds = null;
            hold = new Vector2Int(-1, -1);
            Show(a, 0);
        }

        void NextHold() => hold = holds != null && next < holds.Length ? holds[next++] : new Vector2Int(-1, -1);

        /// <summary>The hit: leaves the hold frames and plays the rest of the swing (up to its next hold, if any).</summary>
        public void Release()
        {
            int after = hold.y + 1;
            NextHold();
            if (!held) return;   // released before the hold was reached: the frames just run on
            held = false;
            if (after < times[anim].Length) Show(anim, after);
            else Base(force: true);
        }

        /// <summary>Back to idle or walk at once (a swing broken off).</summary>
        public void Stop()
        {
            locked = false;
            Base(force: true);
        }

        bool Moving => rb != null && Mathf.Abs(rb.linearVelocity.x) > 0.15f;

        void Base(bool force = false)
        {
            string a = Moving && Has("walk") ? "walk" : "idle";
            if (!force && loop && anim == a) return;
            loop = true;
            held = false;
            holds = null;
            hold = new Vector2Int(-1, -1);
            Show(a, 0);
        }

        void Update()
        {
            if (anim == null) return;
            if (loop && !locked) Base();   // idle <-> walk as soon as he starts or stops
            left -= Time.deltaTime;
            while (left <= 0)
            {
                int n = times[anim].Length;
                if (hold.x >= 0 && frame >= hold.x && frame <= hold.y)
                {
                    held = true;
                    Show(anim, frame < hold.y ? frame + 1 : hold.x);
                }
                else if (frame + 1 < n) Show(anim, frame + 1);
                else if (loop) Show(anim, 0);
                else { Base(force: true); return; }
            }
        }

        void Die()
        {
            if (!Has("death")) return;
            var go = new GameObject(folder + " death");
            go.transform.position = body.transform.position;
            go.transform.localScale = transform.localScale;
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sortingOrder = body.sortingOrder;
            sr.sortingLayerID = body.sortingLayerID;
            sr.sharedMaterial = body.sharedMaterial;
            sr.flipX = body.flipX;
            var d = go.AddComponent<BossDeath>();
            d.frames = new Sprite[times["death"].Length];
            for (int i = 0; i < d.frames.Length; i++) d.frames[i] = Frame("death", i);
            d.times = times["death"];
        }

        /// <summary>True if this boss leaves its own death animation behind (Enemy skips the generic burst).</summary>
        public bool HasDeath => Has("death");
    }

    /// <summary>A dead boss's last animation, left where it fell; removes itself after the last frame.</summary>
    public class BossDeath : MonoBehaviour
    {
        public Sprite[] frames;
        public float[] times;
        SpriteRenderer sr;
        int i;
        float left;

        void Start()
        {
            sr = GetComponent<SpriteRenderer>();
            sr.sprite = frames[0];
            left = times[0];
        }

        void Update()
        {
            left -= Time.deltaTime;
            while (left <= 0)
            {
                if (++i >= frames.Length) { Destroy(gameObject); return; }
                sr.sprite = frames[i];
                left += times[i];
            }
        }
    }
}
