"""SM_Cone - cone latihan (ASSETS.md 3.2 #5). Procedural, headless.
Run: blender -b --factory-startup --python "Blender/scripts/SM_Cone.py"
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

# ------------------------------------------------------------- parameters ---
ASSET_NAME = "SM_Cone"
HEIGHT = 0.30          # total height (m)
BASE_SIZE = 0.20       # square base plate side (m)
BASE_THICK = 0.012     # base plate thickness
BASE_CORNER_R = 0.03   # rounded corner radius of the plate
CORNER_SEGS = 5        # segments per rounded corner -> ring of 4*(CORNER_SEGS+1) verts
R_BOTTOM = 0.070       # cone radius where it meets the plate
R_TOP = 0.022          # cone radius at the top rim
BAND_Z = (0.155, 0.210)  # white band, bottom/top height
RIM_WIDTH = 0.006      # wall thickness visible at the top opening
HOLE_DEPTH = 0.03      # depth of the fake hollow top
COL_ORANGE = "#FF6A13"
COL_WHITE = "#F2F2F2"
SMOOTH_ANGLE_DEG = 30
TRI_BUDGET = 600

# ---------------------------------------------------------------- helpers ---
BLENDER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPORT_DIR = os.path.join(BLENDER_DIR, "export")
PREVIEW_DIR = os.environ.get("PACELAB_PREVIEW_DIR", "/tmp/claude-1000/s/093113669260/scratchpad/previews")


def wipe_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images,
                 bpy.data.cameras, bpy.data.lights):
        for b in list(coll):
            coll.remove(b)
    us = bpy.context.scene.unit_settings
    us.system, us.scale_length = "METRIC", 1.0


def srgb_hex(h):
    """'#RRGGBB' -> linear RGBA tuple."""
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    h = h.lstrip("#")
    return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


def make_material(name, hex_color, metallic=0.0, roughness=0.6):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rgba = srgb_hex(hex_color)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    mat.diffuse_color = rgba
    mat.metallic, mat.roughness = metallic, roughness
    return mat


def make_object(name, bm, materials, smooth=True):
    """bmesh -> object at the world origin (identity transform = transforms applied)."""
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in materials:
        me.materials.append(m)
    if smooth:  # same result as Shade Auto Smooth 30 deg, without needing the modifier asset
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(SMOOTH_ANGLE_DEG))
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def smart_uv(ob):
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    ob.select_set(False)


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def check_and_report(objs, tri_budget):
    """Self-check: identity transforms, UVs present and non-degenerate, budget. Prints summary."""
    print("\n=== %s summary ===" % ASSET_NAME)
    total = 0
    for ob in objs:
        assert ob.matrix_world == Matrix.Identity(4), ob.name + ": transform not applied"
        assert not ob.modifiers, ob.name + ": unapplied modifiers"
        uv = ob.data.uv_layers.active
        assert uv, ob.name + ": no UV"
        for p in ob.data.polygons:
            co = [uv.data[li].uv for li in p.loop_indices]
            area = abs(sum(co[i].cross(co[(i + 1) % len(co)]) for i in range(len(co)))) / 2
            assert area > 1e-9, "%s: zero-area UV on face %d" % (ob.name, p.index)
        xs = [v.co for v in ob.data.vertices]
        lo = [min(c[i] for c in xs) for i in range(3)]
        hi = [max(c[i] for c in xs) for i in range(3)]
        t = tri_count(ob)
        total += t
        print("  %-12s dims %.3f x %.3f x %.3f m  z[%.3f..%.3f]  tris %d  mats %s" % (
            ob.name, *(hi[i] - lo[i] for i in range(3)), lo[2], hi[2], t,
            [m.name for m in ob.data.materials]))
    print("  TOTAL tris: %d (budget %d)" % (total, tri_budget))
    assert total <= tri_budget, "over triangle budget"


def save_and_export(objs):
    os.makedirs(EXPORT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, ASSET_NAME + ".blend"))
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(EXPORT_DIR, ASSET_NAME + ".fbx"),
        use_selection=True, object_types={"MESH"},
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        apply_unit_scale=True, use_space_transform=True, bake_space_transform=True,
        add_leaf_bones=False, mesh_smooth_type="FACE")


def render_previews(objs, views, ground_hex="#9A9A96"):
    """Runs AFTER saving, so camera/lights/ground never end up in the .blend."""
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    scene = bpy.context.scene
    pts = [v.co for ob in objs for v in ob.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    center, size = (lo + hi) / 2, max(hi - lo)

    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size * 20)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -0.002))
    make_object("_ground", bm, [make_material("_M_Ground", ground_hex, roughness=0.9)], smooth=False)
    sun = bpy.data.objects.new("_sun", bpy.data.lights.new("_sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    scene.collection.objects.link(sun)
    world = scene.world or bpy.data.worlds.new("_world")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.75, 0.82, 0.9, 1)
    cam = bpy.data.objects.new("_cam", bpy.data.cameras.new("_cam"))
    cam.data.clip_start = 0.01
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.image_settings.file_format = "PNG"
    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "BLENDER_WORKBENCH"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            pass
    for suffix, direction, dist, *focus in views:
        d = Vector(direction).normalized()
        cam.location = (Vector(focus[0]) if focus else center) + d * size * dist
        cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        scene.render.filepath = os.path.join(PREVIEW_DIR, "%s_%s.png" % (ASSET_NAME, suffix))
        bpy.ops.render.render(write_still=True)
        print("preview:", scene.render.filepath)


# ------------------------------------------------------------------ build ---
def build_cone():
    n = 4 * (CORNER_SEGS + 1)
    bm = bmesh.new()
    h, c = BASE_SIZE / 2, BASE_SIZE / 2 - BASE_CORNER_R

    def plate_ring(z):  # rounded square, CCW
        vs = []
        for k in range(4):
            cx = c * (1 if k in (0, 3) else -1)
            cy = c * (1 if k in (0, 1) else -1)
            for j in range(CORNER_SEGS + 1):
                a = math.radians(k * 90 + j * 90 / CORNER_SEGS)
                vs.append(bm.verts.new((cx + BASE_CORNER_R * math.cos(a), cy + BASE_CORNER_R * math.sin(a), z)))
        return vs

    def circle(r, z):  # same vert count/phase as the plate ring so they bridge 1:1
        return [bm.verts.new((r * math.cos(a), r * math.sin(a), z))
                for a in (math.radians((i + 0.5) * 360 / n) for i in range(n))]

    def bridge(a, b, mat=0):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i])).material_index = mat

    def r_at(z):
        t = (z - BASE_THICK) / (HEIGHT - BASE_THICK)
        return R_BOTTOM + (R_TOP - R_BOTTOM) * t

    p0, p1 = plate_ring(0.0), plate_ring(BASE_THICK)
    c0 = circle(R_BOTTOM, BASE_THICK)
    c1 = circle(r_at(BAND_Z[0]), BAND_Z[0])
    c2 = circle(r_at(BAND_Z[1]), BAND_Z[1])
    c3 = circle(R_TOP, HEIGHT)
    c4 = circle(R_TOP - RIM_WIDTH, HEIGHT)
    c5 = circle(R_TOP - RIM_WIDTH - 0.002, HEIGHT - HOLE_DEPTH)

    bm.faces.new(reversed(p0))   # underside
    bridge(p0, p1)               # plate edge
    bridge(p1, c0)               # plate top
    bridge(c0, c1)               # body
    bridge(c1, c2, mat=1)        # white band
    bridge(c2, c3)               # body
    bridge(c3, c4)               # rim
    bridge(c4, c5)               # inner wall of the fake hole
    bm.faces.new(c5)             # hole floor
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


wipe_scene()
m_orange = make_material("M_ConeOrange", COL_ORANGE, roughness=0.55)
m_white = make_material("M_LineWhite", COL_WHITE, roughness=0.3)  # glossier = "reflective" strip
cone = make_object(ASSET_NAME, build_cone(), [m_orange, m_white])
smart_uv(cone)
check_and_report([cone], TRI_BUDGET)
save_and_export([cone])
render_previews([cone], [("34", (1, -1.2, 0.7), 3.2), ("top", (0.3, -0.5, 1), 3.2)])
