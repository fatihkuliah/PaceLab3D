using UnityEngine;

/// Mendeteksi saat kaki menapak dari fase animasi lari, lalu: debu (particle), bunyi langkah (procedural audio)
/// dan pengukuran form saat kontak (sudut tulang kering & lutut) untuk Form Visualizer.
/// Semua klip SK_Runner disinkronkan blend tree: kaki kiri menapak di fase 0, kanan di fase 0,5 (Notes/RUNNER.md).
[RequireComponent(typeof(RunnerMotor))]
public class Footsteps : MonoBehaviour
{
    public static float Volume = 0.8f;     // diatur PaceLabApp dari pengaturan "Efek suara"
    public bool audible = true;

    /// Hasil ukur kontak terakhir. Tibia: + = pergelangan di depan lutut (cenderung overstride). Lutut: 0 = lurus.
    public float LastTibia { get; private set; }
    public float LastKnee { get; private set; }
    public float LastFootAhead { get; private set; }   // jarak pergelangan di depan pinggul (m)
    public int Steps { get; private set; }             // langkah yang terukur

    RunnerMotor motor;
    Animator anim;
    AudioSource src;
    Transform[] hip, knee, ankle, toe;
    float lastPhase = -1f;

    void Awake()
    {
        motor = GetComponent<RunnerMotor>();
        anim = GetComponentInChildren<Animator>();
        src = gameObject.AddComponent<AudioSource>();
        src.playOnAwake = false;
        src.spatialBlend = 1f;                         // suara 3D: terdengar dari posisi pelari
        src.rolloffMode = AudioRolloffMode.Linear;
        src.minDistance = 2f;
        src.maxDistance = 35f;
        if (!anim || !anim.isHuman) return;
        hip = new[] { anim.GetBoneTransform(HumanBodyBones.LeftUpperLeg), anim.GetBoneTransform(HumanBodyBones.RightUpperLeg) };
        knee = new[] { anim.GetBoneTransform(HumanBodyBones.LeftLowerLeg), anim.GetBoneTransform(HumanBodyBones.RightLowerLeg) };
        ankle = new[] { anim.GetBoneTransform(HumanBodyBones.LeftFoot), anim.GetBoneTransform(HumanBodyBones.RightFoot) };
        toe = new[] { anim.GetBoneTransform(HumanBodyBones.LeftToes), anim.GetBoneTransform(HumanBodyBones.RightToes) };
    }

    void LateUpdate()   // setelah Animator: tulang sudah di pose frame ini
    {
        if (hip == null || motor.speed < 0.3f || Time.deltaTime <= 0f) { lastPhase = -1f; return; }
        float ph = Mathf.Repeat(anim.GetCurrentAnimatorStateInfo(0).normalizedTime, 1f);
        if (lastPhase >= 0f)
        {
            if (Crossed(lastPhase, ph, 0f)) Contact(0, Mathf.Repeat(ph, 1f));
            if (Crossed(lastPhase, ph, 0.5f)) Contact(1, Mathf.Repeat(ph - 0.5f, 1f));
        }
        lastPhase = ph;
    }

    /// Apakah fase melewati x dari a ke b (fase berulang 0..1).
    public static bool Crossed(float a, float b, float x) => a <= b ? a < x && x <= b : a < x || x <= b;

    /// late = seberapa jauh fase sudah lewat titik kontak (frame tersendat / time scale tinggi).
    void Contact(int i, float late)
    {
        var p = (ankle[i].position + toe[i].position) * 0.5f;
        p.y = transform.position.y + 0.02f;
        Fx.Dust(p, transform.forward, motor.speed);
        if (audible && Volume > 0f)
        {
            src.pitch = Random.Range(0.9f, 1.1f);
            src.PlayOneShot(ProceduralAudio.Footstep, Volume * Mathf.Lerp(0.5f, 1f, Mathf.InverseLerp(1.5f, 6f, motor.speed)));
        }
        if (late > 0.06f) return;          // pose sudah lewat kontak: jangan ukur (hasilnya bukan sudut saat mendarat)
        Steps++;
        Vector3 f = transform.forward, up = Vector3.up;
        Vector3 shank = ankle[i].position - knee[i].position, thigh = knee[i].position - hip[i].position;
        LastTibia = Mathf.Atan2(Vector3.Dot(shank, f), -Vector3.Dot(shank, up)) * Mathf.Rad2Deg;
        LastKnee = Vector3.Angle(thigh, shank);
        LastFootAhead = Vector3.Dot(ankle[i].position - hip[i].position, f);
    }
}
