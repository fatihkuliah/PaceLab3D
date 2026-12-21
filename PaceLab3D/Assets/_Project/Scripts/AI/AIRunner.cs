using System.Collections.Generic;
using UnityEngine;

/// Pelari AI dengan FSM sederhana (PLAN §6.5). Kecepatan diatur lewat WorkoutRunner (rencana pace per putaran),
/// AI hanya memutuskan kapan menempel (drafting), menyalip, sprint akhir, atau melambat karena lelah.
/// Perpindahan lane (menyalip/kembali ke lane 1) ditangani Traffic() untuk semua pelari, termasuk pemain.
[RequireComponent(typeof(WorkoutRunner), typeof(Stamina))]
public class AIRunner : MonoBehaviour
{
    public enum State { Pacing, Drafting, Overtake, Kick, Fatigued }

    public State state;
    public string strategyName;
    public float kickDistance = 300f;   // jarak sisa untuk mulai sprint (diskalakan stamina)
    public float patience = 6f;         // detik menempel sebelum mencoba menyalip

    public static readonly List<RunnerMotor> Field = new();

    WorkoutRunner w;
    RunnerMotor m;
    Stamina st;
    float timer;

    void Awake()
    {
        w = GetComponent<WorkoutRunner>();
        m = GetComponent<RunnerMotor>();
        st = GetComponent<Stamina>();
    }

    float KickAt => kickDistance * (0.4f + st.value);

    void Update()
    {
        if (!w.running) return;
        float dt = Time.deltaTime, remaining = w.TotalDistance - m.distance;
        var ahead = Ahead(m, 2.5f, out float gap);
        timer -= dt;
        st.drainScale = state == State.Drafting ? 0.88f : 1f;
        if (st.Exhausted && state != State.Fatigued) state = State.Fatigued;

        switch (state)
        {
            case State.Pacing:
                w.paceAdjust = Mathf.MoveTowards(w.paceAdjust, 0f, 4f * dt);
                if (remaining < KickAt) state = State.Kick;
                else if (ahead && gap < 2.0f && ahead.speed < m.speed + 0.2f) { state = State.Drafting; timer = patience; }
                break;
            case State.Drafting:
                if (!ahead) { state = State.Pacing; break; }
                float follow = PaceMath.PaceFromSpeed(Mathf.Max(ahead.speed, 0.5f)) - w.Current.pace;
                w.paceAdjust = Mathf.MoveTowards(w.paceAdjust, follow, 12f * dt);
                if (remaining < KickAt) state = State.Kick;
                else if (timer <= 0f && st.value > 0.45f) { state = State.Overtake; timer = 10f; }
                break;
            case State.Overtake:
                w.paceAdjust = Mathf.MoveTowards(w.paceAdjust, -10f, 15f * dt);
                if (remaining < KickAt) state = State.Kick;
                else if (timer <= 0f || !ahead && timer < 7f) state = State.Pacing;
                break;
            case State.Kick:
                w.paceAdjust = 0f;
                w.kick = true;
                break;
            case State.Fatigued:
                w.kick = false;
                w.paceAdjust = Mathf.MoveTowards(w.paceAdjust, 0f, 6f * dt);
                if (st.value > 0.15f) state = remaining < KickAt ? State.Kick : State.Pacing;
                break;
        }
    }

    /// Pelari terdekat di depan (dalam `range` m) yang lajurnya bersinggungan.
    public static RunnerMotor Ahead(RunnerMotor me, float range, out float gap)
    {
        RunnerMotor best = null;
        gap = float.MaxValue;
        foreach (var o in Field)
        {
            if (o == me || !o) continue;
            float d = o.distance - me.distance;
            if (d > 0f && d < range && Mathf.Abs(o.lateral - me.lateral) < 0.75f && d < gap) { gap = d; best = o; }
        }
        return best;
    }

    static bool LaneFree(RunnerMotor me, float lateral)
    {
        foreach (var o in Field)
        {
            if (o == me || !o) continue;
            float d = o.distance - me.distance;
            if (d > -1.6f && d < 2.2f && Mathf.Abs(o.lateral - lateral) < 0.8f) return false;
        }
        return true;
    }

    /// Pindah keluar bila terhalang pelari yang lebih lambat, kembali ke dalam bila kosong (setelah `mergeAfter` m).
    public static void Traffic(RunnerMotor me, float mergeAfter)
    {
        var blocker = Ahead(me, 1.8f, out _);
        if (blocker && me.targetSpeed > blocker.speed + 0.05f)
        {
            float outLat = blocker.lateral + 1.0f;
            if (LaneFree(me, outLat)) me.targetLateral = Mathf.Min(outLat, TrackPath.LaneOffset(8));
        }
        else if (me.distance > mergeAfter && me.targetLateral > 0.01f)
        {
            float inLat = Mathf.Max(0f, me.targetLateral - 1.0f);
            if (LaneFree(me, inLat)) me.targetLateral = inLat;
        }
    }
}
