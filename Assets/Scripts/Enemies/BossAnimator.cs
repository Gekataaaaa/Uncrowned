using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Enemies
{
    /// <summary>
    /// Frame animation of a zone boss drawn by Tools/ArtGen/boss_anims.py: Resources/Art/Bosses/&lt;folder&gt;/&lt;anim&gt;/&lt;anim&gt;_N
    /// with the frame times in &lt;folder&gt;/timings.txt. Bosses without frames keep their still sprite and the wind-up tint.
    /// Regular mobs redrawn by Tools/ArtGen/mob_art.py use the same player from Resources/Art/Mobs/Anim/&lt;look&gt;/, their
    /// hold frames written into timings.txt ("hold &lt;anim&gt;: first last"), a "hit" flinch and their attack as <see cref="Strike"/>.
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

        /// <summary>The frames of one blow, for the death screen (DodgeScene).</summary>
        public class Reel
        {
            public Sprite[] idle, swing;
            public float[] idleTimes, times;
            public int hit;   // the first frame after the blow lands

            static Sprite Run(Sprite[] s, float[] d, float t, bool loop)
            {
                float all = 0;
                foreach (var x in d) all += x;
                if (loop) t %= all;
                for (int i = 0; i < s.Length; i++) if ((t -= d[i]) < 0) return s[i];
                return loop ? s[^1] : null;
            }

            /// <summary>What shows `u` seconds from the blow: the wind-up comes in time for it and waits on its last frame.</summary>
            public Sprite At(float u, float t)
            {
                float before = 0;
                for (int i = 0; i < hit; i++) before += times[i];
                float lead = Mathf.Max(before, 0.7f);
                if (u < -lead) return Run(idle, idleTimes, t, true);
                if (u < 0)
                {
                    float e = u + lead;
                    for (int i = 0; i < hit; i++) if ((e -= times[i]) < 0) return swing[i];
                    return swing[Mathf.Max(0, hit - 1)];
                }
                return Run(swing, times, u + before, false) ?? Run(idle, idleTimes, t, true);
            }
        }

        static readonly Dictionary<string, string> KingAnims = new()
        {
            ["Mirror Dome"] = "reflect", ["Sceptre Smash"] = "smash", ["Royal Edict"] = "edict", ["Crimson Sweep"] = "sweep", ["Charge"] = "charge",
        };

        /// <summary>`look`'s blow called `move`; `swing` is the animation it was struck with, if known (bosses).</summary>
        public static Reel ReelOf(string look, string move, string swing)
        {
            bool king = look == "king_aurelian", boss = Folders.TryGetValue(look, out var folder) || king;
            string root = king ? "Bosses/KingAurelian" : boss ? "Bosses/" + folder : "Mobs/Anim/" + look;
            var times = Load(root);
            var still = new[] { ArtKit.Sprite("Mobs/" + look) };
            if (times == null)
            {
                // mobs not redrawn yet: four frames of a swing (MobAttackFrames)
                var old = new List<Sprite>();
                for (int i = 1; i <= 4; i++) if (ArtKit.Sprite($"Mobs/Attacks/{look}/{look}_attack{i}", warnIfMissing: false) is { } s) old.Add(s);
                return old.Count == 4 ? new Reel { idle = still, idleTimes = new[] { 1f }, swing = old.ToArray(), times = new[] { 0.4f, 0.1f, 0.2f, 0.25f }, hit = 1 }
                    : new Reel { idle = still, idleTimes = new[] { 1f }, swing = still, times = new[] { 0.4f }, hit = 1 };
            }
            var holds = holdCache[root];
            string a = swing ?? (king ? KingAnims.GetValueOrDefault(move ?? "", "smash") : MobMoves.AnimOf(look, move));
            if (a == null || !times.ContainsKey(a)) a = times.ContainsKey("strike") ? "strike" : null;
            if (a == null) foreach (var h in holds.Keys) if (times.ContainsKey(h)) { a = h; break; }
            a ??= "idle";
            int hit = holds.TryGetValue(a, out var own) ? own[0].y + 1 : king ? (a == "edict" ? 4 : 1) : boss && Holds.TryGetValue(a, out var theirs) ? theirs[0].y + 1 : 1;
            Sprite[] All(string n)
            {
                var s = new Sprite[times[n].Length];
                for (int i = 0; i < s.Length; i++) s[i] = ArtKit.Sprite($"{root}/{n}/{n}_{i}");
                return s;
            }
            return new Reel { idle = All("idle"), idleTimes = times["idle"], swing = All(a), times = times[a], hit = Mathf.Min(hit, times[a].Length - 1) };
        }

        /// <summary>The swing or move it played last.</summary>
        public string LastSwing { get; private set; }

        string AnimOf(BossMoves.Move m) => Anims.TryGetValue(folder, out var a) && a.TryGetValue(m, out var n) ? n : null;

        /// <summary>Adds the animator if the boss has frames; null otherwise.</summary>
        public static BossAnimator Attach(GameObject go, string look)
        {
            if (look == null) return null;
            bool boss = Folders.TryGetValue(look, out var folder);
            string root = boss ? "Bosses/" + folder : "Mobs/Anim/" + look;
            var times = Load(root);
            if (times == null) return null;
            var a = go.AddComponent<BossAnimator>();
            a.folder = boss ? folder : look;
            a.root = root;
            a.times = times;
            a.fileHolds = holdCache[root];
            a.fileChains = chainCache[root];
            return a;
        }

        static readonly Dictionary<string, Dictionary<string, Sprite[]>> cache = new();
        static readonly Dictionary<string, Dictionary<string, float[]>> timeCache = new();
        static readonly Dictionary<string, Dictionary<string, Vector2Int[]>> holdCache = new();
        static readonly Dictionary<string, Dictionary<string, Vector2Int>> chainCache = new();

        static Dictionary<string, float[]> Load(string root)
        {
            if (timeCache.TryGetValue(root, out var t)) return t;
            var txt = Resources.Load<TextAsset>($"Art/{root}/timings");
            if (txt == null) return null;
            t = new Dictionary<string, float[]>();
            var holds = new Dictionary<string, Vector2Int[]>();
            var chains = new Dictionary<string, Vector2Int>();
            foreach (var line in txt.text.Split('\n'))
            {
                int c = line.IndexOf(':');
                if (c <= 0 || line.StartsWith("Frame") || line.StartsWith("centre")) continue;
                var ms = line.Substring(c + 1).Split(new[] { ' ' }, System.StringSplitOptions.RemoveEmptyEntries);
                string key = line.Substring(0, c).Trim();
                if (key.StartsWith("chain "))
                {
                    chains[key.Substring(6).Trim()] = new Vector2Int(int.Parse(ms[0]), ms.Length > 1 ? int.Parse(ms[1]) : -1);
                    continue;
                }
                if (key.StartsWith("hold "))
                {
                    holds[key.Substring(5).Trim()] = new[] { new Vector2Int(int.Parse(ms[0]), int.Parse(ms[1])) };
                    continue;
                }
                var s = new float[ms.Length];
                for (int i = 0; i < ms.Length; i++) s[i] = int.Parse(ms[i]) / 1000f;
                t[key] = s;
            }
            timeCache[root] = t;
            holdCache[root] = holds;
            chainCache[root] = chains;
            return t;
        }

        string folder;
        string root;              // Resources/Art/<root>/<anim>/<anim>_N
        Dictionary<string, float[]> times;
        Dictionary<string, Vector2Int[]> fileHolds;
        // "chain <anim>: N W": a swing started again from frame N on plays <anim>_again; while Linger it waits on frame W
        Dictionary<string, Vector2Int> fileChains;

        /// <summary>Set by Enemy while the hero is in reach: a chained swing stays on its wait frame (the Living Cage
        /// keeps the cage overhead) instead of going back to rest, ready for the next.</summary>
        public bool Linger;

        /// <summary>Elites: every frame in the affix's palette (EliteAffixes.Recolor caches them).</summary>
        public System.Func<Sprite, Sprite> Recolor;

        /// <summary>The swing Enemy plays on its wind-up: "strike" for bosses, a mob's first attack with a hold.</summary>
        public string Strike
        {
            get
            {
                if (Has("strike")) return "strike";
                foreach (var k in fileHolds.Keys) if (Has(k)) return k;
                return null;
            }
        }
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

        /// <summary>The swing to play for a new strike: `a`, or `a`_again when the last one is still in its recovery
        /// (past its "chain" frame), so a mob strikes again without first going back to its rest pose (the Living Cage
        /// lifts its cage straight back overhead instead of putting it on its back).</summary>
        public string Chain(string a)
        {
            if (a == null || fileChains == null || !fileChains.TryGetValue(a, out var ch) || !Has(a + "_again")) return a;
            return (anim == a || anim == a + "_again") && frame >= ch.x ? a + "_again" : a;
        }

        /// <summary>A swing or move is on screen: the boss stands still until its frames end, or it slides.</summary>
        public bool Busy => anim != null && !loop && anim != "hit";

        /// <summary>A mob's flinch when hit; never breaks a swing.</summary>
        public void Hit()
        {
            if (Has("hit") && !Busy) Play("hit");
        }

        void Start()
        {
            body = transform.Find("Body").GetComponent<SpriteRenderer>();
            rb = GetComponent<Rigidbody2D>();
            Base(force: true);
            GetComponent<Health>().Died += Die;
        }

        Sprite Frame(string a, int i)
        {
            if (!cache.TryGetValue(root, out var byAnim)) cache[root] = byAnim = new Dictionary<string, Sprite[]>();
            if (!byAnim.TryGetValue(a, out var s))
            {
                s = new Sprite[times[a].Length];
                for (int k = 0; k < s.Length; k++) s[k] = ArtKit.Sprite($"{root}/{a}/{a}_{k}");
                byAnim[a] = s;
            }
            return s[i];
        }

        void Show(string a, int i)
        {
            anim = a;
            frame = i;
            left = times[a][i];
            body.sprite = Recolor != null ? Recolor(Frame(a, i)) : Frame(a, i);
        }

        /// <summary>Plays a swing or move from its first frame; it stops on its hold frames until Release.</summary>
        public void Play(string a)
        {
            if (a == null || !Has(a)) { if (locked) Stop(); return; }
            if (a != "hit") LastSwing = a;
            loop = false;
            locked = false;
            held = false;
            // a mob's holds are only its own (timings.txt): the bosses' table has names a mob uses too ("volley")
            holds = fileHolds.TryGetValue(a, out var fh) ? fh : !root.StartsWith("Mobs/") && Holds.TryGetValue(a, out var h) ? h : null;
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
            if (Linger && !loop && left <= 0 && fileChains != null && WaitFrame() == frame) left = 0.01f;   // waits for the next swing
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

        int WaitFrame()
        {
            string a = anim != null && anim.EndsWith("_again") ? anim.Substring(0, anim.Length - 6) : anim;
            return a != null && fileChains.TryGetValue(a, out var ch) ? ch.y : -1;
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
            for (int i = 0; i < d.frames.Length; i++) d.frames[i] = Recolor != null ? Recolor(Frame("death", i)) : Frame("death", i);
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
