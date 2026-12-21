"""SM_Grandstand - tribun modular (1 segmen 10 m, 8 baris). ASSETS.md #3.
Run: blender -b --factory-startup --python Blender/scripts/SM_Grandstand.py
Sisi lintasan = -Y, baris naik ke +Y. Origin: bawah-depan-tengah. Tiling tiap 10 m di X.
"""
NAME = "SM_Grandstand"
MAX_TRIS = 5000
WIDTH = 10.0          # lebar segmen (X)
ROWS = 8
RISER = 0.4           # tinggi anak tangga
TREAD = 0.8           # kedalaman baris
BACK_WALL_H = 1.1     # dinding belakang di atas baris teratas
BACK_WALL_T = 0.2
AISLE_W = 1.2         # tangga akses di tengah
SEATS_PER_SIDE = 8
SEAT_PITCH = 0.5
SEAT_W, SEAT_D, SEAT_H, SEAT_BACK_H, SEAT_T = 0.44, 0.42, 0.30, 0.75, 0.05
RAIL_H, RAIL_T = 1.0, 0.05   # pagar depan (di atas baris 0)
COL_CONCRETE, COL_SEAT, COL_METAL = "#9A9A96", "#2F5DA8", "#C8CCD0"

# ---------------------------------------------------------------- helpers
import bpy, bmesh, os
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PREVIEW_DIR = "/tmp/claude-1000/s/093113669260/scratchpad/previews"


def wipe():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials,
                 bpy.data.cameras, bpy.data.lights):
        for item in list(coll):
            coll.remove(item)
    us = bpy.context.scene.unit_settings
    us.system, us.scale_length = "METRIC", 1.0


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def make_mat(name, hexcol, metallic=0.0, roughness=0.6):
    rgb = [srgb_to_linear(int(hexcol[i:i + 2], 16) / 255) for i in (1, 3, 5)] + [1.0]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = rgb
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    m.diffuse_color, m.metallic, m.roughness = rgb, metallic, roughness
    return m


def box(bm, x0, x1, y0, y1, z0, z1, mat=0):
    """Axis-aligned box from min/max corners, faces get material index `mat`."""
    size = Vector((x1 - x0, y1 - y0, z1 - z0))
    center = Vector((x0 + x1, y0 + y1, z0 + z1)) / 2
    verts = bmesh.ops.create_cube(
        bm, size=1.0, matrix=Matrix.Translation(center) @ Matrix.Diagonal(size).to_4x4())["verts"]
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat


def finish(name, bm, mats):
    """Normals outward, box-projected UVs (1 UV unit = 1 m, tiling), -> object at origin."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.normal_update()
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        a = max(range(3), key=lambda i: abs(f.normal[i]))
        u, v = [i for i in range(3) if i != a]
        for l in f.loops:
            l[uv].uv = (l.vert.co[u], l.vert.co[v])
        assert f.calc_area() > 1e-8, "degenerate face / zero-area UV"
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)  # identity transform = transforms applied
    bpy.context.scene.collection.objects.link(ob)
    return ob


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def save_export(name, max_tris):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Blender", name + ".blend"))
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(ROOT, "Blender", "export", name + ".fbx"),
        object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y", apply_unit_scale=True,
        use_space_transform=True, bake_space_transform=True,
        add_leaf_bones=False, mesh_smooth_type="FACE")
    total = 0
    print("=== SUMMARY", name)
    for ob in bpy.data.objects:
        t = tris(ob); total += t
        print(f"  {ob.name}: dims {tuple(round(d, 3) for d in ob.dimensions)} m, {t} tris, "
              f"materials {[m.name for m in ob.data.materials]}")
    print(f"  TOTAL {total} tris (budget {max_tris})")
    assert total <= max_tris, "over triangle budget"


def preview(name, shots):
    """Workbench renders AFTER save, so camera never lands in the .blend. shots: {suffix: (cam_loc, target)}"""
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_backface_culling = "STUDIO", "MATERIAL", True
    sh.show_cavity = sh.show_shadows = True
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for suffix, (loc, target) in shots.items():
        cam.location = loc
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(PREVIEW_DIR, f"{name}_{suffix}.png")
        bpy.ops.render.render(write_still=True)

# ---------------------------------------------------------------- build
wipe()
mats = [make_mat("M_Concrete", COL_CONCRETE, 0.0, 0.85),
        make_mat("M_SeatBlue", COL_SEAT, 0.0, 0.5),
        make_mat("M_Metal", COL_METAL, 1.0, 0.35)]
CONC, SEAT, METAL = 0, 1, 2
HW = WIDTH / 2
DEPTH, TOP = ROWS * TREAD, ROWS * RISER
bm = bmesh.new()

# 1) Struktur beton: profil tangga (Y,Z) + dinding belakang, diekstrusi sepanjang X -> tertutup penuh
prof = [(0.0, 0.0)]
for i in range(ROWS):
    prof += [(i * TREAD, (i + 1) * RISER), ((i + 1) * TREAD, (i + 1) * RISER)]
prof += [(DEPTH, TOP + BACK_WALL_H), (DEPTH + BACK_WALL_T, TOP + BACK_WALL_H), (DEPTH + BACK_WALL_T, 0.0)]
va = [bm.verts.new((-HW, y, z)) for y, z in prof]
vb = [bm.verts.new((HW, y, z)) for y, z in prof]
bm.faces.new(va)
bm.faces.new(vb)
for i in range(len(prof)):
    j = (i + 1) % len(prof)
    bm.faces.new((va[i], va[j], vb[j], vb[i]))

# 2) Tangga akses: anak tangga setengah-tinggi di lorong tengah
for i in range(ROWS - 1):
    box(bm, -AISLE_W / 2, AISLE_W / 2, (i + 0.5) * TREAD, (i + 1) * TREAD,
        (i + 1) * RISER, (i + 1.5) * RISER, CONC)

# 3) Pagar depan (M_Metal) dengan bukaan di lorong. Tiang tepi = setengah tebal -> menyatu saat tiling
z0, y0 = RISER, 0.03
for s in (-1, 1):
    xa, xb = sorted((s * AISLE_W / 2, s * HW))
    for zr in (RAIL_H, RAIL_H * 0.5):
        box(bm, xa, xb, y0, y0 + RAIL_T, z0 + zr - RAIL_T, z0 + zr, METAL)
    for xc, w in ((s * (AISLE_W + RAIL_T) / 2, RAIL_T), (s * (AISLE_W / 2 + HW) / 2, RAIL_T),
                  (s * (HW - RAIL_T / 4), RAIL_T / 2)):
        box(bm, xc - w / 2, xc + w / 2, y0, y0 + RAIL_T, z0, z0 + RAIL_H - RAIL_T, METAL)

# 4) Kursi: 1 kursi low-poly (dudukan + sandaran menempel ke riser) -> Array X, Array lorong, Array baris
sbm = bmesh.new()
sx = -HW + (HW - AISLE_W / 2 - SEATS_PER_SIDE * SEAT_PITCH) / 2 + SEAT_PITCH / 2   # pusat kursi pertama
box(sbm, sx - SEAT_W / 2, sx + SEAT_W / 2, TREAD - SEAT_D, TREAD - SEAT_T, RISER + SEAT_H, RISER + SEAT_H + SEAT_T, SEAT)
box(sbm, sx - SEAT_W / 2, sx + SEAT_W / 2, TREAD - SEAT_T, TREAD, RISER + SEAT_H, RISER + SEAT_BACK_H, SEAT)
sme = bpy.data.meshes.new("seat_tmp")
sbm.to_mesh(sme)
sbm.free()
seat = bpy.data.objects.new("seat_tmp", sme)
bpy.context.scene.collection.objects.link(seat)
for count, off in ((SEATS_PER_SIDE, (SEAT_PITCH, 0, 0)), (2, (HW + AISLE_W / 2, 0, 0)), (ROWS, (0, TREAD, RISER))):
    mod = seat.modifiers.new("Array", "ARRAY")
    mod.count, mod.use_relative_offset, mod.use_constant_offset = count, False, True
    mod.constant_offset_displace = off
applied = bpy.data.meshes.new_from_object(seat.evaluated_get(bpy.context.evaluated_depsgraph_get()))  # = apply modifiers
bm.from_mesh(applied)
bpy.data.objects.remove(seat)
bpy.data.meshes.remove(sme)
bpy.data.meshes.remove(applied)

ob = finish(NAME, bm, mats)
assert abs(ob.dimensions.x - WIDTH) < 1e-4, "segment must be exactly WIDTH wide to tile"
assert tris(ob) > 2000, "seat arrays did not apply"
save_export(NAME, MAX_TRIS)

# ---------------------------------------------------------------- preview only (tidak disimpan)
preview(NAME, {"front": ((-11, -13, 8), (0, 3, 1.8)), "back": ((12, 17, 9), (0, 3, 1.8))})
for dx in (-WIDTH, WIDTH):
    c = bpy.data.objects.new("tile", ob.data)
    c.location.x = dx
    bpy.context.scene.collection.objects.link(c)
preview(NAME, {"tiled": ((-14, -24, 10), (0, 3, 1.5)), "seam": ((3.5, -5, 3.2), (5, 2, 1.6))})
