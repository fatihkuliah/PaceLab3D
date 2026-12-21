"""SM_LightTower - tiang lampu stadion 25 m + panel lampu (ASSETS.md #9).
Run: blender -b --factory-startup --python Blender/scripts/SM_LightTower.py
Lamps face -Y, tilted down. LightTower_Lamps = separate emissive lens object. Origin bottom-center."""

# ------------------------------------------------------------- parameters ---
HEIGHT = 25.0            # total height incl. lamp head (m)
BASE = (1.8, 1.8, 0.5)   # concrete footing
POLE_D0, POLE_D1 = 0.9, 0.4  # pole diameter bottom / top
POLE_SEGS = 12
COLS, ROWS = 5, 4        # lamp grid
LAMP = (0.6, 0.4, 0.5)   # lamp housing (w, depth, h)
PITCH = (0.72, 0.62)     # lamp spacing (x, z)
LENS = (0.5, 0.4)        # emissive lens quad (w, h)
HEAD_OFF = 0.5           # head back-plate distance in front of pole axis
TILT_DEG = 15.0          # head tilt downward
LADDER_Z0 = 1.5          # ladder starts above reach
LADDER_W, RUNG_STEP = 0.4, 0.5
EPS = 0.01
TRI_BUDGET = 2000

# ---------------------------------------------------------------- helpers ---
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PREVIEW_DIR = os.environ.get("PACELAB_PREVIEW_DIR")  # set to render preview PNGs


def reset_scene():
    """Wipe everything from the startup scene, metric units, scale 1."""
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials,
                 bpy.data.cameras, bpy.data.lights, bpy.data.images):
        for block in list(coll):
            coll.remove(block)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    s.unit_settings.scale_length = 1.0
    bpy.context.preferences.filepaths.save_version = 0  # no .blend1 backups


def make_mat(name, hexcol, metallic=0.0, rough=0.6, emit_hex=None, emit=0.0):
    h = hexcol.lstrip("#")
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    rgba = (*[lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)], 1.0)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None) \
            or nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs[0], out.inputs[0])
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    if emit_hex:
        e = emit_hex.lstrip("#")
        bsdf.inputs["Emission Color"].default_value = (
            *[lin(int(e[i:i + 2], 16) / 255) for i in (0, 2, 4)], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = rgba
    m.metallic, m.roughness = metallic, rough
    return m


def _set_mat(geom, mi):
    for v in geom["verts"]:
        for f in v.link_faces:
            f.material_index = mi


def box(bm, center, size, mi, xf=None):
    """Axis-aligned box (optionally pre-transformed by xf)."""
    m = Matrix.Translation(center) @ Matrix.Diagonal((*size, 1.0))
    _set_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=xf @ m if xf else m), mi)


def beam(bm, p0, p1, w, mi, segs=4, w2=None):
    """Bar from p0 to p1. segs=4: square section of side w; else round, diameter w."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    k = 1 / math.sqrt(2) if segs == 4 else 0.5
    m = (Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
         @ Matrix.Rotation(math.pi / segs, 4, "Z"))
    _set_mat(bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=w * k,
                                   radius2=(w2 or w) * k, depth=d.length, matrix=m), mi)


def to_obj(name, bm, mats, unwrap=True):
    """bmesh -> linked object, smooth-by-angle 30 deg, Smart UV unless unwrap=False."""
    if unwrap:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(30))  # = applied "Smooth by Angle"
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if unwrap:
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.01)
        bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def face_obj(name, quads, mat):
    """Object made of quads (center, right_vec, up_vec); each gets a clean 0-1 UV.
    Normal = right x up, text reads left->right along right_vec."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    for c, r, u in quads:
        c, r, u = Vector(c), Vector(r) / 2, Vector(u) / 2
        f = bm.faces.new([bm.verts.new(p) for p in (c - r - u, c + r - u, c + r + u, c - r + u)])
        for loop, t in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop[uv].uv = t
    return to_obj(name, bm, [mat], unwrap=False)


def tri_count(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def bounds(objs, zmin=None):
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    pts = [p for p in pts if zmin is None or p.z >= zmin]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


def render_previews(asset, objs, views):
    """views: (tag, camera_direction, zmin or None). Workbench render; not saved in .blend."""
    sc = bpy.context.scene
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 1000
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "MATERIAL"
    sc.display.shading.show_cavity = True
    sc.display.shading.show_object_outline = True
    for tag, d, zmin in views:
        lo, hi = bounds(objs, zmin)
        d = Vector(d).normalized()
        cam.location = (lo + hi) / 2 + d * ((hi - lo).length / 2 / math.sin(math.radians(11)))
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(PREVIEW_DIR, f"{asset}_{tag}.png")
        bpy.ops.render.render(write_still=True)


def finish(asset, tri_budget, views=(("front", (-1, -1.6, 0.6), None), ("back", (1, 1.6, 0.6), None))):
    """Self-check, summary, save .blend, export .fbx, optional previews."""
    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total = 0
    print(f"\n=== {asset} ===")
    for o in objs:
        assert o.matrix_world == Matrix.Identity(4), f"{o.name}: transform not applied"
        uv = o.data.uv_layers.active.data
        for p in o.data.polygons:  # no zero-area UVs (shoelace)
            pts = [uv[i].uv for i in p.loop_indices]
            a = sum(pts[i].x * pts[i - 1].y - pts[i - 1].x * pts[i].y for i in range(len(pts)))
            assert abs(a) > 1e-12, f"{o.name}: zero-area UV on face {p.index}"
        t = tri_count(o)
        total += t
        print(f"  {o.name:24s} dims {o.dimensions.x:6.2f} x {o.dimensions.y:5.2f} x {o.dimensions.z:5.2f} m  tris {t}")
    lo, hi = bounds(objs)
    print(f"  TOTAL bbox {hi.x - lo.x:.2f} x {hi.y - lo.y:.2f} x {hi.z - lo.z:.2f} m, "
          f"z {lo.z:.3f}..{hi.z:.3f}, tris {total} (budget {tri_budget})")
    assert total <= tri_budget, "over triangle budget"
    assert abs(lo.z) < 1e-4 and abs(lo.x + hi.x) < 1e-3, "origin not at bottom-center"

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Blender", f"{asset}.blend"))
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(ROOT, "Blender", "export", f"{asset}.fbx"),
        use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y", apply_unit_scale=True, use_space_transform=True,
        bake_space_transform=True, add_leaf_bones=False, mesh_smooth_type="FACE")
    if PREVIEW_DIR:
        render_previews(asset, objs, views)
    return lo, hi

# ------------------------------------------------------------------ build ---
reset_scene()
M_METAL = make_mat("M_Metal", "#C8CCD0", metallic=1.0, rough=0.4)
M_CONCRETE = make_mat("M_Concrete", "#9A9A96", rough=0.9)
M_CASING = make_mat("M_CasingDark", "#2A2D31", rough=0.5)
M_LAMP = make_mat("M_LampEmissive", "#FFF6DC", rough=0.2, emit_hex="#FFF6DC", emit=8.0)
METAL, CONCRETE, CASING = 0, 1, 2

# head is built in local space (pivot = head center), tilted, then lifted so its top = HEIGHT
PLATE_T = 0.08
head_w, head_h = COLS * PITCH[0] + 0.1, ROWS * PITCH[1] + 0.1
y_plate = -HEAD_OFF
y_lamp = y_plate - PLATE_T / 2 - LAMP[1] / 2
y_lens = y_lamp - LAMP[1] / 2 - EPS
rot = Matrix.Rotation(math.radians(TILT_DEG), 4, "X")   # lens normal -Y tips toward -Z
pivot_z = HEIGHT - max((rot @ Vector((0, y, z))).z
                       for y in (y_lens, y_plate + PLATE_T / 2) for z in (-head_h / 2, head_h / 2))
xf = Matrix.Translation((0, 0, pivot_z)) @ rot

bm = bmesh.new()
box(bm, (0, 0, BASE[2] / 2), BASE, CONCRETE)
pole_top = pivot_z + 0.4
beam(bm, (0, 0, BASE[2]), (0, 0, pole_top), POLE_D0, METAL, segs=POLE_SEGS, w2=POLE_D1)
box(bm, (0, y_plate, 0), (head_w, PLATE_T, head_h), METAL, xf)          # back plate
lenses = []
for c in range(COLS):
    for r in range(ROWS):
        x, z = (c - (COLS - 1) / 2) * PITCH[0], (r - (ROWS - 1) / 2) * PITCH[1]
        box(bm, (x, y_lamp, z), LAMP, CASING, xf)
        lenses.append((xf @ Vector((x, y_lens, z)), rot @ Vector((LENS[0], 0, 0)), rot @ Vector((0, 0, LENS[1]))))
for z in (-0.6, 0.6):                                                     # brackets pole -> head
    beam(bm, (0, 0, pivot_z + z * 0.5), xf @ Vector((0, y_plate, z)), 0.12, METAL)

# maintenance ladder on the back (+Y), following the pole taper
pole_r = lambda z: (POLE_D0 + (POLE_D1 - POLE_D0) * (z - BASE[2]) / (pole_top - BASE[2])) / 2
lad_y = lambda z: pole_r(z) + 0.15
lz0, lz1 = LADDER_Z0, pivot_z - head_h / 2 - 0.3
for sx in (-1, 1):
    x = sx * LADDER_W / 2
    beam(bm, (x, lad_y(lz0), lz0), (x, lad_y(lz1), lz1), 0.04, METAL)
z = lz0 + RUNG_STEP / 2
while z < lz1:
    box(bm, (0, lad_y(z), z), (LADDER_W, 0.03, 0.03), METAL)
    z += RUNG_STEP
to_obj("SM_LightTower", bm, [M_METAL, M_CONCRETE, M_CASING])
face_obj("LightTower_Lamps", lenses, M_LAMP)

lo, hi = finish("SM_LightTower", TRI_BUDGET, views=(
    ("front", (-1, -1.6, 0.3), None), ("head_front", (-1, -1.6, -0.2), 20.0), ("head_back", (1, 1.6, 0.4), 20.0)))
assert abs(hi.z - HEIGHT) < 1e-3
