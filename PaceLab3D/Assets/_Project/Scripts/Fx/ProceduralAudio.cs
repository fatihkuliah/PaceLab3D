using UnityEngine;

/// Efek suara yang disintesis dari rumus saat runtime (procedural audio): tidak ada file audio pihak ketiga,
/// jadi bebas lisensi. Klip dibuat sekali lalu dipakai ulang.
public static class ProceduralAudio
{
    const int Rate = 44100;
    static AudioClip footstep, crowd, whistle;

    /// Langkah di tartan: dentum rendah (±90 Hz, tumit/sol) + desis pendek (gesekan), meluruh ±40 ms.
    public static AudioClip Footstep
    {
        get
        {
            if (!footstep)
            {
                var rnd = new System.Random(7);
                float lp = 0f;
                footstep = Make("Footstep", 0.12f, t =>
                {
                    lp += 0.35f * ((float)rnd.NextDouble() * 2f - 1f - lp);       // noise low-pass: "tep" teredam, bukan klik
                    return Mathf.Exp(-t * 60f) * (0.55f * Mathf.Sin(2f * Mathf.PI * 90f * t) + 0.9f * lp);
                });
            }
            return footstep;
        }
    }

    /// Riuh penonton: noise yang disaring dua kali + amplitudo naik-turun pelan. Ujung klip di-crossfade ke awal supaya loop mulus.
    public static AudioClip Crowd
    {
        get
        {
            if (!crowd)
            {
                const float len = 6f, fade = 0.5f;
                int n = (int)(len * Rate), nf = (int)(fade * Rate);
                var rnd = new System.Random(11);
                var d = new float[n + nf];
                float a = 0f, b = 0f;
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate;
                    a += 0.08f * ((float)rnd.NextDouble() * 2f - 1f - a);
                    b += 0.25f * (a - b);
                    d[i] = b * 2.2f * (0.75f + 0.25f * Mathf.Sin(2f * Mathf.PI * t / len * 2f) * Mathf.Sin(2f * Mathf.PI * t / len * 3f));
                }
                for (int i = 0; i < nf; i++) d[i] = Mathf.Lerp(d[n + i], d[i], i / (float)nf);
                crowd = AudioClip.Create("Crowd", n, 1, Rate, false);
                crowd.SetData(d[..n], 0);
            }
            return crowd;
        }
    }

    /// Peluit start (pea whistle): nada ±2,8 kHz yang bergetar 28 Hz karena bola di dalam peluit.
    public static AudioClip Whistle
    {
        get
        {
            if (!whistle)
            {
                float phase = 0f;
                whistle = Make("Whistle", 0.7f, t =>
                {
                    float f = 2800f + 220f * Mathf.Sin(2f * Mathf.PI * 28f * t);
                    phase += 2f * Mathf.PI * f / Rate;
                    float env = Mathf.Clamp01(t / 0.02f) * Mathf.Clamp01((0.7f - t) / 0.08f);
                    return 0.35f * env * (Mathf.Sin(phase) + 0.25f * Mathf.Sin(2f * phase));
                });
            }
            return whistle;
        }
    }

    static AudioClip Make(string name, float seconds, System.Func<float, float> sample)
    {
        int n = (int)(seconds * Rate);
        var d = new float[n];
        for (int i = 0; i < n; i++) d[i] = Mathf.Clamp(sample(i / (float)Rate), -1f, 1f);
        var c = AudioClip.Create(name, n, 1, Rate, false);
        c.SetData(d, 0);
        return c;
    }
}
