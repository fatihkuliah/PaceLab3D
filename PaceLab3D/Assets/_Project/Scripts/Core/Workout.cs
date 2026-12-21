using System;
using System.Collections.Generic;
using UnityEngine;

/// Satu bagian latihan: jarak tertentu pada pace tertentu (PLAN §6.4).
[Serializable]
public struct WorkoutSegment
{
    public string label;
    public float distance;   // m
    public float pace;       // detik/km (0 = berhenti)
    public bool isWork;

    public WorkoutSegment(string label, float distance, float pace, bool isWork)
    {
        this.label = label; this.distance = distance; this.pace = pace; this.isWork = isWork;
    }
}

/// Menjalankan daftar segment berurutan pada RunnerMotor, mencatat waktu per segment & per putaran.
[RequireComponent(typeof(RunnerMotor))]
public class WorkoutRunner : MonoBehaviour
{
    public readonly List<WorkoutSegment> segments = new();
    public readonly List<float> segmentTimes = new();
    public readonly List<float> lapTimes = new();     // waktu kumulatif tiap kelipatan 400 m
    public float elapsed;
    public int index;
    public bool running, finished;
    public float paceAdjust;                           // detik/km, diubah pemain saat berlari
    public bool kick;                                  // sprint akhir (pemain)

    public RunnerMotor Motor { get; private set; }
    public Stamina Stamina { get; private set; }
    public float TotalDistance { get; private set; }
    public float SegmentStart { get; private set; }
    public float SegmentElapsed => elapsed - segStartTime;
    public WorkoutSegment Current => segments[Mathf.Clamp(index, 0, segments.Count - 1)];
    public float FinishTime { get; private set; }
    public event Action<int> SegmentChanged;

    float segStartTime;

    void Awake() { Motor = GetComponent<RunnerMotor>(); Stamina = GetComponent<Stamina>(); }

    public void Begin(IEnumerable<WorkoutSegment> segs, bool flyingStart)
    {
        segments.Clear(); segments.AddRange(segs);
        segmentTimes.Clear(); lapTimes.Clear();
        TotalDistance = 0f;
        foreach (var s in segments) TotalDistance += s.distance;
        elapsed = 0f; index = 0; segStartTime = 0f; SegmentStart = 0f; paceAdjust = 0f; kick = false;
        finished = false; running = true;
        Motor.distance = 0f;
        Motor.targetSpeed = TargetSpeed();
        if (flyingStart) Motor.speed = Motor.targetSpeed;
        SegmentChanged?.Invoke(0);
    }

    public float TargetSpeed()
    {
        var seg = Current;
        if (seg.pace <= 0f) return 0f;
        float v = PaceMath.SpeedFromPace(Mathf.Max(seg.pace + paceAdjust, 120f));
        if (kick) v = Mathf.Max(v * 1.18f, v + 0.9f);
        return Stamina ? Stamina.Limit(v) : v;
    }

    void Update()
    {
        if (!running) return;
        float dt = Time.deltaTime;
        elapsed += dt;
        float d = Motor.distance, v = Mathf.Max(Motor.speed, 0.01f);
        // waktu tepat saat melewati kelipatan 400 m (interpolasi di dalam frame)
        while (d >= (lapTimes.Count + 1) * TrackPath.LapLength && (lapTimes.Count + 1) * TrackPath.LapLength <= TotalDistance + 0.01f)
            lapTimes.Add(elapsed - (d - (lapTimes.Count + 1) * TrackPath.LapLength) / v);
        while (running && d >= SegmentStart + Current.distance)
        {
            float t = elapsed - (d - (SegmentStart + Current.distance)) / v;
            segmentTimes.Add(t - segStartTime);
            SegmentStart += Current.distance; segStartTime = t;
            if (++index >= segments.Count)
            {
                running = false; finished = true; FinishTime = t;
                Motor.targetSpeed = 0f;
                SegmentChanged?.Invoke(-1);
                return;
            }
            SegmentChanged?.Invoke(index);
        }
        Motor.targetSpeed = TargetSpeed();
    }
}
