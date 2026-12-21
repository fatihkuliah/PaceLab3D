"""SM_Flag - tiang bendera + kain (ASSETS.md 3.2 #11). Procedural, headless.
Objects: Flag_Pole (static) and Flag_Cloth (flat subdivided plane for Unity Cloth).
Run: blender -b --factory-startup --python "Blender/scripts/SM_Flag.py"
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

# ------------------------------------------------------------- parameters ---
ASSET_NAME = "SM_Flag"
TOTAL_HEIGHT = 4.0     # ground to top of finial (m)
POLE_R = 0.03
POLE_SEGS = 12
FINIAL_R = 0.045       # ball on top
BASE_R = 0.12          # ground flange
BASE_H = 0.03
CLOTH_W = 1.5          # along +X, away from the pole
CLOTH_H = 1.0          # along Z
CLOTH_QUADS = (20, 14)  # grid for Unity Cloth
CLOTH_TOP_GAP = 0.02   # cloth top edge below the pole top
COL_METAL = "#C8CCD0"
COL_CLOTH = "#D62828"
SMOOTH_ANGLE_DEG = 30
TRI_BUDGET = 1000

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
POLE_TOP = TOTAL_HEIGHT - 2 * FINIAL_R + 0.01   # ball sinks 1 cm into the pole


def build_pole():
    bm = bmesh.new()

    def cyl(r, z0, z1):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=POLE_SEGS, radius1=r, radius2=r,
                              depth=z1 - z0, matrix=Matrix.Translation((0, 0, (z0 + z1) / 2)))

    cyl(BASE_R, 0.0, BASE_H)
    cyl(POLE_R, 0.0, POLE_TOP)
    bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=FINIAL_R,
                              matrix=Matrix.Translation((0, 0, TOTAL_HEIGHT - FINIAL_R)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_cloth():
    """Flat grid in the XZ plane, hoist edge on the pole surface, front face = -Y, UV 0-1."""
    nx, nz = CLOTH_QUADS
    z_top = POLE_TOP - CLOTH_TOP_GAP
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    grid = [[bm.verts.new((POLE_R + CLOTH_W * i / nx, 0.0, z_top - CLOTH_H + CLOTH_H * j / nz))
             for i in range(nx + 1)] for j in range(nz + 1)]
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            for loop, (di, dj) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                loop[uv].uv = ((i + di) / nx, (j + dj) / nz)
    return bm


wipe_scene()
pole = make_object("Flag_Pole", build_pole(), [make_material("M_Metal", COL_METAL, metallic=1.0, roughness=0.35)])
smart_uv(pole)
cloth = make_object("Flag_Cloth", build_cloth(), [make_material("M_FlagCloth", COL_CLOTH, roughness=0.8)])
assert len(cloth.data.polygons) == CLOTH_QUADS[0] * CLOTH_QUADS[1]
assert all(p.normal.y < -0.99 for p in cloth.data.polygons), "cloth must face -Y"
check_and_report([pole, cloth], TRI_BUDGET)
save_and_export([pole, cloth])
render_previews([pole, cloth], [("34", (0.6, -1, 0.25), 3.4, (0.4, 0, 2.0)),
                               ("cloth", (0.5, -1, 0.3), 1.0, (0.7, 0, 3.4)),
                               ("base", (0.6, -1, 0.6), 0.25, (0, 0, 0.15))])
