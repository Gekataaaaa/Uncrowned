using System.IO;
using System.Linq;
using Uncrowned.Dev.Trailer;
using UnityEditor;
using UnityEditor.Recorder;
using UnityEditor.Recorder.Encoder;
using UnityEditor.Recorder.Input;
using UnityEngine;

namespace Uncrowned.EditorTools.Trailer
{
    /// <summary>
    /// Tools/Trailer/Shoot: reads Recordings/Trailer/shots.txt, enters Play and hands the list to a TrailerDirector
    /// (Scripts/Dev/Trailer), which records each shot through the Unity Recorder hooks below.
    /// Back up the save first (reg export HKCU\Software\Unity\UnityEditor\DefaultCompany\Uncrowned): the shoot
    /// raises every skill to its mastery.
    /// </summary>
    [InitializeOnLoad]
    static class TrailerMenu
    {
        const string Pending = "Uncrowned.Trailer.Pending";
        static RecorderController recorder;

        static TrailerMenu()
        {
            TrailerDirector.StartClip = StartClip;
            TrailerDirector.StopClip = StopClip;
            TrailerDirector.Finished = () => { StopClip(); EditorApplication.isPlaying = false; };
            EditorApplication.playModeStateChanged += s =>
            {
                if (s == PlayModeStateChange.ExitingPlayMode) StopClip();
                if (s != PlayModeStateChange.EnteredPlayMode) return;
                string list = SessionState.GetString(Pending, "");
                if (list.Length == 0) return;
                SessionState.EraseString(Pending);
                var go = new GameObject("Trailer Director");
                var d = go.AddComponent<TrailerDirector>();
                d.shots = list.Split('\n').Select(l => l.Trim()).Where(l => l.Length > 0 && !l.StartsWith("#")).ToList();
            };
        }

        [MenuItem("Tools/Trailer/Shoot")]
        static void Shoot()
        {
            string file = Path.Combine(TrailerDirector.OutDir, "shots.txt");
            if (!File.Exists(file)) { Debug.LogError("[Trailer] no " + file); return; }
            string done = Path.Combine(TrailerDirector.OutDir, "done.txt");
            if (File.Exists(done)) File.Delete(done);
            SessionState.SetString(Pending, File.ReadAllText(file));
            EditorApplication.isPlaying = true;
        }

        static void StartClip(string path)
        {
            StopClip();
            var settings = ScriptableObject.CreateInstance<RecorderControllerSettings>();
            var movie = ScriptableObject.CreateInstance<MovieRecorderSettings>();
            movie.name = Path.GetFileName(path);
            movie.Enabled = true;
            movie.EncoderSettings = new CoreEncoderSettings
            {
                Codec = CoreEncoderSettings.OutputCodec.MP4,
                EncodingQuality = CoreEncoderSettings.VideoEncodingQuality.High,
            };
            movie.CaptureAudio = false;
            movie.ImageInputSettings = new GameViewInputSettings { OutputWidth = 1920, OutputHeight = 1080 };
            movie.OutputFile = path;
            settings.AddRecorderSettings(movie);
            settings.SetRecordModeToManual();
            settings.FrameRate = 60f;
            settings.CapFrameRate = true;
            settings.ExitPlayMode = false;
            recorder = new RecorderController(settings);
            recorder.PrepareRecording();
            recorder.StartRecording();
        }

        static void StopClip()
        {
            if (recorder != null && recorder.IsRecording()) recorder.StopRecording();
            recorder = null;
        }
    }
}
