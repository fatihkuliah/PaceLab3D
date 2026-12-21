"""SK_Runner — karakter pelari "kalcer" (tanpa armature), procedural.

Jalankan dari root project:
    blender -b --factory-startup --python "Blender/scripts/SK_Runner.py"
Preview opsional: set env SK_PREVIEW_DIR=/path (render setelah .blend disimpan).

Outfit (terinspirasi, bukan replika 1:1, tanpa logo/teks merek):
  sepatu  : gaya Adidas Adizero Evo SL (upper putih, midsole tebal, 3 strip hitam)
  kaos    : gaya Satisfy MothTech muscle tee (boxy, tanpa lengan, lubang "ngengat")
  jam     : gaya Garmin Forerunner 965 (case bulat 47 mm, 5 tombol, strap 22 mm)
  + topi lari, kacamata sport wrap-around, kaos kaki crew putih, split shorts hitam

Metode: badan = cincin vertex di-loft (bmesh) -> mirror X -> Subdivision 1.
Aksesori (sepatu, topi, kacamata, jam) dibangun analitik lalu di-join.
Tiap bagian punya vertex group `part_*` untuk memudahkan weight painting
(mis. part_cap + part_glasses -> 100% bone Head, part_watch -> LowerArm.L).
Kiri karakter = +X, menghadap -Y.
"""
import bpy, bmesh, math, os, random
from mathutils import Vector

# ---------------------------------------------------------------- parameter
NAME = "SK_Runner"
MAX_TRIS = 25000
MAX_GAP_LEG, MAX_GAP_ARM = 0.045, 0.04
MATS = {               # nama: (RGBA linear, roughness, metallic)
    "M_Skin":        ((0.55, 0.32, 0.21, 1), 0.60, 0.0),
    "M_Hair":        ((0.015, 0.012, 0.010, 1), 0.55, 0.0),
    "M_Shirt":       ((0.56, 0.52, 0.44, 1), 0.90, 0.0),   # "aged lunar rock"
    "M_Shorts":      ((0.012, 0.012, 0.014, 1), 0.75, 0.0),
    "M_White":       ((0.90, 0.90, 0.88, 1), 0.70, 0.0),   # kaos kaki, midsole, tali, patch
    "M_ShoeUpper":   ((0.78, 0.80, 0.82, 1), 0.85, 0.0),
    "M_BlackGear":   ((0.010, 0.010, 0.012, 1), 0.40, 0.0),  # outsole, strip, frame, jam
    "M_Cap":         ((0.86, 0.82, 0.72, 1), 0.85, 0.0),
    "M_Lens":        ((0.95, 0.30, 0.05, 1), 0.08, 1.0),   # lensa mirror oranye
    "M_WatchScreen": ((0.02, 0.05, 0.08, 1), 0.10, 0.0),
}
(SKIN, HAIR, SHIRT, SHORTS, WHITE, UPPER, BLACK, CAP, LENS, SCREEN) = range(10)

# Torso: setengah ring 9 vertex (depan-tengah -> sisi -> belakang-tengah)
# (z, rx, ry_depan, ry_belakang, cy, material interval dari ring sebelumnya, tag)
HIP_DROP = 0.07
CROTCH = (0.0, 0.005, 0.80)
TORSO_POW = 0.85       # <1 = penampang lebih kotak
TORSO = [
    (0.920, 0.170, 0.100, 0.122, 0.0, SHORTS, "hip"),
    (0.975, 0.166, 0.098, 0.120, 0.0, SHORTS, ""),
    (0.955, 0.182, 0.114, 0.132, 0.0, SHIRT, "hem"),      # lipatan: ujung kaos menjuntai
    (1.000, 0.178, 0.112, 0.126, 0.0, SHIRT, ""),
    (1.060, 0.170, 0.106, 0.110, 0.0, SHIRT, "waist"),
    (1.120, 0.168, 0.106, 0.104, 0.0, SHIRT, ""),
    (1.180, 0.173, 0.110, 0.104, -0.004, SHIRT, ""),
    (1.240, 0.181, 0.117, 0.107, -0.006, SHIRT, "chest"),
    (1.300, 0.187, 0.122, 0.109, -0.006, SHIRT, "A"),      # ketiak
    (1.365, 0.199, 0.113, 0.107, -0.004, SHIRT, "B"),
    (1.430, 0.205, 0.085, 0.091, 0.004, SHIRT, "C"),       # puncak bahu
    (1.468, 0.086, 0.066, 0.072, 0.007, SHIRT, "neckbase"),
    (1.474, 0.066, 0.056, 0.062, 0.009, SHIRT, ""),        # rib kerah
    (1.500, 0.056, 0.052, 0.058, 0.010, SKIN, "neck"),
]
# Kepala: rahang manual, tengkorak mengikuti elipsoid (dipakai juga topi & kacamata)
HEAD_C = Vector((0.0, 0.002, 1.650))
HEAD_R = Vector((0.078, 0.098, 0.102))
JAW = [   # (z, rx, ry_depan, ry_belakang, cy)
    (1.515, 0.050, 0.068, 0.060, 0.006),
    (1.535, 0.062, 0.086, 0.070, 0.004),
    (1.565, 0.070, 0.094, 0.084, 0.002),
    (1.600, 0.0755, 0.097, 0.094, 0.002),   # hidung
]
SKULL_Z = [1.635, 1.668, 1.700, 1.727, 1.744]
NOSE_OUT, EAR_OUT = 0.006, 0.004

# Lengan: A-pose. (t dari SHOULDER, r_tebal, r_lebar(Y), material)
SHOULDER = Vector((0.198, 0.0, 1.385))
ARM_ANGLE = 45.0
ELBOW_T, WRIST_T = 0.29, 0.54
ARM = [
    (0.050, 0.070, 0.070, SHIRT), (0.085, 0.068, 0.069, SHIRT),   # bahu muscle tee
    (0.080, 0.059, 0.061, SHIRT),                                   # lipatan lubang lengan
    (0.110, 0.057, 0.059, SKIN), (0.160, 0.054, 0.056, SKIN), (0.220, 0.048, 0.049, SKIN),
    (0.265, 0.043, 0.043, SKIN), (0.290, 0.042, 0.042, SKIN), (0.315, 0.043, 0.043, SKIN),
    (0.360, 0.046, 0.047, SKIN), (0.430, 0.039, 0.040, SKIN), (0.500, 0.031, 0.034, SKIN),
    (0.520, 0.029, 0.033, SKIN), (0.540, 0.028, 0.034, SKIN), (0.560, 0.026, 0.037, SKIN),
]
HAND = [(0.585, 0.020, 0.043), (0.62, 0.020, 0.050), (0.67, 0.018, 0.049),
        (0.71, 0.015, 0.041), (0.735, 0.009, 0.025)]
THUMB = [(0.022, 0.85), (0.045, 0.75), (0.065, 0.5)]

# Kaki: ring penuh 10 vertex. (z, cx, cy, rx, ry, tilt, material)
KNEE_Z, ANKLE_Z = 0.49, 0.11
LEG = [
    (0.815, 0.097, 0.0, 0.086, 0.098, 0.035, SHORTS),
    (0.760, 0.097, 0.0, 0.090, 0.099, 0.0, SHORTS),
    (0.722, 0.097, 0.0, 0.096, 0.104, 0.0, SHORTS),    # ujung split shorts (longgar)
    (0.738, 0.096, 0.0, 0.078, 0.086, 0.0, SHORTS),    # lipatan dalam
    (0.690, 0.095, 0.0, 0.076, 0.084, 0.0, SKIN),
    (0.620, 0.093, -0.002, 0.070, 0.078, 0.0, SKIN),
    (0.560, 0.091, -0.003, 0.062, 0.068, 0.0, SKIN),
    (0.520, 0.089, -0.004, 0.055, 0.059, 0.0, SKIN),
    (0.490, 0.088, -0.004, 0.053, 0.057, 0.0, SKIN),   # lutut
    (0.460, 0.087, -0.002, 0.051, 0.055, 0.0, SKIN),
    (0.400, 0.086, 0.008, 0.057, 0.065, 0.0, SKIN),    # betis
    (0.330, 0.085, 0.010, 0.053, 0.060, 0.0, SKIN),
    (0.262, 0.0845, 0.010, 0.045, 0.050, 0.0, SKIN),
    (0.268, 0.0845, 0.010, 0.050, 0.055, 0.0, WHITE),  # tepi atas kaos kaki crew
    (0.230, 0.084, 0.010, 0.046, 0.050, 0.0, WHITE),
    (0.150, 0.083, 0.010, 0.039, 0.043, 0.0, WHITE),
    (0.110, 0.083, 0.010, 0.038, 0.043, 0.0, WHITE),   # pergelangan kaki
    (0.060, 0.083, 0.004, 0.036, 0.044, 0.0, WHITE),   # masuk ke dalam sepatu
]

# Sepatu (s = 0 tumit -> 1 ujung jari). Kurva = titik kontrol (s, nilai)
FOOT_X, HEEL_Y, TOE_Y = 0.083, 0.090, -0.205
SHOE_SECTIONS = 28
SH_WU = [(0, 0.014), (0.04, 0.029), (0.12, 0.037), (0.30, 0.040), (0.50, 0.043),
         (0.68, 0.049), (0.80, 0.047), (0.90, 0.040), (0.97, 0.027), (1, 0.013)]
SH_FLARE = [(0, 0.007), (0.15, 0.009), (0.5, 0.006), (0.75, 0.005), (1, 0.003)]
SH_ZB = [(0, 0.024), (0.06, 0.008), (0.15, 0.0), (0.60, 0.0), (0.75, 0.004), (0.88, 0.016), (1, 0.036)]
SH_STACK = [(0, 0.032), (0.10, 0.041), (0.40, 0.038), (0.70, 0.031), (0.90, 0.022), (1, 0.012)]
SH_ZU = [(0, 0.092), (0.05, 0.108), (0.20, 0.100), (0.33, 0.106), (0.40, 0.116), (0.50, 0.100),
         (0.65, 0.080), (0.80, 0.068), (0.92, 0.064), (1, 0.056)]
SH_ARC = [12, 35, 60, 90, 120, 145, 168]
STRIPE_S0, STRIPE_STEP, STRIPE_LEAN, STRIPE_HALF_W = 0.37, 0.078, 0.12, 0.0085
LACE_S = [0.44, 0.49, 0.54, 0.59, 0.64]
HOLE_SIZE = 0.006      # lubang "ngengat" kaos

# Topi
CAP_OFF, CAP_FRONT_Z, CAP_SLOPE = 0.007, 1.688, 0.14
BRIM_LEN, BRIM_HALF_ANGLE, BRIM_DROOP = 0.082, 50.0, 0.22
# Kacamata
GL_TOP_Z, GL_H, GL_HALF_ANGLE = 1.657, 0.046, 66.0
GL_OFF = Vector((0.010, 0.017, 0))
# Jam (lengan kiri)
WATCH_T, WATCH_R, WATCH_H, STRAP_W = 0.505, 0.0235, 0.012, 0.022

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BLEND = os.path.join(ROOT, "Blender", NAME + ".blend")
FBX = os.path.join(ROOT, "Blender", "export", NAME + ".fbx")


# ---------------------------------------------------------------- helper
def sp(v, p):
    return math.copysign(abs(v) ** p, v)


def curve(s, pts):
    """Interpolasi smoothstep antar titik kontrol."""
    if s <= pts[0][0]:
        return pts[0][1]
    for (s0, v0), (s1, v1) in zip(pts, pts[1:]):
        if s <= s1:
            t = (s - s0) / (s1 - s0)
            t = t * t * (3 - 2 * t)
            return v0 + (v1 - v0) * t
    return pts[-1][1]


def densify(specs, max_gap, n_num):
    """Sisipkan ring di antara spec yang berjauhan; kolom setelah n_num disalin dari ujung."""
    out = [specs[0]]
    for a, b in zip(specs, specs[1:]):
        n = max(1, math.ceil(abs(b[0] - a[0]) / max_gap - 1e-6))
        for i in range(1, n + 1):
            out.append(tuple(x + (y - x) * i / n for x, y in zip(a[:n_num], b[:n_num])) + b[n_num:])
    return out


def loft(bm, a, b, mat, closed=True, skip=()):
    n = len(a)
    for j in range(n if closed else n - 1):
        if j in skip:
            continue
        k = (j + 1) % n
        f = bm.faces.new((a[j], a[k], b[k], b[j]))
        f.material_index = mat(j) if callable(mat) else mat


def cap_ring(bm, s, mat):
    n = len(s)
    faces = [(s[0], s[1], s[-1])]
    faces += [(s[i], s[i + 1], s[n - 1 - i], s[n - i]) for i in range(1, n // 2 - 1)]
    faces += [(s[n // 2 - 1], s[n // 2], s[n // 2 + 1])]
    for f in faces:
        bm.faces.new(f).material_index = mat


def box_strip(bm, pts, wvecs, nvecs, w, t, mat):
    """Pita berpenampang kotak (w x t) sepanjang pts; tertutup di kedua ujung."""
    rings = []
    for c, wv, nv in zip(pts, wvecs, nvecs):
        a, n = wv.normalized() * w / 2, nv.normalized() * t / 2
        rings.append([bm.verts.new(c - a - n), bm.verts.new(c + a - n),
                      bm.verts.new(c + a + n), bm.verts.new(c - a + n)])
    for r0, r1 in zip(rings, rings[1:]):
        loft(bm, r0, r1, mat)
    bm.faces.new(rings[0]).material_index = mat
    bm.faces.new(rings[-1][::-1]).material_index = mat


def box(bm, c, ax, ay, az, mat):
    """Kotak dari pusat + tiga setengah-sumbu."""
    v = [bm.verts.new(c + sx * ax + sy * ay + sz * az)
         for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    for idx in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([v[i] for i in idx]).material_index = mat


def torso_ring(bm, z, rx, ryf, ryb, cy, drop=0.0, pw=TORSO_POW):
    vs = []
    for i in range(9):
        th = i * math.pi / 8
        s, c = math.sin(th), math.cos(th)
        x = 0.0 if i in (0, 8) else rx * sp(s, pw)
        y = cy - (ryf if c > 0 else ryb) * sp(c, pw)
        vs.append(bm.verts.new((x, y, z - drop * c * c)))
    return vs


def leg_ring(bm, cx, cy, cz, rx, rf, tilt_z=0.0):
    """10 vertex: idx0 dalam-depan, 4 luar, 8 dalam-belakang, 9 dalam."""
    vs = []
    for j in range(10):
        al = math.radians(306 + 36 * j)
        s, c = math.sin(al), math.cos(al)
        vs.append(bm.verts.new((cx + rx * s, cy - rf * c, cz + tilt_z * s)))
    return vs


def arm_frame():
    a = math.radians(ARM_ANGLE)
    return (Vector((math.cos(a), 0, -math.sin(a))),      # d: sepanjang lengan
            Vector((math.sin(a), 0, math.cos(a))),       # u: sisi luar/atas (punggung tangan)
            Vector((0, 1, 0)))


def head_ell(z):
    return math.sqrt(max(0.0, 1 - ((z - HEAD_C.z) / HEAD_R.z) ** 2))


# ---------------------------------------------------------------- badan
def build_half(bm):
    # --- torso + leher + kepala
    specs = [(z, rx, rf, rb, cy, m, tag, TORSO_POW) for z, rx, rf, rb, cy, m, tag in TORSO]
    n_torso = len(specs)
    for z, rx, rf, rb, cy in JAW:
        specs.append((z, rx, rf, rb, cy, None, "jaw", 1.0))
    for z in SKULL_Z:
        e = head_ell(z)
        specs.append((z, HEAD_R.x * e, HEAD_R.y * e, HEAD_R.y * e, HEAD_C.y, None, "skull", 1.0))
    tags = [s[6] for s in specs]
    iA, iC = tags.index("A"), tags.index("C")
    assert iC == iA + 2
    rings = [torso_ring(bm, s[0], s[1], s[2], s[3], s[4],
                        drop=HIP_DROP if i == 0 else 0.0, pw=s[7]) for i, s in enumerate(specs)]

    def head_mat(zmid):
        return lambda j: HAIR if (zmid > 1.64 and j >= 3) or (zmid > 1.575 and j >= 4) else SKIN
    for i in range(len(rings) - 1):
        m = specs[i + 1][5]
        if m is None:
            m = head_mat((specs[i][0] + specs[i + 1][0]) / 2)
        skip = (3, 4) if iA <= i < iC else ()
        loft(bm, rings[i], rings[i + 1], m, closed=False, skip=skip)
    A, B, C = rings[iA], rings[iA + 1], rings[iC]
    bm.verts.remove(B[4])
    nose = n_torso + len(JAW) - 1
    rings[nose][0].co.y -= NOSE_OUT
    rings[nose][1].co.y -= NOSE_OUT * 0.25
    rings[nose + 1][0].co.y -= NOSE_OUT * 0.30
    rings[nose - 1][0].co.y -= 0.004           # bibir
    for r in (nose, nose + 1):                 # telinga
        rings[r][4].co.x += EAR_OUT
        rings[r][4].co.y += 0.006

    # tutup kepala: grid 2x4
    R = rings[-1]
    apex = Vector((0, HEAD_C.y, HEAD_C.z + HEAD_R.z))

    def mid(v):
        p = v.co.lerp(apex, 0.5)
        p.z = v.co.z + (apex.z - v.co.z) * 0.8
        return bm.verts.new(p)
    G = {(0, 0): R[0], (1, 0): R[1], (2, 0): R[2], (2, 1): R[3], (2, 2): R[4],
         (2, 3): R[5], (2, 4): R[6], (1, 4): R[7], (0, 4): R[8],
         (0, 2): bm.verts.new(apex), (0, 1): mid(R[0]), (0, 3): mid(R[8]),
         (1, 1): mid(R[2]), (1, 2): mid(R[4]), (1, 3): mid(R[6])}
    for c in range(2):
        for r in range(4):
            bm.faces.new((G[c, r], G[c + 1, r], G[c + 1, r + 1], G[c, r + 1])).material_index = HAIR

    # --- lengan
    d, u, Y = arm_frame()

    def arm_ring(t, ru, ry):
        c = SHOULDER + t * d
        return [bm.verts.new(c - ru * math.cos((k - 1) * math.pi / 4) * u
                             + ry * math.sin((k - 1) * math.pi / 4) * Y) for k in range(8)]
    prev = [A[3], A[4], A[5], B[5], C[5], C[4], C[3], B[3]]
    arm = [ARM[0]] + densify(ARM, MAX_GAP_ARM, 3)
    for t, ru, ry, m in arm:
        cur = arm_ring(t, ru, ry)
        loft(bm, prev, cur, m)
        prev = cur
    hands = []
    for i, s_ in enumerate(HAND):
        cur = arm_ring(*s_)
        loft(bm, prev, cur, SKIN, skip=(6, 7) if i == 1 else ())
        hands.append(cur)
        prev = cur
    cap_ring(bm, prev[7:] + prev[:7], SKIN)
    h1, h2 = hands[0], hands[1]
    loop = [h1[6], h1[7], h1[0], h2[0], h2[7], h2[6]]
    cen = sum((v.co for v in loop), Vector()) / 6
    tdir = (-0.6 * Y + 0.8 * d).normalized()
    prev = loop
    for ln, sc in THUMB:
        cur = [bm.verts.new(cen + tdir * ln + (v.co - cen) * sc) for v in loop]
        loft(bm, prev, cur, SKIN)
        prev = cur
    cap_ring(bm, prev[1:] + prev[:1], SKIN)

    # --- kaki (ujungnya ditutup di dalam sepatu)
    prev = rings[0] + [bm.verts.new(CROTCH)]
    for z, cx, cy, rx, ry, tilt, m in [LEG[0]] + densify(LEG, MAX_GAP_LEG, 6):
        cur = leg_ring(bm, cx, cy, z, rx, ry, tilt_z=tilt)
        loft(bm, prev, cur, m)
        prev = cur
    cap_ring(bm, prev[9:] + prev[:9], WHITE)


def shirt_details(bm):
    """Setelah subsurf: lubang 'ngengat' + patch logo oval di dada kiri."""
    bm.faces.ensure_lookup_table()
    shirt = [f for f in bm.faces if f.material_index == SHIRT]
    logo = min((f for f in shirt if f.normal.y < -0.6),
               key=lambda f: (f.calc_center_median() - Vector((0.085, -0.12, 1.335))).length)
    bmesh.ops.inset_individual(bm, faces=[logo], thickness=0.004, depth=0.0015)
    logo.material_index = WHITE
    rng = random.Random(11)
    cand = [f for f in shirt if f is not logo and 1.03 < f.calc_center_median().z < 1.36
            and abs(f.calc_center_median().x) < 0.15 and abs(f.normal.z) < 0.5]
    holes = []
    for f in rng.sample(cand, 60):
        c = f.calc_center_median()
        if all((c - h).length > 0.07 for h in holes) and (c - logo.calc_center_median()).length > 0.06:
            holes.append(c)
            th = min(e.calc_length() for e in f.edges) / 2 - HOLE_SIZE / 2
            if th <= 0.001:
                continue
            bmesh.ops.inset_individual(bm, faces=[f], thickness=th, depth=-0.001)
            f.material_index = SKIN
        if len(holes) >= 14:
            break


def blob(bm, c, r, mat, taper=0.0, lean=0.0):
    """Elipsoid kecil; taper menyempitkan bagian atas, lean menggeser atas ke +Y."""
    vs = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=7, radius=1.0)["verts"]
    for v in vs:
        t = (v.co.z + 1) / 2
        k = 1 - taper * t
        v.co = Vector(c) + Vector((v.co.x * r[0] * k, v.co.y * r[1] * k + lean * t, v.co.z * r[2]))
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = mat


def build_face(bm):
    fy = HEAD_C.y - HEAD_R.y
    blob(bm, (0, fy - 0.006, 1.620), (0.0155, 0.019, 0.030), SKIN, taper=0.55, lean=0.012)   # hidung
    for sgn in (-1, 1):
        blob(bm, (sgn * (HEAD_R.x + 0.001), 0.016, 1.627), (0.007, 0.014, 0.027), SKIN, taper=-0.25)


# ---------------------------------------------------------------- sepatu
def shoe_surface(cx, s, ang):
    """Titik pada upper: ang 0 = sisi +X, 90 = puncak, 180 = sisi -X."""
    a = math.radians(ang)
    zm = curve(s, SH_ZB) + curve(s, SH_STACK)
    y = HEEL_Y + (TOE_Y - HEEL_Y) * s
    return Vector((cx + curve(s, SH_WU) * sp(math.cos(a), 0.8), y,
                   zm + (curve(s, SH_ZU) - zm) * math.sin(a) ** 0.7))


def shoe_normal(cx, s, ang):
    p = shoe_surface(cx, s, ang)
    zm = curve(s, SH_ZB) + curve(s, SH_STACK)
    return (p - Vector((cx, p.y, zm - 0.01))).normalized()


def build_shoe(bm, cx):
    rings = []
    for i in range(SHOE_SECTIONS + 1):
        s = i / SHOE_SECTIONS
        y = HEEL_Y + (TOE_Y - HEEL_Y) * s
        wu, zb = curve(s, SH_WU), curve(s, SH_ZB)
        wm, zm = wu + curve(s, SH_FLARE), zb + curve(s, SH_STACK)
        pts = [(k * wm, zb) for k in (-0.8, -0.4, 0.0, 0.4, 0.8)]
        pts += [(wm, zb + 0.006), (wm + 0.002, (zb + zm) / 2), (wm - 0.001, zm)]
        pts += [(p.x - cx, p.z) for p in (shoe_surface(cx, s, a) for a in SH_ARC)]
        pts += [(-wm + 0.001, zm), (-wm - 0.002, (zb + zm) / 2), (-wm, zb + 0.006)]
        rings.append([bm.verts.new((cx + x, y, z)) for x, z in pts])
    seg_mat = [BLACK] * 5 + [WHITE] * 2 + [UPPER] * 8 + [WHITE] * 2 + [BLACK]
    for r0, r1 in zip(rings, rings[1:]):
        loft(bm, r0, r1, lambda j: seg_mat[j])
    bm.faces.new(rings[0]).material_index = WHITE
    bm.faces.new(rings[-1][::-1]).material_index = WHITE

    # tiga strip di sisi luar & dalam: atas condong ke depan
    for side in (0, 180):
        for k in range(3):
            pts, wv, nv = [], [], []
            for q in range(6):
                f = q / 5
                s = STRIPE_S0 + STRIPE_STEP * k + STRIPE_LEAN * f
                ang = abs(side - (6 + 58 * f))
                n = shoe_normal(cx, s, ang)
                pts.append(shoe_surface(cx, s, ang) + n * 0.0012)
                wv.append(Vector((0, 1, 0)))
                nv.append(n)
            box_strip(bm, pts, wv, nv, STRIPE_HALF_W * 2, 0.0024, BLACK)
    # tali sepatu
    for s in LACE_S:
        pts, wv, nv = [], [], []
        for q in range(7):
            ang = 58 + 64 * q / 6
            n = shoe_normal(cx, s, ang)
            pts.append(shoe_surface(cx, s, ang) + n * 0.002)
            wv.append(Vector((0, 1, 0)))
            nv.append(n)
        box_strip(bm, pts, wv, nv, 0.006, 0.004, WHITE)
    # pull tab tumit
    p = shoe_surface(cx, 0.0, 90)
    box(bm, p + Vector((0, -0.006, 0.006)), Vector((0.008, 0, 0)), Vector((0, 0.002, 0)),
        Vector((0, 0, 0.014)), BLACK)


# ---------------------------------------------------------------- topi
def cap_point(phi, th, off):
    """phi dari depan (-Y) ke arah +X; th = elevasi."""
    R = HEAD_R + Vector((off, off, off))
    return HEAD_C + Vector((R.x * math.cos(th) * math.sin(phi),
                            -R.y * math.cos(th) * math.cos(phi), R.z * math.sin(th)))


def cap_rim_theta(phi, off):
    lo, hi = -0.5, 1.2
    for _ in range(40):
        m = (lo + hi) / 2
        p = cap_point(phi, m, off)
        target = CAP_FRONT_Z - CAP_SLOPE * (p.y - (HEAD_C.y - HEAD_R.y))
        lo, hi = (m, hi) if p.z < target else (lo, m)
    return lo


def build_cap(bm):
    n, rows = 32, 7
    rings = []
    inner = [bm.verts.new(cap_point(2 * math.pi * i / n, cap_rim_theta(2 * math.pi * i / n, 0.0), -0.002))
             for i in range(n)]
    for r in range(rows):
        ring = []
        for i in range(n):
            phi = 2 * math.pi * i / n
            t0 = cap_rim_theta(phi, CAP_OFF)
            ring.append(bm.verts.new(cap_point(phi, t0 + (math.pi / 2 - t0) * r / rows, CAP_OFF)))
        rings.append(ring)
    loft(bm, inner, rings[0], CAP)
    for r0, r1 in zip(rings, rings[1:]):
        loft(bm, r0, r1, CAP)
    top = bm.verts.new(cap_point(0, math.pi / 2, CAP_OFF))
    for i in range(n):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % n], top)).material_index = CAP
    box(bm, top.co + Vector((0, 0, 0.002)), Vector((0.006, 0, 0)), Vector((0, 0.006, 0)),
        Vector((0, 0, 0.002)), CAP)                     # kancing atas

    # brim: grid atas + bawah, dijahit di tepi
    nu, nv = 14, 5
    out = Vector((0, -1, -BRIM_DROOP)).normalized()
    ha = math.radians(BRIM_HALF_ANGLE)

    def brim(u, v, dz):
        phi = u * ha
        base = cap_point(phi, cap_rim_theta(phi, CAP_OFF), CAP_OFF - 0.002)
        p = base + out * (BRIM_LEN * (1 - 0.35 * u * u) * v)
        p.x *= 1 - 0.10 * v
        p.z += dz - 0.006 * u * u * v
        return p
    top_g = [[bm.verts.new(brim(-1 + 2 * i / nu, j / nv, 0.0)) for j in range(nv + 1)] for i in range(nu + 1)]
    bot_g = [[bm.verts.new(brim(-1 + 2 * i / nu, j / nv, -0.004)) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((top_g[i][j], top_g[i][j + 1], top_g[i + 1][j + 1], top_g[i + 1][j])).material_index = CAP
            bm.faces.new((bot_g[i][j], bot_g[i + 1][j], bot_g[i + 1][j + 1], bot_g[i][j + 1])).material_index = BLACK
        bm.faces.new((top_g[i][nv], bot_g[i][nv], bot_g[i + 1][nv], top_g[i + 1][nv])).material_index = CAP
        bm.faces.new((top_g[i][0], top_g[i + 1][0], bot_g[i + 1][0], bot_g[i][0])).material_index = CAP
    for j in range(nv):
        bm.faces.new((top_g[0][j], bot_g[0][j], bot_g[0][j + 1], top_g[0][j + 1])).material_index = CAP
        bm.faces.new((top_g[nu][j], top_g[nu][j + 1], bot_g[nu][j + 1], bot_g[nu][j])).material_index = CAP


# ---------------------------------------------------------------- kacamata
def build_glasses(bm):
    R = HEAD_R + GL_OFF
    ha = math.radians(GL_HALF_ANGLE)
    nu = 20

    def lens(u, v, inset):
        phi = u * ha
        top = GL_TOP_Z - 0.005 * u * u
        h = GL_H - 0.018 * u * u - 0.015 * math.exp(-(u / 0.13) ** 2) * v
        return Vector((HEAD_C.x + (R.x - inset) * math.sin(phi),
                       HEAD_C.y - (R.y - inset) * math.cos(phi), top - h * v))
    vs = (0.0, 0.5, 1.0)
    front = [[bm.verts.new(lens(-1 + 2 * i / nu, v, 0.0)) for v in vs] for i in range(nu + 1)]
    back = [[bm.verts.new(lens(-1 + 2 * i / nu, v, 0.003)) for v in vs] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(2):
            bm.faces.new((front[i][j], front[i + 1][j], front[i + 1][j + 1], front[i][j + 1])).material_index = LENS
            bm.faces.new((back[i][j], back[i][j + 1], back[i + 1][j + 1], back[i + 1][j])).material_index = BLACK
        bm.faces.new((front[i][0], back[i][0], back[i + 1][0], front[i + 1][0])).material_index = BLACK
        bm.faces.new((front[i][2], front[i + 1][2], back[i + 1][2], back[i][2])).material_index = BLACK
    for j in range(2):
        bm.faces.new((front[0][j], front[0][j + 1], back[0][j + 1], back[0][j])).material_index = BLACK
        bm.faces.new((front[nu][j], back[nu][j], back[nu][j + 1], front[nu][j + 1])).material_index = BLACK
    # frame atas
    pts, wv, nv = [], [], []
    for i in range(nu + 1):
        u = -1 + 2 * i / nu
        p = lens(u, 0.0, -0.001)
        pts.append(p + Vector((0, 0, 0.001)))
        wv.append(Vector((0, 0, 1)))
        nv.append(Vector((p.x - HEAD_C.x, p.y - HEAD_C.y, 0)))
    box_strip(bm, pts, wv, nv, 0.007, 0.006, BLACK)
    # gagang ke telinga
    for sgn in (-1, 1):
        pts, wv, nv = [], [], []
        for q in range(6):
            f = q / 5
            phi = sgn * (ha + (math.radians(108) - ha) * f)
            off = GL_OFF.x * (1 - f) + 0.005 * f
            p = Vector((HEAD_C.x + (HEAD_R.x + off) * math.sin(phi),
                        HEAD_C.y - (HEAD_R.y + off + (GL_OFF.y - GL_OFF.x) * (1 - f)) * math.cos(phi),
                        GL_TOP_Z - 0.009 - 0.006 * f))
            pts.append(p)
            wv.append(Vector((0, 0, 1)))
            nv.append(Vector((p.x - HEAD_C.x, p.y - HEAD_C.y, 0)))
        box_strip(bm, pts, wv, nv, 0.009 , 0.003, BLACK)


# ---------------------------------------------------------------- jam
def build_watch(bm):
    d, u, Y = arm_frame()
    c = SHOULDER + WATCH_T * d
    spec = [a for a in ARM if a[0] <= WATCH_T][-1], [a for a in ARM if a[0] >= WATCH_T][0]
    f = (WATCH_T - spec[0][0]) / max(1e-6, spec[1][0] - spec[0][0])
    ru = spec[0][1] + (spec[1][1] - spec[0][1]) * f
    ry = spec[0][2] + (spec[1][2] - spec[0][2]) * f
    # strap: cincin berpenampang kotak
    n, rings = 24, []
    for i in range(n):
        th = 2 * math.pi * i / n
        rad = (-math.cos(th) * u * ru + math.sin(th) * Y * ry)
        e = rad.normalized()
        rings.append([bm.verts.new(c + rad - e * 0.0005 - d * STRAP_W / 2),
                      bm.verts.new(c + rad + e * 0.003 - d * STRAP_W / 2),
                      bm.verts.new(c + rad + e * 0.003 + d * STRAP_W / 2),
                      bm.verts.new(c + rad - e * 0.0005 + d * STRAP_W / 2)])
    for i in range(n):
        loft(bm, rings[i], rings[(i + 1) % n], BLACK)
    # case di punggung pergelangan
    base = c + u * (ru + 0.002)
    m = 24
    circ = lambda r, h: [bm.verts.new(base + u * h + r * (math.cos(2 * math.pi * i / m) * d
                                                             + math.sin(2 * math.pi * i / m) * Y))
                         for i in range(m)]
    b0, b1 = circ(WATCH_R, 0.0), circ(WATCH_R, WATCH_H - 0.002)
    b2, b3 = circ(WATCH_R - 0.0015, WATCH_H), circ(WATCH_R - 0.0045, WATCH_H)
    loft(bm, b0, b1, BLACK)
    loft(bm, b1, b2, BLACK)
    loft(bm, b2, b3, BLACK)
    bm.faces.new(b3).material_index = SCREEN
    bm.faces.new(b0[::-1]).material_index = BLACK
    for ang in (35, 0, -35, 145, 215):                   # 5 tombol (3 + 2)
        a = math.radians(ang + 90)
        e = math.cos(a) * d + math.sin(a) * Y
        t = math.cos(a) * Y - math.sin(a) * d
        box(bm, base + u * WATCH_H * 0.5 + e * (WATCH_R + 0.001), e * 0.002, t * 0.003, u * 0.002, BLACK)


# ---------------------------------------------------------------- scene
def wipe():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights,
                 bpy.data.images, bpy.data.curves):
        for b in list(coll):
            coll.remove(b)
    us = bpy.context.scene.unit_settings
    us.system, us.scale_length = "METRIC", 1.0


def make_material(name, rgba, rough, metal):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    m.diffuse_color = rgba
    return m


def to_object(bm, name, group, mats):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    for m in mats:
        me.materials.append(m)
    obj.vertex_groups.new(name=group).add(range(len(me.vertices)), 1.0, "REPLACE")
    return obj


def main():
    wipe()
    mats = [make_material(n, *v) for n, v in MATS.items()]

    # badan
    bm = bmesh.new()
    build_half(bm)
    bmesh.ops.mirror(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], axis="X", merge_dist=1e-5)
    body = to_object(bm, NAME, "part_body", mats)
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
    mod = body.modifiers.new("Subdivision", "SUBSURF")
    mod.levels = mod.render_levels = 1
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new()
    bm.from_mesh(body.data)
    shirt_details(bm)
    bm.to_mesh(body.data)
    bm.free()
    body.vertex_groups["part_body"].add(range(len(body.data.vertices)), 1.0, "REPLACE")

    # aksesori
    parts = []
    for name, group, fn in (("shoeL", "part_shoe_L", lambda b: build_shoe(b, FOOT_X)),
                            ("shoeR", "part_shoe_R", lambda b: build_shoe(b, -FOOT_X)),
                            ("face", "part_body", build_face), ("cap", "part_cap", build_cap), ("glasses", "part_glasses", build_glasses),
                            ("watch", "part_watch", build_watch)):
        bm = bmesh.new()
        fn(bm)
        parts.append(to_object(bm, name, group, mats))
    for p in parts:
        p.select_set(True)
    bpy.ops.object.join()
    obj, me = body, body.data

    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(40))
    me.update()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003)
    bpy.ops.object.mode_set(mode="OBJECT")

    # ---- self-check
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    zs = [v.co.z for v in me.vertices]
    d = obj.dimensions
    print(f"[{NAME}] dims={d.x:.3f} x {d.y:.3f} x {d.z:.3f}  z=[{min(zs):.3f},{max(zs):.3f}] "
          f"verts={len(me.vertices)} tris={tris}")
    print(f"[{NAME}] groups:", [g.name for g in obj.vertex_groups])
    dd, _, _ = arm_frame()
    pt = lambda t: tuple(round(x, 3) for x in (SHOULDER + t * dd))
    print(f"[{NAME}] joints (kiri=+X, cerminkan X):",
          {"hip": (0.092, 0.0, 0.92), "knee": (0.088, 0.0, KNEE_Z), "ankle": (FOOT_X, 0.01, ANKLE_Z),
           "toe": (FOOT_X, -0.13, 0.04), "shoulder": pt(0), "elbow": pt(ELBOW_T), "wrist": pt(WRIST_T),
           "hand_tip": pt(HAND[-1][0]), "neck_base": (0, 0.007, 1.468), "head_base": (0, 0.006, 1.515),
           "head_top": (0, 0, round(HEAD_C.z + HEAD_R.z, 3)), "waist": (0, 0, 1.06), "chest": (0, 0, 1.24)})
    assert abs(min(zs)) < 0.002, min(zs)
    assert 1.74 < max(zs) < 1.80, max(zs)
    assert tris <= MAX_TRIS, tris
    assert len(me.materials) == len(MATS)

    os.makedirs(os.path.dirname(FBX), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=FBX, use_selection=True, object_types={"MESH"},
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        apply_unit_scale=True, use_space_transform=True, bake_space_transform=True,
        add_leaf_bones=False, mesh_smooth_type="FACE")
    print(f"[{NAME}] saved {BLEND} + {FBX}")

    pdir = os.environ.get("SK_PREVIEW_DIR")
    if pdir:
        previews(pdir)


def previews(pdir):
    """Render Eevee setelah .blend disimpan (kamera/lampu tidak ikut tersimpan)."""
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            pass
    sc.render.resolution_x, sc.render.resolution_y = 1000, 1000
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.55, 0.60, 0.66, 1)
    bg.inputs[1].default_value = 0.9
    sc.world = world
    for m in bpy.data.materials:
        m.use_backface_culling = True
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(55), 0, math.radians(-35))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    sc.camera = cam
    views = {"front": ((0, -5, 0.9), 1.95, (0, 0, 0.9)), "side": ((5, 0, 0.9), 1.95, (0, 0, 0.9)),
             "back": ((0, 5, 0.9), 1.95, (0, 0, 0.9)), "34": ((3, -4, 1.6), 1.95, (0, 0, 0.9)),
             "head": ((1.2, -2.5, 1.85), 0.42, (0, -0.02, 1.64)),
             "head_side": ((3, -0.3, 1.66), 0.42, (0, -0.02, 1.64)),
             "torso": ((0.6, -3, 1.4), 0.75, (0, 0, 1.2)),
             "shoes": ((2.2, -2.0, 0.7), 0.48, (0.02, -0.05, 0.09)),
             "shoe_side": ((3, -0.1, 0.12), 0.40, (0.083, -0.06, 0.08)),
             "watch": ((2.2, -1.5, 2.2), 0.30, (0.55, 0, 1.03))}
    for name, (loc, scale, tgt) in views.items():
        cam.location = loc
        cam.data.ortho_scale = scale
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(pdir, f"{NAME}_{name}.png")
        bpy.ops.render.render(write_still=True)


main()
