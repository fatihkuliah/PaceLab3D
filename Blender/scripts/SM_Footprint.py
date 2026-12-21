"""SM_Footprint - decal jejak sepatu (ASSETS.md 3.2 #12). Procedural, headless.
Also generates the alpha texture Blender/export/T_Footprint.png.
Run: blender -b --factory-startup --python "Blender/scripts/SM_Footprint.py"
"""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

# ------------------------------------------------------------- parameters ---
ASSET_NAME = "SM_Footprint"
LENGTH = 0.30          # along Y; toe points to -Y (same facing as SK_Runner)
WIDTH = 0.12           # along X
TEX_NAME = "T_Footprint"
TEX_SIZE = (512, 256)  # U = heel -> toe, V = across the sole
TREAD_BARS = 13        # number of tread stripes along the sole
SMOOTH_ANGLE_DEG = 30
TRI_BUDGET = 2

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


# ---------------------------------------------------------------- texture ---
def make_texture():
    """White shoe-sole silhouette with tread grooves, transparent background."""
    w, h = TEX_SIZE
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    t1 = np.clip(((np.arange(w) + 0.5) / w - 0.04) / 0.92, 0, 1)   # 0 = heel, 1 = toe

    def smooth(a):  # blur the piecewise-linear profile so the outline has no kinks
        k = np.hanning(w // 8)
        return np.convolve(np.pad(a, len(k), mode="edge"), k / k.sum(), mode="same")[len(k):-len(k)]

    # half-width profile (fraction of V): heel, arch (narrow), ball of foot (wide), toe
    half = smooth(np.interp(t1, [0, 0.18, 0.45, 0.74, 1], [0.32, 0.34, 0.23, 0.42, 0.36]))
    half = half * (1 - np.abs(2 * t1 - 1) ** 4) ** 0.35           # round off both ends
    # arch is cut on one side only (-X) -> asymmetric, reads as a LEFT foot; mirror X for right
    mid = 0.5 + 0.05 * np.exp(-((t1 - 0.45) / 0.18) ** 2)
    t = np.broadcast_to(t1, (h, w))
    edge = half - np.abs(v - mid)                                  # >0 inside the outline
    inside = ((u > 0.04) & (u < 0.96)) * np.clip(edge * h / 1.5, 0, 1)
    groove = ((t * TREAD_BARS) % 1 < 0.28) & (edge > 0.055) & (
        ((t > 0.05) & (t < 0.34)) | ((t > 0.52) & (t < 0.92)))
    alpha = inside * ~groove
    px = np.ones((h, w, 4), dtype=np.float32)
    px[..., 3] = alpha
    assert 0.3 < alpha.mean() < 0.8 and alpha[0].max() == 0 and alpha[-1].max() == 0

    img = bpy.data.images.new(TEX_NAME, w, h, alpha=True)
    img.alpha_mode = "STRAIGHT"
    img.pixels.foreach_set(px.ravel())
    os.makedirs(EXPORT_DIR, exist_ok=True)
    path = os.path.join(EXPORT_DIR, TEX_NAME + ".png")
    img.filepath_raw, img.file_format = path, "PNG"
    img.save()
    img.filepath = bpy.path.relpath(path, start=BLENDER_DIR)  # //export/T_Footprint.png
    return img


def make_footprint_material(img):
    mat = make_material("M_Footprint", "#FFFFFF", roughness=0.9)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.location = (bsdf.location.x - 320, bsdf.location.y)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    for attr, val in (("surface_render_method", "DITHERED"), ("blend_method", "HASHED")):
        try:  # name differs across Blender versions
            setattr(mat, attr, val)
        except (AttributeError, TypeError):
            pass
    return mat


def build_quad():
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    hx, hy = WIDTH / 2, LENGTH / 2
    # (x, y) -> (u, v): U runs heel(+Y) -> toe(-Y), V runs -X -> +X; winding gives +Z normal
    corners = [((-hx, -hy), (1, 0)), ((hx, -hy), (1, 1)), ((hx, hy), (0, 1)), ((-hx, hy), (0, 0))]
    f = bm.faces.new([bm.verts.new((x, y, 0.0)) for (x, y), _ in corners])
    for loop, (_, tc) in zip(f.loops, corners):
        loop[uv].uv = tc
    return bm


wipe_scene()
decal = make_object(ASSET_NAME, build_quad(), [make_footprint_material(make_texture())], smooth=False)
assert decal.data.polygons[0].normal.z > 0.99, "decal must face +Z"
check_and_report([decal], TRI_BUDGET)
save_and_export([decal])
render_previews([decal], [("34", (0.8, -1, 0.9), 2.4), ("top", (0, -0.001, 1), 2.6)], ground_hex="#B0413E")
