using UnityEngine;

/// Pola aktivasi otot tungkai saat lari (relatif 0..1, bentuk kualitatif dari literatur EMG, bukan amplitudo terukur).
/// Kunci dalam "waktu event": 0..1 = stance (0 = mendarat, 1 = toe-off), 1..2 = ayun (2 = mendarat lagi),
/// lalu dipetakan ke fase siklus sesuai duty factor gaya lari saat ini. Sumber: Notes/BIOMEKANIKA.md.
public static class Muscles
{
    public struct Muscle
    {
        public string name, role;
        public Color color;
        public Vector2[] keys;   // (waktu event, aktivasi)
    }

    static Vector2 K(float x, float a) => new(x, a);

    public static readonly Muscle[] All =
    {
        new() { name = "Gluteus maximus", color = new Color(0.95f, 0.35f, 0.30f),
                role = "Menahan badan agar tidak terlipat ke depan saat mendarat, mengerem kaki ayun, ekstensi pinggul di awal tumpu",
                keys = new[] { K(0f, 1f), K(0.3f, 0.7f), K(0.6f, 0.15f), K(1f, 0.05f), K(1.6f, 0.05f), K(1.8f, 0.6f), K(1.95f, 0.95f) } },
        new() { name = "Gluteus medius", color = new Color(1f, 0.55f, 0.25f),
                role = "Menjaga panggul tetap rata (menahan pelvic drop) dan lutut tidak masuk ke dalam",
                keys = new[] { K(0f, 0.85f), K(0.25f, 1f), K(0.6f, 0.3f), K(1f, 0.05f), K(1.75f, 0.05f), K(1.9f, 0.5f) } },
        new() { name = "Quadriceps (vasti)", color = new Color(0.95f, 0.8f, 0.25f),
                role = "Meredam benturan & menopang berat badan (lutut menekuk terkontrol) di awal tumpu",
                keys = new[] { K(0f, 0.9f), K(0.3f, 1f), K(0.6f, 0.3f), K(1f, 0.05f), K(1.8f, 0.05f), K(1.95f, 0.6f) } },
        new() { name = "Betis (gastrocnemius & soleus)", color = new Color(0.35f, 0.8f, 0.4f),
                role = "Penyumbang dorongan (propulsi) terbesar & penopang di tumpu; pegas tendon Achilles",
                keys = new[] { K(0f, 0.7f), K(0.4f, 1f), K(0.8f, 0.6f), K(1f, 0.1f), K(1.1f, 0f), K(1.85f, 0f), K(1.95f, 0.4f) } },
        new() { name = "Fleksor pinggul (iliopsoas, rectus femoris)", color = new Color(0.3f, 0.7f, 0.95f),
                role = "Mengayunkan paha ke depan setelah toe-off (knee drive)",
                keys = new[] { K(0f, 0.1f), K(0.7f, 0.2f), K(1f, 0.7f), K(1.15f, 1f), K(1.35f, 0.6f), K(1.6f, 0.1f), K(1.9f, 0.05f) } },
        new() { name = "Hamstring", color = new Color(0.6f, 0.45f, 0.95f),
                role = "Mengerem tungkai bawah di akhir ayun (sebelum mendarat) & membantu ekstensi pinggul",
                keys = new[] { K(0f, 0.6f), K(0.3f, 0.3f), K(0.6f, 0.05f), K(1.4f, 0.2f), K(1.7f, 0.9f), K(1.9f, 1f) } },
        new() { name = "Tibialis anterior", color = new Color(0.8f, 0.8f, 0.85f),
                role = "Mengangkat ujung kaki saat ayun (tidak tersandung) & mengontrol telapak saat mendarat",
                keys = new[] { K(0f, 0.7f), K(0.2f, 0.2f), K(0.6f, 0.05f), K(1f, 0.2f), K(1.15f, 0.8f), K(1.4f, 0.6f), K(1.8f, 0.4f), K(1.97f, 0.6f) } },
    };

    /// Waktu event (0..2) dari fase siklus kaki (0..1) dan duty factor.
    public static float EventTime(float phase, float duty) =>
        phase < duty ? phase / duty : 1f + (phase - duty) / (1f - duty);

    public static float Activation(Muscle m, float eventTime)
    {
        var k = m.keys;
        for (int i = 0; i < k.Length; i++)
        {
            var a = i == 0 ? k[^1] - new Vector2(2f, 0f) : k[i - 1];
            if (eventTime <= k[i].x) return Mathf.Lerp(a.y, k[i].y, Mathf.InverseLerp(a.x, k[i].x, eventTime));
        }
        var b = k[0] + new Vector2(2f, 0f);
        return Mathf.Lerp(k[^1].y, b.y, Mathf.InverseLerp(k[^1].x, b.x, eventTime));
    }

    public static string PhaseName(float eventTime) => eventTime switch
    {
        < 0.15f => "Kontak awal / loading",
        < 0.5f => "Tumpu tengah (midstance)",
        < 1f => "Dorong (propulsi → toe-off)",
        < 1.35f => "Ayun awal",
        < 1.7f => "Ayun tengah",
        _ => "Ayun akhir (siap mendarat)",
    };

    public static void SelfTest()
    {
        foreach (var m in All)
        {
            Debug.Assert(Mathf.Abs(Activation(m, 0f) - Activation(m, 2f - 1e-5f)) < 0.02f, m.name + " periodik");
            for (float x = 0f; x < 2f; x += 0.05f)
                Debug.Assert(Activation(m, x) is >= 0f and <= 1f, m.name);
        }
        Debug.Assert(Mathf.Abs(EventTime(0.2f, 0.4f) - 0.5f) < 1e-5f && Mathf.Abs(EventTime(0.7f, 0.4f) - 1.5f) < 1e-5f, "EventTime");
    }
}
