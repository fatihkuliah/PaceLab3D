"""SM_Track - lintasan atletik 400 m (standar World Athletics), procedural.

Jalankan dari root project:
    blender -b --factory-startup --python "Blender/scripts/SM_Track.py"
    (opsional preview:  ... -- --preview /path/ke/folder)

Konvensi geometri
- Sumbu panjang = X, tengah lapangan di origin, tanah di z = 0.
- "offset d" = jarak ke luar dari garis kerb (tepi dalam lane 1, radius R_KERB).
- Arah lari berlawanan jarum jam dilihat dari +Z. Home straight = sisi -Y,
  garis finish di ujung +X-nya (x = +STRAIGHT/2), yang juga awal tikungan.
- Garis lari lane 1 = 0,30 m dari kerb; lane n>=2 = 0,20 m dari tepi luar garis
  dalam lane itu:  r_n = R_KERB + (n-1)*LANE_W + 0.20.
- Garis lane 5 cm berada DI DALAM lebar lane, di sisi luarnya:
  d in [n*LANE_W - 0.05, n*LANE_W]. Garis tepi dalam: d in [0, 0.05].
- Stagger start 400 m (2 tikungan penuh):  stagger_n = 2*pi*(r_n - r_1),
  diukur sepanjang garis lari lane n dari garis finish, jadi sudut di tikungan
  pertama = stagger_n / r_n. Tepi belakang garis start = titik start.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

# ----------------------------------------------------------------- parameter
STRAIGHT = 84.39          # panjang lurus (m)
R_KERB = 36.50            # radius tepi dalam lane 1
LANES = 8
LANE_W = 1.22
LINE_W = 0.05
RUN_L1 = 0.30             # garis lari lane 1 dari kerb
RUN_LN = 0.20             # garis lari lane n>=2 dari garis dalamnya
RUNOFF_W = 2.0            # tartan polos di luar lane 8
APRON_W = 6.0             # beton di luar run-off
KERB_W = 0.05
KERB_H = 0.05
LINE_Z = 0.002            # garis lane di atas tartan
MARK_Z = 0.003            # garis start/finish di atas garis lane
FINISH_W = 0.10           # garis finish "tebal" (standar WA 5 cm), tepi dekat start tepat di x=+H
BEND_SEGS = 128           # segmen per setengah lingkaran (>= 64)
STRAIGHT_SEGS = 4
UV_TILES_U = 100          # jumlah tile tartan per putaran (~4 m per tile), bulat = seamless
UV_TILE_V = 4.0           # meter per tile melintang / planar

COLORS = {                # ASSETS.md §4
    "M_Tartan": ("#B0413E", 0.0, 0.9),
    "M_LineWhite": ("#F2F2F2", 0.0, 0.6),
    "M_Grass": ("#4C7A2E", 0.0, 0.95),
    "M_Concrete": ("#9A9A96", 0.0, 0.85),
    "M_Metal": ("#C8CCD0", 1.0, 0.35),
}
KERB_MAT = "M_Metal"

BLEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_BLEND = os.path.join(BLEND_DIR, "SM_Track.blend")
OUT_FBX = os.path.join(BLEND_DIR, "export", "SM_Track.fbx")

H = STRAIGHT / 2
TRACK_W = LANES * LANE_W
R1 = R_KERB + RUN_L1


def lane_radius(n):
    return R1 if n == 1 else R_KERB + (n - 1) * LANE_W + RUN_LN


def stagger(n):
    return 2 * math.pi * (lane_radius(n) - R1)


# ------------------------------------------------------------------ presisi
PERIM = 2 * STRAIGHT + 2 * math.pi * R1
print(f"[SM_Track] keliling garis lari lane 1 (analitik) = {PERIM:.4f} m")
assert abs(PERIM - 400.0) < 0.05, PERIM

# ------------------------------------------------------------------- stasiun
# Tiap stasiun = (cx, nx, ny): titik pada offset d = (cx + (R_KERB+d)*nx, (R_KERB+d)*ny).
# Urutan CCW mulai dari garis finish (x=+H, sisi -Y).
ST = []
for k in range(BEND_SEGS + 1):
    a = -math.pi / 2 + math.pi * k / BEND_SEGS
    ST.append((H, math.cos(a), math.sin(a)))
for j in range(1, STRAIGHT_SEGS):
    ST.append((H - STRAIGHT * j / STRAIGHT_SEGS, 0.0, 1.0))
for k in range(BEND_SEGS + 1):
    a = math.pi / 2 + math.pi * k / BEND_SEGS
    ST.append((-H, math.cos(a), math.sin(a)))
for j in range(1, STRAIGHT_SEGS):
    ST.append((-H + STRAIGHT * j / STRAIGHT_SEGS, 0.0, -1.0))
NS = len(ST)


def pt(i, d, z=0.0):
    cx, nx, ny = ST[i % NS]
    return Vector((cx + (R_KERB + d) * nx, (R_KERB + d) * ny, z))


# panjang kumulatif poligon di garis lari lane 1 -> koordinat U
S = [0.0]
for i in range(NS):
    S.append(S[-1] + (pt(i + 1, RUN_L1) - pt(i, RUN_L1)).length)
POLY_PERIM = S[-1]
print(f"[SM_Track] keliling garis lari lane 1 (mesh, {NS} segmen) = {POLY_PERIM:.4f} m")
assert abs(POLY_PERIM - 400.0) < 0.05, POLY_PERIM


# --------------------------------------------------------------------- scene
def wipe():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for b in list(coll):
            coll.remove(b)
    bpy.data.orphans_purge(do_recursive=True)
    us = bpy.context.scene.unit_settings
    us.system, us.scale_length = "METRIC", 1.0


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def material(name):
    hexc, metallic, rough = COLORS[name]
    rgba = [srgb_to_linear(int(hexc[i:i + 2], 16) / 255) for i in (1, 3, 5)] + [1.0]
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    m.diffuse_color, m.metallic, m.roughness = rgba, metallic, rough
    return m


def finish(name, bm, mat):
    """bmesh -> objek di origin, 1 material, shading by angle 30 deg."""
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material(mat))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(30))
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def planar(v):
    return (v.x / UV_TILE_V, v.y / UV_TILE_V)


def add_strips(bm, uv, profile, uv_planar=False):
    """Sapu profil [(d, z), ...] keliling oval. Urutan dalam->luar memberi normal +Z."""
    cols = [[bm.verts.new(pt(i, d, z)) for d, z in profile] for i in range(NS)]
    vdist = [0.0]
    for (d0, z0), (d1, z1) in zip(profile, profile[1:]):
        vdist.append(vdist[-1] + math.hypot(d1 - d0, z1 - z0))
    # v diberi offset d awal supaya strip berbeda tidak menumpuk di UV
    vs = [(profile[0][0] + x) / UV_TILE_V for x in vdist]
    for i in range(NS):
        a, b = cols[i], cols[(i + 1) % NS]
        u0, u1 = (S[i] * UV_TILES_U / POLY_PERIM, S[i + 1] * UV_TILES_U / POLY_PERIM)
        for k in range(len(profile) - 1):
            f = bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
            uvs = ((u0, vs[k]), (u0, vs[k + 1]), (u1, vs[k + 1]), (u1, vs[k]))
            for loop, st in zip(f.loops, uvs):
                loop[uv].uv = planar(loop.vert.co) if uv_planar else st


def new_bm():
    bm = bmesh.new()
    return bm, bm.loops.layers.uv.new("UVMap")


def build():
    d_run = TRACK_W + RUNOFF_W
    objs = []

    bm, uv = new_bm()                                   # tartan: 8 lane + run-off
    add_strips(bm, uv, [(0.0, 0.0), (d_run, 0.0)])
    objs.append(finish("Track_Surface", bm, "M_Tartan"))

    bm, uv = new_bm()                                   # 9 garis: tepi dalam + sisi luar tiap lane
    add_strips(bm, uv, [(0.0, LINE_Z), (LINE_W, LINE_Z)])
    for n in range(1, LANES + 1):
        add_strips(bm, uv, [(n * LANE_W - LINE_W, LINE_Z), (n * LANE_W, LINE_Z)])
    objs.append(finish("Track_Lines", bm, "M_LineWhite"))

    bm, uv = new_bm()                                   # kerb 5x5 cm, sisi luarnya = garis ukur R_KERB
    add_strips(bm, uv, [(-KERB_W, 0.0), (-KERB_W, KERB_H), (0.0, KERB_H), (0.0, 0.0)])
    objs.append(finish("Track_Kerb", bm, KERB_MAT))

    bm, uv = new_bm()                                   # infield: kipas dari pusat (oval konveks)
    c = bm.verts.new((0, 0, 0))
    ring = [bm.verts.new(pt(i, 0.0)) for i in range(NS)]
    for i in range(NS):
        f = bm.faces.new((c, ring[i], ring[(i + 1) % NS]))
        for loop in f.loops:
            loop[uv].uv = planar(loop.vert.co)
    objs.append(finish("Infield_Grass", bm, "M_Grass"))

    bm, uv = new_bm()                                   # apron beton
    add_strips(bm, uv, [(d_run, 0.0), (d_run + APRON_W, 0.0)], uv_planar=True)
    objs.append(finish("Ground_Outer", bm, "M_Concrete"))

    bm, uv = new_bm()                                   # finish + stagger start
    quads = [[Vector((H, -R_KERB, MARK_Z)), Vector((H, -R_KERB - TRACK_W, MARK_Z)),
              Vector((H + FINISH_W, -R_KERB - TRACK_W, MARK_Z)), Vector((H + FINISH_W, -R_KERB, MARK_Z))]]
    for n in range(2, LANES + 1):
        rn = lane_radius(n)
        a0 = -math.pi / 2 + stagger(n) / rn
        a1 = a0 + LINE_W / rn
        ri, ro = R_KERB + (n - 1) * LANE_W, R_KERB + n * LANE_W
        quads.append([Vector((H + r * math.cos(a), r * math.sin(a), MARK_Z))
                      for r, a in ((ri, a0), (ro, a0), (ro, a1), (ri, a1))])
    for q, corners in enumerate(quads):
        f = bm.faces.new([bm.verts.new(p) for p in corners])
        u0, u1 = q / len(quads), (q + 1) / len(quads)
        for loop, st in zip(f.loops, ((u0, 0), (u0, 1), (u1, 1), (u1, 0))):
            loop[uv].uv = st
    objs.append(finish("Track_StartFinish", bm, "M_LineWhite"))
    return objs


def check_and_report(objs):
    print("\n[SM_Track] ===== RINGKASAN =====")
    total = 0
    for ob in objs:
        me = ob.data
        me.calc_loop_triangles()
        tris = len(me.loop_triangles)
        total += tris
        # self-check: tidak ada face/UV berluas nol, tidak ada face horizontal yang menghadap bawah
        assert min(p.area for p in me.polygons) > 1e-6, ob.name
        assert all(p.normal.z > 0.99 for p in me.polygons if abs(p.normal.z) > 0.5), ob.name
        uvd = me.uv_layers[0].data
        for p in me.polygons:
            uvs = [uvd[li].uv for li in p.loop_indices]
            area = sum(uvs[i].cross(uvs[(i + 1) % len(uvs)]) for i in range(len(uvs))) / 2
            assert abs(area) > 1e-9, (ob.name, p.index)
        d = ob.dimensions
        print(f"  {ob.name:18s} {d.x:8.3f} x {d.y:7.3f} x {d.z:.3f} m  tris={tris:5d}  mat={me.materials[0].name}")
    print(f"  TOTAL tris = {total}")
    assert total < 60000
    print("\n[SM_Track] ===== DATA JALUR (koordinat Blender X,Y; Unity: X->X, Y->Z) =====")
    print(f"  lane 1: straight home  ({-H:.3f}, {-R1:.3f}) -> ({H:.3f}, {-R1:.3f})   [finish di x=+{H:.3f}]")
    print(f"          tikungan 1     pusat ({H:.3f}, 0) r={R1:.3f}, sudut -90 -> +90 deg (CCW)")
    print(f"          straight back  ({H:.3f}, {R1:.3f}) -> ({-H:.3f}, {R1:.3f})")
    print(f"          tikungan 2     pusat ({-H:.3f}, 0) r={R1:.3f}, sudut +90 -> +270 deg (CCW)")
    print(f"          keliling = 2*{STRAIGHT} + 2*pi*{R1} = {PERIM:.4f} m")
    print("  lane n: r_n = R_KERB + (n-1)*LANE_W + 0.20 ; stagger_n = 2*pi*(r_n - r_1)")
    for n in range(1, LANES + 1):
        rn = lane_radius(n)
        print(f"    lane {n}: r={rn:.3f} m  keliling={2 * STRAIGHT + 2 * math.pi * rn:8.3f} m  "
              f"stagger={stagger(n):7.3f} m  sudut start={math.degrees(stagger(n) / rn):6.2f} deg dari finish")


def export(objs):
    os.makedirs(os.path.dirname(OUT_FBX), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    for ob in bpy.context.view_layer.objects:
        ob.select_set(ob in objs)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(
        filepath=OUT_FBX, use_selection=True, object_types={"MESH"},
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        apply_unit_scale=True, use_space_transform=True, bake_space_transform=True,
        add_leaf_bones=False, mesh_smooth_type="FACE")
    print(f"[SM_Track] saved {OUT_BLEND}\n[SM_Track] exported {OUT_FBX}")


def previews(out_dir):
    """Dipanggil SETELAH save, jadi kamera tidak ikut tersimpan di .blend."""
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "MATERIAL"
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 2000
    fy = -R_KERB - TRACK_W / 2
    views = {
        "overview": ((-170, -200, 130), (0, 0, 0), None),
        "top": ((0, 0, 300), (0, 0, 0), 205),
        "finish": ((H - 14, fy - 9, 7), (H + 8, fy + 3, 0), None),
        "stagger": ((H + 62, -30, 22), (H + 36, 6, 0), None),
        "kerb": ((H - 3, -R_KERB + 2.2, 0.9), (H + 1.5, -R_KERB - 1.2, 0), None),
    }
    for name, (loc, target, ortho) in views.items():
        cam.location = loc
        d = Vector(target) - Vector(loc)
        # top view: -Z lurus ke bawah, biarkan +Y dunia di atas gambar
        cam.rotation_euler = (0, 0, 0) if ortho else d.to_track_quat("-Z", "Y").to_euler()
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho
        sc.render.filepath = os.path.join(out_dir, f"SM_Track_{name}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[SM_Track] preview {sc.render.filepath}")


wipe()
OBJS = build()
check_and_report(OBJS)
export(OBJS)
if "--preview" in sys.argv:
    previews(sys.argv[sys.argv.index("--preview") + 1])
