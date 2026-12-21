using System.Collections.Generic;
using UnityEngine;

/// Simulasi data "jam lari" untuk satu pelari: VO2, detak jantung, laktat darah, kalori, beban latihan, running dynamics.
/// Rumus bersumber (lihat Notes/TRAINING.md); konstanta waktu respons adalah asumsi model, ditandai di bawah.
[RequireComponent(typeof(RunnerMotor))]
public class Physiology : MonoBehaviour
{
    public float hr, vo2, lactate, kcal, trimp, activeTime;
    public readonly float[] zoneTime = new float[6];
    public float hrPeak, lactatePeak, hrSum, cadSum, gctSum, voSum, samples;
    public readonly List<Vector3> trace = new();         // grafik hasil: (waktu s, HR bpm, laktat mmol/L) tiap 2 s
    float clock, nextTrace;
    public readonly List<Vector2> segHr = new();         // per segment workout: (jumlah HR, jumlah sampel)

    RunnerMotor motor;
    WorkoutRunner workout;
    float drift;

    // Asumsi model (bukan dari sumber spesifik): respons HR naik ±25 s / turun ±50 s,
    // laktat naik ±90 s / dibersihkan ±7 menit, cardiac drift maks 0,4 bpm/menit (total maks 10 bpm).
    const float TauVO2Up = 30f, TauVO2Down = 40f, TauHRUp = 25f, TauHRDown = 50f, TauLacUp = 90f, TauLacDown = 420f;

    void Awake()
    {
        motor = GetComponent<RunnerMotor>();
        workout = GetComponent<WorkoutRunner>();
        ResetState();
    }

    public void ResetState()
    {
        hr = RunnerProfile.RestHR + 20f;              // berdiri, siap lari
        vo2 = 5f;
        lactate = 1.0f;
        kcal = trimp = activeTime = drift = 0f;
        hrPeak = lactatePeak = hrSum = cadSum = gctSum = voSum = samples = 0f;
        System.Array.Clear(zoneTime, 0, zoneTime.Length);
        segHr.Clear();
        trace.Clear();
        clock = nextTrace = 0f;
    }

    /// Kebutuhan O2 (ml/kg/menit) pada kecepatan m/s: Daniels & Gilbert untuk lari, ACSM untuk jalan (0,1 x v + 3,5).
    public static float VO2Demand(float mps)
    {
        float v = mps * 60f;
        if (v < 1f) return 3.5f;
        float walk = 0.1f * v + 3.5f, run = Mathf.Max(Daniels.VO2Cost(v), 3.5f);
        return Mathf.Lerp(walk, run, Mathf.InverseLerp(100f, 130f, v));
    }

    /// Laktat steady-state (mmol/L) vs fraksi VO2max; dikalibrasi ke ±1 istirahat, 2 di ±73% (LT1), 4 di 88% (LT2/T pace), 8 di 100%.
    public static float LactateSteady(float fraction) => Mathf.Min(0.9f + 0.00716f * Mathf.Exp(6.9f * fraction), 22f);

    static float Approach(float x, float target, float dt, float tauUp, float tauDown) =>
        x + (target - x) * (1f - Mathf.Exp(-dt / (target > x ? tauUp : tauDown)));

    void Update()
    {
        float dt = Time.deltaTime;
        if (dt <= 0f) return;
        float vmax = RunnerProfile.VDOT, hrMax = RunnerProfile.HRmax, rest = RunnerProfile.RestHR;
        float demand = VO2Demand(motor.speed);
        float fDemand = demand / vmax;

        vo2 = Approach(vo2, Mathf.Min(demand, vmax), dt, TauVO2Up, TauVO2Down);
        // cardiac drift: naik pelan saat lari > 60% VO2max lama, turun saat santai
        drift = Mathf.Clamp(drift + (fDemand > 0.6f ? fDemand - 0.6f : -1f) * dt / 60f, 0f, 10f);   // bpm per menit
        float hrTarget = fDemand >= 1f ? hrMax
            : rest + (hrMax - rest) * Mathf.Clamp01((vo2 - 3.5f) / (vmax - 3.5f)) + drift;
        hr = Approach(hr, Mathf.Min(hrTarget, hrMax), dt, TauHRUp, TauHRDown);
        lactate = Approach(lactate, LactateSteady(fDemand), dt, TauLacUp, TauLacDown);

        kcal += vo2 * RunnerProfile.Weight / 1000f * 5f * dt / 60f;              // ±5 kkal per liter O2
        float hrr = Mathf.Clamp01((hr - rest) / (hrMax - rest));
        trimp += dt / 60f * hrr * 0.64f * Mathf.Exp(1.92f * hrr);                 // TRIMP Banister (pria)
        zoneTime[RunnerProfile.Zone(hr)] += dt;
        hrPeak = Mathf.Max(hrPeak, hr);
        lactatePeak = Mathf.Max(lactatePeak, lactate);
        clock += dt;
        if (clock >= nextTrace) { trace.Add(new Vector3(clock, hr, lactate)); nextTrace += 2f; }

        if (motor.speed > 0.5f)
        {
            activeTime += dt;
            samples += dt;
            hrSum += hr * dt;
            cadSum += motor.Cadence * dt;
            gctSum += GroundContactMs * dt;
            voSum += VerticalOscCm * dt;
        }
        if (workout && workout.running)
        {
            while (segHr.Count <= workout.index) segHr.Add(Vector2.zero);
            segHr[workout.index] += new Vector2(hr * dt, dt);
        }
    }

    // ---- running dynamics, dari animasi SK_Runner_Anim (kontak & osilasi per clip, interpolasi per kecepatan)
    static readonly float[] DynSpeed = { 1.8f, 2.78f, 4.0f, 6.5f };
    static readonly float[] DynGct = { 330f, 278f, 205f, 122f };
    static readonly float[] DynVo = { 4.7f, 5.2f, 5.2f, 6.5f };

    static float Interp(float[] ys, float v)
    {
        if (v <= DynSpeed[0]) return ys[0] + (ys[1] - ys[0]) / (DynSpeed[1] - DynSpeed[0]) * (v - DynSpeed[0]);
        for (int i = 1; i < DynSpeed.Length; i++)
            if (v <= DynSpeed[i]) return Mathf.Lerp(ys[i - 1], ys[i], Mathf.InverseLerp(DynSpeed[i - 1], DynSpeed[i], v));
        return ys[^1];
    }

    public bool Running => motor.speed > 1.7f;
    public float GroundContactMs => Running ? Mathf.Clamp(Interp(DynGct, motor.speed), 110f, 360f) : 0f;
    public float VerticalOscCm => Running ? Mathf.Clamp(Interp(DynVo, motor.speed), 4f, 10f) : 0f;
    public float VerticalRatio => Running && motor.Stride > 0.1f ? VerticalOscCm / (motor.Stride * 100f) * 100f : 0f;
    public float VO2Fraction => vo2 / RunnerProfile.VDOT;
    public int Zone => RunnerProfile.Zone(hr);
    public float AvgHR => samples > 0f ? hrSum / samples : 0f;
    public float AvgCadence => samples > 0f ? cadSum / samples : 0f;
    public float AvgGct => samples > 0f ? gctSum / samples : 0f;
    public float AvgVo => samples > 0f ? voSum / samples : 0f;
    public float SegmentAvgHR(int i) => i < segHr.Count && segHr[i].y > 0f ? segHr[i].x / segHr[i].y : 0f;

    public string LactateStatus => lactate < 2f ? "di bawah LT1 (aerobik ringan)"
        : lactate < 4f ? "antara LT1–LT2 (tempo/threshold)" : "di atas LT2 (akumulasi laktat)";

    public static readonly string[] ZoneNames = { "Istirahat", "Z1 Pemulihan", "Z2 Aerobik dasar", "Z3 Tempo", "Z4 Ambang", "Z5 Maksimal" };
}
