using UnityEngine;

/// Particle system bersama (satu sistem per efek, partikel dipancarkan lewat Emit): debu tartan tiap kaki
/// menapak dan confetti saat finish. Satu sistem untuk semua pelari = satu draw call, tanpa Instantiate per langkah.
public static class Fx
{
    static ParticleSystem dust, confetti;
    static Transform floor;
    static Material mat;

    static Material Mat => mat ? mat : mat = Resources.Load<Material>("Fx/M_Particle");

    /// Debu kecil di titik kaki menapak. Makin cepat lari, makin banyak dan makin jauh terlempar.
    public static void Dust(Vector3 pos, Vector3 runDir, float speed)
    {
        if (!dust) dust = MakeDust();
        int n = Mathf.RoundToInt(Mathf.Lerp(5f, 14f, Mathf.InverseLerp(2f, 7f, speed)));
        var p = new ParticleSystem.EmitParams { applyShapeToPosition = true };
        for (int i = 0; i < n; i++)
        {
            // terlempar ke belakang (kaki mendorong) dan ke atas
            p.position = pos;
            p.velocity = -runDir * Random.Range(0.1f, 0.25f) * speed + Vector3.up * Random.Range(0.25f, 0.7f)
                         + Random.insideUnitSphere * 0.25f;
            dust.Emit(p, 1);
        }
    }

    /// Ledakan confetti, jatuh dengan gravitasi dan memantul pelan di lantai (modul collision, bidang setinggi groundY).
    public static void Confetti(Vector3 pos, float groundY)
    {
        if (!confetti) confetti = MakeConfetti();
        confetti.transform.position = pos;
        floor.position = new Vector3(0f, groundY, 0f);
        confetti.Emit(400);
    }

    public static void Clear()
    {
        if (dust) dust.Clear();
        if (confetti) confetti.Clear();
    }

    static ParticleSystem Base(string name, int max)
    {
        var go = new GameObject(name);
        Object.DontDestroyOnLoad(go);
        var ps = go.AddComponent<ParticleSystem>();
        ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
        var m = ps.main;
        m.playOnAwake = false;
        m.loop = false;
        m.simulationSpace = ParticleSystemSimulationSpace.World;
        m.maxParticles = max;
        var e = ps.emission;
        e.enabled = false;
        go.GetComponent<ParticleSystemRenderer>().sharedMaterial = Mat;
        return ps;
    }

    static ParticleSystem MakeDust()
    {
        var ps = Base("Fx_Dust", 1500);
        var m = ps.main;
        m.startLifetime = new ParticleSystem.MinMaxCurve(0.35f, 0.7f);
        m.startSize = new ParticleSystem.MinMaxCurve(0.07f, 0.16f);
        m.startColor = new ParticleSystem.MinMaxGradient(new Color(0.92f, 0.78f, 0.72f, 0.55f), new Color(1f, 0.92f, 0.88f, 0.4f));   // debu terang: kontras dengan tartan
        m.gravityModifier = 0.6f;
        var sh = ps.shape;
        sh.shapeType = ParticleSystemShapeType.Circle;
        sh.radius = 0.06f;
        sh.rotation = new Vector3(90f, 0f, 0f);                   // lingkaran rata di tanah
        var sz = ps.sizeOverLifetime;
        sz.enabled = true;
        sz.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, 0.6f, 1f, 1.6f));
        var col = ps.colorOverLifetime;
        col.enabled = true;
        col.color = Fade(Color.white);
        var lv = ps.limitVelocityOverLifetime;
        lv.enabled = true;
        lv.drag = 3f;                                              // hambatan udara: debu cepat melambat
        lv.multiplyDragByParticleSize = false;
        lv.multiplyDragByParticleVelocity = true;
        return ps;
    }

    static ParticleSystem MakeConfetti()
    {
        var ps = Base("Fx_Confetti", 800);
        var m = ps.main;
        m.startLifetime = new ParticleSystem.MinMaxCurve(5f, 7f);
        m.startSpeed = new ParticleSystem.MinMaxCurve(6f, 11f);
        m.startSize3D = true;
        m.startSizeX = new ParticleSystem.MinMaxCurve(0.12f, 0.2f);
        m.startSizeY = new ParticleSystem.MinMaxCurve(0.06f, 0.1f);
        m.startSizeZ = 1f;
        m.startRotation3D = true;
        m.startRotationX = m.startRotationY = m.startRotationZ = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
        var g = new Gradient();
        g.SetKeys(new[] { new GradientColorKey(new Color(1f, 0.4f, 0.1f), 0f), new GradientColorKey(new Color(1f, 0.85f, 0.1f), 0.25f),
                          new GradientColorKey(new Color(0.2f, 0.8f, 0.3f), 0.5f), new GradientColorKey(new Color(0.2f, 0.5f, 1f), 0.75f),
                          new GradientColorKey(Color.white, 1f) },
                  new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(1f, 1f) });
        m.startColor = new ParticleSystem.MinMaxGradient(g) { mode = ParticleSystemGradientMode.RandomColor };
        m.gravityModifier = 0.15f;
        var sh = ps.shape;
        sh.shapeType = ParticleSystemShapeType.Cone;
        sh.angle = 30f;
        sh.radius = 0.2f;
        sh.rotation = new Vector3(-90f, 0f, 0f);                  // menyembur ke atas
        var rot = ps.rotationOverLifetime;
        rot.enabled = true;
        rot.separateAxes = true;
        rot.x = rot.y = rot.z = new ParticleSystem.MinMaxCurve(-6f, 6f);   // kertas berputar saat jatuh
        var lv = ps.limitVelocityOverLifetime;
        lv.enabled = true;
        lv.drag = 0.9f;                                            // kertas ringan: hambatan linear, jatuh terminal
        lv.multiplyDragByParticleSize = false;                     // = g'/drag ±1,6 m/s (melayang), puncak ±5 m
        lv.multiplyDragByParticleVelocity = false;
        var noise = ps.noise;
        noise.enabled = true;
        noise.strength = 1.2f;
        noise.frequency = 0.8f;                                    // melayang ke kiri-kanan
        var col = ps.collision;
        col.enabled = true;
        col.type = ParticleSystemCollisionType.Planes;           // lantai lintasan sebagai bidang: murah, tanpa collider
        floor = new GameObject("Fx_ConfettiFloor").transform;
        Object.DontDestroyOnLoad(floor.gameObject);
        col.SetPlane(0, floor);
        col.dampen = 0.7f;
        col.bounce = 0.15f;
        col.lifetimeLoss = 0f;
        col.radiusScale = 0.05f;                                   // ukuran Z = 1 (mesh quad); radius tumbukan cukup setebal kertas
        var c = ps.colorOverLifetime;
        c.enabled = true;
        c.color = Fade(Color.white);
        var r = ps.GetComponent<ParticleSystemRenderer>();
        r.renderMode = ParticleSystemRenderMode.Mesh;              // potongan kertas (quad 3D), bukan billboard
        r.mesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
        r.sharedMaterial = Resources.Load<Material>("Fx/M_Confetti");
        r.alignment = ParticleSystemRenderSpace.Local;
        return ps;
    }

    static ParticleSystem.MinMaxGradient Fade(Color c)
    {
        var g = new Gradient();
        g.SetKeys(new[] { new GradientColorKey(c, 0f), new GradientColorKey(c, 1f) },
                  new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(1f, 0.7f), new GradientAlphaKey(0f, 1f) });
        return g;
    }
}
