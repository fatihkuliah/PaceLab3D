using UnityEngine;

/// Jalur lari oval standar 400 m (sama persis dengan SM_Track di Blender).
/// Jarak `s` diukur sepanjang garis lari lane 1 dari garis finish, searah lari (berlawanan jarum jam dari atas).
/// `lateral` = geser ke luar dari garis lane 1 (m). Lane lain memakai sudut yang sama (start ala waterfall):
/// semua pelari dibandingkan dengan jarak lane 1, jadi perhitungan pace adil di lane mana pun.
/// Koordinat: Blender (x, y) -> Unity (X = -x, Z = -y). Finish di X = -42,195, lurusan depan di sisi +Z.
public static class TrackPath
{
    public const float Straight = 84.39f, RKerb = 36.5f, LaneWidth = 1.22f;
    public const float R1 = RKerb + 0.30f;                      // garis lari lane 1
    public static readonly float LapLength = 2f * Straight + 2f * Mathf.PI * R1;   // 400,0012 m
    const float H = Straight / 2f;

    /// Geser lateral garis lari lane n terhadap lane 1 (lane >= 2 diukur 0,20 m dari garis dalamnya).
    public static float LaneOffset(int lane) => lane <= 1 ? 0f : (lane - 1) * LaneWidth - 0.10f;

    public static void Sample(float s, float lateral, out Vector3 position, out Vector3 forward)
    {
        float r = R1 + lateral, bend = Mathf.PI * R1;
        float u = Mathf.Repeat(s, LapLength);
        float px, py, tx, ty;
        if (u < bend)
        {
            float th = -Mathf.PI / 2f + u / R1;
            px = H + r * Mathf.Cos(th); py = r * Mathf.Sin(th); tx = -Mathf.Sin(th); ty = Mathf.Cos(th);
        }
        else if ((u -= bend) < Straight) { px = H - u; py = r; tx = -1f; ty = 0f; }
        else if ((u -= Straight) < bend)
        {
            float th = Mathf.PI / 2f + u / R1;
            px = -H + r * Mathf.Cos(th); py = r * Mathf.Sin(th); tx = -Mathf.Sin(th); ty = Mathf.Cos(th);
        }
        else { u -= bend; px = -H + u; py = -r; tx = 1f; ty = 0f; }
        position = new Vector3(-px, 0f, -py);
        forward = new Vector3(-tx, 0f, -ty);
    }

    public static Vector3 Point(float s, float lateral = 0f)
    {
        Sample(s, lateral, out var p, out _);
        return p;
    }

    /// Titik start agar finish jatuh di garis finish: start = -jarak (mod 400).
    public static float StartFor(float raceDistance) => Mathf.Repeat(-raceDistance, LapLength);
}
