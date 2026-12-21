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

    const string TexDir = "Assets/_Project/Art/Textures/";

    static Color Hex(string h) => ColorUtility.TryParseHtmlString(h, out var c) ? c : Color.magenta;

    /// Simpan tekstur sebagai PNG lalu atur import: mipmap + anisotropic supaya garis tipis tidak "pecah" di kejauhan.
    static Texture2D SaveTex(Color32[] px, int w, int h, string name, TextureWrapMode wrapV)
    {
        var t = new Texture2D(w, h, TextureFormat.RGBA32, false);
        t.SetPixels32(px);
        System.IO.Directory.CreateDirectory(TexDir);
        System.IO.File.WriteAllBytes(TexDir + name + ".png", t.EncodeToPNG());
        Object.DestroyImmediate(t);
        AssetDatabase.ImportAsset(TexDir + name + ".png");
        var ti = (TextureImporter)AssetImporter.GetAtPath(TexDir + name + ".png");
        ti.mipmapEnabled = true;
        ti.anisoLevel = 16;
        ti.filterMode = FilterMode.Trilinear;
        ti.wrapModeU = TextureWrapMode.Repeat;
        ti.wrapModeV = wrapV;
        ti.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(TexDir + name + ".png");
    }

    /// Tartan + 9 garis lane, mengikuti UV Track_Surface dari SM_Track.py: u = 100 tile per putaran (±4 m),
    /// v = jarak dari kerb / 4 m. Tekstur mencakup 12 m melintang (material tiling v = 1/3).
    static Texture2D TrackTexture()
    {
        const int W = 512, H = 2048;
        const float span = 12f, lineW = 0.05f, laneW = 1.22f;
        var lines = new float[9];
        for (int n = 1; n <= 8; n++) lines[n] = n * laneW - lineW;
        Color tartan = Hex("#B0413E"), white = Hex("#F2F2F2");
        var rnd = new System.Random(7);
        var px = new Color32[W * H];
        for (int j = 0; j < H; j++)
        {
            float d0 = j * span / H, d1 = (j + 1) * span / H, cov = 0f;
            foreach (var a in lines) cov += Mathf.Max(0f, Mathf.Min(d1, a + lineW) - Mathf.Max(d0, a));
            cov = Mathf.Clamp01(cov / (d1 - d0));               // anti-alias tepi garis
            for (int i = 0; i < W; i++)
            {
                float g = 1f + ((float)rnd.NextDouble() - 0.5f) * 0.16f;   // butiran karet tartan
                px[j * W + i] = Color.Lerp(tartan * g, white * (1f + (g - 1f) * 0.25f), cov);
            }
        }
        return SaveTex(px, W, H, "T_TrackLanes", TextureWrapMode.Clamp);
    }

    /// Noise halus bertingkat (tileable) untuk rumput / beton.
    static Texture2D NoiseTexture(string name, Color baseCol, float amount)
    {
        const int N = 512;
        var rnd = new System.Random(name.GetHashCode());
        float ox = (float)rnd.NextDouble() * 100f, oy = (float)rnd.NextDouble() * 100f;
        var px = new Color32[N * N];
        for (int y = 0; y < N; y++)
            for (int x = 0; x < N; x++)
            {
                float v = 0f, amp = 0.5f;
                for (int o = 0; o < 4; o++)
                {
                    int f = 4 << o;                                   // kelipatan -> tileable
                    float a = 2f * Mathf.PI * x / N, b = 2f * Mathf.PI * y / N;
                    v += amp * (Mathf.PerlinNoise(ox + f * Mathf.Cos(a) * 0.3f + f * Mathf.Sin(b) * 0.2f,
                                                   oy + f * Mathf.Sin(a) * 0.3f + f * Mathf.Cos(b) * 0.2f) - 0.5f);
                    amp *= 0.5f;
                }
                float g = 1f + v * amount * 2f + ((float)rnd.NextDouble() - 0.5f) * amount * 0.5f;
                px[y * N + x] = baseCol * g;
            }
        return SaveTex(px, N, N, name, TextureWrapMode.Repeat);
    }

    const string FxDir = "Assets/_Project/Art/Fx/Resources/Fx/";

    /// Material efek: partikel (salinan URP Particles Unlit, dimuat lewat Resources supaya shadernya ikut build),
    /// bendera (Lit dua sisi, tekstur kotak-kotak diisi runtime) dan tiang.
    public static (Material flag, Material pole) FxMaterials()
    {
        System.IO.Directory.CreateDirectory(FxDir);
        AssetDatabase.Refresh();
        if (!AssetDatabase.LoadAssetAtPath<Material>(FxDir + "M_Particle.mat"))
            AssetDatabase.CopyAsset("Packages/com.unity.render-pipelines.universal/Runtime/Materials/ParticlesUnlit.mat", FxDir + "M_Particle.mat");
        if (!AssetDatabase.LoadAssetAtPath<Material>(FxDir + "M_Confetti.mat"))
        {
            AssetDatabase.CopyAsset(FxDir + "M_Particle.mat", FxDir + "M_Confetti.mat");
            var cm = AssetDatabase.LoadAssetAtPath<Material>(FxDir + "M_Confetti.mat");
            cm.SetTexture("_BaseMap", null);                 // potongan kertas: warna rata, bukan lingkaran lembut
            EditorUtility.SetDirty(cm);
        }
        Material Lit(string name, Color c, float smooth, bool twoSided)
        {
            var m = AssetDatabase.LoadAssetAtPath<Material>(FxDir + name + ".mat");
            if (!m) { m = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(m, FxDir + name + ".mat"); }
            m.SetColor("_BaseColor", c);
            m.SetFloat("_Smoothness", smooth);
            m.SetFloat("_Cull", twoSided ? 0f : 2f);
            m.doubleSidedGI = twoSided;
            EditorUtility.SetDirty(m);
            return m;
        }
        var flag = Lit("M_Flag", Color.white, 0.1f, true);
        var pole = Lit("M_Pole", new Color(0.75f, 0.76f, 0.78f), 0.6f, false);
        pole.SetFloat("_Metallic", 0.8f);
        AssetDatabase.SaveAssets();
        return (flag, pole);
    }

    static Material Mat(string name, Texture2D tex, Vector2 tiling, float smooth)
    {
        var path = TexDir + name + ".mat";
        var m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (!m) { m = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(m, path); }
        m.SetTexture("_BaseMap", tex);
        m.SetTextureScale("_BaseMap", tiling);
        m.SetColor("_BaseColor", Color.white);
        m.SetFloat("_Smoothness", smooth);
        EditorUtility.SetDirty(m);
        return m;
    }

    static void TextureTrack(GameObject track)
    {
        var lanes = Mat("M_TrackLanes", TrackTexture(), new Vector2(1f, 1f / 3f), 0.12f);
        var grass = Mat("M_GrassTex", NoiseTexture("T_Grass", Hex("#4C7A2E"), 0.12f), Vector2.one, 0.05f);
        var concrete = Mat("M_ConcreteTex", NoiseTexture("T_Concrete", Hex("#9A9A96"), 0.07f), Vector2.one, 0.15f);
        foreach (var r in track.GetComponentsInChildren<MeshRenderer>())
            switch (r.name)
            {
                case "Track_Surface": r.sharedMaterial = lanes; break;
                case "Track_Lines": r.enabled = false; break;           // diganti garis di tekstur
                case "Infield_Grass": r.sharedMaterial = grass; break;
                case "Ground_Outer": r.sharedMaterial = concrete; break;
            }
        // tanah luas di luar stadion supaya horizon tidak kosong
        var far = GameObject.CreatePrimitive(PrimitiveType.Plane);
        far.name = "Ground_Far";
        Object.DestroyImmediate(far.GetComponent<Collider>());
        far.transform.SetParent(track.transform.parent);
        far.transform.SetPositionAndRotation(new Vector3(0f, -0.02f, 0f), Quaternion.identity);
        far.transform.localScale = new Vector3(80f, 1f, 80f);                // 800 x 800 m
        far.GetComponent<MeshRenderer>().sharedMaterial =
            Mat("M_GroundFar", AssetDatabase.LoadAssetAtPath<Texture2D>(TexDir + "T_Grass.png"), new Vector2(200f, 200f), 0.05f);
        far.isStatic = true;
    }

    [MenuItem("PaceLab/Build Track Scene")]
    public static void Build()
    {
        PaceMath.SelfTest();
        RunnerProfile.SelfTest();
        TrainingLibrary.SelfTest();
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

        var env = new GameObject("Environment").transform;
        TextureTrack(Put("SM_Track", Vector3.zero, 0f, env));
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
        c.nearClipPlane = 0.1f;
        cam.AddComponent<AudioListener>();
        var rig = cam.AddComponent<CameraRig>();
        // MSAA (di URP asset) + SMAA menghaluskan garis lintasan yang tipis di kejauhan
        var camData = cam.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
        camData.renderPostProcessing = true;
        camData.antialiasing = UnityEngine.Rendering.Universal.AntialiasingMode.SubpixelMorphologicalAntiAliasing;
        camData.antialiasingQuality = UnityEngine.Rendering.Universal.AntialiasingQuality.High;

        var volGo = new GameObject("PostProcess");
        var vol = volGo.AddComponent<UnityEngine.Rendering.Volume>();
        vol.isGlobal = true;
        var profile = AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.VolumeProfile>("Assets/_Project/UI/PP_Track.asset");
        if (!profile)
        {
            profile = ScriptableObject.CreateInstance<UnityEngine.Rendering.VolumeProfile>();
            AssetDatabase.CreateAsset(profile, "Assets/_Project/UI/PP_Track.asset");
            var tm = profile.Add<UnityEngine.Rendering.Universal.Tonemapping>(true);
            tm.mode.Override(UnityEngine.Rendering.Universal.TonemappingMode.ACES);
            var bloom = profile.Add<UnityEngine.Rendering.Universal.Bloom>(true);
            bloom.intensity.Override(0.3f);
            bloom.threshold.Override(1.1f);
            var ca = profile.Add<UnityEngine.Rendering.Universal.ColorAdjustments>(true);
            ca.postExposure.Override(0.25f);
            ca.saturation.Override(8f);
            foreach (var comp in profile.components) AssetDatabase.AddObjectToAsset(comp, profile);
            AssetDatabase.SaveAssets();
        }
        vol.sharedProfile = profile;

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
        (app.flagMaterial, app.poleMaterial) = FxMaterials();
        ui.SetActive(true);

        EditorSceneManager.SaveScene(scene, ScenePath);
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
        Debug.Log("TrackScene dibangun: " + ScenePath);
    }
}
