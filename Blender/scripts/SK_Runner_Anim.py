"""SK_Runner_Anim — animasi procedural untuk SK_Runner (Idle, Walk, SlowJog, Jog, Run, Sprint).

Jalankan SETELAH SK_Runner.py, dari root project:
    blender -b --factory-startup --python "Blender/scripts/SK_Runner_Anim.py"
Preview opsional: set env SK_PREVIEW_DIR=/path (butuh ImageMagick `montage`).

Tiap gaya lari = satu siklus (2 langkah) yang loop, dibangun dari kurva sudut sendi per fase:
pinggul, lutut, pergelangan kaki, ayunan lengan, siku, rotasi panggul, condong badan.
Kaki otomatis menapak tanah (titik tumit/bola kaki/ujung jari terendah = 0), plus fase melayang
untuk lari. Animasi in-place: perpindahan ditangani script Unity (RunnerMotor).
Kecepatan putar di Unity: animator.speed = cadence_target / CADENCE klip.
"""
import bpy, math, os, subprocess
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BLEND = os.path.join(ROOT, "Blender", "SK_Runner.blend")
FBX = os.path.join(ROOT, "Blender", "export", "SK_Runner.fbx")
P, FPS = "mixamorig:", 30

# Parameter tiap gaya, diambil dari literatur biomekanika lari (Physio-pedia "Running Biomechanics";
# Novacheck 1998 "The biomechanics of running") + panduan teknik (lengan 90° dari bahu, condong dari
# pergelangan kaki, kaki mendarat dekat di bawah badan):
#   speed   = kecepatan ambang blend tree Unity (m/s); kaki stance bergerak mundur tepat di kecepatan ini
#   stance  = porsi siklus kaki menapak (duty factor)
#   land    = posisi pergelangan kaki saat mendarat, di depan pinggul, sebagai fraksi panjang kontak
#   knee_st = tekukan lutut (kontak, tengah stance [jalan], toe-off) -> tinggi pinggul; drop = turun di tengah stance (m)
#   pitch   = sudut telapak terhadap tanah [(u, derajat)], + = ujung kaki ke bawah, - = tumit duluan
#   hip_sw, knee_sw = fleksi pinggul maks & fleksi lutut maks saat ayun (knee drive, heel recovery)
#   lean    = condong badan ke depan (derajat), arm = (bias, amplitudo) ayunan bahu, + = ke depan
#   elbow   = (dasar, amplitudo) relatif pose rest yang sikunya sudah menekuk ±46° (44 -> ±90°)
# Anti-overstride: saat kontak tulang kering hampir tegak (lutut di atas pergelangan kaki), target < ±5°
# (pelari tanpa keluhan ±6,4°, dengan nyeri SI ±10°: PMC8989488; tibia vertikal/fleksi meredam impak lebih baik:
# Souza 2016 via Physio-pedia "Assessment of Running Biomechanics"). Dicapai dengan lutut lebih menekuk saat kontak,
# plus waktu kontak lebih singkat (kaki lebih "kaku" seperti pegas = running economy lebih baik: Moore 2016;
# meta-analisis Sports Med 2024) supaya kaki tidak tertinggal jauh di belakang saat toe-off. Lihat check_gait -> "tibia".
GAITS = {
    "Walk":   dict(cadence=112, speed=1.4, stance=0.62, land=0.34, knee_st=(3, 20, 0), drop=0.0,
                   pitch=[(0, -16), (0.2, 0), (0.5, 0), (1, 52)], hip_sw=33, knee_sw=62,
                   lean=2, arm=(-6, 16), elbow=(-14, 8), yaw=4, abd=36),
    # jogging pelan (±7:30–9:30/km): tetap lari (ada fase melayang kecil), langkah pendek, cadence ±160
    "SlowJog": dict(cadence=160, speed=1.8, stance=0.44, land=0.28, knee_st=(18, 0, 18), drop=0.045,
                   pitch=[(0, -8), (0.15, 0), (0.45, 0), (1, 56)], hip_sw=34, knee_sw=92,
                   lean=4, arm=(-10, 24), elbow=(44, 14), yaw=7, abd=34),
    "Jog":    dict(cadence=164, speed=2.78, stance=0.38, land=0.28, knee_st=(24, 0, 22), drop=0.045,
                   pitch=[(0, -7), (0.14, 0), (0.45, 0), (1, 62)], hip_sw=38, knee_sw=96,
                   lean=5, arm=(-12, 30), elbow=(46, 16), yaw=8, abd=34),
    "Run":    dict(cadence=176, speed=4.0, stance=0.30, land=0.28, knee_st=(22, 0, 20), drop=0.035,
                   pitch=[(0, -3), (0.1, 0), (0.4, 0), (1, 66)], hip_sw=50, knee_sw=112,
                   lean=7, arm=(-14, 34), elbow=(50, 18), yaw=9, abd=34),
    "Sprint": dict(cadence=196, speed=6.5, stance=0.20, land=0.28, knee_st=(24, 0, 14), drop=0.03,
                   pitch=[(0, 10), (0.25, 6), (0.35, 8), (1, 70)], hip_sw=72, knee_sw=128,
                   lean=10, arm=(-10, 52), elbow=(48, 22), yaw=10, abd=32),
}
IDLE_FRAMES = 72
# Lebar langkah lari: kaki mendarat dekat garis tengah badan (±0–3 cm dari garis tengah, Cavanagh 1987 via Arellano & Kram 2011),
# jalan ±13% panjang tungkai (±12 cm). Rest MakeHuman kakinya terbuka (pergelangan 31 cm) -> rapatkan paha
# sampai jarak antar pergelangan ±12 cm (sepatu tidak bertabrakan saat kaki berayun melewati kaki tumpu).
ADDUCT = 9.0
# Pelvic drop: saat satu kaki menapak, panggul sisi kaki ayun turun sedikit lalu ditahan gluteus medius
# (aktif dari sebelum kontak sampai fase loading). Drop berlebih terkait cedera: tiap +1° -> odds cedera +80%
# (Bramah et al. 2018, AJSM 46(12)). 4° = asumsi model untuk "drop kecil terkontrol" (bukan nilai norma terverifikasi).
CPD = 4.0
TWIST = 2.4                                          # rotasi tulang belakang berlawanan panggul (x yaw panggul)
TRUNK_BOB = 0.3                                      # osilasi condong badan saat tumpu (fraksi lean)
SCAP = 7.0                                           # protraksi/retraksi bahu ikut ayun lengan (derajat)
ARM_IN = 24.0                                        # lengan bawah diputar ke dalam saat ayun depan (derajat)
OBL_SIGN = 1.0                                       # diisi build_actions: arah rotasi Y yang menurunkan sisi kanan
SIDES = (("Left", 1, 0.0), ("Right", -1, 0.5))       # nama, tanda sisi, offset fase


def periodic(keys, x):
    """Interpolasi Catmull-Rom periodik; keys = [(fase 0..1, nilai)], fase 1 = fase 0."""
    keys = sorted(keys)
    xs = [k[0] for k in keys]
    ys = [k[1] for k in keys]
    n = len(keys)
    x %= 1.0
    i = max([j for j in range(n) if xs[j] <= x], default=n - 1)
    x0 = xs[i] - (1.0 if x < xs[i] else 0.0)
    x1 = xs[(i + 1) % n] + (1.0 if i == n - 1 else 0.0) - (1.0 if x < xs[i] else 0.0)
    t = (x - x0) / (x1 - x0)
    p0, p1, p2, p3 = ys[(i - 1) % n], ys[i], ys[(i + 1) % n], ys[(i + 2) % n]
    return 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)


def smooth_keys(keys, u):
    """Interpolasi smoothstep antar key [(u, v)] (tidak periodik, u dijepit 0..1)."""
    u = min(max(u, 0.0), 1.0)
    for (u0, v0), (u1, v1) in zip(keys, keys[1:]):
        if u <= u1:
            t = (u - u0) / (u1 - u0)
            return v0 + (v1 - v0) * t * t * (3 - 2 * t)
    return keys[-1][1]


def hermite(z0, z1, m0, m1, s):
    """Kurva Hermite kubik: nilai & kemiringan (per panjang segmen) di kedua ujung."""
    s2, s3 = s * s, s * s * s
    return (2 * s3 - 3 * s2 + 1) * z0 + (s3 - 2 * s2 + s) * m0 + (-2 * s3 + 3 * s2) * z1 + (s3 - s2) * m1


def rot2(v, deg):
    """Putar vektor 2D (maju, z) sebesar `deg` dengan + = ujung depan turun."""
    r = math.radians(deg)
    return (v[0] * math.cos(r) + v[1] * math.sin(r), -v[0] * math.sin(r) + v[1] * math.cos(r))


class Leg2D:
    """Geometri kaki di bidang sagital (maju = -Y Blender, z ke atas), diukur dari rig."""

    def __init__(self, ps, side):
        f = lambda v: (-v.y, v.z)
        self.H = f(ps.head(side + "UpLeg"))
        self.z0 = ps.ground_z()                         # sol sedikit turun karena abduksi kaki
        self.half_w = abs(ps.head(side + "UpLeg").x - ps.head("Hips").x)
        K, A = f(ps.head(side + "Leg")), f(ps.head(side + "Foot"))
        T = f(ps.head(side + "ToeBase"))
        self.L1, self.L2 = math.dist(self.H, K), math.dist(K, A)
        self.a1 = math.degrees(math.atan2(K[0] - self.H[0], self.H[1] - K[1]))
        self.a2 = math.degrees(math.atan2(A[0] - K[0], K[1] - A[1]))
        heel = (A[0] - 0.05, 0.0)                       # titik kontak tumit (sama dengan Poser.contacts)
        self.A, self.mtp_z = A, T[1]
        self.heel_rel = (A[0] - heel[0], A[1])          # pergelangan relatif tumit
        self.ball_rel = (A[0] - T[0], A[1] - T[1])      # pergelangan relatif sendi jari (MTP): telapak berguling di sini
        self.heel_to_ball = T[0] - heel[0]

    def ankle_from_pivot(self, pivot_f, pitch):
        if pitch < 0:
            d = rot2(self.heel_rel, pitch)
            return (pivot_f + d[0], d[1])
        d = rot2(self.ball_rel, pitch)
        return (pivot_f + d[0], self.mtp_z + d[1])

    def ik(self, hip_pt, ankle_pt):
        """2-bone IK analitik -> (fleksi pinggul, fleksi lutut) relatif rest, derajat."""
        df, dz = ankle_pt[0] - hip_pt[0], ankle_pt[1] - hip_pt[1]
        D = min(math.hypot(df, dz), (self.L1 + self.L2) * 0.9995)
        phi = math.degrees(math.atan2(df, -dz))
        c1 = (self.L1 ** 2 + D * D - self.L2 ** 2) / (2 * self.L1 * D)
        c2 = (self.L2 ** 2 + D * D - self.L1 ** 2) / (2 * self.L2 * D)
        T = phi + math.degrees(math.acos(max(-1, min(1, c1))))
        S = phi - math.degrees(math.acos(max(-1, min(1, c2))))
        hip = T - self.a1
        return hip, self.a2 + hip - S

    def hip_height(self, ankle_pt, hip_f, knee):
        """Tinggi pinggul agar lutut menekuk `knee` derajat dengan pergelangan di ankle_pt."""
        D2 = self.L1 ** 2 + self.L2 ** 2 + 2 * self.L1 * self.L2 * math.cos(math.radians(knee))
        return ankle_pt[1] + math.sqrt(max(D2 - (ankle_pt[0] - hip_f) ** 2, 0.01))


class Gait:
    """Seluruh kurva satu gaya lari, dihitung analitik (tanpa Blender) per fase 0..1 (fase 0 = kaki kiri mendarat)."""

    def __init__(self, g, leg):
        self.g, self.leg = g, leg
        st = g["stance"]
        self.T = 120.0 / g["cadence"]                   # durasi satu siklus (2 langkah), detik
        self.Lc = g["speed"] * st * self.T              # jarak yang ditempuh badan selama kaki menapak
        p0 = g["pitch"][0][1]
        a_c = g["land"] * self.Lc                       # pergelangan saat mendarat (maju dari pinggul)
        rel = rot2(leg.heel_rel if p0 < 0 else leg.ball_rel, p0)
        piv = a_c - rel[0]
        self.heel0 = piv if p0 < 0 else piv - leg.heel_to_ball
        # tinggi pinggul: saat kontak dari tekukan lutut kontak, saat toe-off dari tekukan lutut toe-off.
        # Lari: tumpu = kurva Hermite halus turun ke titik terendah (pegas kaki, `drop`) lalu naik;
        # melayang = parabola balistik (g = 9,81) dari toe-off ke kontak berikutnya. Kecepatan vertikal
        # menyambung di kedua titik, jadi tidak ada lonjakan ("keangkat") sebelum mendarat.
        kc, km, kt = g["knee_st"]
        h_c = leg.hip_height(self.ankle_stance(0.0), leg.H[0], kc)
        if st < 0.5:
            # toe-off tidak lebih tinggi dari kontak (langkah simetris); kt = tekuk lutut minimum saat toe-off
            h_to = min(h_c, leg.hip_height(self.ankle_stance(1.0), leg.H[0], kt))
            self.tf = (0.5 - st) * self.T                                   # durasi melayang (s)
            self.v_to = (h_c - h_to + 9.81 * self.tf ** 2 / 2) / self.tf    # kecepatan naik saat toe-off
            self.v_c = self.v_to - 9.81 * self.tf                           # kecepatan saat mendarat (turun)
            self.h_c, self.h_to = h_c, h_to
            self.z_min = min(h_c - g["drop"], h_to - 0.01)
            self.hkeys = None
        else:                                           # jalan: pendulum terbalik, tertinggi di tengah stance
            self.hkeys = [(0.0, h_c), (0.45 * st, leg.hip_height(self.ankle_stance(0.45), leg.H[0], km))]
        # kunci sendi: sampel stance (IK) + kunci ayun dari literatur
        sw = 1 - st
        stance = [(u * st, self.stance_joints(u * st)) for u in (0.0, 0.25, 0.5, 0.75, 1.0)]
        (h_to_, k_to, a_to, _), (h_c, k_c, a_c_, _) = stance[-1][1], stance[0][1]
        hp, kp = g["hip_sw"], g["knee_sw"]
        swing = [(0.12, (0.55 * h_to_, k_to + 0.55 * (kp - k_to), 0.6 * a_to)),
                 (0.32, (0.25 * hp, kp, 0.0)),
                 (0.55, (0.8 * hp, 0.72 * kp, -10.0)),
                 (0.76, (hp, 0.42 * kp, -9.0)),
                 (0.91, (h_c + 0.35 * (hp - h_c), k_c + 12, a_c_ - 2))]
        self.keys = [(ph, j[:3]) for ph, j in stance[:-1]] + [(st, stance[-1][1][:3])] \
            + [(st + s_ * sw, j) for s_, j in swing]

    def ankle_stance(self, u):
        g, leg = self.g, self.leg
        pitch = smooth_keys(g["pitch"], u)
        heel = self.heel0 - g["speed"] * u * g["stance"] * self.T
        piv = heel if pitch < 0 else heel + leg.heel_to_ball
        return leg.ankle_from_pivot(piv, pitch)

    def yaw(self, ph_global):
        return -self.g["yaw"] * math.cos(2 * math.pi * (ph_global - 0.95))

    def hip_z(self, ph):
        if self.hkeys:
            return periodic(self.hkeys + [(x + 0.5, v) for x, v in self.hkeys], ph)
        st, T, p = self.g["stance"], self.T, ph % 0.5           # tiap langkah identik (kiri/kanan)
        if p >= st:                                             # melayang: balistik
            t = (p - st) * T
            return self.h_to + self.v_to * t - 9.81 * t * t / 2
        um = 0.45 * st                                          # titik terendah: sedikit sebelum tengah tumpu
        if p < um:
            return hermite(self.h_c, self.z_min, self.v_c * T * um, 0.0, p / um)
        return hermite(self.z_min, self.h_to, 0.0, self.v_to * T * (st - um), (p - um) / (st - um))

    def vo(self):
        zs = [self.hip_z(i / 400) for i in range(400)]
        return max(zs) - min(zs)

    def hip_f(self, ph_leg, sgn):
        # rotasi panggul memajukan sendi pinggul sisi yang berayun; simetris -> cukup hitung dari kaki kiri
        yaw = self.yaw(ph_leg if sgn > 0 else ph_leg - 0.5)
        return self.leg.H[0] - sgn * self.leg.half_w * math.sin(math.radians(yaw))

    def drop(self, ph_leg):
        """Pelvic drop sisi ayun (derajat, >= 0) selama kaki ini menapak; puncak di tengah stance."""
        st, ph = self.g["stance"], ph_leg % 1.0
        return CPD * math.sin(math.pi * ph / st) if ph < st else 0.0

    def stance_joints(self, ph, sgn=1):
        """Fase kaki (0..stance) -> (hip, knee, ankle, toe) dengan IK; ph global = ph kaki ini."""
        g, leg = self.g, self.leg
        u = ph / g["stance"]
        A = self.ankle_stance(u)
        # panggul miring: sendi pinggul sisi tumpu naik half_w * sin(drop) -> IK menekuk lutut agar kaki tetap menapak
        hz = self.hip_z(ph) + leg.half_w * math.sin(math.radians(self.drop(ph)))
        hip, knee = leg.ik((self.hip_f(ph, sgn), hz), A)
        pitch = smooth_keys(g["pitch"], u)
        return hip, knee, pitch + hip - knee, -min(max(pitch, 0.0), 60.0)

    def joints(self, ph_leg, sgn):
        st = self.g["stance"]
        ph_leg %= 1.0
        if ph_leg <= st:
            return self.stance_joints(ph_leg, sgn)
        hip, knee, ankle = (periodic([(x, j[i]) for x, j in self.keys], ph_leg) for i in range(3))
        s = (ph_leg - st) / (1 - st)
        toe0 = -min(max(self.g["pitch"][-1][1], 0.0), 60.0)
        return hip, knee, ankle, toe0 * (1 - smooth_keys([(0, 0), (0.25, 1)], s))


class Poser:
    def __init__(self, rig):
        self.rig = rig
        self.pb = {b.name[len(P):]: b for b in rig.pose.bones if b.name.startswith(P)}
        for b in rig.pose.bones:
            b.rotation_mode = "QUATERNION"
        rest = {n: self.pb[n].bone.head_local.copy() for n in ("LeftFoot", "LeftToeBase", "RightFoot", "RightToeBase")}
        # titik kontak tanah (rest, di dasar sol z=0): tumit & bola kaki ikut Foot, ujung jari ikut ToeBase
        self.contacts = []
        for s in ("Left", "Right"):
            f, t = rest[s + "Foot"], rest[s + "ToeBase"]
            self.contacts += [(s + "Foot", Vector((f.x, f.y + 0.05, 0.0))), (s + "Foot", Vector((t.x, t.y, 0.0))),
                              (s + "ToeBase", Vector((t.x, t.y - 0.075, 0.0)))]

    def head(self, name):
        return self.pb[name].head.copy()

    def point(self, bone, rest_pt):
        pb = self.pb[bone]
        return pb.matrix @ pb.bone.matrix_local.inverted() @ rest_pt

    def reset(self):
        for b in self.rig.pose.bones:
            b.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()

    def rot(self, name, axis, deg):
        """Putar bone di sekitar kepalanya pada sumbu dunia (anak ikut)."""
        if abs(deg) < 1e-6:
            return
        pb = self.pb[name]
        piv = pb.matrix.to_translation()
        pb.matrix = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-piv) @ pb.matrix
        bpy.context.view_layer.update()

    def lift(self, dz):
        pb = self.pb["Hips"]
        pb.matrix = Matrix.Translation((0, 0, dz)) @ pb.matrix
        bpy.context.view_layer.update()

    def ground_z(self):
        return min((self.pb[b].matrix @ self.pb[b].bone.matrix_local.inverted() @ p).z for b, p in self.contacts)

    def curl_fingers(self, amount):
        for n, pb in self.pb.items():
            if "Hand" in n and n not in ("LeftHand", "RightHand"):
                k = 0.55 if "Thumb" in n else 1.0
                pb.rotation_quaternion = Matrix.Rotation(math.radians(amount * k), 4, "X").to_quaternion()
        bpy.context.view_layer.update()

    def key(self, frame):
        for pb in self.rig.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=frame)
        self.pb["Hips"].keyframe_insert("location", frame=frame)


def pose_arms(ps, abd, arm_l, arm_r, el_l, el_r, in_l=0.0, in_r=0.0, sc_l=0.0, sc_r=0.0):
    for side, sgn, a, e, i, sc in (("Left", 1, arm_l, el_l, in_l, sc_l), ("Right", -1, arm_r, el_r, in_r, sc_r)):
        ps.rot(side + "Shoulder", "Z", sgn * OBL_SIGN * sc)  # bahu (klavikula/skapula) maju ikut ayun depan, mundur saat belakang
        ps.rot(side + "Arm", "Y", sgn * abd)        # lengan dari A-pose turun ke samping badan
        ps.rot(side + "Arm", "X", -a)               # ayun: + = ke depan
        ps.rot(side + "ForeArm", "X", -e)           # tekuk siku
        ps.rot(side + "ForeArm", "Z", sgn * OBL_SIGN * i)  # tangan mengarah sedikit ke garis tengah (tanpa menyilang)


def pose_gait(ps, gt, phase):
    g, st = gt.g, gt.g["stance"]
    ps.reset()
    ps.curl_fingers(30)                             # kepalan longgar (tangan rileks)
    yaw = gt.yaw(phase)
    ps.rot("Hips", "Z", yaw)                        # panggul berputar ikut kaki yang berayun
    obl = OBL_SIGN * (gt.drop(phase) - gt.drop(phase + 0.5))
    ps.rot("Hips", "Y", obl)                        # pelvic drop kecil (sisi ayun turun), ditahan gluteus medius
    ps.rot("Spine", "Y", -obl)                      # badan tetap tegak
    # condong dari pergelangan kaki + sedikit menekuk saat tumpu (meredam, terendah di 45% tumpu) dan
    # tegak lagi saat melayang: 2 osilasi per siklus
    lean = g["lean"] + TRUNK_BOB * g["lean"] * math.cos(4 * math.pi * (phase - 0.45 * st))
    ps.rot("Spine", "X", lean * 0.5)
    ps.rot("Spine1", "X", lean * 0.3)
    ps.rot("Spine2", "X", lean * 0.2)
    # dada berputar berlawanan panggul, dibagi ke 3 ruas tulang belakang (rotasi terbesar di torakal);
    # bahu ±2x panggul (Lang 2023). Net dada = yaw * (1 - TWIST).
    tw = TWIST if st < 0.5 else 1.6                 # jalan: putaran dada lebih kecil
    for b, w in (("Spine", 0.2), ("Spine1", 0.35), ("Spine2", 0.45)):
        ps.rot(b, "Z", -yaw * tw * w)
    ps.rot("Neck", "Z", -yaw * (1 - tw) * 0.9)  # kepala hampir diam menghadap depan (sisa 10% = tidak kaku)
    ps.rot("Neck", "X", -lean * 0.5)                # pandangan lurus ke depan
    ps.rot("Head", "X", -g["lean"] * 0.45)
    for side, sgn, off in SIDES:
        hip, knee, ankle, toe = gt.joints(phase + off, sgn)
        ps.rot(side + "UpLeg", "Z", -yaw)           # kaki tetap lurus ke depan walau panggul berputar
        ps.rot(side + "UpLeg", "Y", -obl)           # paha tetap tegak walau panggul miring (= adduksi pinggul relatif panggul)
        ps.rot(side + "UpLeg", "Y", sgn * ADDUCT)   # kaki mendarat di bawah badan (rest agak terbuka)
        ps.rot(side + "UpLeg", "X", -hip)
        ps.rot(side + "Leg", "X", knee)
        ps.rot(side + "Foot", "X", ankle)
        ps.rot(side + "Foot", "Y", -sgn * ADDUCT)   # telapak tetap rata (tidak miring ke dalam karena paha dirapatkan)
        ps.rot(side + "ToeBase", "X", toe)          # jari tetap rata di tanah saat tumit naik
    # lengan berayun dari bahu, berlawanan kaki: lengan kiri paling depan saat paha kanan paling depan
    ab, aa = g["arm"]
    e0, e1 = g["elbow"]
    pk = st + 0.76 * (1 - st) - 0.5
    c = lambda off: math.cos(2 * math.pi * (phase - pk - off))
    # Ayunan depan sedikit ke dalam, belakang lurus: lengan menyeimbangkan putaran badan (Hinrichs 1987),
    # tangan mendekati garis tengah tapi tidak menyilangnya (menyilang = rotasi badan berlebih).
    pose_arms(ps, g["abd"], ab + aa * c(0), ab + aa * c(0.5), e0 + e1 * c(0), e0 + e1 * c(0.5),
              ARM_IN * (1 + c(0)) / 2, ARM_IN * (1 + c(0.5)) / 2, SCAP * aa / 34 * c(0), SCAP * aa / 34 * c(0.5))
    ps.lift(gt.hip_z(phase) - gt.leg.H[1] - gt.leg.z0)


def check_gait(ps, gt, n):
    """Ukur kaki stance: titik tumpu (tumit, atau ujung jari setelah tumit naik) harus di tanah dan
    bergerak mundur tepat = speed (tidak selip); titik terendah kedua kaki tidak boleh menembus tanah."""
    g, st = gt.g, gt.g["stance"]
    err_z = slip = 0.0
    low, low_at = 1.0, ""
    for side, sgn, off in SIDES:
        starts = {}
        heel, tip = [(b, p) for b, p in ps.contacts if b.startswith(side)][0::2]
        for f in range(n):
            ph = f / n
            pose_gait(ps, gt, ph)
            for b, p in ps.contacts:
                if b.startswith(side) and (z := ps.point(b, p).z) < low:
                    low, low_at = z, f"kaki {side} fase {(ph + off) % 1.0:.2f}"
            phl = (ph + off) % 1.0
            if phl > st:
                continue
            key = heel if smooth_keys(g["pitch"], phl / st) <= 0 else tip
            w = ps.point(*key)
            fwd = -w.y + g["speed"] * phl * gt.T        # konstan bila tidak selip
            starts.setdefault(key[0], fwd)
            err_z, slip = max(err_z, abs(w.z)), max(slip, abs(fwd - starts[key[0]]))
    return err_z, slip, low, low_at


def pose_idle(ps, t):
    ps.reset()
    ps.curl_fingers(22)
    br = math.sin(2 * math.pi * t)
    ps.rot("Hips", "Y", 1.2 * math.sin(2 * math.pi * t * 0.5 + 0.3))
    ps.rot("Spine1", "X", -1.0 * br)
    ps.rot("Spine2", "X", -0.8 * br)
    ps.rot("Head", "X", 0.8 * br)
    for side, sgn in (("Left", 1), ("Right", -1)):
        ps.rot(side + "UpLeg", "Y", sgn * 6.0)      # berdiri: kaki selebar panggul (±21 cm)
        ps.rot(side + "Leg", "X", 4)
        ps.rot(side + "Foot", "X", -3)
        ps.rot(side + "Foot", "Y", -sgn * 6.0)
    pose_arms(ps, 38, 2 + 1.5 * br, 2 - 1.5 * br, -30, -30)
    ps.lift(-ps.ground_z())


def build_actions(rig):
    global OBL_SIGN
    ps = Poser(rig)
    rig.animation_data_create()
    ps.reset()
    # rotasi +Y menurunkan titik di +x -> pilih tanda yang menurunkan sisi kanan saat kaki kiri menapak
    OBL_SIGN = 1.0 if ps.head("RightUpLeg").x > ps.head("Hips").x else -1.0
    for side, sgn, _ in SIDES:
        ps.rot(side + "UpLeg", "Y", sgn * ADDUCT)
        ps.rot(side + "Foot", "Y", -sgn * ADDUCT)
    leg = Leg2D(ps, "Left")
    made = []
    specs = [("Idle", IDLE_FRAMES, lambda f, n: pose_idle(ps, f / n))]
    for name, g in GAITS.items():
        n = round(FPS * 120 / g["cadence"])
        gt = Gait(g, leg)
        ez, sl, low, low_at = check_gait(ps, gt, n)
        print(f"[SK_Runner_Anim] cek {name}: titik tumpu dari tanah maks {ez * 1000:.1f} mm, "
              f"selip {sl * 1000:.1f} mm, titik terendah {low * 1000:.1f} mm ({low_at}), "
              f"osilasi vertikal {gt.vo() * 100:.1f} cm, "
              f"kontak {gt.Lc:.2f} m, tibia saat mendarat {leg.a2 + gt.stance_joints(0.0)[0] - gt.stance_joints(0.0)[1]:+.1f}°")
        if os.environ.get("SK_NOCHECK") is None:
            assert ez < 0.01 and sl < 0.01 and low > -0.01, name
        specs.append((name, n, (lambda gt: lambda f, n: pose_gait(ps, gt, f / n))(gt)))
    for name, n, poser in specs:
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        rig.animation_data.action = act
        for f in range(n + 1):                      # frame n = frame 0 -> loop mulus
            poser(f, n)
            ps.key(f)
        act.frame_range = (0, n)
        made.append((name, n))
        print(f"[SK_Runner_Anim] {name}: {n} frame"
              + (f", cadence {GAITS[name]['cadence']} spm" if name in GAITS else ""))
    rig.animation_data.action = None
    ps.reset()
    return made


def previews(rig, made, pdir):
    import tempfile
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 300, 420
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.55, 0.6, 0.66, 1), 0.9
    sc.world = w
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(55), 0, math.radians(-35))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", 2.0
    sc.camera = cam
    tmp = tempfile.mkdtemp(dir=pdir)
    for name, n in made:
        act = bpy.data.actions[name]
        rig.animation_data.action = act
        for view, loc in (("side", (5, 0, 0.95)), ("34", (3, -4, 1.4))):
            cam.location = loc
            cam.rotation_euler = (Vector((0, 0, 0.95)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
            frames = [round(n * k / 6) for k in range(6)]
            files = []
            for i, f in enumerate(frames):
                sc.frame_set(f)
                sc.render.filepath = os.path.join(tmp, f"{name}_{view}_{i}.png")
                bpy.ops.render.render(write_still=True)
                files.append(sc.render.filepath)
            subprocess.run(["montage", *files, "-tile", "6x1", "-geometry", "+0+0",
                            os.path.join(pdir, f"anim_{name}_{view}.png")], check=True)
    rig.animation_data.action = None


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    rig = bpy.data.objects["SK_Runner"]
    bpy.context.scene.render.fps, bpy.context.scene.render.fps_base = FPS, 1.0   # FBX memakai fps scene
    for a in list(bpy.data.actions):                # jalankan ulang = bangun ulang
        bpy.data.actions.remove(a)
    made = build_actions(rig)
    assert len(made) == 6 and all(n > 10 for _, n in made), made
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig]
    for o in meshes + [rig]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(
        filepath=FBX, use_selection=True, object_types={"ARMATURE", "MESH"},
        apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y",
        apply_unit_scale=True, use_space_transform=True, bake_space_transform=False,
        add_leaf_bones=False, mesh_smooth_type="FACE", path_mode="RELATIVE",
        bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
        bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0)
    print(f"[SK_Runner_Anim] saved {BLEND} + {FBX}")
    pdir = os.environ.get("SK_PREVIEW_DIR")
    if pdir:
        previews(rig, made, pdir)


main()
