"""Ukur kinematika animasi SK_Runner dan cetak tabel markdown (untuk Notes/RUNNER.md).

    blender -b Blender/SK_Runner.blend --factory-startup --python Blender/scripts/measure_gait.py

Semua sudut dari posisi sendi dunia (bidang sagital = Y/Z Blender, maju = -Y):
  tibia  = sudut tulang kering dari vertikal saat kontak (+ = pergelangan di depan lutut = cenderung overstride)
  lutut  = tekukan lutut (0 = lurus), paha = sudut paha dari vertikal (+ = ke depan)
"""
import bpy, math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
rig = bpy.data.objects["SK_Runner"]
P = "mixamorig:"
GAITS = {"Walk": (112, 0.62), "SlowJog": (160, 0.44), "Jog": (164, 0.38), "Run": (176, 0.30), "Sprint": (196, 0.20)}
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "SK_Runner_Anim.py")).read()
for name in GAITS:                                   # ambil cadence & stance terbaru dari script animasi
    i = src.index(f'"{name}":')
    blk = src[i:src.index("abd=", i)]
    cad = float(blk.split("cadence=")[1].split(",")[0])
    st = float(blk.split("stance=")[1].split(",")[0])
    GAITS[name] = (cad, st)


def W(b):
    return rig.matrix_world @ rig.pose.bones[P + b].head


def fwd(v):
    return -v.y


def seg_angle(a, b):                                 # sudut segmen a->b dari vertikal ke bawah, + = ujung di depan
    return math.degrees(math.atan2(fwd(b) - fwd(a), a.z - b.z))


def bend(a, b, c):
    v1, v2 = (b - a).normalized(), (c - b).normalized()
    return math.degrees(math.acos(max(-1.0, min(1.0, v1.dot(v2)))))


rows = []
for name, (cad, st) in GAITS.items():
    rig.animation_data.action = bpy.data.actions[name]
    n = int(bpy.data.actions[name].frame_range[1])
    T = 120.0 / cad
    d = {}
    hz, el, cross, lean, width = [], [], 0, [], []
    knee_st, knee_sw, thigh = [], [], []
    for f in range(n):
        bpy.context.scene.frame_set(f)
        hip, knee, ank = W("LeftUpLeg"), W("LeftLeg"), W("LeftFoot")
        k = bend(hip, knee, ank)
        (knee_st if f / n <= st else knee_sw).append(k)
        thigh.append(seg_angle(hip, knee))
        if f == 0:
            d["tibia"] = seg_angle(knee, ank)
            d["ahead"] = (fwd(ank) - fwd(hip)) * 100
            d["k_c"] = k
        if f == round(st * n):
            d["thigh_to"] = seg_angle(hip, knee)
        hz.append(W("Hips").z)
        el.append(bend(W("LeftArm"), W("LeftForeArm"), W("LeftHand")))
        mid = W("Hips").x
        side = 1 if W("LeftUpLeg").x > mid else -1
        cross += (W("LeftHand").x - mid) * side < 0
        nk, hp = W("Neck"), W("Hips")
        lean.append(math.degrees(math.atan2(fwd(nk) - fwd(hp), nk.z - hp.z)))
        width.append(abs(W("LeftFoot").x - W("RightFoot").x))
    rows.append((name, cad, st, st * T * 1000, d["tibia"], d["ahead"], d["k_c"], max(knee_st), d["thigh_to"],
                 max(knee_sw) if knee_sw else 0, max(thigh), (max(hz) - min(hz)) * 100,
                 sum(width) / len(width) * 100, min(el), max(el), sum(lean) / len(lean), cross))

print("MD | Gaya | Cadence | Duty | GCT | Tibia kontak | Pergelangan di depan pinggul | Lutut kontak | Lutut maks tumpu "
      "| Paha saat toe-off | Lutut maks ayun | Paha maks ke depan | Osilasi vertikal | Lebar langkah | Siku | Condong badan "
      "| Tangan menyilang |")
print("MD |---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in rows:
    print(f"MD | {r[0]} | {r[1]:.0f} spm | {r[2]:.2f} | {r[3]:.0f} ms | {r[4]:+.1f}° | {r[5]:.0f} cm | {r[6]:.0f}° | {r[7]:.0f}° "
          f"| {r[8]:+.0f}° | {r[9]:.0f}° | {r[10]:.0f}° | {r[11]:.1f} cm | {r[12]:.1f} cm | {r[13]:.0f}–{r[14]:.0f}° | {r[15]:.1f}° "
          f"| {r[16]} frame |")
