using Uncrowned.Core;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.UI;

namespace Uncrowned.Scenes
{
    /// <summary>Title screen: New Game (with prologue), Continue, Quit.</summary>
    public class MainMenuBootstrap : MonoBehaviour
    {
        const string Prologue =
            "In the Kingdom of Etheraion, an old law says a child born with mismatched eyes\n" +
            "carries a curse upon the crown.\n\n" +
            "You were born a prince - with one eye violet, and one eye crimson.\n\n" +
            "They took your name, your title, your throne. Then they threw you into\n" +
            "the Abyss of Despair, where the kingdom buries what it fears.\n\n" +
            "No one has ever climbed out.\n\n" +
            "You will be the first. And when you reach the light,\n" +
            "every one of them will kneel - or fall.";

        GameObject menu;
        GameObject prologue;

        void Start()
        {
            MenuCamera.Setup(new Color(0.02f, 0.01f, 0.04f));
            AudioListener.volume = GameSettings.Volume;
            var root = UiKit.Canvas("Main Menu");

            // Key art (Tools/ArtGen/key_art.py): the prince at the bottom of the Abyss, the crown in the light above.
            // Fills the screen whatever its shape (cropped, never stretched).
            var art = UiKit.Fill(root, "Key Art", Color.white);
            art.sprite = ArtKit.Sprite("Menu/key_art");
            art.preserveAspect = false;
            var fitter = art.gameObject.AddComponent<AspectRatioFitter>();
            fitter.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
            fitter.aspectRatio = 16f / 9f;
            art.raycastTarget = false;

            menu = new GameObject("Menu", typeof(RectTransform));
            menu.transform.SetParent(root, false);
            Stretch(menu);
            var m = menu.transform;
            // Title and buttons on the dark left half; the hero and the light on the right.
            var title = UiKit.Text(m, "UNCROWNED", 118, new Vector2(0, 0.5f), new Vector2(520, 250), new Vector2(900, 160), color: UiKit.Gold);
            title.font = UiKit.TitleFont;
            title.fontStyle = FontStyle.Bold;
            UiKit.Divider(m, new Vector2(0, 0.5f), new Vector2(520, 165), 620);
            UiKit.Text(m, "Cast into the Abyss for the colour of his eyes.\nHe will climb back - and take the crown.",
                26, new Vector2(0, 0.5f), new Vector2(520, 110), new Vector2(800, 80), color: UiKit.Muted).fontStyle = FontStyle.Italic;

            UiKit.Button(m, "New Game", new Vector2(0, 0.5f), new Vector2(520, -20), new Vector2(380, 70), ShowPrologue);
            var cont = UiKit.Button(m, "Continue", new Vector2(0, 0.5f), new Vector2(520, -110), new Vector2(380, 70),
                () => SceneTransition.Load(GameState.WorldMapScene));
            cont.interactable = GameState.HasSave;
            UiKit.Button(m, "Quit", new Vector2(0, 0.5f), new Vector2(520, -200), new Vector2(380, 70), Quit);
            UiKit.Text(m, "prototype build", 18, new Vector2(1, 0), new Vector2(-120, 30), new Vector2(220, 30), color: new Color(1, 1, 1, 0.3f));

            prologue = new GameObject("Prologue", typeof(RectTransform));
            prologue.transform.SetParent(root, false);
            Stretch(prologue);
            UiKit.Fill(prologue.transform, "Dim", new Color(0, 0, 0, 0.92f));
            UiKit.Text(prologue.transform, Prologue, 30, new Vector2(0.5f, 0.5f), new Vector2(0, 60), new Vector2(1500, 640), color: new Color(0.9f, 0.86f, 0.95f));
            UiKit.Button(prologue.transform, "Begin the climb", new Vector2(0.5f, 0.5f), new Vector2(0, -360), new Vector2(420, 70), Begin);
            prologue.SetActive(false);
        }

        void ShowPrologue()
        {
            menu.SetActive(false);
            prologue.SetActive(true);
        }

        void Begin()
        {
            GameState.NewGame();
            SceneTransition.Load(GameState.WorldMapScene);
        }

        static void Quit()
        {
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }

        static void Stretch(GameObject go)
        {
            var rt = (RectTransform)go.transform;
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = rt.offsetMax = Vector2.zero;
        }
    }

    /// <summary>Camera for UI-only scenes.</summary>
    public static class MenuCamera
    {
        public static Camera Setup(Color background)
        {
            var cam = Camera.main;
            if (cam == null)
            {
                var go = new GameObject("Main Camera") { tag = "MainCamera" };
                cam = go.AddComponent<Camera>();
            }
            cam.orthographic = true;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = background;
            return cam;
        }
    }
}
