using UnityEditor;
using UnityEditor.SceneManagement;

namespace Uncrowned.EditorTools
{
    /// <summary>Uncrowned > Test Room: opens Assets/Scenes/MobTest.unity and presses Play (Docs/MobTestRoom.md).</summary>
    public static class MobTestMenu
    {
        const string Scene = "Assets/Scenes/MobTest.unity";

        [MenuItem("Uncrowned/Test Room (mobs and bosses)")]
        static void Open()
        {
            if (EditorApplication.isPlaying) { EditorApplication.isPlaying = false; return; }
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            EditorSceneManager.OpenScene(Scene);
            EditorApplication.isPlaying = true;
        }
    }
}
