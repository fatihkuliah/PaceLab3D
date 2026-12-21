using UnityEngine;

/// Rumus Daniels & Gilbert (Oxygen Power, 1979; Daniels' Running Formula): biaya O2 lari dan %VO2max yang bisa
/// dipertahankan selama t menit. VDOT = biaya O2 pace lomba / fraksi tersebut.
public static class Daniels
{
    public static float VO2Cost(float mPerMin) => -4.60f + 0.182258f * mPerMin + 0.000104f * mPerMin * mPerMin;

    public static float FractionMax(float minutes) =>
        0.8f + 0.1894393f * Mathf.Exp(-0.012778f * minutes) + 0.2989558f * Mathf.Exp(-0.1932605f * minutes);

    public static float Vdot(float meters, float seconds)
    {
        float t = seconds / 60f;
        return VO2Cost(meters / t) / FractionMax(t);
    }

    /// Kecepatan (m/s) yang biaya O2-nya = vo2 (invers VO2Cost).
    public static float SpeedAtVO2(float vo2)
    {
        const float a = 0.000104f, b = 0.182258f;
        float c = -(4.60f + vo2);
        return (-b + Mathf.Sqrt(b * b - 4f * a * c)) / (2f * a) / 60f;
    }

    /// Prediksi waktu lomba (detik) untuk VDOT tertentu (bisection; Vdot turun bila waktu naik).
    public static float RaceTime(float meters, float vdot)
    {
        float lo = meters / 12f, hi = meters / 0.8f;
        for (int i = 0; i < 60; i++)
        {
            float m = (lo + hi) / 2f;
            if (Vdot(meters, m) > vdot) lo = m; else hi = m;
        }
        return (lo + hi) / 2f;
    }
}

/// Profil pelari (disimpan di PlayerPrefs) + semua turunan: HRmax, zona HR, VDOT, pace latihan.
public static class RunnerProfile
{
    public static int Age = 22;
    public static float Weight = 65f, RestHR = 60f, FiveK = 1500f;   // detik

    static bool loaded;

    public static void Load()
    {
        if (loaded) return;
        loaded = true;
        Age = PlayerPrefs.GetInt("p_age", Age);
        Weight = PlayerPrefs.GetFloat("p_weight", Weight);
        RestHR = PlayerPrefs.GetFloat("p_rest", RestHR);
        FiveK = PlayerPrefs.GetFloat("p_5k", FiveK);
    }

    public static void Save()
    {
        PlayerPrefs.SetInt("p_age", Age);
        PlayerPrefs.SetFloat("p_weight", Weight);
        PlayerPrefs.SetFloat("p_rest", RestHR);
        PlayerPrefs.SetFloat("p_5k", FiveK);
        PlayerPrefs.Save();
    }

    /// Tanaka, Monahan & Seals (2001): HRmax = 208 - 0,7 x umur.
    public static float HRmax => 208f - 0.7f * Age;
    public static float VDOT => Daniels.Vdot(5000f, FiveK);

    /// Pace (detik/km) pada fraksi VDOT tertentu.
    public static float PaceAt(float fraction) => 1000f / Daniels.SpeedAtVO2(fraction * VDOT);

    // Pace latihan Daniels: E ±59-74% (dipakai 70%), M = prediksi pace maraton, T ±88%, I ±97,5% (≈vVO2max),
    // R = pace lomba 1 mil. Recovery lebih pelan dari E.
    public static float Recovery => PaceAt(0.62f);
    public static float Easy => PaceAt(0.70f);
    public static float Marathon => Daniels.RaceTime(42195f, VDOT) / 42.195f;
    public static float Threshold => PaceAt(0.88f);
    public static float Interval => PaceAt(0.975f);
    public static float VVO2max => PaceAt(1.0f);
    public static float Repetition => Daniels.RaceTime(1609.34f, VDOT) / 1.60934f;
    public static float FiveKPace => FiveK / 5f;
    public const float WalkPace = 800f;   // jalan kaki ±4,5 km/j untuk istirahat aktif

    /// HR steady-state pada pace tertentu: %HRR = %VO2R (Swain & Leutholtz 1997; ACSM).
    public static float HRAtPace(float secPerKm)
    {
        float vo2 = Mathf.Min(Physiology.VO2Demand(1000f / secPerKm), VDOT);
        return RestHR + (HRmax - RestHR) * Mathf.Clamp01((vo2 - 3.5f) / (VDOT - 3.5f));
    }

    /// Batas zona 5 tingkat (%HRmax, default jam Garmin): Z1 50-60, Z2 60-70, Z3 70-80, Z4 80-90, Z5 90-100.
    public static int Zone(float hr)
    {
        float p = hr / HRmax;
        return p < 0.5f ? 0 : Mathf.Min(5, 1 + Mathf.FloorToInt((p - 0.5f) / 0.1f));
    }

    public static string ZoneRange(int z) =>
        $"{Mathf.RoundToInt(HRmax * (0.4f + 0.1f * z))}–{Mathf.RoundToInt(HRmax * (0.5f + 0.1f * z))} bpm";

    public static void SelfTest()
    {
        // 5K 25:00 -> VDOT ±38,3 dan T pace ±5:17/km (tabel Daniels VDOT 38: 5:16/km)
        Debug.Assert(Mathf.Abs(Daniels.Vdot(5000f, 1500f) - 38.3f) < 0.3f, "VDOT 25:00 5K");
        Debug.Assert(Mathf.Abs(Daniels.RaceTime(5000f, Daniels.Vdot(5000f, 1500f)) - 1500f) < 0.5f, "RaceTime invers");
        float v = 200f;
        Debug.Assert(Mathf.Abs(Daniels.SpeedAtVO2(Daniels.VO2Cost(v)) * 60f - v) < 0.01f, "SpeedAtVO2 invers");
    }
}
