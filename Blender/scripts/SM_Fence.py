"""SM_Fence - modul pagar rendah 2,5 m x 1 m. ASSETS.md #10.
Run: blender -b --factory-startup --python Blender/scripts/SM_Fence.py
Origin: bawah-tengah. Tiling tiap 2,5 m di X (tiang berjarak rata 1,25 m, rail menerus).
"""
NAME = "SM_Fence"
MAX_TRIS = 500
LENGTH = 2.5
HEIGHT = 1.0
POST_W = 0.06
POST_X = (-0.625, 0.625)      # LENGTH/4 -> jarak tiang seragam saat tiling
RAIL_H, RAIL_D = 0.05, 0.04
BOTTOM_RAIL_Z = 0.12
BAR_W = 0.02
BAR_COUNT = 20                # jeruji vertikal, jarak LENGTH/BAR_COUNT
COL_METAL = "#C8CCD0"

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
mats = [make_mat("M_Metal", COL_METAL, 1.0, 0.35)]
HL = LENGTH / 2
bm = bmesh.new()
for x in POST_X:
    box(bm, x - POST_W / 2, x + POST_W / 2, -POST_W / 2, POST_W / 2, 0, HEIGHT)
for z in (HEIGHT - RAIL_H - 0.03, BOTTOM_RAIL_Z):          # rail atas sedikit di bawah puncak tiang
    box(bm, -HL, HL, -RAIL_D / 2, RAIL_D / 2, z, z + RAIL_H)
step = LENGTH / BAR_COUNT
for k in range(BAR_COUNT):
    x = -HL + step * (k + 0.5)
    box(bm, x - BAR_W / 2, x + BAR_W / 2, -BAR_W / 2, BAR_W / 2, BOTTOM_RAIL_Z + RAIL_H, HEIGHT - RAIL_H - 0.03)

ob = finish(NAME, bm, mats)
assert abs(ob.dimensions.x - LENGTH) < 1e-4 and abs(ob.dimensions.z - HEIGHT) < 1e-4
save_export(NAME, MAX_TRIS)

# ---------------------------------------------------------------- preview only
preview(NAME, {"single": ((-2.2, -3.2, 1.7), (0, 0, 0.5))})
for dx in (-LENGTH, LENGTH):
    c = bpy.data.objects.new("tile", ob.data)
    c.location.x = dx
    bpy.context.scene.collection.objects.link(c)
preview(NAME, {"tiled": ((-4, -6.5, 2.5), (0, 0, 0.4))})
