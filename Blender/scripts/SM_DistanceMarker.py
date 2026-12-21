"""SM_DistanceMarker - papan jarak kecil di tepi lintasan (ASSETS.md #6).
Run: blender -b --factory-startup --python Blender/scripts/SM_DistanceMarker.py
Marker_Face = 2 quads (front -Y and back +Y), each UV 0-1, number reads correctly on both."""

# ------------------------------------------------------------- parameters ---
HEIGHT = 0.6               # total height (m)
BOARD = (0.42, 0.03, 0.30)  # sign board (w, thickness, h)
FACE_MARGIN = 0.02         # frame border around the number face
POST = 0.04                # square post section
BASE = (0.30, 0.22, 0.02)  # base plate (x, y, z)
EPS = 0.004                # face offset against z-fighting
TRI_BUDGET = 300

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
M_FRAME = make_mat("M_ConeOrange", "#FF6A13", rough=0.6)
M_FACE = make_mat("M_MarkerFace", "#F2F2F2", rough=0.6)
METAL, FRAME = 0, 1

bm = bmesh.new()
board_z = HEIGHT - BOARD[2] / 2
box(bm, (0, 0, BASE[2] / 2), BASE, METAL)
beam(bm, (0, 0, BASE[2]), (0, 0, HEIGHT - BOARD[2] + 0.01), POST, METAL)
box(bm, (0, 0, board_z), BOARD, FRAME)
to_obj("SM_DistanceMarker", bm, [M_METAL, M_FRAME])

w, h, y = BOARD[0] - 2 * FACE_MARGIN, BOARD[2] - 2 * FACE_MARGIN, BOARD[1] / 2 + EPS
face_obj("Marker_Face", [((0, -y, board_z), (w, 0, 0), (0, 0, h)),
                         ((0, y, board_z), (-w, 0, 0), (0, 0, h))], M_FACE)

lo, hi = finish("SM_DistanceMarker", TRI_BUDGET)
assert abs(hi.z - HEIGHT) < 1e-4
