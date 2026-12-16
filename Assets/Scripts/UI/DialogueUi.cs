using System;
using System.Collections.Generic;
using Uncrowned.Core;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Uncrowned.UI
{
    /// <summary>One line of a conversation and the hero's answers to it.</summary>
    public class DialogueNode
    {
        public string text;
        /// <summary>Answer label, and what it does: returns the next node, or null to end the talk.</summary>
        public readonly List<(string label, Func<DialogueNode> pick)> options = new();
        public DialogueNode(string text) { this.text = text; }
        public DialogueNode Option(string label, Func<DialogueNode> pick) { options.Add((label, pick)); return this; }
    }

    /// <summary>
    /// Conversation window at the bottom of the screen, as in Darkrise: the speaker's round portrait and name,
    /// what they say, and the hero's answers (click, or keys 1-4). Esc or "Goodbye" ends it.
    /// </summary>
    public class DialogueUi : MonoBehaviour
    {
        static DialogueUi open;
        public static bool IsOpen => open != null;

        string speaker;
        Sprite portrait;
        Color tint;
        DialogueNode node;
        Text body;
        Transform answers;
        int openedFrame;

        public static void Open(string speaker, Sprite portrait, Color tint, DialogueNode first)
        {
            Close();
            var go = new GameObject("Dialogue");
            open = go.AddComponent<DialogueUi>();
            open.speaker = speaker;
            open.portrait = portrait;
            open.tint = tint;
            open.node = first;
            open.openedFrame = Time.frameCount;
        }

        public static void Close()
        {
            if (open != null) Destroy(open.gameObject);
            open = null;
        }

        void OnDestroy() { if (open == this) open = null; }

        void Start()
        {
            var root = UiKit.Canvas("Dialogue Canvas", 506);
            root.SetParent(transform, false);
            // A dark band rising from the bottom keeps the town visible above it.
            var shade = UiKit.Image(root, "Shade", new Color(0.007f, 0.026f, 0.032f, 0.6f), new Vector2(0.5f, 0), new Vector2(0, 230), new Vector2(1920, 460));
            shade.raycastTarget = true;
            UiKit.Wide(shade);

            var panel = UiKit.Frame(root, "Panel", new Vector2(0.5f, 0), new Vector2(0, 200), new Vector2(1560, 340)).transform;

            // Round portrait on the left edge of the panel.
            var well = UiKit.Image(panel, "Portrait", Color.white, new Vector2(0, 0.5f), new Vector2(40, 40), new Vector2(230, 230), UiKit.Skin("round_well"));
            var mask = UiKit.Image(well.transform, "Mask", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(184, 184), UiKit.Skin("round_disc"));
            mask.gameObject.AddComponent<Mask>().showMaskGraphic = false;
            if (portrait != null)
            {
                // The whole figure standing in the circle, a little larger than it fits, feet cut by the rim.
                float h = 184f * 1.15f, w = h * portrait.rect.width / portrait.rect.height;
                var face = UiKit.Image(mask.transform, "Face", tint, new Vector2(0.5f, 0.5f), new Vector2(0, -h * 0.12f), new Vector2(w, h), portrait);
                face.raycastTarget = false;
            }
            UiKit.Image(well.transform, "Ring", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(230, 230), UiKit.Skin("round_frame")).raycastTarget = false;

            var name = UiKit.Text(panel, speaker.ToUpperInvariant(), 34, new Vector2(0, 1), new Vector2(560, -48), new Vector2(560, 46), TextAnchor.MiddleLeft, UiKit.Accent);
            name.font = UiKit.TitleFont;
            UiKit.Divider(panel, new Vector2(0, 1), new Vector2(560, -80), 560);
            body = UiKit.Text(panel, "", 24, new Vector2(0, 1), new Vector2(608, -206), new Vector2(760, 224), TextAnchor.UpperLeft);
            body.resizeTextForBestFit = true;   // a long speech drops to the smaller size
            body.resizeTextMaxSize = 32;
            UiKit.CloseButton(panel, new Vector2(1, 1), new Vector2(-4, -4), Close);
            answers = UiKit.Rect(panel, "Answers", new Vector2(1, 0.5f), new Vector2(-290, 0), new Vector2(520, 300));
            Show(node);
        }

        void Show(DialogueNode n)
        {
            node = n;
            if (n == null) { Close(); return; }
            body.text = n.text;
            foreach (Transform c in answers) Destroy(c.gameObject);
            float step = 70f, y = (n.options.Count - 1) * step / 2f;
            for (int i = 0; i < n.options.Count; i++)
            {
                int k = i;
                var b = UiKit.Button(answers, $"{i + 1}.  {n.options[i].label}", new Vector2(0.5f, 0.5f), new Vector2(0, y - i * step), new Vector2(500, 60), () => Pick(k), 20);
                var t = b.GetComponentInChildren<Text>();
                t.alignment = TextAnchor.MiddleLeft;
                t.rectTransform.sizeDelta = new Vector2(436, 56);
                t.color = new Color(0.95f, 0.9f, 0.8f);
            }
        }

        void Pick(int i)
        {
            if (node == null || i >= node.options.Count) return;
            Show(node.options[i].pick());
        }

        void Update()
        {
            var kb = Keyboard.current;
            if (kb == null || Time.frameCount == openedFrame) return;
            if (kb.escapeKey.wasPressedThisFrame || kb.eKey.wasPressedThisFrame) { GameMenus.ConsumedFrame = Time.frameCount; Close(); return; }
            if (kb.digit1Key.wasPressedThisFrame) Pick(0);
            else if (kb.digit2Key.wasPressedThisFrame) Pick(1);
            else if (kb.digit3Key.wasPressedThisFrame) Pick(2);
            else if (kb.digit4Key.wasPressedThisFrame) Pick(3);
        }
    }
}
