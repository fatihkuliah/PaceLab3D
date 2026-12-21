"""SK_Runner — karakter pelari "kalcer" ber-rig lengkap (siap Unity Humanoid).

Butuh ekstensi Blender **MPFB** (MakeHuman) + paket aset "makehuman_system_assets"
(CC0) terpasang. Jalankan dari root project (TANPA --factory-startup):
    blender -b --python "Blender/scripts/SK_Runner.py"
Preview opsional: set env SK_PREVIEW_DIR=/path.

Sumber:
  badan, kulit, mata, rig  : MPFB / MakeHuman (CC0) — rig "mixamo_unity" (jari lengkap)
  outfit & aksesori        : dibuat procedural di script ini, mengikuti bentuk badan:
      kaos    gaya Satisfy MothTech muscle tee (boxy, tanpa lengan)
      celana  split shorts hitam           kaos kaki crew putih
      sepatu  gaya Adidas Adizero Evo SL   (upper putih, midsole tebal, 3 strip)
      jam     gaya Garmin Forerunner 965   topi lari + kacamata sport wrap-around
  Terinspirasi produk nyata, tanpa logo/teks merek.

Kiri karakter = +X, menghadap -Y. Semua mesh di-skin ke armature `SK_Runner`.
"""
import bpy, bmesh, math, os, shutil, warnings
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

warnings.simplefilter("ignore", RuntimeWarning)   # np.nanmean pada sel kosong

bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService

# ---------------------------------------------------------------- parameter
NAME = "SK_Runner"
PFX = "mixamorig:"
MACRO = dict(gender=1.0, age=0.5, muscle=0.45, weight=0.35, proportions=0.7, height=0.55)
RACE = {"asian": 0.8, "caucasian": 0.1, "african": 0.1}
SKIN = "skins/young_asian_male/young_asian_male.mhmat"
EYES = "eyes/low-poly/low-poly.mhclo"
SKIN_TINT = (0.80, 0.66, 0.56)       # sawo matang
SOLE = 0.034                         # tebal midsole di bawah telapak; badan dinaikkan segini
MATS = {               # nama: (RGBA linear, roughness, metallic)
    "M_Hair":        ((0.012, 0.010, 0.009, 1), 0.60, 0.0),
    "M_Shirt":       ((0.56, 0.52, 0.44, 1), 0.90, 0.0),   # "aged lunar rock"
    "M_Shorts":      ((0.012, 0.012, 0.014, 1), 0.75, 0.0),
    "M_White":       ((0.90, 0.90, 0.88, 1), 0.70, 0.0),   # kaos kaki, midsole, tali
    "M_ShoeUpper":   ((0.014, 0.014, 0.016, 1), 0.90, 0.0),   # mesh hitam
    "M_Midsole":     ((0.030, 0.030, 0.033, 1), 0.55, 0.0),   # busa hitam
    "M_BlackGear":   ((0.010, 0.010, 0.012, 1), 0.40, 0.0),
    "M_Cap":         ((0.86, 0.82, 0.72, 1), 0.85, 0.0),
    "M_Lens":        ((0.95, 0.30, 0.05, 1), 0.08, 1.0),
    "M_WatchScreen": ((0.02, 0.05, 0.08, 1), 0.10, 0.0),
}
# pakaian (meter)
SHIRT_OFF, SHIRT_SMOOTH, SHIRT_REGROW, SHIRT_EASE = 0.009, 24, 0.006, 0.005   # EASE = kelonggaran jatuh kain
CHEST_HALF_W, CHEST_PUSH, SHIRT_TAPER_PEC = 0.170, 0.0, 0.20   # dada bidang: setengah-lebar pelat dada, kemiringan di bawah dada
SHIRT_TAPER_SIDE = 0.03            # sisi badan: kain jatuh hampir lurus (tanpa lekuk pinggang)
SHIRT_TAPER = 0.30                  # kain boleh menyempit maks. 10 cm per meter ke bawah (potongan cowok)
SLEEVE_LEN = 0.075                   # dari sendi bahu sepanjang lengan (muscle tee)
SHORTS_OFF, SHORTS_SMOOTH, SHORTS_REGROW, SHORTS_FLARE = 0.010, 6, 0.005, 0.14
SHORTS_INSEAM = 0.10
SOCK_OFF, SOCK_HEIGHT = 0.004, 0.17  # di atas sendi pergelangan kaki
CLOTH_THICK = 0.004
# sepatu (s = 0 tumit -> 1 ujung jari); nilai untuk setengah-lebar acuan 0.049
SHOE_SECTIONS = 28
SH_WU = [(0, 0.014), (0.04, 0.029), (0.12, 0.037), (0.30, 0.040), (0.50, 0.043),
         (0.68, 0.049), (0.80, 0.047), (0.90, 0.040), (0.97, 0.027), (1, 0.013)]
SH_FLARE = [(0, 0.007), (0.15, 0.009), (0.5, 0.006), (0.75, 0.005), (1, 0.003)]
SH_ZB = [(0, 0.024), (0.06, 0.008), (0.15, 0.0), (0.60, 0.0), (0.75, 0.004), (0.88, 0.016), (1, 0.036)]
SH_STACK = [(0, 0.032), (0.10, 0.041), (0.40, 0.038), (0.70, 0.031), (0.90, 0.022), (1, 0.012)]
SH_ZU = [(0, 0.092), (0.05, 0.108), (0.20, 0.100), (0.33, 0.106), (0.40, 0.116), (0.50, 0.100),
         (0.65, 0.080), (0.80, 0.068), (0.92, 0.064), (1, 0.056)]
SH_ARC = [12, 35, 60, 90, 120, 145, 168]
SH_FIT, SH_COLLAR_Z, SH_COLLAR_TUBE = 0.008, 0.104, 0.008   # kelonggaran dari kaki, tinggi kerah, tebal bantalan kerah
# strip: posisi bawah (s), condong ke depan, lebar (s), tinggi bawah/atas (-1 dasar midsole .. 0 tepi upper .. 1 puncak)
STRIPE_SB, STRIPE_LEAN, STRIPE_W, STRIPE_H0, STRIPE_H1 = (0.20, 0.37, 0.54), 0.25, 0.11, -0.6, 0.55
LACE_S = [0.42, 0.48, 0.54, 0.60, 0.66]
# topi, kacamata, jam
CAP_OFF, CAP_FRONT_DZ, CAP_DROP = 0.008, 0.060, 0.030      # relatif tinggi mata; DROP = turun di sisi/belakang
CAP_FRONT_PUFF = 0.006                                     # panel depan sedikit berstruktur
BRIM_LEN, BRIM_HALF_ANGLE, BRIM_DROOP, BRIM_ARCH = 0.088, 54.0, 0.20, 0.012
GL_UP, GL_DOWN, GL_HALF_ANGLE, GL_CLEAR = 0.022, 0.026, 62.0, 0.007
WATCH_BACK, WATCH_R, WATCH_H, STRAP_W = 0.045, 0.0235, 0.012, 0.022

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BLEND = os.path.join(ROOT, "Blender", NAME + ".blend")
FBX = os.path.join(ROOT, "Blender", "export", NAME + ".fbx")
TEXDIR = os.path.join(ROOT, "Blender", "export", "textures")
MPFB_DATA = bpy.utils.user_resource("EXTENSIONS", path=".user/user_default/mpfb/data")


# ---------------------------------------------------------------- helper umum
def sp(v, p):
    return math.copysign(abs(v) ** p, v)


def curve(s, pts):
    if s <= pts[0][0]:
        return pts[0][1]
    for (s0, v0), (s1, v1) in zip(pts, pts[1:]):
        if s <= s1:
            t = (s - s0) / (s1 - s0)
            t = t * t * (3 - 2 * t)
            return v0 + (v1 - v0) * t
    return pts[-1][1]


def smoothstep(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def loft(bm, a, b, mat, closed=True):
    n = len(a)
    for j in range(n if closed else n - 1):
        k = (j + 1) % n
        bm.faces.new((a[j], a[k], b[k], b[j])).material_index = mat(j) if callable(mat) else mat


def box_strip(bm, pts, wvecs, nvecs, w, t, mat):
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
    v = [bm.verts.new(c + sx * ax + sy * ay + sz * az)
         for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    for idx in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([v[i] for i in idx]).material_index = mat


def make_material(name, rgba, rough, metal):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    m.diffuse_color = rgba
    return m


class Ctx:
    """Ukuran & titik acuan yang diambil dari badan + rig."""


def bone(C, name):
    return C.rig.data.bones[PFX + name].head_local.copy()


def ray_in(C, origin, direction, far=0.5):
    """Tembak dari luar ke arah origin; kembalikan (titik, jarak dari origin)."""
    d = direction.normalized()
    hit = C.bvh.ray_cast(origin + d * far, -d)
    if hit[0] is None:
        return origin.copy(), 0.0
    return hit[0], (hit[0] - origin).length


def skinned_object(C, bm, name, mats, weights):
    """bm -> object ber-armature. weights: fungsi(co) -> {bone: w} atau dict tetap."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.set_sharp_from_angle(angle=math.radians(40))
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    for m in mats:
        me.materials.append(m)
    groups = {}
    for v in me.vertices:
        for b, w in (weights(v.co) if callable(weights) else weights).items():
            if w > 1e-4:
                if b not in groups:
                    groups[b] = obj.vertex_groups.new(name=PFX + b)
                groups[b].add([v.index], w, "REPLACE")
    obj.parent = C.rig
    obj.modifiers.new("Armature", "ARMATURE").object = C.rig
    return obj


# ---------------------------------------------------------------- badan (MPFB)
def build_human(C):
    md = TargetService.get_default_macro_info_dict()
    md.update(MACRO)
    md["race"] = dict(RACE)
    body = HumanService.create_human(scale=0.1, macro_detail_dict=md)
    TargetService.bake_targets(body)
    HumanService.set_character_skin(os.path.join(MPFB_DATA, SKIN), body, skin_type="GAMEENGINE")
    rig = HumanService.add_builtin_rig(body, "mixamo_unity")
    eyes = HumanService.add_mhclo_asset(os.path.join(MPFB_DATA, EYES), body, asset_type="Eyes",
                                        subdiv_levels=0, material_type="GAMEENGINE")
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
    for m in [m for m in body.modifiers if m.type == "MASK"]:
        bpy.ops.object.modifier_apply(modifier=m.name)      # buang helper geometry
    body.name, eyes.name, rig.name = "Runner_Body", "Runner_Eyes", NAME
    rig.data.name = NAME
    C.body, C.eyes, C.rig = body, eyes, rig

    # tekstur: kulit di-tint lalu disimpan di export/textures
    os.makedirs(TEXDIR, exist_ok=True)
    for mat, out, tint in ((body.data.materials[0], "T_Runner_Skin.png", SKIN_TINT),
                           (eyes.data.materials[0], "T_Runner_Eye.png", None)):
        for node in [n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]:
            src = node.image
            path = os.path.join(TEXDIR, out)
            if tint:
                px = np.empty(src.size[0] * src.size[1] * 4, dtype=np.float32)
                src.pixels.foreach_get(px)
                px = px.reshape(-1, 4)
                px[:, :3] *= np.array(tint, dtype=np.float32)
                img = bpy.data.images.new(out[:-4], src.size[0], src.size[1], alpha=True)
                img.pixels.foreach_set(px.ravel())
                img.filepath_raw, img.file_format = path, "PNG"
                img.save()
            else:
                shutil.copyfile(bpy.path.abspath(src.filepath), path)
                img = bpy.data.images.load(path)
            node.image = img
    body.data.materials[0].name, eyes.data.materials[0].name = "M_Skin", "M_Eye"

    # bone dada (Breast) bawaan MakeHuman tidak dipakai: bobotnya dipindah ke bone induk, bone-nya dihapus
    extra = [b.name for b in rig.data.bones if "Breast" in b.name]
    for o in (body, eyes):
        for nme in extra:
            g = o.vertex_groups.get(nme)
            if g is None:
                continue
            par = rig.data.bones[nme].parent.name
            tg = o.vertex_groups.get(par) or o.vertex_groups.new(name=par)
            moved = [(v.index, e.weight) for v in o.data.vertices for e in v.groups if e.group == g.index]
            for vi, wgt in moved:
                tg.add([vi], wgt, "ADD")
            o.vertex_groups.remove(g)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for nme in extra:
        rig.data.edit_bones.remove(rig.data.edit_bones[nme])
    bpy.ops.object.mode_set(mode="OBJECT")

    # data per-vertex
    names = [g.name for g in body.vertex_groups]
    C.dom = []
    for v in body.data.vertices:
        best, bw = "", 0.0
        for g in v.groups:
            n = names[g.group]
            if n.startswith(PFX) and g.weight > bw:
                best, bw = n[len(PFX):], g.weight
        C.dom.append(best)
    C.co = [v.co.copy() for v in body.data.vertices]
    bm = bmesh.new()
    bm.from_mesh(body.data)
    C.bvh = BVHTree.FromBMesh(bm)
    bm.free()

    # titik acuan
    C.hips, C.neck = bone(C, "Hips"), bone(C, "Neck")
    C.eye_z = bone(C, "LeftEye").z
    head = [c for c, d in zip(C.co, C.dom) if d == "Head"]
    C.head_top = max(c.z for c in head)
    skull = [c for c in head if c.z > C.eye_z + 0.04]
    ys = [c.y for c in skull]
    C.hc = Vector((0, (min(ys) + max(ys)) / 2, C.eye_z + 0.035))
    C.hr = Vector((max(c.x for c in skull), (max(ys) - min(ys)) / 2, C.head_top - C.hc.z))
    C.crotch_z = min(c.z for c, d in zip(C.co, C.dom) if d == "Hips" and abs(c.x) < 0.012)
    C.shirt_hem = C.hips.z - 0.015
    C.shorts_hem = C.crotch_z - SHORTS_INSEAM
    C.sock_top = bone(C, "LeftFoot").z + SOCK_HEIGHT


def arm_axis(C, side):
    s, e = bone(C, side + "Arm"), bone(C, side + "ForeArm")
    return s, (e - s).normalized()


def cut(bm, co, no, geom=None):
    """Buang semua di sisi +no dari bidang."""
    g = geom if geom is not None else bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=g, dist=1e-5, plane_co=co, plane_no=no, clear_outer=True)


def shell(C, name, mask, mat, offset, smooth, regrow, cuts, post=None):
    """Garmen = salinan permukaan badan (weight ikut), digeser keluar, dipotong bidang, diberi tebal."""
    obj = C.body.copy()
    obj.data = C.body.data.copy()
    obj.name = obj.data.name = name
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(mask[v.index] for v in f.verts)],
                     context="FACES")
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * offset
    for _ in range(smooth):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=0.5,
                              use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * regrow
    if post:
        post(bm)
    cuts(bm)
    for f in bm.faces:
        f.material_index, f.smooth = 0, True
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness, sol.offset = CLOTH_THICK, -1.0
    bpy.ops.object.modifier_apply(modifier=sol.name)
    return obj


def build_clothes(C, M):
    ARMS = {"LeftArm": "Left", "RightArm": "Right"}
    LOWER = ("ForeArm", "Hand")
    sleeve = {side: arm_axis(C, side) for side in ("Left", "Right")}

    def along(i):
        s, d = sleeve[ARMS[C.dom[i]]]
        return (C.co[i] - s).dot(d)

    def lower_leg(d):
        return ("Leg" in d and "Up" not in d) or "Foot" in d or "Toe" in d
    neck_co = C.neck + Vector((0, 0, 0.012))
    neck_no = Vector((0, -0.38, 1)).normalized()
    n = len(C.co)

    # --- kaos
    def in_shirt(i, margin=0.0):
        c, d = C.co[i], C.dom[i]
        if d == "Head" or any(k in d for k in LOWER) or lower_leg(d):
            return False
        if c.z < C.shirt_hem - 0.04 + margin * 1.6:
            return False
        if (c - neck_co).dot(neck_no) > 0.03 - margin * 2.2:
            return False
        if d in ARMS:
            return along(i) < SLEEVE_LEN + 0.04 - margin * 2.6
        return True
    shoulder_z = bone(C, "LeftArm").z
    chest_z = shoulder_z - 0.09
    pec_z = min((c for c, d in zip(C.co, C.dom) if d.startswith("Spine") and 0.05 < abs(c.x) < 0.12
                 and C.hips.z + 0.25 < c.z < C.neck.z - 0.08), key=lambda c: c.y).z   # puncak dada
    spine_y = bone(C, "Spine").y

    def shirt_post(bm):
        # dada: kain membentang rata dari tulang selangka ke perut, tidak mencetak otot dada
        in_chest = lambda v: (v.co.y < spine_y - 0.03 and abs(v.co.x) < 0.185
                              and pec_z - 0.10 < v.co.z < pec_z + 0.10 and not v.is_boundary)
        # topologi puting sangat rapat (edge < 1 mm) sehingga tidak ikut terhaluskan -> gabungkan dulu
        bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if in_chest(v)], dist=0.006)
        chest = [v for v in bm.verts if in_chest(v)]
        for _ in range(80):
            bmesh.ops.smooth_vert(bm, verts=chest, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        # kerah menempel ke pangkal leher
        for v in bm.verts:
            if abs(v.co.x) > 0.11:
                continue
            t = 1 - smoothstep(-(v.co - neck_co).dot(neck_no) / 0.05)
            if t > 0:
                loc = C.bvh.find_nearest(v.co)[0]
                if loc is not None and (v.co - loc).length > 1e-5:
                    v.co = v.co.lerp(loc + (v.co - loc).normalized() * 0.004, 0.9 * t)
        # jatuh kain: radius kain (polar sekeliling badan) = rata-rata badan yang dihaluskan + kelonggaran;
        # ke bawah hanya boleh menyempit perlahan (SHIRT_TAPER), jadi tidak mencetak dada/pinggang
        # tapi juga tidak menggantung kotak dari dada.
        z1, z0, dz, A = pec_z + 0.09, C.shirt_hem - 0.06, 0.01, 48
        arm_x = bone(C, "LeftArm").x - 0.005
        vs = [v for v in bm.verts if z0 <= v.co.z <= z1
              and abs(v.co.x) < (arm_x if v.co.z <= pec_z + 0.04 else 0.15)]
        cy = sum(v.co.y for v in vs) / len(vs)
        nz = int((z1 - z0) / dz) + 2
        tot, cnt, pol = np.zeros((A, nz)), np.zeros((A, nz)), []
        for v in vs:
            a = (math.atan2(v.co.x, -(v.co.y - cy)) % (2 * math.pi)) / (2 * math.pi) * A
            r = math.hypot(v.co.x, v.co.y - cy)
            k = (z1 - v.co.z) / dz
            pol.append((a, k, r))
            tot[int(a) % A, min(nz - 1, int(round(k)))] += r
            cnt[int(a) % A, min(nz - 1, int(round(k)))] += 1
        grid = np.where(cnt > 0, tot / np.maximum(cnt, 1), np.nan)

        def nbr(g):
            up = np.concatenate([g[:, :1], g[:, :-1]], axis=1)
            dn = np.concatenate([g[:, 1:], g[:, -1:]], axis=1)
            return np.nanmean(np.stack([np.roll(g, 1, 0), np.roll(g, -1, 0), up, dn, g]), axis=0)
        for _ in range(60):
            if not np.isnan(grid).any():
                break
            grid = np.where(np.isnan(grid), nbr(grid), grid)
        for _ in range(2):
            grid = nbr(grid)
        # dada bidang: dari tulang selangka sampai garis bawah dada, bagian depan dijadikan pelat rata selebar
        # CHEST_HALF_W (sudutnya membulat), lalu turun agak tajam di bawah dada, baru menyempit pelan
        ang = (np.arange(A) + 0.5) / A * 2 * math.pi
        ca, sa = np.cos(ang), np.sin(ang)
        fr = ca > 0.45
        kp = int(round((z1 - (pec_z - 0.05)) / dz))
        for k in range(kp + 1):
            rw = smoothstep(k / 7)                           # melandai halus dari tulang selangka
            tgt = (float(np.max(grid[fr, k] * ca[fr])) + CHEST_PUSH * rw) / ca[fr]
            wa = (1 - np.clip((np.abs(tgt * sa[fr]) - (CHEST_HALF_W - 0.05)) / 0.05, 0, 1)) * rw
            grid[fr, k] += np.maximum(tgt - grid[fr, k], 0) * wa
        sw = np.clip((np.abs(sa) - 0.5) / 0.3, 0, 1)         # 0 = depan/belakang, 1 = sisi
        for k in range(1, nz):
            lim = (SHIRT_TAPER_PEC if kp < k <= kp + 4 else SHIRT_TAPER) * (1 - sw) + SHIRT_TAPER_SIDE * sw
            grid[:, k] = np.maximum(grid[:, k], grid[:, k - 1] - lim * dz)
        for _ in range(4):                                   # buang semua tonjolan lokal: kain rata
            grid = nbr(grid)
        grid = (np.roll(grid, 1, 0) + 2 * grid + np.roll(grid, -1, 0)) / 4
        for v, (a, k, r) in zip(vs, pol):
            a0, fa = int(math.floor(a - 0.5)) % A, (a - 0.5) - math.floor(a - 0.5)   # sel berpusat di i + 0,5
            k0 = min(nz - 2, int(k))
            fk = min(1.0, k - k0)
            rn = ((grid[a0, k0] * (1 - fa) + grid[(a0 + 1) % A, k0] * fa) * (1 - fk)
                  + (grid[a0, k0 + 1] * (1 - fa) + grid[(a0 + 1) % A, k0 + 1] * fa) * fk) + SHIRT_EASE
            # di atas puncak dada hanya bagian tengah (menjauhi ketiak), memudar halus ke tepi
            w = max(smoothstep((pec_z + 0.04 - v.co.z) / 0.03),
                    smoothstep((z1 - v.co.z) / 0.03) * (1 - smoothstep((abs(v.co.x) - 0.115) / 0.035)))
            if r > 1e-4:
                s_ = 1 + (rn / r - 1) * w
                v.co.x *= s_
                v.co.y = cy + (v.co.y - cy) * s_
        front = [v for v in bm.verts if not v.is_boundary and abs(v.co.x) < 0.15
                 and C.shirt_hem + 0.03 < v.co.z < pec_z + 0.09 and v.co.y < cy]
        for _ in range(3):
            bmesh.ops.smooth_vert(bm, verts=front, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        for v in bm.verts:
            if abs(v.co.x) < 0.11 and -(v.co - neck_co).dot(neck_no) < 0.05:
                continue                                      # kerah: sudah ditempel di atas
            # bahu & atas celana perlu jarak; di dada memudar ke 0 supaya kain tetap rata (tanpa tepi tajam)
            need = max(0.021 * smoothstep((C.hips.z + 0.13 - v.co.z) / 0.07),
                       0.007 * smoothstep((v.co.z - shoulder_z + 0.07) / 0.05),
                       # depan/belakang ketiak: badan di situ tidak dihapus, jadi kain harus tetap di luarnya
                       0.007 * smoothstep((abs(v.co.x) - 0.12) / 0.03) * smoothstep((v.co.z - pec_z + 0.04) / 0.03))
            if need <= 0:
                continue
            loc, nrm, _, _ = C.bvh.find_nearest(v.co)
            d = (v.co - loc).dot(nrm)
            if d < need:
                v.co += nrm * (need - d)

    def shirt_cuts(bm):
        cut(bm, Vector((0, 0, C.shirt_hem)), Vector((0, 0, -1)))
        cut(bm, neck_co, neck_no)
        for side, sgn in (("Left", 1), ("Right", -1)):
            s, d = sleeve[side]
            sx = s.x * sgn
            g = [e for e in bm.verts[:] + bm.edges[:] + bm.faces[:]
                 if all((v.co.x * sgn) > sx - 0.012 and v.co.z > s.z - 0.17
                        for v in (e.verts if hasattr(e, "verts") else [e]))]
            cut(bm, s + d * SLEEVE_LEN, d, geom=g)
    shirt = shell(C, "Runner_Shirt", [in_shirt(i) for i in range(n)], M["M_Shirt"],
                  SHIRT_OFF, SHIRT_SMOOTH, SHIRT_REGROW, shirt_cuts, shirt_post)

    # --- celana
    waist_z = C.hips.z + 0.075

    def in_shorts(i, margin=0.0):
        c, d = C.co[i], C.dom[i]
        if d in ("Head", "Neck") or "Arm" in d or "Hand" in d or "Shoulder" in d or "Foot" in d or "Toe" in d:
            return False
        return C.shorts_hem - 0.04 + margin * 1.6 < c.z < waist_z
    legs = {sgn: (bone(C, s + "UpLeg"), bone(C, s + "Leg")) for s, sgn in (("Left", 1), ("Right", -1))}

    def shorts_post(bm):
        top = C.crotch_z + 0.02
        for v in bm.verts:                      # ujung celana longgar
            if v.co.z > top or abs(v.co.x) < 1e-4:
                continue
            sgn = 1 if v.co.x > 0 else -1
            a, b = legs[sgn]
            f = (a.z - v.co.z) / (a.z - b.z)
            cx, cy = a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f
            k = 1 + SHORTS_FLARE * smoothstep((top - v.co.z) / (top - C.shorts_hem))
            x = cx + (v.co.x - cx) * k
            v.co.x = sgn * max(0.006, x * sgn)
            v.co.y = cy + (v.co.y - cy) * k
    shorts = shell(C, "Runner_Shorts", [in_shorts(i) for i in range(n)], M["M_Shorts"],
                   SHORTS_OFF, SHORTS_SMOOTH, SHORTS_REGROW,
                   lambda bm: cut(bm, Vector((0, 0, C.shorts_hem)), Vector((0, 0, -1))), shorts_post)

    # --- kaos kaki
    sock_low = bone(C, "LeftFoot").z - 0.025

    def in_socks(i, margin=0.0):
        c, d = C.co[i], C.dom[i]
        if not lower_leg(d):
            return False
        return sock_low < c.z < C.sock_top + 0.04 - margin * 1.6
    socks = shell(C, "Runner_Socks", [in_socks(i) for i in range(n)], M["M_White"],
                  SOCK_OFF, 0, 0.0, lambda bm: cut(bm, Vector((0, 0, C.sock_top)), Vector((0, 0, 1))))

    bm = bmesh.new()
    bm.from_mesh(socks.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(any(h(v.co) for h in C.shoe_hide) for v in f.verts)],
                     context="FACES")
    bm.to_mesh(socks.data)
    bm.free()

    # --- buang permukaan badan yang tertutup (anti tembus saat animasi)
    def covered(i):
        c, d = C.co[i], C.dom[i]
        if in_shirt(i, 0.045) or in_shorts(i, 0.045) or in_socks(i, 0.04):
            return True
        return lower_leg(d) and c.z < C.sock_top - 0.03
    cov = [covered(i) for i in range(n)]
    bm = bmesh.new()
    bm.from_mesh(C.body.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(cov[v.index] for v in f.verts)], context="FACES")
    bm.to_mesh(C.body.data)
    bm.free()
    return [shirt, shorts, socks]


def paint_hair(C, M):
    """Rambut pendek = slot material kedua pada kulit kepala (di bawah & sekitar topi)."""
    me = C.body.data
    me.materials.append(M["M_Hair"])
    ear = max((c for c, d in zip(C.co, C.dom) if d == "Head" and abs(c.z - C.eye_z) < 0.02), key=lambda c: c.x)
    side, _ = ray_in(C, Vector((0, ear.y - 0.01, C.eye_z + 0.03)), Vector((1, 0, 0)))
    for p in me.polygons:
        if not all(C.dom[i] == "Head" for i in p.vertices):
            continue
        c = p.center
        rel = c - C.hc
        cap_z = cap_line(C, c.y)
        if c.z > cap_z + 0.004:                              # tertutup topi
            p.material_index = 1
            continue
        behind = c.y > ear.y + 0.014 and c.z > C.eye_z - 0.055        # belakang telinga s/d tengkuk
        if not behind:
            continue
        # daun telinga: menonjol dari sisi tengkorak / normalnya tidak menghadap keluar
        if abs(c.x) > side.x + 0.003 and c.z < C.eye_z + 0.034 and c.y < ear.y + 0.03:
            continue
        if p.normal.dot(rel.normalized()) < 0.45:
            continue
        p.material_index = 1


# ---------------------------------------------------------------- sepatu
class Shoe:
    """Sepatu di koordinat lokal (tumit +Y, ujung -Y). top/hw = tinggi & setengah-lebar kaki per potongan,
    supaya upper selalu membungkus kaki (tidak ada kaki/kaos kaki yang tembus)."""

    def __init__(self, cx, heel_y, toe_y, wscale, top, hw):
        self.cx, self.heel_y, self.toe_y, self.k, self.top, self.hw = cx, heel_y, toe_y, wscale, top, hw

    def s_of(self, y):
        return (y - self.heel_y) / (self.toe_y - self.heel_y)

    def _fit(self, arr, s):
        f = min(max(s, 0.0), 1.0) * SHOE_SECTIONS
        i = min(int(f), SHOE_SECTIONS - 1)
        return arr[i] + (arr[i + 1] - arr[i]) * (f - i)

    def wu(self, s):
        base = self.k * curve(s, SH_WU)
        return max(base, min(self._fit(self.hw, s) + SH_FIT, base * 1.25))

    def zu(self, s):
        lim = SH_COLLAR_Z + 0.06 * smoothstep((s - 0.33) / 0.09)   # kerah rendah hanya di sekeliling pergelangan
        return max(curve(s, SH_ZU), min(self._fit(self.top, s) + SOLE + SH_FIT, lim))

    def px(self, s):                                        # sekitar pergelangan dinding lebih tegak
        return 0.60 + 0.20 * smoothstep((s - 0.28) / 0.14)

    def surface(self, s, ang):
        a = math.radians(ang)
        zm = curve(s, SH_ZB) + curve(s, SH_STACK)
        y = self.heel_y + (self.toe_y - self.heel_y) * s
        return Vector((self.cx + self.wu(s) * sp(math.cos(a), self.px(s)), y,
                       zm + (self.zu(s) - zm) * math.sin(a) ** 0.7))

    def normal(self, s, ang):
        p = self.surface(s, ang)
        zm = curve(s, SH_ZB) + curve(s, SH_STACK)
        return (p - Vector((self.cx, p.y, zm - 0.01))).normalized()

    def side(self, s, h, sgn):
        """Titik & normal di sisi luar: h -1..0 = dinding midsole, 0..1 = upper (0 tepi bawah, 1 puncak)."""
        if h > 0:
            ang = h * 90 if sgn > 0 else 180 - h * 90
            return self.surface(s, ang), self.normal(s, ang)
        zb = curve(s, SH_ZB)
        zm, wm = zb + curve(s, SH_STACK), self.wu(s) + curve(s, SH_FLARE)
        t = (1 + h) * 2
        a, b = ((wm, zb + 0.006), (wm + 0.002, (zb + zm) / 2)) if t < 1 else ((wm + 0.002, (zb + zm) / 2), (wm - 0.001, zm))
        t -= int(min(t, 1.0))
        y = self.heel_y + (self.toe_y - self.heel_y) * s
        up = 0.7 if h > -0.01 else 0.0                       # di sudut atas midsole, angkat juga ke atas
        return (Vector((self.cx + sgn * (a[0] + (b[0] - a[0]) * t), y, a[1] + (b[1] - a[1]) * t)),
                Vector((sgn * (1 - up * 0.3), 0, up)))

    def build(self, bm, BLACK, WHITE, UPPER, MID):
        cx, rings = self.cx, []
        for i in range(SHOE_SECTIONS + 1):
            s = i / SHOE_SECTIONS
            y = self.heel_y + (self.toe_y - self.heel_y) * s
            wu, zb = self.wu(s), curve(s, SH_ZB)
            wm, zm = wu + curve(s, SH_FLARE), zb + curve(s, SH_STACK)
            pts = [(k * wm, zb) for k in (-0.8, -0.4, 0.0, 0.4, 0.8)]
            pts += [(wm, zb + 0.006), (wm + 0.002, (zb + zm) / 2), (wm - 0.001, zm)]
            pts += [(p.x - cx, p.z) for p in (self.surface(s, a) for a in SH_ARC)]
            pts += [(-wm + 0.001, zm), (-wm - 0.002, (zb + zm) / 2), (-wm, zb + 0.006)]
            rings.append([bm.verts.new((cx + x, y, z)) for x, z in pts])
        seg = [BLACK] * 5 + [MID] * 2 + [UPPER] * 8 + [MID] * 2 + [BLACK]
        for r0, r1 in zip(rings, rings[1:]):
            loft(bm, r0, r1, lambda j: seg[j])
        bm.faces.new(rings[0]).material_index = MID
        bm.faces.new(rings[-1][::-1]).material_index = MID
        length = abs(self.toe_y - self.heel_y)
        # tiga strip putih besar: bawah di midsole, atas condong ke depan. Tiap strip = panel tipis tertutup
        # yang titik-titiknya ditempel ke permukaan sepatu, jadi ikut lengkungnya.
        hs = [STRIPE_H0 + (0.0 - STRIPE_H0) * q / 3 for q in range(4)] + \
             [SH_ARC[0] / 90 + 0.002 + (STRIPE_H1 - SH_ARC[0] / 90 - 0.002) * q / 6 for q in range(7)]
        nu = 4
        for sgn in (1, -1):
            for sb in STRIPE_SB:
                lay = []
                for lift in (0.0025, -0.002):               # lapis luar & dalam
                    lay.append([[(lambda pn: pn[0] + pn[1] * lift)(self.side(
                        sb + STRIPE_LEAN * (h - STRIPE_H0) / (STRIPE_H1 - STRIPE_H0) + (i / nu - 0.5) * STRIPE_W, h, sgn))
                        for i in range(nu + 1)] for h in hs])
                o = [[bm.verts.new(q) for q in row] for row in lay[0]]
                n_ = [[bm.verts.new(q) for q in row] for row in lay[1]]
                R_ = len(hs) - 1
                for r in range(R_):
                    for i in range(nu):
                        bm.faces.new((o[r][i], o[r][i + 1], o[r + 1][i + 1], o[r + 1][i])).material_index = WHITE
                        bm.faces.new((n_[r][i], n_[r + 1][i], n_[r + 1][i + 1], n_[r][i + 1])).material_index = WHITE
                    bm.faces.new((o[r][0], o[r + 1][0], n_[r + 1][0], n_[r][0])).material_index = WHITE
                    bm.faces.new((o[r][nu], n_[r][nu], n_[r + 1][nu], o[r + 1][nu])).material_index = WHITE
                for i in range(nu):
                    bm.faces.new((o[0][i], n_[0][i], n_[0][i + 1], o[0][i + 1])).material_index = WHITE
                    bm.faces.new((o[R_][i], o[R_][i + 1], n_[R_][i + 1], n_[R_][i])).material_index = WHITE
        for s in LACE_S:                                    # tali
            pts, wv, nv = [], [], []
            for q in range(7):
                ang = 62 + 56 * q / 6
                nrm = self.normal(s, ang)
                pts.append(self.surface(s, ang) + nrm * 0.002)
                wv.append(Vector((0, 1, 0)))
                nv.append(nrm)
            box_strip(bm, pts, wv, nv, 0.006, 0.004, BLACK)
        # lidah: naik di depan pergelangan
        pts = [self.surface(s, 90) + Vector((0, 0, dz)) for s, dz in ((0.48, 0.001), (0.45, 0.005), (0.425, 0.011), (0.41, 0.017))]
        box_strip(bm, pts, [Vector((1, 0, 0))] * 4, [Vector((0, -0.6, 0.8))] * 4, 0.046, 0.006, UPPER)
        p = self.surface(0.0, 90)                           # label kecil di tumit
        box(bm, p + Vector((0, 0.001, 0.004)), Vector((0.006, 0, 0)), Vector((0, 0.0015, 0)),
            Vector((0, 0, 0.009)), WHITE)


def build_shoes(C, M):
    mats = [M["M_BlackGear"], M["M_White"], M["M_ShoeUpper"], M["M_Midsole"]]
    out, n = [], SHOE_SECTIONS
    C.shoe_hide = []
    for side in ("Left", "Right"):
        foot = [c for c, d in zip(C.co, C.dom)
                if d.startswith(side) and ("Foot" in d or "Toe" in d) and c.z < 0.09]
        ankle, ball = bone(C, side + "Foot"), bone(C, side + "ToeBase")
        yaw = math.atan2(ball.x - ankle.x, -(ball.y - ankle.y))
        R = Matrix.Rotation(-yaw, 4, "Z")
        Rinv = R.inverted()
        piv = Vector((ankle.x, ankle.y, 0))
        loc = [Rinv @ (c - piv) for c in foot]              # kaki diluruskan ke -Y
        xs, ys = [c.x for c in loc], [c.y for c in loc]
        cx, heel_y, toe_y = (min(xs) + max(xs)) / 2, max(ys) + 0.018, min(ys) - 0.022
        top, hw = [0.0] * (n + 1), [0.0] * (n + 1)          # profil kaki per potongan
        for c in loc:
            i = min(n, max(0, round((c.y - heel_y) / (toe_y - heel_y) * n)))
            top[i], hw[i] = max(top[i], c.z), max(hw[i], abs(c.x - cx))
        top = [max(top[max(i - 1, 0):i + 2]) for i in range(n + 1)]
        hw = [max(hw[max(i - 1, 0):i + 2]) for i in range(n + 1)]
        shoe = Shoe(cx, heel_y, toe_y, ((max(xs) - min(xs)) / 2 + 0.007) / 0.049, top, hw)
        bm = bmesh.new()
        shoe.build(bm, 0, 1, 2, 3)
        ball_y = (Rinv @ (ball - piv)).y
        for v in bm.verts:
            v.co = R @ Vector((v.co.x, v.co.y, v.co.z - SOLE)) + piv

        # kerah berbantalan mengelilingi pergelangan: menutup sambungan kaos kaki - sepatu
        m, ring = 20, []
        for i in range(m):
            th = 2 * math.pi * i / m
            d = Vector((math.cos(th), math.sin(th), 0))
            z = shoe.zu(0.2) - SOLE
            for _ in range(2):
                _, r = ray_in(C, Vector((ankle.x, ankle.y, z)), d, far=0.12)
                pt = piv + d * (min(max(r, 0.028), 0.062) + SOCK_OFF + SH_COLLAR_TUBE * 0.5)
                z = shoe.zu(shoe.s_of((Rinv @ (pt - piv)).y)) - SOLE
            pt.z = z
            ring.append([bm.verts.new(pt + (math.cos(a) * d + math.sin(a) * Vector((0, 0, 1))) * SH_COLLAR_TUBE)
                         for a in (2 * math.pi * q / 6 for q in range(6))])
        for i in range(m):
            loft(bm, ring[i], ring[(i + 1) % m], 2)

        def hide(co, shoe=shoe, Rinv=Rinv, piv=piv):        # titik (kaos kaki) yang berada di dalam sepatu
            l = Rinv @ (co - piv)
            s = shoe.s_of(l.y)
            return -0.05 <= s <= 1.05 and abs(l.x - shoe.cx) < 0.09 and l.z + SOLE < shoe.zu(s) - 0.003
        C.shoe_hide.append(hide)

        def w(co, ball_y=ball_y, Rinv=Rinv, piv=piv, side=side):
            t = smoothstep((ball_y + 0.015 - (Rinv @ (co - piv)).y) / 0.03)
            return {side + "Foot": 1 - t, side + "ToeBase": t}
        out.append(skinned_object(C, bm, "Runner_Shoe_" + side[0], mats, w))
    return out


# ---------------------------------------------------------------- topi
def cap_line(C, y):
    """Tinggi tepi topi pada posisi y (depan tinggi, sisi & belakang lebih rendah)."""
    return C.eye_z + CAP_FRONT_DZ - CAP_DROP * smoothstep((y - (C.hc.y - C.hr.y)) / 0.10)


def head_pt(C, phi, th, off):
    d = Vector((math.cos(th) * math.sin(phi), -math.cos(th) * math.cos(phi), math.sin(th)))
    p, _ = ray_in(C, C.hc, d)
    return p + d * off


def rim_theta(C, phi, off):
    lo, hi = -0.6, 1.3
    for _ in range(30):
        m = (lo + hi) / 2
        p = head_pt(C, phi, m, off)
        lo, hi = (m, hi) if p.z < cap_line(C, p.y) else (lo, m)
    return lo


def build_cap(C, M):
    """Topi lari 5-panel: crown rendah mengikuti kepala, panel depan sedikit tegak, brim sabit melengkung."""
    CAP, BLACK = 0, 1
    bm = bmesh.new()
    n, rows = 40, 9
    th0 = [rim_theta(C, 2 * math.pi * i / n, CAP_OFF) for i in range(n)]

    def crown(i, r):
        phi, t = 2 * math.pi * i / n, r / rows
        off = CAP_OFF + CAP_FRONT_PUFF * max(0.0, math.cos(phi)) ** 2 * math.sin(math.pi * min(1.0, t * 1.15))
        return head_pt(C, phi, th0[i] + (math.pi / 2 - th0[i]) * t, off)
    inner = [bm.verts.new(head_pt(C, 2 * math.pi * i / n, th0[i], -0.003)) for i in range(n)]
    rings = [[bm.verts.new(crown(i, r)) for i in range(n)] for r in range(rows)]
    loft(bm, inner, rings[0], CAP)
    for r0, r1 in zip(rings, rings[1:]):
        loft(bm, r0, r1, CAP)
    top = bm.verts.new(head_pt(C, 0, math.pi / 2, CAP_OFF))
    for i in range(n):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % n], top)).material_index = CAP
    for _ in range(3):                                      # kain topi lebih halus dari tengkorak
        bmesh.ops.smooth_vert(bm, verts=[v for r in rings[1:] for v in r] + [top], factor=0.5,
                              use_axis_x=True, use_axis_y=True, use_axis_z=True)
    # label kain kecil di panel depan (polos, tanpa merek)
    th = th0[0] + 0.30 * (math.pi / 2 - th0[0])
    lp = rings[3][0].co.copy()
    box(bm, lp + Vector((0, -math.cos(th), math.sin(th))) * 0.0008, Vector((0.013, 0, 0)),
        Vector((0, -math.cos(th), math.sin(th))) * 0.0012, Vector((0, math.sin(th), math.cos(th))) * 0.007, BLACK)
    # brim: bentuk sabit (menyatu ke crown di ujung), melengkung turun di sisi
    nu, nv = 18, 5
    out = Vector((0, -1, -BRIM_DROOP)).normalized()
    ha = math.radians(BRIM_HALF_ANGLE)

    def brim(u, v, dz):
        phi = u * ha
        p = head_pt(C, phi, rim_theta(C, phi, CAP_OFF), CAP_OFF - 0.003) \
            + out * (BRIM_LEN * max(math.cos(u * math.pi / 2), 0.03) ** 0.5 * v)
        p.x *= 1 - 0.05 * v
        p.z += dz - BRIM_ARCH * u * u * v
        return p
    tg = [[bm.verts.new(brim(-1 + 2 * i / nu, j / nv, 0.0)) for j in range(nv + 1)] for i in range(nu + 1)]
    bg = [[bm.verts.new(brim(-1 + 2 * i / nu, j / nv, -0.004)) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((tg[i][j], tg[i][j + 1], tg[i + 1][j + 1], tg[i + 1][j])).material_index = CAP
            bm.faces.new((bg[i][j], bg[i + 1][j], bg[i + 1][j + 1], bg[i][j + 1])).material_index = BLACK
        bm.faces.new((tg[i][nv], bg[i][nv], bg[i + 1][nv], tg[i + 1][nv])).material_index = CAP
        bm.faces.new((tg[i][0], tg[i + 1][0], bg[i + 1][0], bg[i][0])).material_index = CAP
    for j in range(nv):
        bm.faces.new((tg[0][j], bg[0][j], bg[0][j + 1], tg[0][j + 1])).material_index = CAP
        bm.faces.new((tg[nu][j], tg[nu][j + 1], bg[nu][j + 1], bg[nu][j])).material_index = CAP
    return skinned_object(C, bm, "Runner_Cap", [M["M_Cap"], M["M_BlackGear"]], {"Head": 1.0})


# ---------------------------------------------------------------- kacamata
def build_glasses(C, M):
    LENS, BLACK = 0, 1
    bm = bmesh.new()
    ez = C.eye_z
    # telinga: titik terluar kepala di sekitar tinggi mata
    ear = max((c for c, d in zip(C.co, C.dom) if d == "Head" and abs(c.z - ez) < 0.02), key=lambda c: c.x)
    cen = Vector((0, ear.y - 0.01, ez))
    bridge, _ = ray_in(C, Vector((0, cen.y, ez + 0.004)), Vector((0, -1, 0)))
    temple, _ = ray_in(C, Vector((0, cen.y, ez + 0.022)), Vector((1, 0, 0)))
    rx, ry = temple.x + 0.006, cen.y - (bridge.y - 0.013)
    ha = math.radians(GL_HALF_ANGLE)
    ztop = ez + GL_UP

    def radius(phi):
        s, c = math.sin(phi), math.cos(phi)
        d = Vector((sp(s, 0.8) * rx, -sp(c, 0.8) * ry, 0))
        r = d.length
        dn = d.normalized()
        for dz in (GL_UP, 0.0, -GL_DOWN * 0.7):             # jaga jarak dari wajah
            _, dist = ray_in(C, Vector((0, cen.y, ez + dz)), dn)
            r = max(r, dist + GL_CLEAR)
        return dn, r
    nu = 22
    cols = [radius((-1 + 2 * i / nu) * ha) for i in range(nu + 1)]
    for _ in range(2):                                      # haluskan lengkung lensa
        rs = [r for _, r in cols]
        cols = [(d, max(r, (rs[max(i - 1, 0)] + r + rs[min(i + 1, nu)]) / 3)) for i, (d, r) in enumerate(cols)]

    def lens(i, v, inset):
        u = -1 + 2 * i / nu
        dn, r = cols[i]
        h = GL_UP + GL_DOWN - 0.018 * u * u - 0.016 * math.exp(-(u / 0.13) ** 2) * v
        p = Vector((0, cen.y, 0)) + dn * (r - inset)
        p.z = ztop - 0.005 * u * u - h * v
        return p
    vs = (0.0, 0.5, 1.0)
    fr = [[bm.verts.new(lens(i, v, 0.0)) for v in vs] for i in range(nu + 1)]
    bk = [[bm.verts.new(lens(i, v, 0.003)) for v in vs] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(2):
            bm.faces.new((fr[i][j], fr[i + 1][j], fr[i + 1][j + 1], fr[i][j + 1])).material_index = LENS
            bm.faces.new((bk[i][j], bk[i][j + 1], bk[i + 1][j + 1], bk[i + 1][j])).material_index = BLACK
        bm.faces.new((fr[i][0], bk[i][0], bk[i + 1][0], fr[i + 1][0])).material_index = BLACK
        bm.faces.new((fr[i][2], fr[i + 1][2], bk[i + 1][2], bk[i][2])).material_index = BLACK
    for j in range(2):
        bm.faces.new((fr[0][j], fr[0][j + 1], bk[0][j + 1], bk[0][j])).material_index = BLACK
        bm.faces.new((fr[nu][j], bk[nu][j], bk[nu][j + 1], fr[nu][j + 1])).material_index = BLACK
    pts, wv, nv = [], [], []
    for i in range(nu + 1):                                 # frame atas
        p = lens(i, 0.0, -0.001)
        pts.append(p + Vector((0, 0, 0.001)))
        wv.append(Vector((0, 0, 1)))
        nv.append(Vector((cols[i][0].x, cols[i][0].y, 0)))
    box_strip(bm, pts, wv, nv, 0.007, 0.006, BLACK)
    for sgn in (-1, 1):                                     # gagang ke atas telinga
        start = lens(nu if sgn > 0 else 0, 0.25, 0.0015)
        end = Vector((sgn * (temple.x + 0.004), ear.y + 0.012, ez + 0.018))
        pts, wv, nv = [], [], []
        for q in range(6):
            f = q / 5
            p = start.lerp(end, f)
            _, dist = ray_in(C, Vector((0, p.y, p.z)), Vector((sgn, 0, 0)))
            p.x = sgn * max(abs(p.x), dist + 0.004)
            pts.append(p)
            wv.append(Vector((0, 0, 1)))
            nv.append(Vector((sgn, 0, 0)))
        box_strip(bm, pts, wv, nv, 0.009, 0.003, BLACK)
    return skinned_object(C, bm, "Runner_Glasses", [M["M_Lens"], M["M_BlackGear"]], {"Head": 1.0})


# ---------------------------------------------------------------- jam
def build_watch(C, M):
    BLACK, SCREEN = 0, 1
    bm = bmesh.new()
    elbow, wrist = bone(C, "LeftForeArm"), bone(C, "LeftHand")
    d = (wrist - elbow).normalized()
    thumb = bone(C, "LeftHandThumb1") - wrist
    n = (thumb - thumb.dot(d) * d).normalized().cross(d).normalized()     # punggung tangan
    b = d.cross(n).normalized()
    c0 = wrist - d * WATCH_BACK
    m = 28
    radii = []
    for i in range(m):
        th = 2 * math.pi * i / m
        e = math.cos(th) * n + math.sin(th) * b
        _, dist = ray_in(C, c0, e, far=0.15)
        radii.append((e, dist))
    rings = []
    for e, r in radii:
        rings.append([bm.verts.new(c0 + e * (r - 0.0005) - d * STRAP_W / 2),
                      bm.verts.new(c0 + e * (r + 0.003) - d * STRAP_W / 2),
                      bm.verts.new(c0 + e * (r + 0.003) + d * STRAP_W / 2),
                      bm.verts.new(c0 + e * (r - 0.0005) + d * STRAP_W / 2)])
    for i in range(m):
        loft(bm, rings[i], rings[(i + 1) % m], BLACK)
    base = c0 + n * (radii[0][1] + 0.002)
    k = 24
    circ = lambda r, h: [bm.verts.new(base + n * h + r * (math.cos(2 * math.pi * i / k) * d
                                                             + math.sin(2 * math.pi * i / k) * b))
                         for i in range(k)]
    b0, b1 = circ(WATCH_R, 0.0), circ(WATCH_R, WATCH_H - 0.002)
    b2, b3 = circ(WATCH_R - 0.0015, WATCH_H), circ(WATCH_R - 0.0045, WATCH_H)
    loft(bm, b0, b1, BLACK)
    loft(bm, b1, b2, BLACK)
    loft(bm, b2, b3, BLACK)
    bm.faces.new(b3).material_index = SCREEN
    bm.faces.new(b0[::-1]).material_index = BLACK
    for ang in (35, 0, -35, 145, 215):                      # 5 tombol
        a = math.radians(ang + 90)
        e = math.cos(a) * d + math.sin(a) * b
        t = math.cos(a) * b - math.sin(a) * d
        box(bm, base + n * WATCH_H * 0.5 + e * (WATCH_R + 0.001), e * 0.002, t * 0.003, n * 0.002, BLACK)
    return skinned_object(C, bm, "Runner_Watch", [M["M_BlackGear"], M["M_WatchScreen"]], {"LeftForeArm": 1.0})


# ---------------------------------------------------------------- main
def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    us = bpy.context.scene.unit_settings
    us.system, us.scale_length = "METRIC", 1.0
    C = Ctx()
    build_human(C)
    M = {n: make_material(n, *v) for n, v in MATS.items()}

    parts = [build_cap(C, M), build_glasses(C, M), build_watch(C, M)] + build_shoes(C, M)
    paint_hair(C, M)
    clothes = build_clothes(C, M)
    meshes = [C.body, C.eyes] + clothes + parts

    # rapikan: hanya vertex group bone, naikkan semuanya setinggi sol
    up = Matrix.Translation((0, 0, SOLE))
    for o in meshes:
        for g in [g for g in o.vertex_groups if not g.name.startswith(PFX)]:
            o.vertex_groups.remove(g)
        o.data.transform(up)
        o.data.update()
    C.rig.data.transform(up)
    bpy.context.view_layer.update()

    tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes}
    zs = [v.co.z for o in meshes for v in o.data.vertices]
    print(f"[{NAME}] tris per mesh: {tris}  total={sum(tris.values())}")
    print(f"[{NAME}] tinggi={max(zs):.3f} m  z_min={min(zs):.4f}  bones={len(C.rig.data.bones)}")
    J = lambda b: tuple(round(x, 3) for x in bone(C, b))
    print(f"[{NAME}] sendi:", {b: J(b) for b in ("Hips", "Spine2", "Neck", "Head", "LeftArm", "LeftForeArm",
                                                   "LeftHand", "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase")})
    chin = min(v.co.z for v in C.body.data.vertices if v.co.y < C.hc.y - 0.04 and v.co.z > bone(C, "Neck").z)
    print(f"[{NAME}] proporsi: kepala={max(v.co.z for v in C.body.data.vertices) - chin:.3f} "
          f"lengan={(bone(C, 'LeftHand') - bone(C, 'LeftArm')).length:.3f} "
          f"tungkai={bone(C, 'LeftUpLeg').z - bone(C, 'LeftFoot').z:.3f}")
    assert abs(min(zs)) < 0.004, min(zs)

    os.makedirs(os.path.dirname(FBX), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes + [C.rig]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = C.rig
    bpy.ops.export_scene.fbx(
        filepath=FBX, use_selection=True, object_types={"ARMATURE", "MESH"},
        apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y",
        apply_unit_scale=True, use_space_transform=True, bake_space_transform=False,
        add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE", path_mode="RELATIVE")
    print(f"[{NAME}] saved {BLEND} + {FBX}")

    pdir = os.environ.get("SK_PREVIEW_DIR")
    if pdir:
        previews(C, pdir)


def previews(C, pdir):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1000, 1000
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.55, 0.60, 0.66, 1), 0.9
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
    ez = C.eye_z + SOLE
    wr = bone(C, "LeftHand")

    def shoot(name, loc, scale, tgt):
        cam.location, cam.data.ortho_scale = loc, scale
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(pdir, f"{NAME}_{name}.png")
        bpy.ops.render.render(write_still=True)
    for name, loc, scale, tgt in (
            ("front", (0, -5, 0.9), 1.95, (0, 0, 0.9)), ("side", (5, 0, 0.9), 1.95, (0, 0, 0.9)),
            ("back", (0, 5, 0.9), 1.95, (0, 0, 0.9)), ("34", (3, -4, 1.6), 1.95, (0, 0, 0.9)),
            ("head", (1.2, -2.5, ez + 0.2), 0.42, (0, -0.04, ez)),
            ("head_side", (3, -0.3, ez), 0.42, (0, -0.04, ez)),
            ("head_front", (0, -3, ez), 0.42, (0, -0.04, ez)),
            ("torso", (0.6, -3, 1.4), 0.85, (0, 0, 1.2)),
            ("shoes", (2.2, -2.0, 0.7), 0.60, (0.02, -0.05, 0.09)),
            ("shoes_back", (-1.8, 2.2, 0.7), 0.60, (0.02, 0.0, 0.09)),
            ("shoes_side", (3, 0.0, 0.12), 0.45, (0.19, -0.05, 0.08)),
            ("chest_34", (2.2, -2.6, 1.55), 0.75, (0, 0, 1.28)),
            ("watch", (wr.x + 1.2, wr.y - 1.6, wr.z + 1.2), 0.30, tuple(wr))):
        shoot(name, loc, scale, tgt)

    old = os.environ.get("SK_COMPARE_FBX")
    if old:                                                  # kiri: versi lama, kanan: versi baru
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=old)
        for o in set(bpy.data.objects) - before:
            if o.parent is None:
                o.location.x -= 1.15
        sc.render.resolution_x = 1600
        shoot("compare_front", (-0.575, -6, 0.9), 3.1, (-0.575, 0, 0.9))
        shoot("compare_34", (2.4, -5, 1.5), 3.1, (-0.575, 0, 0.9))
        for o in set(bpy.data.objects) - before:
            bpy.data.objects.remove(o, do_unlink=True)
        sc.render.resolution_x = 1000

    # uji deformasi rig: pose lari kasar (hanya untuk preview, tidak disimpan)
    def rot(bname, axis, deg):
        pb = C.rig.pose.bones[PFX + bname]
        piv = pb.matrix.to_translation()
        pb.matrix = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, axis) \
            @ Matrix.Translation(-piv) @ pb.matrix
        bpy.context.view_layer.update()
    for b, ax, deg in (("Spine", "X", -8), ("RightUpLeg", "X", -55), ("RightLeg", "X", 75),
                       ("LeftUpLeg", "X", 22), ("LeftLeg", "X", 40), ("LeftFoot", "X", 25),
                       ("LeftArm", "Y", 35), ("LeftArm", "X", -40), ("LeftForeArm", "X", -70),
                       ("RightArm", "Y", -35), ("RightArm", "X", 35), ("RightForeArm", "X", -60)):
        rot(b, ax, deg)
    shoot("pose_side", (5, 0, 0.9), 1.95, (0, 0, 0.9))
    shoot("pose_34", (3, -4, 1.6), 1.95, (0, 0, 0.9))


main()
