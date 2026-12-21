using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

/// Pengendali aplikasi: menu, 4 mode (Form Visualizer, Pace Simulator, Interval, Race Strategy), HUD, pause, hasil.
/// UI dibangun lewat kode (UI Toolkit) dengan gaya dari PaceLab.uss.
public class PaceLabApp : MonoBehaviour
{
    public enum Mode { None, Form, PaceSim, Interval, Race }

    [Header("Referensi (diisi TrackSceneBuilder)")]
    public GameObject runnerPrefab;
    public GameObject conePrefab;
    public CameraRig cameraRig;
    public UIDocument document;
    public StyleSheet styleSheet;
    public TextMesh scoreboardText;

    static readonly Color[] ShirtColors =
        { new(0.56f, 0.52f, 0.44f), new(0.12f, 0.30f, 0.72f), new(0.72f, 0.16f, 0.16f), new(0.16f, 0.55f, 0.28f) };
    static readonly string[] RunnerNames = { "Kamu", "Rafi (AI)", "Dina (AI)", "Bayu (AI)" };
    static readonly float[] SimDistances = { 400f, 800f, 1000f, 1600f, 5000f };
    static readonly float[] RaceDistances = { 1600f, 3000f, 5000f };
    static readonly string[] Strategies = { "Even split", "Negative split", "Fast start", "Sit & kick" };

    // pengaturan (bertahan selama sesi)
    float simPace = 300f, workPace = 240f, recPace = 420f, racePace = 270f;
    float formPace = 300f, formCadence = 172f, formStride = 1.16f, comparePace = 420f;
    int simDist = 0, reps = 6, workDist = 1, recDist = 1, raceDist = 0, raceStrategy = 0, aiCount = 3, formLock = 0;
    bool formAuto = true, formCompare;
    float timeScale = 1f;
    static readonly float[] WorkDistances = { 200f, 400f, 800f, 1000f };
    static readonly float[] RecDistances = { 100f, 200f, 400f };

    Mode mode;
    bool paused;
    float finishWait;
    readonly List<WorkoutRunner> runners = new();
    readonly List<GameObject> spawned = new();
    WorkoutRunner player;

    VisualElement root, hud, hudRight, progressFill, staminaFill, staminaRow;
    Label hudPhase, hudMain, hudSub, hudBoard, hint, formData, formFeedback;
    Slider sPace, sCad, sStride;

    // ---------------------------------------------------------------- siklus hidup
    void OnEnable()
    {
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
            if (kb.escapeKey.wasPressedThisFrame && (mode is Mode.PaceSim or Mode.Interval or Mode.Race) && player) TogglePause();
            if (kb.cKey.wasPressedThisFrame && mode != Mode.None && !paused) cameraRig.Cycle();
            if (mode == Mode.Race && player && player.running && !paused)
            {
                if (kb.upArrowKey.wasPressedThisFrame || kb.wKey.wasPressedThisFrame) player.paceAdjust -= 5f;
                if (kb.downArrowKey.wasPressedThisFrame || kb.sKey.wasPressedThisFrame) player.paceAdjust += 5f;
                if (kb.spaceKey.wasPressedThisFrame) player.kick = true;
            }
        }
        if (mode == Mode.Race)
            foreach (var r in runners) if (r.running) AIRunner.Traffic(r.Motor, 60f);
        UpdateHud();
        if (scoreboardText) scoreboardText.text = player && mode is Mode.PaceSim or Mode.Interval or Mode.Race
            ? PaceMath.FormatTime(player.finished ? player.FinishTime : player.elapsed) : "PACELAB 3D";
    }

    // ---------------------------------------------------------------- UI helper
    VisualElement Card(string extraClass)
    {
        var c = new VisualElement();
        c.AddToClassList("card");
        if (extraClass != null) c.AddToClassList(extraClass);
        root.Add(c);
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
        var d = new DropdownField(choices.ToList(), index);
        d.AddToClassList("row-slider");
        d.RegisterValueChangedCallback(_ => onChange(d.index));
        row.Add(d);
        parent.Add(row);
        return d;
    }

    static string Pace(float v) => PaceMath.FormatPace(v) + " /km";
    static string Meters(float v) => $"{v:0} m";

    VisualElement ButtonRow(VisualElement parent)
    {
        var r = new VisualElement();
        r.AddToClassList("btn-row");
        parent.Add(r);
        return r;
    }

    void ClearUI()
    {
        root.Clear();
        hud = null;
        formData = null;
    }

    // ---------------------------------------------------------------- dunia
    WorkoutRunner Spawn(int index, float s, float lateral, bool stamina, bool ai)
    {
        var go = Instantiate(runnerPrefab);
        go.name = "Runner_" + RunnerNames[index];
        var m = go.AddComponent<RunnerMotor>();
        if (stamina) go.AddComponent<Stamina>();
        var w = go.AddComponent<WorkoutRunner>();
        if (ai) go.AddComponent<AIRunner>();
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
        player = null;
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
        B(c, "Interval Training", () => ShowSetup(Mode.Interval));
        B(c, "Race Strategy vs AI", () => ShowSetup(Mode.Race));
        B(c, "Keluar", () =>
        {
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }, "secondary");
        L(c, "Final Project Permodelan 3D · Unity 6 + Blender", "credits");
    }

    // ---------------------------------------------------------------- setup per mode
    void ShowSetup(Mode m)
    {
        ClearUI();
        mode = m;
        if (m == Mode.Form) { ShowForm(); return; }
        var c = Card("setup");
        switch (m)
        {
            case Mode.PaceSim:
                L(c, "Pace Simulator", "h1");
                L(c, "Pelari berlari dengan pace tetap. Start melayang: langsung di pace target, jadi waktunya bisa dicek dengan rumus.", "note");
                S(c, "Pace", 150f, 540f, simPace, Pace, v => simPace = Mathf.Round(v));
                D(c, "Jarak", SimDistances.Select(d => Meters(d)).ToArray(), simDist, i => simDist = i);
                break;
            case Mode.Interval:
                L(c, "Interval Training", "h1");
                L(c, "Contoh: 6 × 400 m @ 4:00/km, recovery 200 m jog @ 7:00/km. Cone menandai titik ganti fase.", "note");
                Slider sReps = null, sWork = null, sRec = null;
                DropdownField dWork = null, dRec = null;
                D(c, "Preset", new[] { "Custom", "8 × 200 m", "6 × 400 m", "5 × 1000 m", "4 × 800 m" }, 0, i =>
                {
                    if (i == 0) return;
                    (reps, workDist, workPace, recDist) = i switch
                    {
                        1 => (8, 0, 225f, 1), 2 => (6, 1, 240f, 1), 3 => (5, 3, 265f, 2), _ => (4, 2, 250f, 2)
                    };
                    SetSlider(sReps, reps, v => $"{v:0}×");
                    SetSlider(sWork, workPace, Pace);
                    dWork.index = workDist;
                    dRec.index = recDist;
                });
                sReps = S(c, "Repetisi", 1f, 12f, reps, v => $"{v:0}×", v => reps = Mathf.RoundToInt(v));
                dWork = D(c, "Jarak kerja", WorkDistances.Select(d => Meters(d)).ToArray(), workDist, i => workDist = i);
                sWork = S(c, "Pace kerja", 150f, 420f, workPace, Pace, v => workPace = Mathf.Round(v));
                dRec = D(c, "Jarak recovery", RecDistances.Select(d => Meters(d)).ToArray(), recDist, i => recDist = i);
                sRec = S(c, "Pace recovery", 300f, 900f, recPace, Pace, v => recPace = Mathf.Round(v));
                break;
            case Mode.Race:
                L(c, "Race Strategy vs AI", "h1");
                L(c, "Atur strategi pace. Lari di atas ambang menguras stamina; kalau habis, pace turun paksa. Saat lomba: ↑/↓ ubah pace ±5 s/km, Spasi = sprint akhir.", "note");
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

    // ---------------------------------------------------------------- Form Visualizer
    void ShowForm()
    {
        ClearWorld();
        var main = Spawn(0, TrackPath.LapLength - 30f, 0f, false, false);
        main.Motor.frozen = true;
        cameraRig.target = main.transform;
        cameraRig.mode = CameraRig.Mode.Side;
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
        foreach (var t in new[] { 0.25f, 0.5f, 1f }) B(slow, $"{t}×", () => SetTimeScale(t), "small");
        L(c, "Kamera (atau tekan C)", "label");
        var cams = ButtonRow(c);
        B(cams, "Samping", () => cameraRig.mode = CameraRig.Mode.Side, "small");
        B(cams, "Depan", () => cameraRig.mode = CameraRig.Mode.Front, "small");
        B(cams, "Belakang", () => cameraRig.mode = CameraRig.Mode.Follow, "small");
        B(cams, "Orbit", () => cameraRig.mode = CameraRig.Mode.Orbit, "small");
        B(c, "Kembali ke menu", ShowMenu, "secondary");
        ApplyForm();
    }

    void AddCompareRunner()
    {
        if (runners.Count > 1) return;
        var w = Spawn(1, runners[0].Motor.startS, TrackPath.LaneOffset(2), false, false);
        w.Motor.frozen = true;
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
        switch (mode)
        {
            case Mode.PaceSim:
            {
                float d = SimDistances[simDist];
                player = Spawn(0, TrackPath.StartFor(d), 0f, false, false);
                player.Begin(new[] { new WorkoutSegment("Total", d, simPace, true) }, true);
                break;
            }
            case Mode.Interval:
            {
                var segs = new List<WorkoutSegment>();
                for (int i = 1; i <= reps; i++)
                {
                    segs.Add(new WorkoutSegment($"Rep {i}", WorkDistances[workDist], workPace, true));
                    if (i < reps) segs.Add(new WorkoutSegment($"Recovery {i}", RecDistances[recDist], recPace, false));
                }
                player = Spawn(0, 0f, 0f, false, false);
                player.Motor.acceleration = 1.5f;
                player.Begin(segs, false);
                float acc = 0f;
                var marks = new List<float>();
                foreach (var s in segs) { if (s.isWork) { marks.Add(acc); marks.Add(acc + s.distance); } acc += s.distance; }
                PlaceCones(marks);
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
                    var w = Spawn(i, start, TrackPath.LaneOffset(i + 1), true, ai);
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
        staminaRow = new VisualElement();
        L(staminaRow, "Stamina", "label");
        var sbar = new VisualElement();
        sbar.AddToClassList("bar");
        staminaFill = new VisualElement();
        staminaFill.AddToClassList("bar-fill");
        staminaFill.AddToClassList("stamina");
        sbar.Add(staminaFill);
        staminaRow.Add(sbar);
        hud.Add(staminaRow);
        staminaRow.style.display = mode == Mode.Race ? DisplayStyle.Flex : DisplayStyle.None;
        if (mode != Mode.Race)
        {
            L(hud, "Kecepatan waktu", "label");
            var ts = ButtonRow(hud);
            foreach (var t in new[] { 1f, 2f, 4f, 10f }) B(ts, $"{t}×", () => SetTimeScale(t), "small");
        }
        hudRight = Card("hud-right");
        hudBoard = L(hudRight, "", "hud-text");
        hudRight.style.display = mode == Mode.Race ? DisplayStyle.Flex : DisplayStyle.None;
        hint = L(root, "", "hint");
    }

    void UpdateHud()
    {
        if (hud == null || !player) return;
        var m = player.Motor;
        float t = player.finished ? player.FinishTime : player.elapsed;
        string lap = $"Putaran {Mathf.Min(Mathf.FloorToInt(m.distance / TrackPath.LapLength) + 1, Mathf.CeilToInt(player.TotalDistance / TrackPath.LapLength))}";
        string last = player.lapTimes.Count > 0
            ? $"   ·   Split terakhir {PaceMath.FormatTime(player.lapTimes[^1] - (player.lapTimes.Count > 1 ? player.lapTimes[^2] : 0f))}" : "";
        hint.text = $"Kamera: {CameraRig.ModeNames[(int)cameraRig.mode]}  [C]   ·   Pause [Esc]" + (mode == Mode.Race ? "   ·   Pace [↑/↓]   ·   Sprint [Spasi]" : "");

        switch (mode)
        {
            case Mode.PaceSim:
                hudPhase.text = $"PACE SIMULATOR · target {PaceMath.FormatPace(simPace)}/km";
                hudMain.text = PaceMath.FormatTime(t);
                hudSub.text = $"{Mathf.Min(m.distance, player.TotalDistance):0} / {player.TotalDistance:0} m   ·   {Pace(m.Pace)}\n{lap}{last}\n"
                              + $"Target finish {PaceMath.FormatTime(player.TotalDistance / PaceMath.SpeedFromPace(simPace))}";
                progressFill.style.width = Length.Percent(100f * Mathf.Clamp01(m.distance / player.TotalDistance));
                break;
            case Mode.Interval:
            {
                var seg = player.Current;
                int rep = player.segments.Take(player.index + 1).Count(s => s.isWork);
                float segDone = Mathf.Clamp(m.distance - player.SegmentStart, 0f, seg.distance);
                hudPhase.text = player.finished ? "SELESAI" : seg.isWork ? $"WORK · Rep {rep}/{reps}" : $"RECOVERY · setelah rep {rep}";
                hudPhase.EnableInClassList("work", seg.isWork && !player.finished);
                hudPhase.EnableInClassList("recovery", !seg.isWork && !player.finished);
                hudMain.text = player.finished ? PaceMath.FormatTime(t) : $"{seg.distance - segDone:0} m";
                hudSub.text = $"Fase {PaceMath.FormatTime(player.SegmentElapsed)}   ·   target {PaceMath.FormatPace(seg.pace)}/km   ·   sekarang {Pace(m.Pace)}\n"
                              + $"Total {PaceMath.FormatTime(t)}   ·   {m.distance:0} / {player.TotalDistance:0} m";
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
        var existing = root.Q(className: "pause");
        existing?.RemoveFromHierarchy();
        if (!paused) return;
        var c = Card("pause");
        L(c, "Pause", "h1");
        B(c, "Lanjut", TogglePause, "primary");
        B(c, "Ulangi", () => { paused = false; StartRun(); });
        B(c, "Menu utama", ShowMenu, "secondary");
    }

    // ---------------------------------------------------------------- hasil
    void ShowResults()
    {
        var keepMode = mode;
        ClearUI();
        SetTimeScale(1f);
        var c = Card("results");
        L(c, "Hasil", "h1");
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
            case Mode.Interval:
            {
                lines.Add($"{reps} × {WorkDistances[workDist]:0} m @ {PaceMath.FormatPace(workPace)}/km, recovery {RecDistances[recDist]:0} m");
                lines.Add("");
                lines.Add("Rep    Waktu      Pace rata-rata");
                for (int i = 0, rep = 0; i < player.segments.Count && i < player.segmentTimes.Count; i++)
                {
                    if (!player.segments[i].isWork) continue;
                    float tt = player.segmentTimes[i];
                    lines.Add($"{++rep,-6} {PaceMath.FormatTime(tt),-10} {PaceMath.FormatPace(tt / player.segments[i].distance * 1000f)}/km");
                }
                lines.Add("");
                lines.Add($"Total waktu {PaceMath.FormatTime(player.FinishTime)}  (rep pertama lebih lambat karena start dari diam)");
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
        L(c, string.Join("\n", lines), "result-text");
        var row = ButtonRow(c);
        B(row, "Menu", ShowMenu, "secondary");
        B(row, "Atur ulang", () => ShowSetup(keepMode));
        B(row, "Ulangi", () => { mode = keepMode; StartRun(); }, "primary");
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
