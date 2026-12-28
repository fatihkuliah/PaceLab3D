using UnityEditor;
using UnityEditor.Build.Reporting;

// Build WebGL dari command line:
// Unity -batchmode -quit -projectPath PaceLab3D -buildTarget WebGL -executeMethod WebBuild.Build
public static class WebBuild
{
    public static void Build()
    {
        var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions
        {
            scenes = new[] { "Assets/_Project/Scenes/TrackScene.unity" },
            locationPathName = "../Builds/WebGL",
            target = BuildTarget.WebGL,
        });
        if (r.summary.result != BuildResult.Succeeded) EditorApplication.Exit(1);
    }
}
