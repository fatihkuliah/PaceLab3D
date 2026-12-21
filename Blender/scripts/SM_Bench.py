"""SM_Bench - bangku pemain 2 m, rangka besi + bilah kayu. ASSETS.md #8.
Run: blender -b --factory-startup --python Blender/scripts/SM_Bench.py
Origin: bawah-tengah. Depan bangku menghadap -Y.
"""
NAME = "SM_Bench"
MAX_TRIS = 1000
LENGTH = 2.0
SEAT_Z = 0.45          # tinggi permukaan dudukan
SEAT_D = 0.40
BACK_TOP = 0.85
SLAT_T = 0.03
SEAT_SLATS, BACK_SLATS = 3, 2
SLAT_GAP = 0.02
BACK_SLAT_H = 0.10
TUBE = 0.04            # profil rangka kotak
FRAME_X = (-0.8, 0.8)  # posisi rangka kaki
COL_METAL, COL_WOOD = "#C8CCD0", "#8B5A2B"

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
mats = [make_mat("M_Metal", COL_METAL, 1.0, 0.35), make_mat("M_Wood", COL_WOOD, 0.0, 0.7)]
METAL, WOOD = 0, 1
HL, HD, T = LENGTH / 2, SEAT_D / 2, TUBE
frame_top = SEAT_Z - SLAT_T
bm = bmesh.new()
for x in FRAME_X:
    xa, xb = x - T / 2, x + T / 2
    box(bm, xa, xb, -HD, -HD + T, 0, frame_top, METAL)                 # kaki depan
    box(bm, xa, xb, HD, HD + T, 0, BACK_TOP, METAL)                    # kaki belakang + tiang sandaran
    box(bm, xa, xb, -HD + T, HD, frame_top - T, frame_top, METAL)      # penyangga dudukan
    box(bm, xa, xb, -HD + T, HD, 0.08, 0.08 + T, METAL)                # palang bawah
box(bm, FRAME_X[0] + T / 2, FRAME_X[1] - T / 2, HD, HD + T, 0.08, 0.08 + T, METAL)   # palang memanjang
slat_d = (SEAT_D - SLAT_GAP * (SEAT_SLATS - 1)) / SEAT_SLATS
for k in range(SEAT_SLATS):
    y = -HD + k * (slat_d + SLAT_GAP)
    box(bm, -HL, HL, y, y + slat_d, frame_top, SEAT_Z, WOOD)
for k in range(BACK_SLATS):
    z = BACK_TOP - BACK_SLAT_H - k * (BACK_SLAT_H + SLAT_GAP * 2)
    box(bm, -HL, HL, HD - SLAT_T, HD, z, z + BACK_SLAT_H, WOOD)

ob = finish(NAME, bm, mats)
assert abs(ob.dimensions.x - LENGTH) < 1e-4
save_export(NAME, MAX_TRIS)

# ---------------------------------------------------------------- preview only
preview(NAME, {"front": ((-2.2, -2.8, 1.6), (0, 0, 0.4)), "back": ((2.2, 2.8, 1.4), (0, 0, 0.4))})
