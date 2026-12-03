using Uncrowned.Core;
using Uncrowned.Items;
using Uncrowned.UI;

namespace Uncrowned.Story
{
    /// <summary>
    /// What the townsfolk say. Every service NPC greets the hero and offers its service, a word about the town
    /// and goodbye; the elder of each town (Maren, Oskar, Brann, Ilse) tells the story and hands out quests.
    /// </summary>
    public static class Talk
    {
        /// <summary>The elder who tells the story in this town.</summary>
        public static (string name, string title, string sprite) ElderOf(string town) => town switch
        {
            "town2" => ("Oskar", "Oskar the Hangman", "Town/Objects/npc_hangman"),
            "town3" => ("Brann", "Captain Brann", "Town/Objects/npc_captain"),
            "town4" => ("Ilse", "Sister Ilse", "Town/Objects/npc_sister"),
            _ => ("Maren", "Maren the Elder", "Town/Objects/npc_elder"),
        };

        static string Greeting(Service s) => s switch
        {
            Service.Shop => "Potions, blades, trinkets. Everything has a price down here - even hope.",
            Service.Enchanter => "Every item remembers more than one shape. I can wake its power, or give it another name. Past +5 it may resist, mind you.",
            Service.Artisan => "Stones from the deep keep the light of what they have seen. Set them in steel and they keep fighting.",
            Service.Forge => "You outgrow your steel, so I hammer it up to you. Each time it takes more gold than the last.",
            Service.Craft => "Bring me what the deep is made of - its iron, its silk, its glass - and I will shape it into armour.",
            _ => "Well met.",
        };

        static string Offer(Service s) => s switch
        {
            Service.Shop => "Show me your wares.",
            Service.Enchanter => "Enchant an item.",
            Service.Artisan => "Gems and sockets.",
            Service.Forge => "Raise my gear's level.",
            Service.Craft => "Craft gear.",
            _ => "Let's trade.",
        };

        static string Lore(string town) => town switch
        {
            "town2" => "The ropes up there held the hanged, once. Now they hold the lanterns of everyone the king forgot. Gallows Rest - a joke that stuck.",
            "town3" => "Deserters keep the watchfire. They left your father's border when he ordered the forests burned with people still in them.",
            "town4" => "Lowgate lives in the shadow of the walls. The kingdom pours its slops down here and calls it charity.",
            _ => "Lastlight is the last light before the dark, and the first one you see when you crawl out of the Pit. Nobody here asks about your eyes.",
        };

        /// <summary>A service NPC: greeting, then the service, the town, goodbye.</summary>
        public static DialogueNode ForService(Service s, string town)
        {
            var root = new DialogueNode(Greeting(s));
            root.Option(Offer(s), () => { ServiceUi.Open(s); return null; });
            root.Option("Tell me about this place.", () => new DialogueNode(Lore(town)).Option("Back.", () => ForService(s, town)).Option("Goodbye.", () => null));
            root.Option("Goodbye.", () => null);
            return root;
        }

        /// <summary>The town elder: their quests (turn in, take, ask about), the story so far, goodbye.</summary>
        public static DialogueNode Elder(string town, string status = null)
        {
            var (name, _, _) = ElderOf(town);
            var list = Quests.Of(name);
            string hello = status ?? (list.Count == 0 ? "Rest while you can. The road will still be there tomorrow." : "You came back. Good.");
            var root = new DialogueNode(hello);
            foreach (var q in list)
            {
                var st = Quests.State(q);
                if (st == QuestState.Ready)
                    root.Option((q.main ? "[Story] " : "[Bounty] ") + q.title + " - done", () =>
                    {
                        string reward = Quests.TurnIn(q);
                        Hud.Toast(q.title + " complete!");
                        return new DialogueNode(q.thanks + "\n\n<color=#eed878>" + reward + "</color>")
                            .Option("Anything else?", () => Elder(town))
                            .Option("Goodbye.", () => null);
                    });
                else if (st == QuestState.Available)
                    root.Option((q.main ? "[Story] " : "[Bounty] ") + q.title, () =>
                        new DialogueNode(q.offer + $"\n\n<color=#a09ab8>Goal: {q.Goal}  |  Reward: {q.gold} {UiKit.Coin}, {q.crystals} crystals, {q.xp} XP</color>")
                            .Option(q.accept, () => { Quests.Accept(q); return Elder(town, "Then go. And come back alive."); })
                            .Option("Not yet.", () => Elder(town)));
                else if (st == QuestState.Active)
                    root.Option("About \"" + q.title + "\"...", () =>
                        new DialogueNode(q.waiting + $"\n\n<color=#a09ab8>{q.Goal}: {Quests.Count(q)} / {Quests.Need(q)}</color>")
                            .Option("Back.", () => Elder(town)));
                if (root.options.Count >= 3) break;   // room for goodbye
            }
            root.Option("Goodbye.", () => null);
            return root;
        }
    }
}
