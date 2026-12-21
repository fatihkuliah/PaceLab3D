"""SK_Runner — base mesh karakter pelari (tanpa armature), procedural.

Jalankan dari root project:
    blender -b --factory-startup --python "Blender/scripts/SK_Runner.py"
Preview opsional: set env SK_PREVIEW_DIR=/path  (render setelah .blend disimpan,
jadi kamera tidak ikut tersimpan).

Metode: setengah badan (+X) dibangun dari cincin (ring) vertex yang di-loft
dengan bmesh -> mirror X -> Subdivision Surface level 1 (apply).
Setiap ring = satu edge loop, jadi topologi sendi bisa diatur lewat tabel di bawah.
"""
import bpy, bmesh, math, os
from mathutils import Vector, kdtree

# ---------------------------------------------------------------- parameter
NAME = "SK_Runner"
HEIGHT = 1.75          # m, mesh diskalakan tepat ke tinggi ini di akhir
SUBDIV = 1
MAX_GAP_LEG = 0.045    # jarak maksimum antar edge loop sebelum disisipi loop baru
MAX_GAP_ARM = 0.04
COLORS = {             # RGBA linear
    "M_Skin":   (0.80, 0.52, 0.38, 1),
    "M_Shirt":  (0.90, 0.16, 0.10, 1),
    "M_Shorts": (0.04, 0.07, 0.20, 1),
    "M_Shoes":  (0.95, 0.80, 0.10, 1),
}
SKIN, SHIRT, SHORTS, SHOES = 0, 1, 2, 3

# Torso + kepala, setengah ring 9 vertex (depan-tengah -> sisi -> belakang-tengah)
# (z, rx, ry_depan, ry_belakang, cy)
HIP_DROP = 0.07        # ring pinggul turun di tengah (selangkangan)
CROTCH = (0.0, 0.005, 0.80)
WAIST_Z, NECKBASE_Z = 1.02, 1.47
TORSO = [
    (0.92, 0.172, 0.098, 0.122, 0.0),    # pinggul (sendi hip)
    (0.97, 0.168, 0.096, 0.120, 0.0),
    (1.02, 0.152, 0.090, 0.100, 0.0),    # karet celana
    (1.07, 0.142, 0.088, 0.086, 0.0),    # pinggang
    (1.12, 0.146, 0.092, 0.086, 0.0),
    (1.18, 0.160, 0.102, 0.092, -0.004),
    (1.24, 0.174, 0.114, 0.100, -0.006),
    (1.30, 0.182, 0.120, 0.106, -0.006), # A: ketiak
    (1.365, 0.194, 0.110, 0.104, -0.004),# B
    (1.43, 0.200, 0.080, 0.088, 0.004),  # C: puncak bahu
    (1.47, 0.085, 0.062, 0.068, 0.005),  # pangkal leher
    (1.50, 0.057, 0.055, 0.057, 0.0),    # leher
    (1.525, 0.064, 0.072, 0.062, -0.005),# rahang
    (1.56, 0.077, 0.092, 0.078, -0.005),
    (1.61, 0.085, 0.100, 0.092, -0.005),
    (1.66, 0.089, 0.102, 0.098, -0.005),
    (1.70, 0.086, 0.097, 0.095, -0.005),
    (1.735, 0.066, 0.074, 0.072, -0.005),
]
ARM_A, ARM_C = 7, 9    # indeks ring ketiak & puncak bahu (lubang lengan di antaranya)
HEAD_TOP_Z = 1.765
NOSE_RING, NOSE_OUT = 14, 0.022
TORSO_POW = 0.85       # <1 = penampang lebih kotak

# Lengan: A-pose. (t sepanjang lengan dari SHOULDER, r_tebal, r_lebar(Y))
SHOULDER = Vector((0.195, 0.0, 1.385))
ARM_THICK = 1.12      # pengali radius lengan + tangan
ARM_ANGLE = 45.0       # derajat turun dari horizontal
ELBOW_T, WRIST_T = 0.29, 0.54
ARM = [
    (0.05, 0.056, 0.056), (0.10, 0.051, 0.053), (0.16, 0.047, 0.049),
    (0.22, 0.042, 0.043),
    (0.265, 0.038, 0.038), (0.29, 0.037, 0.037), (0.315, 0.038, 0.038),  # siku
    (0.36, 0.040, 0.041), (0.43, 0.034, 0.035), (0.50, 0.028, 0.030),
    (0.52, 0.026, 0.029), (0.54, 0.025, 0.030), (0.56, 0.023, 0.033),    # pergelangan
]
HAND = [(0.585, 0.018, 0.039), (0.62, 0.018, 0.045), (0.67, 0.016, 0.044),
        (0.71, 0.013, 0.037), (0.735, 0.008, 0.022)]
THUMB = [(0.022, 0.85), (0.045, 0.75), (0.065, 0.5)]   # (panjang, skala penampang)

# Kaki, ring penuh 10 vertex. (z, cx, cy, rx, ry, tilt)
HEM_Z, SHOE_Z = 0.6925, 0.0915
KNEE_Z, ANKLE_Z = 0.49, 0.10
LEG = [
    (0.815, 0.097, 0.0, 0.082, 0.094, 0.035),
    (0.75, 0.096, 0.0, 0.082, 0.092, 0.0),
    (0.695, 0.095, 0.0, 0.083, 0.090, 0.0),   # ujung celana
    (0.69, 0.095, 0.0, 0.072, 0.080, 0.0),
    (0.62, 0.093, -0.002, 0.066, 0.074, 0.0),
    (0.56, 0.091, -0.003, 0.059, 0.065, 0.0),
    (0.52, 0.089, -0.004, 0.053, 0.057, 0.0),
    (0.49, 0.088, -0.004, 0.051, 0.055, 0.0), # lutut
    (0.46, 0.087, -0.002, 0.050, 0.053, 0.0),
    (0.40, 0.086, 0.008, 0.055, 0.061, 0.0),  # betis
    (0.33, 0.085, 0.010, 0.051, 0.057, 0.0),
    (0.23, 0.084, 0.010, 0.040, 0.044, 0.0),
    (0.15, 0.083, 0.010, 0.034, 0.038, 0.0),
    (0.125, 0.083, 0.010, 0.033, 0.038, 0.0),
    (0.10, 0.083, 0.010, 0.034, 0.039, 0.0),  # pergelangan kaki
    (0.093, 0.083, 0.010, 0.034, 0.039, 0.0),
    (0.09, 0.083, 0.010, 0.044, 0.052, 0.0),  # kerah sepatu
]
# Sepatu: ring dimiringkan dari horizontal (0) ke vertikal (90). (cy, cz, tilt_deg, rx, r_f)
FOOT = [(0.02, 0.048, 45, 0.047, 0.070), (-0.06, 0.046, 90, 0.049, 0.046),
        (-0.125, 0.040, 90, 0.053, 0.040), (-0.18, 0.034, 90, 0.050, 0.034),
        (-0.212, 0.030, 90, 0.036, 0.024)]
FOOT_X = 0.083
SOLE_POW = 0.6

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BLEND = os.path.join(ROOT, "Blender", NAME + ".blend")
FBX = os.path.join(ROOT, "Blender", "export", NAME + ".fbx")


# ---------------------------------------------------------------- helper
def sp(v, p):
    return math.copysign(abs(v) ** p, v)


def densify(specs, max_gap):
    out = [specs[0]]
    for a, b in zip(specs, specs[1:]):
        n = max(1, math.ceil(abs(b[0] - a[0]) / max_gap - 1e-6))
        out += [tuple(x + (y - x) * i / n for x, y in zip(a, b)) for i in range(1, n + 1)]
    return out


def loft(bm, a, b, mat, closed=True, skip=()):
    n = len(a)
    for j in range(n if closed else n - 1):
        if j in skip:
            continue
        k = (j + 1) % n
        f = bm.faces.new((a[j], a[k], b[k], b[j]))
        f.material_index = mat(j) if callable(mat) else mat


def cap(bm, s, mat):
    """Tutup ring genap; s[0] dan s[n/2] jadi ujung. Tri di ujung jadi quad setelah subsurf."""
    n = len(s)
    faces = [(s[0], s[1], s[-1])]
    faces += [(s[i], s[i + 1], s[n - 1 - i], s[n - i]) for i in range(1, n // 2 - 1)]
    faces += [(s[n // 2 - 1], s[n // 2], s[n // 2 + 1])]
    for f in faces:
        bm.faces.new(f).material_index = mat


def torso_ring(bm, z, rx, ryf, ryb, cy, drop=0.0):
    vs = []
    for i in range(9):
        th = i * math.pi / 8
        s, c = math.sin(th), math.cos(th)
        x = 0.0 if i in (0, 8) else rx * sp(s, TORSO_POW)
        y = cy - (ryf if c > 0 else ryb) * sp(c, TORSO_POW)
        vs.append(bm.verts.new((x, y, z - drop * c * c)))
    return vs


def leg_ring(bm, cx, cy, cz, rx, rf, tilt_z=0.0, tau=0.0, sole_pow=1.0):
    """10 vertex: idx0 dalam-depan, 4 luar, 8 dalam-belakang, 9 dalam."""
    F = Vector((0, -math.cos(tau), math.sin(tau)))
    vs = []
    for j in range(10):
        al = math.radians(306 + 36 * j)
        s, c = math.sin(al), math.cos(al)
        if c < 0:
            c = sp(c, sole_pow)
        p = Vector((cx + rx * s, cy, cz + tilt_z * s)) + rf * c * F
        vs.append(bm.verts.new(p))
    return vs


def build_half(bm):
    # --- torso + kepala
    rings = [torso_ring(bm, *sp_, drop=HIP_DROP if i == 0 else 0.0) for i, sp_ in enumerate(TORSO)]
    for i in range(len(rings) - 1):
        zmid = (TORSO[i][0] + TORSO[i + 1][0]) / 2

        def mat(j, i=i, zmid=zmid):
            if zmid < WAIST_Z:
                return SHORTS
            if zmid > NECKBASE_Z:
                return SKIN
            if (i == ARM_C and j in (0, 1, 7)) or (i == ARM_C - 1 and j in (0, 1)):
                return SKIN        # leher singlet (scoop depan)
            return SHIRT
        skip = (3, 4) if ARM_A <= i < ARM_C else ()
        loft(bm, rings[i], rings[i + 1], mat, closed=False, skip=skip)
    A, B, C = rings[ARM_A], rings[ARM_A + 1], rings[ARM_C]
    assert ARM_C == ARM_A + 2
    bm.verts.remove(B[4])
    rings[NOSE_RING][0].co.y -= NOSE_OUT      # hint hidung
    rings[NOSE_RING][4].co.x += 0.012         # hint telinga

    # tutup kepala: grid 2x4 (setengah dari 4x4)
    R = rings[-1]
    apex = Vector((0, TORSO[-1][4], HEAD_TOP_Z))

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
            bm.faces.new((G[c, r], G[c + 1, r], G[c + 1, r + 1], G[c, r + 1])).material_index = SKIN

    # --- lengan
    a = math.radians(ARM_ANGLE)
    d = Vector((math.cos(a), 0, -math.sin(a)))
    u = Vector((math.sin(a), 0, math.cos(a)))
    Y = Vector((0, 1, 0))

    def arm_ring(t, ru, ry):
        c = SHOULDER + t * d
        ru, ry = ru * ARM_THICK, ry * ARM_THICK
        return [bm.verts.new(c - ru * math.cos((k - 1) * math.pi / 4) * u
                             + ry * math.sin((k - 1) * math.pi / 4) * Y) for k in range(8)]
    prev = [A[3], A[4], A[5], B[5], C[5], C[4], C[3], B[3]]
    for s_ in densify(ARM, MAX_GAP_ARM):
        cur = arm_ring(*s_)
        loft(bm, prev, cur, SKIN)
        prev = cur
    hands = []
    for i, s_ in enumerate(HAND):
        cur = arm_ring(*s_)
        loft(bm, prev, cur, SKIN, skip=(6, 7) if i == 1 else ())
        hands.append(cur)
        prev = cur
    cap(bm, prev[7:] + prev[:7], SKIN)
    # ibu jari dari lubang 2 face di sisi depan telapak
    h1, h2 = hands[0], hands[1]
    loop = [h1[6], h1[7], h1[0], h2[0], h2[7], h2[6]]
    cen = sum((v.co for v in loop), Vector()) / 6
    tdir = (-0.6 * Y + 0.8 * d).normalized()
    prev = loop
    for ln, sc in THUMB:
        cur = [bm.verts.new(cen + tdir * ln + (v.co - cen) * sc) for v in loop]
        loft(bm, prev, cur, SKIN)
        prev = cur
    cap(bm, prev[1:] + prev[:1], SKIN)

    # --- kaki + sepatu
    prev = rings[0] + [bm.verts.new(CROTCH)]
    pz = TORSO[0][0]
    for z, cx, cy, rx, ry, tilt in densify(LEG, MAX_GAP_LEG):
        cur = leg_ring(bm, cx, cy, z, rx, ry, tilt_z=tilt)
        zmid = (pz + z) / 2
        loft(bm, prev, cur, SHORTS if zmid > HEM_Z else SKIN if zmid > SHOE_Z else SHOES)
        prev, pz = cur, z
    for cy, cz, tau, rx, rf in FOOT:
        cur = leg_ring(bm, FOOT_X, cy, cz, rx, rf, tau=math.radians(tau),
                       sole_pow=SOLE_POW if tau == 90 else 1.0)
        loft(bm, prev, cur, SHOES)
        prev = cur
    cap(bm, prev[9:] + prev[:9], SHOES)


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


def make_material(name, rgba):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = 0.7
    m.diffuse_color = rgba
    return m


def main():
    wipe()
    bm = bmesh.new()
    build_half(bm)
    bmesh.ops.mirror(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], axis="X", merge_dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(NAME)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(NAME, me)
    bpy.context.scene.collection.objects.link(obj)
    for n, c in COLORS.items():
        me.materials.append(make_material(n, c))
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

    mod = obj.modifiers.new("Subdivision", "SUBSURF")
    mod.levels = mod.render_levels = SUBDIV
    bpy.ops.object.modifier_apply(modifier=mod.name)

    # tapak di z=0, tinggi tepat HEIGHT, simetri X dijaga
    zs = [v.co.z for v in me.vertices]
    z0, k = min(zs), HEIGHT / (max(zs) - min(zs))
    for v in me.vertices:
        v.co = Vector((v.co.x, v.co.y, v.co.z - z0)) * k
        if abs(v.co.x) < 1e-6:
            v.co.x = 0.0
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.005)
    bpy.ops.object.mode_set(mode="OBJECT")

    # ---- self-check
    bm = bmesh.new()
    bm.from_mesh(me)
    tris = sum(len(f.verts) - 2 for f in bm.faces)
    quads = sum(len(f.verts) == 4 for f in bm.faces)
    bad = [e for e in bm.edges if len(e.link_faces) != 2]
    kd = kdtree.KDTree(len(bm.verts))
    for v in bm.verts:
        kd.insert(v.co, v.index)
    kd.balance()
    asym = [v for v in bm.verts if kd.find((-v.co.x, v.co.y, v.co.z))[2] > 1e-5]
    nfaces = len(bm.faces)
    bm.free()
    d = obj.dimensions
    print(f"[{NAME}] dims={d.x:.3f} x {d.y:.3f} x {d.z:.3f}  verts={len(me.vertices)} "
          f"faces={nfaces} quads={quads} tris={tris}  scale={k:.4f} z0={z0:.4f}")
    a = math.radians(ARM_ANGLE)

    def arm_pt(t):
        return (round((SHOULDER.x + t * math.cos(a)) * k, 3), 0.0,
                round((SHOULDER.z - t * math.sin(a) - z0) * k, 3))
    Z = lambda z: round((z - z0) * k, 3)
    print(f"[{NAME}] joints (x,y,z; mirror x for the other side):",
          {"hip": (round(0.092 * k, 3), 0.0, Z(TORSO[0][0])), "knee": (round(0.088 * k, 3), 0.0, Z(KNEE_Z)),
           "ankle": (round(FOOT_X * k, 3), 0.01, Z(ANKLE_Z)), "shoulder": arm_pt(0.0),
           "elbow": arm_pt(ELBOW_T), "wrist": arm_pt(WRIST_T), "hand_tip": arm_pt(HAND[-1][0]),
           "neck_base": (0, 0, Z(NECKBASE_Z)), "head_base": (0, 0, Z(TORSO[12][0])),
           "waist": (0, 0, Z(1.07)), "chest": (0, 0, Z(1.24))})
    assert abs(d.z - HEIGHT) < 1e-3, d.z
    assert not bad, f"{len(bad)} non-manifold edges"
    assert not asym, f"{len(asym)} asymmetric verts"
    assert 8000 <= tris <= 12000, tris
    assert len(me.materials) == 4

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
        previews(obj, pdir)


def previews(obj, pdir):
    """Render Workbench setelah .blend disimpan (kamera tidak ikut tersimpan)."""
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "MATERIAL"
    sc.display.shading.show_cavity = True
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    sc.camera = cam
    wire = obj.copy()
    wire.data = obj.data.copy()
    sc.collection.objects.link(wire)
    wire.modifiers.new("w", "WIREFRAME").thickness = 0.0015
    wm = bpy.data.materials.new("wire")
    wm.diffuse_color = (0, 0, 0, 1)
    wire.data.materials.clear()
    wire.data.materials.append(wm)
    views = {"front": ((0, -5, 0.9), 3.3, 0.9, False), "side": ((5, 0, 0.9), 3.3, 0.9, False),
             "back": ((0, 5, 0.9), 3.3, 0.9, False), "34": ((3, -4, 2.2), 3.3, 0.9, False),
             "wire_front": ((0, -5, 0.9), 3.3, 0.9, True), "wire_34": ((3.5, -3.5, 1.6), 3.3, 0.9, True),
             "wire_upper": ((1.5, -4, 1.6), 0.9, 1.35, True), "wire_lower": ((2.5, -4, 1.5), 1.1, 0.3, True),
             "wire_back": ((-2, 4, 1.2), 3.3, 0.9, True)}
    for name, (loc, scale, tz, w) in views.items():
        wire.hide_render = not w
        cam.location = loc
        cam.data.ortho_scale = scale
        cam.rotation_euler = (Vector((0, 0, tz)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(pdir, f"{NAME}_{name}.png")
        bpy.ops.render.render(write_still=True)


main()
