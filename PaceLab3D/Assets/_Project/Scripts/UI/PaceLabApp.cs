using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

/// Pengendali aplikasi: menu, profil pelari, 4 mode (Form Visualizer, Pace Simulator, Training, Race), HUD + data jam
/// lari, pilihan kamera, pause, hasil. UI dibangun lewat kode (UI Toolkit) dengan gaya dari PaceLab.uss.
public class PaceLabApp : MonoBehaviour
{
    public enum Mode { None, Form, PaceSim, Training, Race }

    [Header("Referensi (diisi TrackSceneBuilder)")]
    public GameObject runnerPrefab;
    public GameObject conePrefab;
    public CameraRig cameraRig;
    public UIDocument document;
    public StyleSheet styleSheet;
    public TextMesh scoreboardText;
    [Header("Efek (Resources/Fx)")]
    public Material flagMaterial, poleMaterial;

    static readonly Color[] ShirtColors =
        { new(0.56f, 0.52f, 0.44f), new(0.12f, 0.30f, 0.72f), new(0.72f, 0.16f, 0.16f), new(0.16f, 0.55f, 0.28f) };
    static readonly string[] RunnerNames = { "Kamu", "Rafi (AI)", "Dina (AI)", "Bayu (AI)" };
    static readonly float[] SimDistances = { 400f, 800f, 1000f, 1600f, 5000f };
    static readonly float[] RaceDistances = { 1600f, 3000f, 5000f };
    static readonly string[] Strategies = { "Even split", "Negative split", "Fast start", "Sit & kick" };

    // pengaturan (bertahan selama sesi)
    float simPace = 300f, racePace = 270f;
    float formPace = 300f, formCadence = 172f, formStride = 1.16f, comparePace = 420f;
    int simDist = 0, raceDist = 0, raceStrategy = 0, aiCount = 3, formLock = 0, trainMethod = 0, trainVariant = 0;
    bool formAuto = true, formCompare, warmup;
    float timeScale = 1f;

    Mode mode;
    bool paused;
    AudioSource music, sfx, crowd;
    float finishWait;
    readonly List<WorkoutRunner> runners = new();
    readonly List<GameObject> spawned = new();
    WorkoutRunner player;
    Physiology physio;
    TrainingMethod Method => TrainingLibrary.All[trainMethod];

    VisualElement root, hud, progressFill, staminaFill, lacFill;
    Label hudPhase, hudMain, hudSub, hudBoard, hint, formData, formFeedback, formCheck, watchHr, watchZone, watchBody;
    Slider sPace, sCad, sStride;
    readonly List<VisualElement> zoneCells = new();
    readonly List<Button> camButtons = new();

    // ---------------------------------------------------------------- siklus hidup
    // Start, bukan OnEnable: UIDocument baru membuat rootVisualElement di OnEnable-nya sendiri, dan urutan OnEnable
    // antar komponen tidak dijamin. Kalau menu dibangun lebih dulu, panelnya dibuat ulang dan menu hilang ("kadang tidak muncul").
    void Start()
    {
        RunnerProfile.Load();
        StartMusic();
        SpawnFlags();
        root = document.rootVisualElement;
        root.styleSheets.Add(styleSheet);
        root.AddToClassList("root");
        ShowMenu();
    }

    void Update()
    {
        var kb = Keyboard.current;
        if (kb != null)
        {
            if (kb.escapeKey.wasPressedThisFrame && (mode is Mode.PaceSim or Mode.Training or Mode.Race) && player) TogglePause();
            if (kb.cKey.wasPressedThisFrame && mode != Mode.None && !paused)
            {
                if (mode == Mode.Form) cameraRig.SetFormView((cameraRig.formView + 1) % CameraRig.FormViews.Length);
                else cameraRig.Cycle();
            }
            if (mode == Mode.Race && player && player.running && !paused)
            {
                if (kb.upArrowKey.wasPressedThisFrame || kb.wKey.wasPressedThisFrame) player.paceAdjust -= 5f;
                if (kb.downArrowKey.wasPressedThisFrame || kb.sKey.wasPressedThisFrame) player.paceAdjust += 5f;
                if (kb.spaceKey.wasPressedThisFrame) player.kick = true;
            }
            if (kb.mKey.wasPressedThisFrame) SetAudio("a_mute", music.mute ? 0f : 1f);
        }
        if (mode == Mode.Race)
            foreach (var r in runners) if (r.running) AIRunner.Traffic(r.Motor, 60f);
        for (int i = 0; i < camButtons.Count; i++)
            camButtons[i].EnableInClassList("on", mode == Mode.Form
                ? cameraRig.mode == CameraRig.Mode.Analysis && cameraRig.formView == i
                : (int)cameraRig.mode == i);
        UpdateHud();
        UpdateFormCheck();
        if (scoreboardText) scoreboardText.text = player && mode is Mode.PaceSim or Mode.Training or Mode.Race
            ? PaceMath.FormatTime(player.finished ? player.FinishTime : player.elapsed) : "PACELAB 3D";
    }

    // ---------------------------------------------------------------- UI helper
    VisualElement Card(string extraClass, VisualElement parent = null)
    {
        var c = new VisualElement();
        c.AddToClassList("card");
        if (extraClass != null) c.AddToClassList(extraClass);
        (parent ?? root).Add(c);
        return c;
    }

    static Label L(VisualElement parent, string text, string cls = null)
    {
        var l = new Label(text);
        if (cls != null) l.AddToClassList(cls);
        parent.Add(l);
        return l;
    }

    static Button B(VisualElement parent, string text, Action onClick, string cls = null)
    {
        var b = new Button(onClick) { text = text };
        b.AddToClassList("btn");
        if (cls != null) b.AddToClassList(cls);
        parent.Add(b);
        return b;
    }

    static Slider S(VisualElement parent, string name, float lo, float hi, float value, Func<float, string> fmt, Action<float> onChange)
    {
        var row = new VisualElement();
        row.AddToClassList("row");
        L(row, name, "row-label");
        var s = new Slider(lo, hi) { value = value };
        s.AddToClassList("row-slider");
        row.Add(s);
        var v = L(row, fmt(value), "row-value");
        s.RegisterValueChangedCallback(e => { v.text = fmt(e.newValue); onChange(e.newValue); });
        s.userData = v;
        parent.Add(row);
        return s;
    }

    static void SetSlider(Slider s, float value, Func<float, string> fmt)
    {
        s.SetValueWithoutNotify(value);
        ((Label)s.userData).text = fmt(value);
    }

    static DropdownField D(VisualElement parent, string name, string[] choices, int index, Action<int> onChange)
    {
        var row = new VisualElement();
        row.AddToClassList("row");
        L(row, name, "row-label");
        var d = new DropdownField(choices.ToList(), Mathf.Clamp(index, 0, choices.Length - 1));
        d.AddToClassList("row-slider");
        d.RegisterValueChangedCallback(_ => onChange(d.index));
        row.Add(d);
        parent.Add(row);
        return d;
    }

    static string Pace(float v) => PaceMath.FormatPace(v) + " /km";
    static string Meters(float v) => v >= 1000f ? $"{v / 1000f:0.##} km" : $"{v:0} m";

    static VisualElement ButtonRow(VisualElement parent, string cls = "btn-row")
    {
        var r = new VisualElement();
        r.AddToClassList(cls);
        parent.Add(r);
        return r;
    }

    void ClearUI()
    {
        root.Clear();
        hud = null;
        formData = null;
        formCheck = null;
        watchHr = null;
        zoneCells.Clear();
        camButtons.Clear();
    }

    /// Baris tombol sudut pandang kamera.
    void CamBar(VisualElement parent, string cls)
    {
        var bar = ButtonRow(parent, cls);
        for (int i = 0; i < CameraRig.Selectable; i++)
        {
            var m = (CameraRig.Mode)i;
            camButtons.Add(B(bar, CameraRig.ModeNames[i], () => cameraRig.mode = m, "cam"));
        }
    }

    // ---------------------------------------------------------------- dunia
    WorkoutRunner Spawn(int index, float s, float lateral, bool stamina, bool ai, bool physiology = false)
    {
        var go = Instantiate(runnerPrefab);
        go.name = "Runner_" + RunnerNames[index];
        var m = go.AddComponent<RunnerMotor>();
        if (stamina) go.AddComponent<Stamina>();
        var w = go.AddComponent<WorkoutRunner>();
        if (ai) go.AddComponent<AIRunner>();
        if (physiology) go.AddComponent<Physiology>();
        go.AddComponent<Footsteps>();
        m.ResetTo(s, lateral);
        foreach (var r in go.GetComponentsInChildren<Renderer>())
        {
            if (r.name == "Runner_Shirt") r.material.color = ShirtColors[index];
            if (r.name == "Runner_Cap" && index > 0) r.material.color = Color.Lerp(ShirtColors[index], Color.white, 0.6f);
        }
        runners.Add(w);
        spawned.Add(go);
        return w;
    }

    void ClearWorld()
    {
        foreach (var g in spawned) if (g) Destroy(g);
        spawned.Clear();
        runners.Clear();
        AIRunner.Field.Clear();
        Fx.Clear();
        player = null;
        physio = null;
        paused = false;
        SetTimeScale(1f);
    }

    void SetTimeScale(float t)
    {
        timeScale = t;
        Time.timeScale = paused ? 0f : t;
    }

    void PlaceCones(IEnumerable<float> trackPositions)
    {
        if (!conePrefab) return;
        var done = new List<float>();
        foreach (var s in trackPositions)
        {
            float u = Mathf.Repeat(s, TrackPath.LapLength);
            if (done.Any(d => Mathf.Abs(Mathf.DeltaAngle(d / TrackPath.LapLength * 360f, u / TrackPath.LapLength * 360f)) < 0.5f)) continue;
            done.Add(u);
            TrackPath.Sample(u, -0.7f, out var p, out var f);
            spawned.Add(Instantiate(conePrefab, p, Quaternion.LookRotation(f)));
        }
    }

    // ---------------------------------------------------------------- menu
    void ShowMenu()
    {
        ClearWorld();
        ClearUI();
        mode = Mode.None;
        var demo = Spawn(0, 380f, 0f, false, false);
        demo.Begin(new[] { new WorkoutSegment("demo", 1e7f, 330f, true) }, true);
        cameraRig.target = demo.transform;
        cameraRig.mode = CameraRig.Mode.Showcase;
        cameraRig.Snap();

        var c = Card("menu");
        L(c, "PaceLab 3D", "title");
        L(c, "Simulator latihan lari di lintasan atletik 400 m", "subtitle");
        B(c, "Form Visualizer", () => ShowSetup(Mode.Form));
        B(c, "Pace Simulator", () => ShowSetup(Mode.PaceSim));
        B(c, "Training Mode", () => ShowSetup(Mode.Training));
        B(c, "Race Strategy vs AI", () => ShowSetup(Mode.Race));
        B(c, "Profil Pelari & Zona", ShowProfile, "secondary");
        B(c, "Pengaturan Suara", () => ShowSettings(ShowMenu), "secondary");
        B(c, "Keluar", () =>
        {
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }, "secondary");
        L(c, $"VDOT {RunnerProfile.VDOT:0.0} · HRmax {RunnerProfile.HRmax:0} bpm · ubah di Profil", "credits");
        L(c, "Final Project Permodelan 3D · Unity 6 + Blender", "credits");
    }

    // ---------------------------------------------------------------- audio
    // Musik dari Resources/Music (lagu tidak ikut repo publik karena hak cipta; kalau file tidak ada, aplikasi tetap jalan tanpa musik).
    void StartMusic()
    {
        if (!TryGetComponent(out music)) music = gameObject.AddComponent<AudioSource>();
        music.clip = Resources.Load<AudioClip>("Music/PelariKalcer");
        music.loop = true;
        music.playOnAwake = false;
        music.ignoreListenerPause = true;
        ApplyAudio();
        if (music.clip) music.Play();
        sfx = gameObject.AddComponent<AudioSource>();       // peluit & efek 2D
        sfx.playOnAwake = false;
        crowd = gameObject.AddComponent<AudioSource>();     // riuh stadion (procedural, loop)
        crowd.clip = ProceduralAudio.Crowd;
        crowd.loop = true;
        crowd.Play();
        ApplyAudio();
    }

    /// Dua bendera finish (simulasi kain) di sisi dalam dan luar lintasan, tepat di garis finish.
    void SpawnFlags()
    {
        if (!flagMaterial || !poleMaterial) return;
        var flagMat = new Material(flagMaterial) { mainTexture = ClothFlag.Checker() };
        const float s = -5f;                                  // 5 m sebelum garis finish, tidak bertumpuk dengan gantry
        TrackPath.Sample(s, 0f, out _, out var f);
        foreach (var lat in new[] { -1.4f, TrackPath.LaneOffset(8) + 2.4f })
            spawnedFlags.Add(ClothFlag.Create(TrackPath.Point(s, lat), -f, poleMaterial, flagMat));
    }
    readonly List<GameObject> spawnedFlags = new();

    void ApplyAudio()
    {
        AudioListener.volume = PlayerPrefs.GetFloat("a_master", 1f);
        music.volume = PlayerPrefs.GetFloat("a_music", 0.6f);
        music.mute = PlayerPrefs.GetFloat("a_mute", 0f) > 0.5f;
        float fx = PlayerPrefs.GetFloat("a_sfx", 0.8f);
        Footsteps.Volume = fx;
        if (sfx) sfx.volume = fx;
        if (crowd) crowd.volume = 0.18f * fx;
    }

    void SetAudio(string key, float v)
    {
        PlayerPrefs.SetFloat(key, v);
        PlayerPrefs.Save();
        ApplyAudio();
    }

    /// Pengaturan suara; back = null berarti panel ditutup kembali ke layar sebelumnya (dipakai dari menu pause).
    void ShowSettings(Action back)
    {
        if (back != null) ClearUI();
        var c = Card("settings");
        L(c, "Pengaturan Suara", "h1");
        L(c, music.clip ? "Lagu: Sastra Silalahi ft. Mamang Kesbor – Pelari Kalcer" : "File lagu tidak ditemukan (Assets/_Project/Audio/Resources/Music/PelariKalcer.mp3).", "note");
        L(c, "Efek suara dibuat procedural dari rumus (tanpa file audio): langkah sinkron cadence, riuh penonton, peluit start.", "note");
        var on = new Toggle("Musik menyala  [M]") { value = !music.mute };
        on.AddToClassList("toggle");
        on.RegisterValueChangedCallback(e => SetAudio("a_mute", e.newValue ? 0f : 1f));
        c.Add(on);
        S(c, "Volume musik", 0f, 1f, music.volume, v => $"{v * 100f:0}%", v => SetAudio("a_music", v));
        S(c, "Efek suara (langkah, penonton, peluit)", 0f, 1f, PlayerPrefs.GetFloat("a_sfx", 0.8f), v => $"{v * 100f:0}%", v => SetAudio("a_sfx", v));
        S(c, "Volume utama", 0f, 1f, AudioListener.volume, v => $"{v * 100f:0}%", v => SetAudio("a_master", v));
        var row = ButtonRow(c);
        B(row, "Ulang lagu dari awal", () => { if (music.clip) { music.time = 0f; music.Play(); } }, "small");
        B(c, "Kembali", back ?? (() => c.RemoveFromHierarchy()), "secondary");
    }

    // ---------------------------------------------------------------- profil
    void ShowProfile()
    {
        ClearUI();
        var c = Card("profile");
        L(c, "Profil Pelari", "h1");
        L(c, "Dipakai untuk menghitung pace latihan (VDOT Daniels), HRmax, zona detak jantung, laktat, dan kalori. Ubah sesuai data dirimu.", "note");
        Label info = null;
        void Refresh()
        {
            RunnerProfile.Save();
            var p = new System.Text.StringBuilder();
            p.Append($"VDOT (Daniels): {RunnerProfile.VDOT:0.0}   ·   HRmax (Tanaka): {RunnerProfile.HRmax:0} bpm   ·   HR istirahat {RunnerProfile.RestHR:0}\n\n");
            p.Append("PACE LATIHAN (Daniels)\n");
            p.Append($"Recovery  {PaceMath.FormatPace(RunnerProfile.Recovery)}/km   ·   E (easy)  {PaceMath.FormatPace(RunnerProfile.Easy)}/km\n");
            p.Append($"M (maraton) {PaceMath.FormatPace(RunnerProfile.Marathon)}/km   ·   T (threshold) {PaceMath.FormatPace(RunnerProfile.Threshold)}/km\n");
            p.Append($"I (interval) {PaceMath.FormatPace(RunnerProfile.Interval)}/km   ·   R (repetisi) {PaceMath.FormatPace(RunnerProfile.Repetition)}/km\n\n");
            p.Append("PREDIKSI LOMBA (VDOT)\n");
            p.Append($"1 mil {PaceMath.FormatTime(Daniels.RaceTime(1609.34f, RunnerProfile.VDOT))}   ·   10K {PaceMath.FormatTime(Daniels.RaceTime(10000f, RunnerProfile.VDOT))}   ·   "
                     + $"HM {PaceMath.FormatTime(Daniels.RaceTime(21097.5f, RunnerProfile.VDOT))}   ·   Maraton {PaceMath.FormatTime(Daniels.RaceTime(42195f, RunnerProfile.VDOT))}\n\n");
            p.Append("ZONA DETAK JANTUNG (%HRmax)\n");
            for (int z = 1; z <= 5; z++) p.Append($"{Physiology.ZoneNames[z],-18} {RunnerProfile.ZoneRange(z)}\n");
            p.Append($"\nPerkiraan HR di ambang laktat (pace T): ±{RunnerProfile.HRAtPace(RunnerProfile.Threshold):0} bpm");
            info.text = p.ToString();
        }
        S(c, "Umur", 14f, 70f, RunnerProfile.Age, v => $"{v:0} th", v => { RunnerProfile.Age = Mathf.RoundToInt(v); Refresh(); });
        S(c, "Berat badan", 40f, 110f, RunnerProfile.Weight, v => $"{v:0} kg", v => { RunnerProfile.Weight = Mathf.Round(v); Refresh(); });
        S(c, "HR istirahat", 40f, 90f, RunnerProfile.RestHR, v => $"{v:0} bpm", v => { RunnerProfile.RestHR = Mathf.Round(v); Refresh(); });
        S(c, "Waktu 5K terbaik", 900f, 2700f, RunnerProfile.FiveK, PaceMath.FormatPace,
          v => { RunnerProfile.FiveK = Mathf.Round(v / 5f) * 5f; Refresh(); });
        info = L(c, "", "data");
        info.AddToClassList("mono");
        L(c, "Sumber: Daniels & Gilbert (1979) / Daniels' Running Formula; Tanaka et al. (2001) JACC; zona 5 tingkat %HRmax (manual Garmin). Detail di Notes/TRAINING.md.", "credits");
        B(c, "Kembali", ShowMenu, "secondary");
        Refresh();
    }

    // ---------------------------------------------------------------- setup per mode
    void ShowSetup(Mode m)
    {
        ClearUI();
        mode = m;
        if (m == Mode.Form) { ShowForm(); return; }
        if (m == Mode.Training) { ShowTraining(); return; }
        var c = Card("setup");
        switch (m)
        {
            case Mode.PaceSim:
                L(c, "Pace Simulator", "h1");
                L(c, "Pelari berlari dengan pace tetap. Start melayang (langsung di pace target), jadi waktunya bisa dicek dengan rumus. Data HR, laktat, dan lainnya disimulasikan dari profilmu.", "note");
                S(c, "Pace", 150f, 540f, simPace, Pace, v => simPace = Mathf.Round(v));
                D(c, "Jarak", SimDistances.Select(d => Meters(d)).ToArray(), simDist, i => simDist = i);
                break;
            case Mode.Race:
                L(c, "Race Strategy vs AI", "h1");
                L(c, "Atur strategi pace. Lari di atas ambang menguras stamina, dan kalau habis pace turun paksa. Saat lomba: ↑/↓ ubah pace ±5 s/km, Spasi = sprint akhir.", "note");
                D(c, "Jarak", RaceDistances.Select(d => Meters(d)).ToArray(), raceDist, i => raceDist = i);
                D(c, "Strategi", Strategies.Take(3).ToArray(), raceStrategy, i => raceStrategy = i);
                S(c, "Target pace", 180f, 420f, racePace, Pace, v => racePace = Mathf.Round(v));
                S(c, "Jumlah AI", 1f, 3f, aiCount, v => $"{v:0}", v => aiCount = Mathf.RoundToInt(v));
                break;
        }
        var row = ButtonRow(c);
        B(row, "Kembali", ShowMenu, "secondary");
        B(row, "Mulai", StartRun, "primary");
    }

    // ---------------------------------------------------------------- Training Mode
    void ShowTraining()
    {
        ClearUI();
        mode = Mode.Training;
        var list = Card("training-list");
        L(list, "Training Mode", "h1");
        L(list, "Pilih metode latihan. Pace dihitung dari profilmu.", "note");
        var sv = new ScrollView(ScrollViewMode.Vertical);
        sv.AddToClassList("scroll");
        list.Add(sv);
        string cat = null;
        for (int i = 0; i < TrainingLibrary.All.Length; i++)
        {
            var m = TrainingLibrary.All[i];
            if (m.category != cat) L(sv, (cat = m.category).ToUpper(), "cat");
            int idx = i;
            var b = B(sv, m.name, () => { trainMethod = idx; trainVariant = 0; ShowTraining(); }, "list-btn");
            b.EnableInClassList("selected", i == trainMethod);
        }
        B(list, "Kembali ke menu", ShowMenu, "secondary");

        var m0 = Method;
        var d = Card("training-detail");
        L(d, m0.name, "h1");
        L(d, m0.summary, "subtitle");
        var body = new ScrollView(ScrollViewMode.Vertical);
        body.AddToClassList("scroll");
        d.Add(body);
        void Sec(string title, string text)
        {
            L(body, title, "sec-title");
            L(body, text, "body");
        }
        Sec("Apa itu", m0.what);
        Sec("Cara kerja & fungsi", m0.why);
        Sec("Cara melakukan yang benar", m0.how);
        Sec("Kesalahan umum", m0.mistakes);
        float kp = m0.keyPace();
        Sec("Intensitas untukmu", $"{m0.intensity}\nPace utama: {PaceMath.FormatPace(kp)}/km  ·  perkiraan HR steady ±{RunnerProfile.HRAtPace(kp):0} bpm "
            + $"({Physiology.ZoneNames[RunnerProfile.Zone(RunnerProfile.HRAtPace(kp))]})  ·  laktat ±{Physiology.LactateSteady(Physiology.VO2Demand(1000f / kp) / RunnerProfile.VDOT):0.0} mmol/L");
        L(body, "Sumber", "sec-title");
        foreach (var (title, url) in m0.sources)
            B(body, "↗ " + title, () => Application.OpenURL(url), "src-btn");

        var bottom = new VisualElement();
        bottom.AddToClassList("detail-bottom");
        d.Add(bottom);
        var segInfo = L(bottom, "", "note");
        void Preview()
        {
            var segs = m0.variants[trainVariant].build();
            if (warmup) segs = TrainingLibrary.WithWarmup(segs);
            float dist = segs.Sum(s => s.distance), time = segs.Sum(s => s.distance / 1000f * s.pace);
            segInfo.text = $"Total {Meters(dist)} · ±{PaceMath.FormatTime(time)} · {segs.Count(s => s.isWork)} bagian kerja";
        }
        D(bottom, "Sesi", m0.variants.Select(v => v.name).ToArray(), trainVariant, i => { trainVariant = i; Preview(); });
        var wu = new Toggle("Tambah pemanasan 1,6 km + pendinginan 800 m (pace E)") { value = warmup };
        wu.AddToClassList("toggle");
        wu.RegisterValueChangedCallback(e => { warmup = e.newValue; Preview(); });
        bottom.Add(wu);
        B(bottom, "Mulai latihan", StartRun, "primary");
        Preview();
    }

    // ---------------------------------------------------------------- Form Visualizer
    void ShowForm()
    {
        ClearWorld();
        var main = Spawn(0, TrackPath.LapLength - 30f, 0f, false, false);
        cameraRig.target = main.transform;
        cameraRig.SetFormView(0);
        cameraRig.Snap();
        if (formCompare) AddCompareRunner();

        var c = Card("setup");
        L(c, "Form Visualizer", "h1");
        L(c, "Kecepatan = cadence × panjang langkah. Atur dua, yang ketiga dihitung.", "note");
        var auto = new Toggle("Auto (cadence dari tabel pelari rekreasi)") { value = formAuto };
        auto.AddToClassList("toggle");
        c.Add(auto);
        var lockDd = D(c, "Dihitung otomatis", new[] { "Panjang langkah", "Cadence", "Pace" }, formLock, i => { formLock = i; ApplyForm(); });
        sPace = S(c, "Pace", 150f, 540f, formPace, Pace, v => { formPace = v; ApplyForm(); });
        sCad = S(c, "Cadence", 140f, 210f, formCadence, v => $"{v:0} spm", v => { formCadence = v; ApplyForm(); });
        sStride = S(c, "Langkah", 0.6f, 2.2f, formStride, v => $"{v:0.00} m", v => { formStride = v; ApplyForm(); });
        auto.RegisterValueChangedCallback(e => { formAuto = e.newValue; lockDd.SetEnabled(!formAuto); ApplyForm(); });
        lockDd.SetEnabled(!formAuto);
        formData = L(c, "", "data");
        formFeedback = L(c, "", "feedback");
        formCheck = L(c, "", "data");

        var cmp = new Toggle("Bandingkan dengan pelari kedua (lane 2)") { value = formCompare };
        cmp.AddToClassList("toggle");
        c.Add(cmp);
        var sCmp = S(c, "Pace pembanding", 150f, 540f, comparePace, Pace, v => { comparePace = v; ApplyForm(); });
        sCmp.parent.SetEnabled(formCompare);
        cmp.RegisterValueChangedCallback(e =>
        {
            formCompare = e.newValue;
            sCmp.parent.SetEnabled(formCompare);
            if (formCompare) AddCompareRunner();
            else if (runners.Count > 1) { Destroy(runners[1].gameObject); spawned.Remove(runners[1].gameObject); runners.RemoveAt(1); }
            ApplyForm();
        });

        L(c, "Slow-motion", "label");
        var slow = ButtonRow(c);
        foreach (var t in new[] { 0.1f, 0.25f, 0.5f, 1f }) B(slow, $"{t}×", () => SetTimeScale(t), "small");
        B(c, "Kembali ke menu", ShowMenu, "secondary");
        var bar = ButtonRow(root, "cam-bar");
        for (int i = 0; i < CameraRig.FormViews.Length; i++)
        {
            int v = i;
            camButtons.Add(B(bar, CameraRig.FormViews[i].name, () => cameraRig.SetFormView(v), "cam"));
        }
        B(bar, "−", () => cameraRig.Zoom(1.25f), "cam");
        B(bar, "+", () => cameraRig.Zoom(0.8f), "cam");
        L(root, "Putar kamera: drag klik kanan  ·  Zoom: scroll atau −/+  ·  Ganti sudut: [C]", "hint");
        ApplyForm();
    }

    /// Cek form otomatis tiap kaki menapak (diukur dari tulang animasi saat kontak) dibanding acuan riset (Notes/BIOMEKANIKA.md).
    void UpdateFormCheck()
    {
        if (formCheck == null || runners.Count == 0 || !runners[0].TryGetComponent(out Footsteps fs)) return;
        if (fs.Steps == 0) { formCheck.text = "CEK FORM SAAT MENDARAT: menunggu langkah pertama…"; return; }
        if (runners[0].Motor.speed < 1.75f)
        {
            formCheck.text = $"CEK FORM SAAT MENDARAT\nJalan kaki: tumit mendarat lebih dulu, tulang kering {fs.LastTibia:+0;-0}° (normal untuk jalan).";
            return;
        }
        string tib = fs.LastTibia < 6.4f ? "[BAIK] tegak (sehat < 6,4°)" : fs.LastTibia < 10f ? "[WASPADA] mulai condong (6,4–10°)" : "[OVERSTRIDE] > 10°";
        string knee = fs.LastKnee < 15f ? "[KURANG] terlalu lurus: kaki mengerem" : fs.LastKnee <= 35f ? "[BAIK] menekuk seperti pegas (15–35°)" : "[WASPADA] terlalu menekuk";
        formCheck.text = "CEK FORM SAAT MENDARAT (tiap langkah)\n"
                         + $"Tulang kering {fs.LastTibia:+0.0;-0.0}°  {tib}\nLutut {fs.LastKnee:0}°  {knee}\n"
                         + $"Kaki {fs.LastFootAhead * 100f:0} cm di depan pinggul · {fs.Steps} langkah";
    }

    void AddCompareRunner()
    {
        if (runners.Count > 1) return;
        Spawn(1, runners[0].Motor.TrackS, TrackPath.LaneOffset(2), false, false);
    }

    void ApplyForm()
    {
        if (formData == null) return;
        if (formAuto)
        {
            formCadence = PaceMath.DefaultCadence(formPace);
            formStride = PaceMath.Stride(PaceMath.SpeedFromPace(formPace), formCadence);
        }
        else switch (formLock)
        {
            case 0: formStride = PaceMath.Stride(PaceMath.SpeedFromPace(formPace), formCadence); break;
            case 1: formCadence = PaceMath.Cadence(PaceMath.SpeedFromPace(formPace), formStride); break;
            default: formPace = PaceMath.PaceFromSpeed(PaceMath.Speed(formCadence, formStride)); break;
        }
        formCadence = Mathf.Clamp(formCadence, 120f, 240f);
        formStride = Mathf.Clamp(formStride, 0.4f, 2.6f);
        formPace = Mathf.Clamp(formPace, 120f, 900f);
        SetSlider(sPace, formPace, Pace);
        SetSlider(sCad, formCadence, v => $"{v:0} spm");
        SetSlider(sStride, formStride, v => $"{v:0.00} m");
        sPace.SetEnabled(formAuto || formLock != 2);
        sCad.SetEnabled(!formAuto && formLock != 1);
        sStride.SetEnabled(!formAuto && formLock != 0);

        float v = PaceMath.SpeedFromPace(formPace);
        var m = runners[0].Motor;
        m.speed = m.targetSpeed = v;
        m.cadenceOverride = formAuto ? 0f : formCadence;
        if (runners.Count > 1)
        {
            var c = runners[1].Motor;
            c.speed = c.targetSpeed = PaceMath.SpeedFromPace(comparePace);
        }
        formData.text = $"Kecepatan  {v * 3.6f:0.0} km/j  ({v:0.00} m/s)\nCadence  {formCadence:0} spm   ·   Langkah  {formStride:0.00} m"
                        + $"\nPerkiraan HR steady ±{RunnerProfile.HRAtPace(formPace):0} bpm · laktat ±{Physiology.LactateSteady(Physiology.VO2Demand(v) / RunnerProfile.VDOT):0.0} mmol/L"
                        + (runners.Count > 1 ? $"\nPembanding: {PaceMath.FormatPace(comparePace)}/km, {PaceMath.DefaultCadence(comparePace):0} spm, "
                                               + $"{PaceMath.DefaultStride(PaceMath.SpeedFromPace(comparePace)):0.00} m" : "");
        formFeedback.text = PaceMath.Feedback(formCadence, formStride, v, out bool ok);
        formFeedback.EnableInClassList("good", ok);
    }

    // ---------------------------------------------------------------- mulai lari
    void StartRun()
    {
        ClearWorld();
        ClearUI();
        finishWait = 0f;
        sfx.PlayOneShot(ProceduralAudio.Whistle);
        switch (mode)
        {
            case Mode.PaceSim:
            {
                float d = SimDistances[simDist];
                player = Spawn(0, TrackPath.StartFor(d), 0f, false, false, true);
                player.Begin(new[] { new WorkoutSegment("Total", d, simPace, true) }, true);
                break;
            }
            case Mode.Training:
            {
                var segs = Method.variants[trainVariant].build();
                if (warmup) segs = TrainingLibrary.WithWarmup(segs);
                player = Spawn(0, 0f, 0f, false, false, true);
                player.Motor.acceleration = 2.0f;
                player.Begin(segs, false);
                float acc = 0f;
                var marks = new List<float>();
                foreach (var s in segs)
                {
                    if (s.isWork && s.distance <= 2000f) { marks.Add(acc); marks.Add(acc + s.distance); }
                    acc += s.distance;
                }
                if (marks.Count <= 40) PlaceCones(marks);
                break;
            }
            case Mode.Race:
            {
                float d = RaceDistances[raceDist], start = TrackPath.StartFor(d);
                var rnd = new System.Random();
                for (int i = 0; i <= aiCount; i++)
                {
                    bool ai = i > 0;
                    int strat = ai ? (raceStrategy + i) % Strategies.Length : raceStrategy;
                    float pace = ai ? racePace + (float)(rnd.NextDouble() * 12.0 - 5.0) : racePace;
                    var w = Spawn(i, start, TrackPath.LaneOffset(i + 1), true, ai, !ai);
                    w.Motor.acceleration = 2.0f;
                    w.Stamina.Configure(PaceMath.SpeedFromPace(pace), d / PaceMath.SpeedFromPace(pace),
                                        ai ? 0.98f + (float)rnd.NextDouble() * 0.05f : 1f);
                    w.Begin(Plan(d, pace, strat), false);
                    if (ai)
                    {
                        var a = w.GetComponent<AIRunner>();
                        a.strategyName = Strategies[strat];
                        a.kickDistance = strat == 3 ? 450f : 250f + (float)rnd.NextDouble() * 100f;
                        a.patience = 4f + (float)rnd.NextDouble() * 6f;
                    }
                    AIRunner.Field.Add(w.Motor);
                }
                player = runners[0];
                break;
            }
        }
        physio = player.GetComponent<Physiology>();
        cameraRig.target = player.transform;
        cameraRig.mode = CameraRig.Mode.Follow;
        cameraRig.Snap();
        BuildHud();
    }

    /// Rencana pace per putaran (segment terakhir selalu berakhir di garis finish).
    static List<WorkoutSegment> Plan(float distance, float pace, int strategy)
    {
        var segs = new List<WorkoutSegment>();
        int n = Mathf.CeilToInt(distance / TrackPath.LapLength - 0.001f);
        float first = distance - (n - 1) * TrackPath.LapLength;
        for (int i = 0; i < n; i++)
        {
            float f = (i + 0.5f) / n;
            float p = strategy switch
            {
                1 => pace + 16f * (0.5f - f),                 // negative split: +8 -> -8 s/km
                2 => f < 0.25f ? pace - 10f : pace + 3.3f,    // fast start
                3 => f < 0.85f ? pace + 3f : pace - 17f,      // sit & kick
                _ => pace
            };
            segs.Add(new WorkoutSegment($"Lap {i + 1}", i == 0 ? first : TrackPath.LapLength, p, true));
        }
        return segs;
    }

    // ---------------------------------------------------------------- HUD
    void BuildHud()
    {
        hud = Card("hud");
        hudPhase = L(hud, "", "hud-phase");
        hudMain = L(hud, "", "hud-big");
        hudSub = L(hud, "", "hud-text");
        var bar = new VisualElement();
        bar.AddToClassList("bar");
        progressFill = new VisualElement();
        progressFill.AddToClassList("bar-fill");
        bar.Add(progressFill);
        hud.Add(bar);
        if (mode == Mode.Race)
        {
            L(hud, "Stamina", "label");
            var sbar = new VisualElement();
            sbar.AddToClassList("bar");
            staminaFill = new VisualElement();
            staminaFill.AddToClassList("bar-fill");
            staminaFill.AddToClassList("stamina");
            sbar.Add(staminaFill);
            hud.Add(sbar);
            hudBoard = L(Card("hud-right"), "", "hud-text");
        }
        else
        {
            L(hud, "Kecepatan waktu", "label");
            var ts = ButtonRow(hud);
            foreach (var t in new[] { 1f, 2f, 5f, 10f, 20f }) B(ts, $"{t}×", () => SetTimeScale(t), "small");
        }
        BuildWatch();
        CamBar(root, "cam-bar");
        hint = L(root, "", "hint");
    }

    /// Panel data ala jam lari (HR, zona, laktat, VO2, kalori, beban, running dynamics).
    void BuildWatch()
    {
        if (!physio) return;
        var w = Card(mode == Mode.Race ? "watch-race" : "watch");
        w.AddToClassList("watch-card");
        var top = ButtonRow(w, "watch-top");
        watchHr = L(top, "", "watch-hr");
        watchZone = L(top, "", "watch-zone");
        var zr = ButtonRow(w, "zone-row");
        for (int z = 1; z <= 5; z++)
        {
            var cell = new VisualElement();
            cell.AddToClassList("zone");
            cell.AddToClassList("z" + z);
            zr.Add(cell);
            zoneCells.Add(cell);
        }
        L(w, "Laktat darah (mmol/L) · garis: LT1 2 / LT2 4", "label");
        var lb = new VisualElement();
        lb.AddToClassList("bar");
        lb.AddToClassList("lac-bar");
        lacFill = new VisualElement();
        lacFill.AddToClassList("bar-fill");
        lacFill.AddToClassList("lac");
        lb.Add(lacFill);
        foreach (var mark in new[] { 2f, 4f })
        {
            var tick = new VisualElement();
            tick.AddToClassList("lac-tick");
            tick.style.left = Length.Percent(mark / 10f * 100f);
            lb.Add(tick);
        }
        w.Add(lb);
        watchBody = L(w, "", "watch-body");
    }

    void UpdateWatch()
    {
        if (watchHr == null || !physio) return;
        var m = player.Motor;
        int z = physio.Zone;
        watchHr.text = $"♥ {physio.hr:0}";
        watchZone.text = $"{Physiology.ZoneNames[z]}\n{physio.hr / RunnerProfile.HRmax * 100f:0}% HRmax";
        for (int i = 0; i < zoneCells.Count; i++) zoneCells[i].EnableInClassList("on", z == i + 1);
        lacFill.style.width = Length.Percent(Mathf.Clamp01(physio.lactate / 10f) * 100f);
        lacFill.EnableInClassList("high", physio.lactate >= 4f);
        watchBody.text =
            $"Laktat {physio.lactate:0.0} mmol/L · {physio.LactateStatus}\n" +
            $"VO2 {physio.vo2:0.0} ml/kg/mnt ({physio.VO2Fraction * 100f:0}% VO2max)\n" +
            $"Kalori {physio.kcal:0} kkal · Beban (TRIMP) {physio.trimp:0}\n" +
            $"Cadence {m.Cadence:0} spm · Langkah {m.Stride:0.00} m\n" +
            (physio.Running
                ? $"GCT {physio.GroundContactMs:0} ms · VO {physio.VerticalOscCm:0.0} cm · VR {physio.VerticalRatio:0.0}%"
                : "GCT / VO / VR: — (jalan / berhenti)");
    }

    void UpdateHud()
    {
        if (hud == null || !player) return;
        UpdateWatch();
        var m = player.Motor;
        float t = player.finished ? player.FinishTime : player.elapsed;
        string lap = $"Putaran {Mathf.Min(Mathf.FloorToInt(m.distance / TrackPath.LapLength) + 1, Mathf.CeilToInt(player.TotalDistance / TrackPath.LapLength))}";
        string last = player.lapTimes.Count > 0
            ? $"   ·   Split terakhir {PaceMath.FormatTime(player.lapTimes[^1] - (player.lapTimes.Count > 1 ? player.lapTimes[^2] : 0f))}" : "";
        hint.text = "Kamera: klik tombol atau [C]   ·   Pause [Esc]" + (mode == Mode.Race ? "   ·   Pace [↑/↓]   ·   Sprint [Spasi]" : "")
                    + (cameraRig.mode == CameraRig.Mode.Orbit ? "   ·   Orbit: drag klik kanan, scroll zoom" : "");

        switch (mode)
        {
            case Mode.PaceSim:
                hudPhase.text = $"PACE SIMULATOR · target {PaceMath.FormatPace(simPace)}/km";
                hudMain.text = PaceMath.FormatTime(t);
                hudSub.text = $"{Mathf.Min(m.distance, player.TotalDistance):0} / {player.TotalDistance:0} m   ·   {Pace(m.Pace)}\n{lap}{last}\n"
                              + $"Target finish {PaceMath.FormatTime(player.TotalDistance / PaceMath.SpeedFromPace(simPace))}";
                progressFill.style.width = Length.Percent(100f * Mathf.Clamp01(m.distance / player.TotalDistance));
                break;
            case Mode.Training:
            {
                var seg = player.Current;
                int works = player.segments.Count(s => s.isWork);
                int done = player.segments.Take(player.index + 1).Count(s => s.isWork);
                float segDone = Mathf.Clamp(m.distance - player.SegmentStart, 0f, seg.distance);
                hudPhase.text = player.finished ? $"{Method.name.ToUpper()} · SELESAI"
                    : $"{Method.name.ToUpper()} · " + (seg.isWork ? $"KERJA {done}/{works}" : "PEMULIHAN");
                hudPhase.EnableInClassList("work", seg.isWork && !player.finished);
                hudPhase.EnableInClassList("recovery", !seg.isWork && !player.finished);
                hudMain.text = player.finished ? PaceMath.FormatTime(t) : $"{Meters(seg.distance - segDone)}";
                string next = player.index + 1 < player.segments.Count ? $"\nBerikutnya: {player.segments[player.index + 1].label}" : "";
                hudSub.text = $"{seg.label}\nTarget {PaceMath.FormatPace(seg.pace)}/km · sekarang {Pace(m.Pace)} · fase {PaceMath.FormatTime(player.SegmentElapsed)}\n"
                              + $"Target HR ±{RunnerProfile.HRAtPace(seg.pace):0} bpm\n"
                              + $"Total {PaceMath.FormatTime(t)} · {m.distance:0} / {player.TotalDistance:0} m{next}";
                progressFill.style.width = Length.Percent(100f * segDone / Mathf.Max(seg.distance, 1f));
                break;
            }
            case Mode.Race:
            {
                var order = runners.OrderByDescending(r => r.finished ? 1e9f - r.FinishTime : r.Motor.distance).ToList();
                int pos = order.IndexOf(player) + 1;
                hudPhase.text = $"RACE {player.TotalDistance:0} m · {Strategies[raceStrategy]}";
                hudMain.text = $"P{pos}/{runners.Count}   {PaceMath.FormatTime(t)}";
                string adj = player.paceAdjust == 0f ? "" : $" ({player.paceAdjust:+0;-0} s/km)";
                hudSub.text = $"{Mathf.Min(m.distance, player.TotalDistance):0} / {player.TotalDistance:0} m   ·   {Pace(m.Pace)}\n"
                              + $"Rencana {PaceMath.FormatPace(player.Current.pace)}/km{adj}{(player.kick ? "   ·   SPRINT!" : "")}\n{lap}{last}";
                progressFill.style.width = Length.Percent(100f * Mathf.Clamp01(m.distance / player.TotalDistance));
                staminaFill.style.width = Length.Percent(100f * player.Stamina.value);
                staminaFill.EnableInClassList("low", player.Stamina.value < 0.2f);
                var lead = order[0].Motor.distance;
                hudBoard.text = "KLASEMEN\n" + string.Join("\n", order.Select((r, i) =>
                {
                    string name = RunnerNames[runners.IndexOf(r)];
                    string gap = r.finished ? PaceMath.FormatTime(r.FinishTime) : i == 0 ? "—" : $"-{lead - r.Motor.distance:0.0} m";
                    var ai = r.GetComponent<AIRunner>();
                    return $"{i + 1}. {name,-10} {gap}" + (ai ? $"  <size=14>{ai.state}</size>" : "");
                }));
                break;
            }
        }

        if (player.finished)
        {
            finishWait += Time.unscaledDeltaTime;
            bool allDone = mode != Mode.Race || runners.All(r => r.finished) || finishWait > 45f;
            if (allDone && finishWait > 1.5f) ShowResults();
        }
    }

    void TogglePause()
    {
        paused = !paused;
        Time.timeScale = paused ? 0f : timeScale;
        root.Q(className: "pause")?.RemoveFromHierarchy();
        if (!paused) return;
        var c = Card("pause");
        L(c, "Pause", "h1");
        B(c, "Lanjut", TogglePause, "primary");
        B(c, "Ulangi", () => { paused = false; StartRun(); });
        B(c, "Pengaturan Suara", () => ShowSettings(null), "secondary");
        B(c, "Menu utama", ShowMenu, "secondary");
    }

    // ---------------------------------------------------------------- hasil
    void ShowResults()
    {
        var keepMode = mode;
        ClearUI();
        SetTimeScale(1f);
        if (player) Fx.Confetti(player.transform.position + Vector3.up * 0.3f, player.transform.position.y);
        var c = Card("results");
        L(c, "Hasil", "h1");
        var sv = new ScrollView(ScrollViewMode.Vertical);
        sv.AddToClassList("scroll");
        c.Add(sv);
        var lines = new List<string>();
        switch (keepMode)
        {
            case Mode.PaceSim:
            {
                float target = player.TotalDistance / PaceMath.SpeedFromPace(simPace);
                lines.Add($"Jarak {player.TotalDistance:0} m @ {PaceMath.FormatPace(simPace)}/km");
                lines.Add($"Waktu: {PaceMath.FormatTime(player.FinishTime)}   (rumus: {PaceMath.FormatTime(target)}, selisih {player.FinishTime - target:+0.00;-0.00} s)");
                AddSplits(lines);
                break;
            }
            case Mode.Training:
            {
                lines.Add($"{Method.name} · {Method.variants[trainVariant].name}{(warmup ? " · + pemanasan/pendinginan" : "")}");
                lines.Add("");
                lines.Add($"{"Bagian",-26} {"Waktu",-9} {"Pace",-7} {"Target",-7} HR rata2");
                for (int i = 0; i < player.segments.Count && i < player.segmentTimes.Count; i++)
                {
                    var s = player.segments[i];
                    if (!s.isWork) continue;
                    float tt = player.segmentTimes[i];
                    lines.Add($"{Trunc(s.label, 26),-26} {PaceMath.FormatTime(tt),-9} {PaceMath.FormatPace(tt / s.distance * 1000f),-7} "
                              + $"{PaceMath.FormatPace(s.pace),-7} {physio.SegmentAvgHR(i):0}");
                }
                lines.Add("");
                lines.Add($"Total {player.TotalDistance / 1000f:0.00} km dalam {PaceMath.FormatTime(player.FinishTime)}");
                break;
            }
            case Mode.Race:
            {
                var order = runners.OrderBy(r => r.finished ? r.FinishTime : 1e9f - r.Motor.distance).ToList();
                float best = order[0].finished ? order[0].FinishTime : 0f;
                lines.Add($"Lomba {player.TotalDistance:0} m");
                lines.Add("");
                foreach (var (r, i) in order.Select((r, i) => (r, i)))
                {
                    var ai = r.GetComponent<AIRunner>();
                    string strat = ai ? ai.strategyName : Strategies[raceStrategy];
                    string time = r.finished ? PaceMath.FormatTime(r.FinishTime) + (i > 0 ? $"  (+{r.FinishTime - best:0.0} s)" : "") : "belum finish";
                    lines.Add($"{i + 1}. {RunnerNames[runners.IndexOf(r)],-10} {strat,-15} {time}");
                }
                lines.Add("");
                lines.Add($"Stamina tersisa: {player.Stamina.value * 100f:0}%");
                AddSplits(lines);
                break;
            }
        }
        AddPhysiology(lines);
        AddCharts(sv);
        L(sv, string.Join("\n", lines), "result-text");
        var row = ButtonRow(c);
        B(row, "Menu", ShowMenu, "secondary");
        B(row, "Atur ulang", () => ShowSetup(keepMode));
        B(row, "Ulangi", () => { mode = keepMode; StartRun(); }, "primary");
    }

    static string Trunc(string s, int n) => s.Length <= n ? s : s.Substring(0, n - 1) + "…";

    void AddPhysiology(List<string> lines)
    {
        if (!physio) return;
        var p = physio;
        lines.Add("");
        lines.Add("DATA JAM LARI (simulasi dari profil)");
        lines.Add($"Detak jantung: rata-rata {p.AvgHR:0} · puncak {p.hrPeak:0} bpm (HRmax {RunnerProfile.HRmax:0})");
        lines.Add($"Laktat puncak: {p.lactatePeak:0.0} mmol/L · akhir {p.lactate:0.0} mmol/L");
        lines.Add($"Kalori: {p.kcal:0} kkal · Beban latihan (TRIMP Banister): {p.trimp:0}");
        lines.Add($"Cadence rata-rata {p.AvgCadence:0} spm · GCT {p.AvgGct:0} ms · osilasi vertikal {p.AvgVo:0.0} cm");
        float total = Mathf.Max(p.zoneTime.Sum(), 0.01f);
        lines.Add("Waktu per zona HR:");
        for (int z = 1; z <= 5; z++)
            lines.Add($"  {Physiology.ZoneNames[z],-18} {PaceMath.FormatTime(p.zoneTime[z]),-9} {p.zoneTime[z] / total * 100f,3:0}%  {new string('█', Mathf.RoundToInt(p.zoneTime[z] / total * 30f))}");
    }

    /// Grafik detak jantung + laktat per waktu dan split tiap 400 m.
    void AddCharts(VisualElement parent)
    {
        if (physio && physio.trace.Count > 2)
        {
            var hr = physio.trace.Select(t => new Vector2(t.x, t.y)).ToList();
            float hrMax = RunnerProfile.HRmax;
            L(parent, $"Detak jantung (bpm) selama {PaceMath.FormatTime(physio.trace[^1].x)} · garis = batas zona Z2–Z5 ({hrMax * 0.6f:0}/{hrMax * 0.7f:0}/{hrMax * 0.8f:0}/{hrMax * 0.9f:0})", "label");
            parent.Add(new LineChart(hr, new Color(1f, 0.32f, 0.32f), RunnerProfile.RestHR, hrMax, false, false,
                (hrMax * 0.6f, new Color(1f, 1f, 1f, 0.15f)), (hrMax * 0.7f, new Color(1f, 1f, 1f, 0.15f)),
                (hrMax * 0.8f, new Color(1f, 1f, 1f, 0.15f)), (hrMax * 0.9f, new Color(1f, 1f, 1f, 0.15f))));
            var lac = physio.trace.Select(t => new Vector2(t.x, t.z)).ToList();
            L(parent, $"Laktat darah (mmol/L) · garis = LT1 2 dan LT2 4 · puncak {physio.lactatePeak:0.0}", "label");
            parent.Add(new LineChart(lac, new Color(1f, 0.8f, 0.2f), 0f, Mathf.Max(6f, physio.lactatePeak * 1.1f), false, false,
                (2f, new Color(1f, 1f, 1f, 0.2f)), (4f, new Color(1f, 1f, 1f, 0.2f))));
        }
        if (player && player.lapTimes.Count > 1)
        {
            var laps = player.lapTimes.Select((t, i) => new Vector2(i + 1, t - (i > 0 ? player.lapTimes[i - 1] : 0f))).ToList();
            float lo = laps.Min(l => l.y), hi = laps.Max(l => l.y);
            L(parent, $"Waktu per 400 m (detik), batang lebih pendek = lebih cepat · tercepat {lo:0.0} s, terlambat {hi:0.0} s", "label");
            parent.Add(new LineChart(laps, new Color(1f, 0.45f, 0.1f), Mathf.Max(0f, lo - 5f), hi + 2f, false, true));
        }
    }

    void AddSplits(List<string> lines)
    {
        if (player.lapTimes.Count == 0) return;
        lines.Add("");
        lines.Add("Split per 400 m:");
        var parts = new List<string>();
        for (int i = 0; i < player.lapTimes.Count; i++)
            parts.Add($"{i + 1}: {PaceMath.FormatTime(player.lapTimes[i] - (i > 0 ? player.lapTimes[i - 1] : 0f))}");
        for (int i = 0; i < parts.Count; i += 4) lines.Add(string.Join("    ", parts.Skip(i).Take(4)));
    }
}
