using System.Collections.Generic;
using Uncrowned.Core;
using UnityEngine;

namespace Uncrowned.Story
{
    public enum QuestKind { Boss, Kills, Elites, Rifts }
    public enum QuestState { Locked, Available, Active, Ready, Done }

    /// <summary>One quest: who gives it, what to do, what it pays, and the giver's lines.</summary>
    public class Quest
    {
        public string id, title, giver, town;
        public bool main;
        public QuestKind kind;
        public string zone;          // Boss: the zone whose boss must fall; Kills: where the monsters count ("" anywhere)
        public int need = 1;         // Kills / Elites / Rifts
        public string requires;      // quest that must be turned in first
        public int gold, crystals, xp;
        public string offer;         // the giver asks
        public string accept;        // the hero's answer that takes it
        public string waiting;       // the giver while it is not done
        public string thanks;        // the giver on turning it in
        public string Goal => kind switch
        {
            QuestKind.Boss => "Defeat " + StageTheme.For(zone).bossName,
            QuestKind.Kills => $"Slay {need} monsters" + (zone == "" ? "" : " in " + WorldMapData.Get(zone)?.title.Substring(5).Trim()),
            QuestKind.Elites => $"Slay {need} empowered monsters",
            _ => $"Close {need} Abyssal Rifts",
        };
    }

    /// <summary>
    /// The story (ten chapters, one per zone boss, told by the four town elders) and the side bounties.
    /// A quest is taken and turned in by talking to its giver (DialogueUi). States and counters are saved in
    /// PlayerPrefs ("uncrowned.quest.&lt;id&gt;"). Monster kills and closed rifts are counted by OnKill / OnRift.
    /// </summary>
    public static class Quests
    {
        public static readonly Quest[] All =
        {
            // ---------------------------------------------------------------- Lastlight: Maren the Elder
            new() { id = "m1", main = true, title = "The Thing in the Pit", giver = "Maren", town = "town", kind = QuestKind.Boss, zone = "1-1", gold = 80, crystals = 5, xp = 60,
                offer = "You woke in the Pit with a blade and no name. I know those eyes, boy - one red, one blue. The king threw you down here like the rest of us.\nSomething gnaws at the bottom of the Pit. It eats what falls. Kill it, and the way up opens.",
                accept = "I'll kill it.", waiting = "The Gnawer still feeds. Go down to the Pit of Exiles.", thanks = "The Pit is quiet for the first time in years. You are more than an exile, I think." },
            new() { id = "m2", main = true, title = "Voices in the Dark", giver = "Maren", town = "town", kind = QuestKind.Boss, zone = "1-2", requires = "m1", gold = 120, crystals = 6, xp = 120,
                offer = "Past the Pit the caves start to weep. They cry with the voices of people we lost. The Mother of Murmurs keeps them.\nSet them free.",
                accept = "Their voices will rest.", waiting = "The Hollows still weep.", thanks = "I heard my sister's voice last night, and then silence. Thank you." },
            new() { id = "m3", main = true, title = "The Listening Chasm", giver = "Maren", town = "town", kind = QuestKind.Boss, zone = "1-3", requires = "m2", gold = 160, crystals = 7, xp = 200,
                offer = "The Chasm of Echoes is the only road up. A wyrm lives in it that hears every step.\nBeyond it is Gallows Rest. Find Oskar there - tell him Maren sent you.",
                accept = "Then it will hear me coming.", waiting = "The Wyrm still listens in the Chasm.", thanks = "Go up, my prince. Oskar waits at Gallows Rest." },
            // ---------------------------------------------------------------- Gallows Rest: Oskar the Hangman
            new() { id = "m4", main = true, title = "The Warden's Keys", giver = "Oskar", town = "town2", kind = QuestKind.Boss, zone = "1-4", requires = "m3", gold = 220, crystals = 8, xp = 320,
                offer = "Maren's boy, eh? I hanged men for your father once. Now I hang lanterns.\nThe Jailer below still keeps exiles in chains. Break him, and they walk free.",
                accept = "No one stays in chains.", waiting = "The Jailer still holds the keys.", thanks = "They came up the ropes all night, the freed ones. Some of them asked your name." },
            new() { id = "m5", main = true, title = "Eyes of the Damned", giver = "Oskar", town = "town2", kind = QuestKind.Boss, zone = "1-5", requires = "m4", gold = 300, crystals = 10, xp = 480,
                offer = "Above us sits the Eyeless Sovereign. He collects eyes - and a red one would crown his throne.\nKill him and the Abyss is yours. Then you can see the sky.",
                accept = "He won't have mine.", waiting = "The Sovereign still hoards his eyes.", thanks = "The Abyss has no king now. Unless it's you. Go - Cinderwatch is at the top." },
            // ---------------------------------------------------------------- Cinderwatch: Captain Brann
            new() { id = "m6", main = true, title = "Ash and Antlers", giver = "Brann", town = "town3", kind = QuestKind.Boss, zone = "2-1", requires = "m5", gold = 380, crystals = 12, xp = 700,
                offer = "A prince climbing out of the Abyss. If the king knew... We deserted his border, lad. He burned the woods so no one could leave.\nThe Ashen Stag still walks there, burning. Put it down.",
                accept = "The fire ends with it.", waiting = "The Stag still burns in the Wilds.", thanks = "The ash is cooling. My men say they saw green under it." },
            new() { id = "m7", main = true, title = "The Last Line", giver = "Brann", town = "town3", kind = QuestKind.Boss, zone = "2-2", requires = "m6", gold = 460, crystals = 14, xp = 950,
                offer = "The March forts were my post. The Iron Marshal still holds them - dead, and still loyal to your father.\nBreak the line and the road to Etheraion is open.",
                accept = "The line breaks today.", waiting = "The Marshal still holds the March.", thanks = "The road is open. In Lowgate, under the walls, ask for Sister Ilse." },
            // ---------------------------------------------------------------- Lowgate: Sister Ilse
            new() { id = "m8", main = true, title = "The Knight at the Gate", giver = "Ilse", town = "town4", kind = QuestKind.Boss, zone = "3-1", requires = "m7", gold = 560, crystals = 16, xp = 1250,
                offer = "I nursed you once, child, before they took you away. Ser Halvard carried you out through the Gilded Gate that night.\nHe guards it still. He will not let you pass without a fight.",
                accept = "Then we'll fight.", waiting = "Ser Halvard holds the Gate.", thanks = "He said your name before the end, didn't he? He was not a cruel man. Only obedient." },
            new() { id = "m9", main = true, title = "The Seer's Eye", giver = "Ilse", town = "town4", kind = QuestKind.Boss, zone = "3-2", requires = "m8", gold = 650, crystals = 18, xp = 1600,
                offer = "The High Seer wrote the law of the eyes. Children with one red eye are cast into the Abyss - for the realm's sake, he said.\nThe law ends with him.",
                accept = "The law ends with him.", waiting = "The Seer still preaches in the Cathedral.", thanks = "The bells stopped. I have something to tell you about your father's eyes..." },
            new() { id = "m10", main = true, title = "Father", giver = "Ilse", town = "town4", kind = QuestKind.Boss, zone = "etheraion", requires = "m9", gold = 900, crystals = 25, xp = 2200,
                offer = "Your father had two colours too. He tore out the red one and wears it on his sceptre. The law was his shield.\nGo up to the throne, child. Take back what is yours.",
                accept = "I'm going home.", waiting = "The king waits on his throne.", thanks = "Long live the king. The uncrowned one." },

            // ---------------------------------------------------------------- side bounties (one per town)
            new() { id = "s1", title = "Vermin of the Pit", giver = "Maren", town = "town", kind = QuestKind.Kills, zone = "1-1", need = 25, requires = "m1", gold = 90, crystals = 3, xp = 80,
                offer = "Crawlers come up from the Pit every night. Thin them out - twenty-five should do.", accept = "Twenty-five it is.",
                waiting = "The crawlers are still coming.", thanks = "We slept the whole night. Take this, for your trouble." },
            new() { id = "s2", title = "Rattling Chains", giver = "Oskar", town = "town2", kind = QuestKind.Elites, zone = "", need = 6, requires = "m4", gold = 250, crystals = 8, xp = 300,
                offer = "Some monsters down there are stronger than the rest - glowing, angry. Kill six of them and I'll pay well.", accept = "Six of them.",
                waiting = "Still glowing out there, are they?", thanks = "Six! I'll drink to that. Here." },
            new() { id = "s3", title = "Embers", giver = "Brann", town = "town3", kind = QuestKind.Kills, zone = "2-1", need = 40, requires = "m6", gold = 420, crystals = 10, xp = 600,
                offer = "The Wilds crawl with burning things. Forty fewer would let my scouts through.", accept = "Your scouts will pass.",
                waiting = "My scouts are still waiting.", thanks = "The scouts are through. You fight like a soldier, lad." },
            new() { id = "s4", title = "Walker of Rifts", giver = "Ilse", town = "town4", kind = QuestKind.Rifts, zone = "", need = 3, requires = "m8", gold = 600, crystals = 20, xp = 900,
                offer = "Rifts of the Abyss open on the old roads - places you have walked before, but darker and hungrier. Close three before they spread.", accept = "I'll close them.",
                waiting = "The rifts are still open. Pick a cleared place on the map and enter its rift.", thanks = "Three closed. The Abyss knows your name now, child." },
        };

        /// <summary>"Maren the Elder in Lastlight".</summary>
        public static string GiverTitle(Quest q) => Talk.ElderOf(q.town).title + " in " + WorldMapData.Get(q.town)?.title;

        public static Quest Get(string id) { foreach (var q in All) if (q.id == id) return q; return null; }

        static string Key(Quest q) => "uncrowned.quest." + q.id;
        static string CountKey(Quest q) => "uncrowned.quest." + q.id + ".n";

        public static int Count(Quest q) => q.kind == QuestKind.Boss ? (GameState.IsClearedAny(q.zone) ? 1 : 0) : PlayerPrefs.GetInt(CountKey(q), 0);
        public static int Need(Quest q) => q.kind == QuestKind.Boss ? 1 : q.need;

        public static QuestState State(Quest q)
        {
            int s = PlayerPrefs.GetInt(Key(q), 0);
            if (s == 2) return QuestState.Done;
            if (s == 1) return Count(q) >= Need(q) ? QuestState.Ready : QuestState.Active;
            var req = q.requires != null ? Get(q.requires) : null;
            return req == null || State(req) == QuestState.Done ? QuestState.Available : QuestState.Locked;
        }

        public static void Accept(Quest q)
        {
            PlayerPrefs.SetInt(Key(q), 1);
            PlayerPrefs.SetInt(CountKey(q), 0);
            PlayerPrefs.Save();
            UI.Hud.Toast("New quest: " + q.title);
        }

        /// <summary>Hands the quest in: its reward, and the next chapter opens.</summary>
        public static string TurnIn(Quest q)
        {
            if (State(q) != QuestState.Ready) return null;
            PlayerPrefs.SetInt(Key(q), 2);
            PlayerPrefs.Save();
            GameState.Gold += q.gold;
            GameState.Crystals += q.crystals;
            Player.HeroProgress.AddXp(q.xp);
            return $"Quest complete: {q.title}   +{q.gold} {UI.UiKit.Coin}   +{q.crystals} crystals   +{q.xp} XP";
        }

        static void Bump(Quest q)
        {
            int n = PlayerPrefs.GetInt(CountKey(q), 0) + 1;
            PlayerPrefs.SetInt(CountKey(q), n);
            if (n == q.need) UI.Hud.Toast($"{q.title}: done - return to {q.giver}");
        }

        /// <summary>A monster died in this zone (Enemy.OnDied).</summary>
        public static void OnKill(string zone, bool elite)
        {
            bool any = false;
            foreach (var q in All)
            {
                if (PlayerPrefs.GetInt(Key(q), 0) != 1) continue;
                if (q.kind == QuestKind.Kills && (q.zone == "" || q.zone == zone) || q.kind == QuestKind.Elites && elite) { Bump(q); any = true; }
            }
            if (any) PlayerPrefs.Save();
        }

        /// <summary>An Abyssal Rift was closed in time (Rift.Finish).</summary>
        public static void OnRift()
        {
            foreach (var q in All)
                if (q.kind == QuestKind.Rifts && PlayerPrefs.GetInt(Key(q), 0) == 1) Bump(q);
            PlayerPrefs.Save();
        }

        /// <summary>The quests a giver has to talk about now, in order: ready ones first, then new ones, then active.</summary>
        public static List<Quest> Of(string giver)
        {
            var list = new List<Quest>();
            foreach (var st in new[] { QuestState.Ready, QuestState.Available, QuestState.Active })
                foreach (var q in All)
                    if (q.giver == giver && State(q) == st) list.Add(q);
            return list;
        }

        /// <summary>"?" when the giver has a quest to turn in, "!" when one to give, "" otherwise.</summary>
        public static string Marker(string giver)
        {
            var l = Of(giver);
            if (l.Count == 0) return "";
            return State(l[0]) switch { QuestState.Ready => "?", QuestState.Available => "!", _ => "" };
        }

        /// <summary>The current main quest (for the HUD tracker): the first one not done.</summary>
        public static Quest CurrentMain()
        {
            foreach (var q in All) if (q.main && State(q) != QuestState.Done) return q;
            return null;
        }

        public static void ResetAll()
        {
            foreach (var q in All) { PlayerPrefs.DeleteKey(Key(q)); PlayerPrefs.DeleteKey(CountKey(q)); }
            PlayerPrefs.Save();
        }
    }
}
