using UnityEngine;

/// Semua rumus lari (PLAN §4). Pace dalam detik per km, kecepatan m/s, cadence langkah/menit, langkah meter.
public static class PaceMath
{
    public static float SpeedFromPace(float secPerKm) => 1000f / Mathf.Max(secPerKm, 1f);
    public static float PaceFromSpeed(float mps) => 1000f / Mathf.Max(mps, 0.01f);
    public static float Speed(float cadence, float stride) => cadence / 60f * stride;
    public static float Stride(float speed, float cadence) => speed / Mathf.Max(cadence / 60f, 0.01f);
    public static float Cadence(float speed, float stride) => speed / Mathf.Max(stride, 0.01f) * 60f;

    // Tabel default mode Auto (pelari rekreasi; verifikasi ke jurnal sebelum masuk PPT).
    // > 9:16/km (< 1,8 m/s) = jalan kaki: cadence turun ke ±112 spm di 1,4 m/s (cocok klip Walk/SlowJog)
    static readonly float[] TabPace = { 714f, 625f, 556f, 480f, 360f, 300f, 240f, 180f };
    static readonly float[] TabCadence = { 112f, 128f, 160f, 160f, 168f, 172f, 178f, 190f };

    public static float DefaultCadence(float secPerKm)
    {
        if (secPerKm >= TabPace[0]) return TabCadence[0];
        for (int i = 1; i < TabPace.Length; i++)
            if (secPerKm >= TabPace[i])
                return Mathf.Lerp(TabCadence[i - 1], TabCadence[i], Mathf.InverseLerp(TabPace[i - 1], TabPace[i], secPerKm));
        return Mathf.Min(TabCadence[^1] + (TabPace[^1] - secPerKm) * 0.2f, 215f);
    }

    public static float DefaultStride(float speed) => Stride(speed, DefaultCadence(PaceFromSpeed(speed)));

    /// Kecepatan yang langkah default-nya sama dengan `stride` (untuk memilih "gaya" animasi dari panjang langkah).
    public static float SpeedForStride(float stride)
    {
        float lo = 0.3f, hi = 10f;
        for (int i = 0; i < 30; i++)
        {
            float m = (lo + hi) / 2f;
            if (DefaultStride(m) < stride) lo = m; else hi = m;
        }
        return (lo + hi) / 2f;
    }

    public static string FormatPace(float secPerKm)
    {
        if (secPerKm <= 0f || secPerKm > 3600f) return "--:--";
        int s = Mathf.RoundToInt(secPerKm);
        return $"{s / 60}:{s % 60:00}";
    }

    public static string FormatTime(float seconds)
    {
        if (seconds < 0f) seconds = 0f;
        int tenths = Mathf.FloorToInt(seconds * 10f);
        int t = tenths / 10, h = t / 3600, m = t / 60 % 60, s = t % 60;
        return h > 0 ? $"{h}:{m:00}:{s:00}" : $"{m}:{s:00}.{tenths % 10}";
    }

    /// Feedback edukasi (aturan praktis, PLAN §4).
    public static string Feedback(float cadence, float stride, float speed, out bool ok, float bodyHeight = 1.75f)
    {
        ok = false;
        if (speed < 1.75f) { ok = true; return "Pace jalan kaki: cadence rendah itu normal saat berjalan."; }
        if (cadence < 160f) return "Cadence rendah (< 160 spm): cenderung overstriding, beban lutut naik.";
        if (speed < 3.4f && stride > 0.9f * bodyHeight) return "Langkah terlalu panjang untuk pace pelan.";
        if (cadence > 200f && speed < 3f) return "Cadence sangat tinggi untuk pace pelan: langkah terlalu pendek.";
        ok = true;
        return "Kombinasi wajar.";
    }

    /// Cek cepat rumus (dipanggil dari editor / TrackSceneBuilder).
    public static void SelfTest()
    {
        Debug.Assert(Mathf.Abs(SpeedFromPace(300f) - 3.3333f) < 1e-3f, "5:00/km harus 3,333 m/s");
        Debug.Assert(Mathf.Abs(400f / SpeedFromPace(240f) - 96f) < 1e-3f, "4:00/km -> 400 m = 96 s");
        Debug.Assert(Mathf.Abs(Stride(Speed(180f, 1.2f), 180f) - 1.2f) < 1e-4f, "stride <-> speed");
        Debug.Assert(Mathf.Abs(DefaultCadence(270f) - 175f) < 1e-3f, "interpolasi tabel");
        Debug.Assert(Mathf.Abs(DefaultStride(SpeedForStride(1.3f)) - 1.3f) < 1e-3f, "SpeedForStride invers");
        Debug.Assert(FormatPace(245.4f) == "4:05" && FormatTime(96f) == "1:36.0", "format");
        Debug.Assert(Mathf.Abs(TrackPath.LapLength - 400f) < 0.01f, "lane 1 harus 400 m");
    }
}
