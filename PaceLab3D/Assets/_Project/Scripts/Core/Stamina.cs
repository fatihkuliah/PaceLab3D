using UnityEngine;

/// Model stamina sederhana (PLAN §6.5): di atas kecepatan ambang stamina terkuras ∝ (v - ambang)², di bawahnya pulih.
[RequireComponent(typeof(RunnerMotor))]
public class Stamina : MonoBehaviour
{
    public float thresholdSpeed = 4.2f;   // m/s (~3:58/km)
    public float drain = 0.010f;          // per detik per (m/s)^2 di atas ambang
    public float baseDrain = 0.0012f;     // per detik saat tepat di ambang
    public float recover = 0.004f;        // per detik saat di bawah ambang
    [Range(0, 1)] public float value = 1f;
    public float drainScale = 1f;         // < 1 saat drafting di belakang pelari lain

    RunnerMotor motor;

    void Awake() => motor = GetComponent<RunnerMotor>();

    void Update()
    {
        float over = motor.speed - thresholdSpeed;
        value += (over > 0f ? -(baseDrain + drain * over * over) * drainScale : motor.speed > 0.5f ? recover * Mathf.Clamp01(-over) : recover * 2f) * Time.deltaTime;
        value = Mathf.Clamp01(value);
    }

    /// Atur agar lari rata di `raceSpeed` selama `duration` detik menghabiskan ±85% stamina.
    public void Configure(float raceSpeed, float duration, float fitness = 1f)
    {
        const float budget = 0.85f;
        duration = Mathf.Max(duration, 30f);
        thresholdSpeed = raceSpeed * 0.95f * fitness;
        float over = Mathf.Max(raceSpeed - thresholdSpeed, 0.05f);
        baseDrain = 0.25f * budget / duration;
        drain = 0.75f * budget / duration / (over * over);
        recover = 2f * baseDrain;
        value = 1f;
    }

    public bool Exhausted => value <= 0.001f;

    /// Kecepatan maksimum yang diizinkan: habis stamina -> 90% ambang.
    public float Limit(float desired) => Exhausted ? Mathf.Min(desired, thresholdSpeed * 0.9f) : desired;
}
