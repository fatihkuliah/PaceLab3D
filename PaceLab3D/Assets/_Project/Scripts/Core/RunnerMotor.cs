using UnityEngine;

/// Menggerakkan pelari sepanjang TrackPath dan menerjemahkan kecepatan/cadence ke Animator (PLAN §6.2–6.3).
public class RunnerMotor : MonoBehaviour
{
    [Header("Posisi")]
    public float startS;              // titik start di lintasan (jarak lane 1 dari garis finish)
    public float distance;            // jarak yang sudah ditempuh sejak start (m)
    public float lateral;             // geser ke luar dari garis lane 1 (m)
    public float targetLateral;
    [Header("Kecepatan")]
    public float speed;               // m/s
    public float targetSpeed;
    public float acceleration = 1.2f; // m/s^2
    public float deceleration = 2.0f;
    [Header("Gaya lari (0 = otomatis dari tabel)")]
    public float cadenceOverride;
    public float strideOverride;

    public float Cadence { get; private set; }
    public float Stride { get; private set; }
    public float Pace => PaceMath.PaceFromSpeed(speed);
    public float TrackS => startS + distance;

    Animator anim;
    static readonly int SpeedId = Animator.StringToHash("Speed"), AnimSpeedId = Animator.StringToHash("AnimSpeed");
    // ambang blend tree AC_Runner dan cadence dasar tiap klip (Notes/RUNNER.md)
    // Walk dipakai dua kali (1,4 & 1,6) supaya campuran jalan+lari hanya di 1,6–1,8 m/s; cadence 128 = Walk diputar tanpa selip di 1,6 m/s
    static readonly float[] ClipSpeed = { 1.4f, 1.6f, 1.8f, 2.78f, 4.0f, 6.5f };
    static readonly float[] ClipCadence = { 112f, 128f, 160f, 164f, 176f, 196f };

    // duty factor (porsi siklus kaki menapak) tiap klip, urutan sama dengan ClipSpeed (SK_Runner_Anim.py)
    static readonly float[] ClipDuty = { 0.62f, 0.62f, 0.44f, 0.40f, 0.34f, 0.25f };

    /// Fase siklus kaki kiri 0..1 (0 = kaki kiri mendarat); klip blend tree tersinkron per normalized time.
    public float GaitPhase => anim ? Mathf.Repeat(anim.GetCurrentAnimatorStateInfo(0).normalizedTime, 1f) : 0f;

    public float DutyFactor
    {
        get
        {
            float v = anim ? anim.GetFloat(SpeedId) : speed;
            if (v <= ClipSpeed[0]) return ClipDuty[0];
            for (int i = 1; i < ClipSpeed.Length; i++)
                if (v <= ClipSpeed[i]) return Mathf.Lerp(ClipDuty[i - 1], ClipDuty[i], Mathf.InverseLerp(ClipSpeed[i - 1], ClipSpeed[i], v));
            return ClipDuty[^1];
        }
    }

    void Awake() => anim = GetComponentInChildren<Animator>();

    void Start() => Place();

    void Update()
    {
        float dt = Time.deltaTime;
        speed = Mathf.MoveTowards(speed, targetSpeed, (targetSpeed > speed ? acceleration : deceleration) * dt);
        distance += speed * dt;
        lateral = Mathf.MoveTowards(lateral, targetLateral, 0.8f * dt);
        Place();
        Animate();
    }

    public void Place()
    {
        TrackPath.Sample(TrackS, lateral, out var p, out var f);
        transform.SetPositionAndRotation(p, Quaternion.LookRotation(f));
    }

    void Animate()
    {
        if (speed < 0.05f) { Cadence = 0f; Stride = 0f; }
        else
        {
            Cadence = cadenceOverride > 0f ? cadenceOverride
                    : strideOverride > 0f ? PaceMath.Cadence(speed, strideOverride)
                    : PaceMath.DefaultCadence(Pace);
            Stride = PaceMath.Stride(speed, Cadence);
        }
        if (!anim) return;
        // gaya (blend) mengikuti panjang langkah, kecepatan putar mengikuti cadence
        bool custom = cadenceOverride > 0f || strideOverride > 0f;
        float look = speed < 0.05f ? 0f : custom ? Mathf.Min(PaceMath.SpeedForStride(Stride), 7f) : speed;
        anim.SetFloat(SpeedId, look);
        anim.SetFloat(AnimSpeedId, look < 1.0f ? 1f : Cadence / BaseCadence(look));
    }

    static float BaseCadence(float blendSpeed)
    {
        if (blendSpeed <= ClipSpeed[0]) return ClipCadence[0];
        for (int i = 1; i < ClipSpeed.Length; i++)
            if (blendSpeed <= ClipSpeed[i])
                return Mathf.Lerp(ClipCadence[i - 1], ClipCadence[i], Mathf.InverseLerp(ClipSpeed[i - 1], ClipSpeed[i], blendSpeed));
        return ClipCadence[^1];
    }

    public void ResetTo(float s, float lat, float startSpeed = 0f)
    {
        startS = s; distance = 0f; lateral = targetLateral = lat;
        speed = targetSpeed = startSpeed;
        Place();
    }
}
