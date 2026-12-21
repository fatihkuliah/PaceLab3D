using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UIElements;

/// Membangun ulang TrackScene dari aset (menu PaceLab > Build Track Scene). Scene bisa dibuat ulang kapan saja.
public static class TrackSceneBuilder
{
    const string Env = "Assets/_Project/Art/Models/Environment/";
    const string ScenePath = "Assets/_Project/Scenes/TrackScene.unity";

    static GameObject Put(string model, Vector3 pos, float rotY, Transform parent)
    {
        var src = AssetDatabase.LoadAssetAtPath<GameObject>(Env + model + ".fbx");
        var go = (GameObject)PrefabUtility.InstantiatePrefab(src, parent);
        go.transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, rotY, 0f) * go.transform.rotation);
        go.isStatic = true;
        foreach (var t in go.GetComponentsInChildren<Transform>()) t.gameObject.isStatic = true;
        return go;
    }

    [MenuItem("PaceLab/Build Track Scene")]
    public static void Build()
    {
        PaceMath.SelfTest();
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

        var env = new GameObject("Environment").transform;
        Put("SM_Track", Vector3.zero, 0f, env);
        // tribun di luar lurusan depan (sisi +Z), menghadap lintasan
        for (int i = -4; i <= 4; i++) Put("SM_Grandstand", new Vector3(i * 10f, 0f, 49.5f), 180f, env);
        for (float x = -45f; x <= 45f; x += 2.5f) Put("SM_Fence", new Vector3(x, 0f, 47.6f), 180f, env);
        Put("SM_FinishGantry", new Vector3(-TrackPath.Straight / 2f, 0f, 41.4f), 90f, env);
        var board = Put("SM_Scoreboard", new Vector3(0f, 0f, -56f), 0f, env);
        foreach (var x in new[] { -78f, 78f })
            foreach (var z in new[] { -52f, 52f })
                Put("SM_LightTower", new Vector3(x, 0f, z), Quaternion.LookRotation(new Vector3(-x, 0f, -z)).eulerAngles.y, env);
        Put("SM_Bench", new Vector3(-20f, 0f, 33f), 0f, env);
        Put("SM_Bench", new Vector3(20f, 0f, 33f), 0f, env);
        Put("SM_Flag", new Vector3(-8f, 0f, -55f), 0f, env);
        Put("SM_Flag", new Vector3(8f, 0f, -55f), 0f, env);
        // papan jarak tiap 100 m di tepi dalam (angka di tekstur belum dibuat per nilai)
        for (int m = 100; m < 400; m += 100)
        {
            TrackPath.Sample(m, -1.0f, out var p, out var f);
            Put("SM_DistanceMarker", p, Quaternion.LookRotation(f).eulerAngles.y + 90f, env);
        }

        // teks waktu di layar papan skor
        var b = new Bounds(board.transform.position, Vector3.zero);
        foreach (var r in board.GetComponentsInChildren<Renderer>()) b.Encapsulate(r.bounds);
        var txtGo = new GameObject("ScoreboardText");
        txtGo.transform.SetPositionAndRotation(new Vector3(0f, b.max.y - 2.0f, b.max.z + 0.05f), Quaternion.Euler(0f, 180f, 0f));
        var txt = txtGo.AddComponent<TextMesh>();
        txt.text = "PACELAB 3D";
        txt.anchor = TextAnchor.MiddleCenter;
        txt.characterSize = 0.09f;
        txt.fontSize = 120;
        txt.color = new Color(1f, 0.55f, 0.15f);
        txt.font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
        txtGo.GetComponent<MeshRenderer>().sharedMaterial = txt.font.material;

        var sun = new GameObject("Sun").AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.intensity = 1.3f;
        sun.color = new Color(1f, 0.95f, 0.86f);
        sun.shadows = LightShadows.Soft;
        sun.transform.rotation = Quaternion.Euler(42f, -35f, 0f);
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Skybox;
        RenderSettings.skybox = AssetDatabase.GetBuiltinExtraResource<Material>("Default-Skybox.mat");

        var cam = new GameObject("Main Camera") { tag = "MainCamera" };
        var c = cam.AddComponent<Camera>();
        c.farClipPlane = 600f;
        c.fieldOfView = 50f;
        cam.AddComponent<AudioListener>();
        var rig = cam.AddComponent<CameraRig>();

        var panel = AssetDatabase.LoadAssetAtPath<PanelSettings>("Assets/_Project/UI/PanelSettings.asset");
        if (!panel)
        {
            panel = ScriptableObject.CreateInstance<PanelSettings>();
            panel.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            panel.referenceResolution = new Vector2Int(1920, 1080);
            panel.match = 0.5f;
            panel.themeStyleSheet = AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>("Assets/_Project/UI/PaceLabTheme.tss");
            AssetDatabase.CreateAsset(panel, "Assets/_Project/UI/PanelSettings.asset");
        }
        var ui = new GameObject("UI");
        ui.SetActive(false);   // isi referensi dulu, baru OnEnable jalan
        var doc = ui.AddComponent<UIDocument>();
        doc.panelSettings = panel;
        var app = ui.AddComponent<PaceLabApp>();
        app.document = doc;
        app.styleSheet = AssetDatabase.LoadAssetAtPath<StyleSheet>("Assets/_Project/UI/PaceLab.uss");
        app.runnerPrefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_Project/Prefabs/Runner.prefab");
        app.conePrefab = AssetDatabase.LoadAssetAtPath<GameObject>(Env + "SM_Cone.fbx");
        app.cameraRig = rig;
        app.scoreboardText = txt;
        ui.SetActive(true);

        EditorSceneManager.SaveScene(scene, ScenePath);
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
        Debug.Log("TrackScene dibangun: " + ScenePath);
    }
}
