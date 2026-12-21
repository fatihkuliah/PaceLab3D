"""SK_Runner_Anim — animasi procedural untuk SK_Runner (Idle, Walk, Jog, Run, Sprint).

Jalankan SETELAH SK_Runner.py, dari root project:
    blender -b --factory-startup --python "Blender/scripts/SK_Runner_Anim.py"
Preview opsional: set env SK_PREVIEW_DIR=/path (butuh ImageMagick `montage`).

Tiap gaya lari = satu siklus (2 langkah) yang loop, dibangun dari kurva sudut sendi per fase:
pinggul, lutut, pergelangan kaki, ayunan lengan, siku, rotasi panggul, condong badan.
Kaki otomatis menapak tanah (titik tumit/bola kaki/ujung jari terendah = 0), plus fase melayang
untuk lari. Animasi in-place: perpindahan ditangani script Unity (RunnerMotor).
Kecepatan putar di Unity: animator.speed = cadence_target / CADENCE klip.
"""
import bpy, math, os, subprocess
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BLEND = os.path.join(ROOT, "Blender", "SK_Runner.blend")
FBX = os.path.join(ROOT, "Blender", "export", "SK_Runner.fbx")
P, FPS = "mixamorig:", 30

# per gaya: cadence (langkah/menit), stance = porsi siklus kaki menapak, sudut (derajat):
# hip = (saat menapak, saat lepas/ekstensi, maks ayun depan), knee = (menapak, redam, lepas, maks ayun),
# ankle = (menapak, dorsifleksi, plantarfleksi saat lepas), arm = (bias, amplitudo), elbow = (dasar, amplitudo)
# elbow relatif pose dasar MakeHuman yang sikunya sudah menekuk ±46° (negatif = meluruskan)
GAITS = {
    "Walk":   dict(cadence=112, stance=0.62, hip=(22, -12, 26), knee=(3, 14, 32, 60), ankle=(-4, -8, 16),
                   flight=0.0, lean=3, arm=(0, 18), elbow=(-26, 6), yaw=4, abd=34),
    "Jog":    dict(cadence=164, stance=0.40, hip=(24, -10, 38), knee=(14, 36, 22, 92), ankle=(-2, -14, 22),
                   flight=0.025, lean=6, arm=(6, 24), elbow=(36, 10), yaw=6, abd=30),
    "Run":    dict(cadence=176, stance=0.34, hip=(28, -16, 50), knee=(16, 40, 22, 112), ankle=(0, -16, 28),
                   flight=0.045, lean=8, arm=(8, 32), elbow=(40, 12), yaw=7, abd=28),
    "Sprint": dict(cadence=196, stance=0.27, hip=(34, -20, 72), knee=(18, 42, 24, 128), ankle=(4, -14, 34),
                   flight=0.06, lean=12, arm=(8, 46), elbow=(42, 16), yaw=8, abd=26),
}
IDLE_FRAMES = 72


def periodic(keys, x):
    """Interpolasi Catmull-Rom periodik; keys = [(fase 0..1, nilai)], fase 1 = fase 0."""
    xs = [k[0] for k in keys]
    ys = [k[1] for k in keys]
    n = len(keys)
    x %= 1.0
    i = max(j for j in range(n) if xs[j] <= x)
    x0, x1 = xs[i], xs[(i + 1) % n] + (1.0 if i == n - 1 else 0.0)
    t = (x - x0) / (x1 - x0)
    p0, p1, p2, p3 = ys[(i - 1) % n], ys[i], ys[(i + 1) % n], ys[(i + 2) % n]
    return 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)


def leg_angles(g, ph):
    st = g["stance"]
    sw = 1 - st
    hc, he, hm = g["hip"]
    kc, kl, kt, ks = g["knee"]
    ac, ad, ap = g["ankle"]
    hip = periodic([(0, hc), (st, he), (st + 0.70 * sw, hm), (st + 0.90 * sw, hc + 0.6 * (hm - hc))], ph)
    knee = periodic([(0, kc), (0.45 * st, kl), (st, kt), (st + 0.40 * sw, ks), (st + 0.82 * sw, kc + 10)], ph)
    ankle = periodic([(0, ac), (0.55 * st, ad), (st, ap), (st + 0.30 * sw, ap * 0.25), (st + 0.85 * sw, ac - 4)], ph)
    return hip, knee, ankle


class Poser:
    def __init__(self, rig):
        self.rig = rig
        self.pb = {b.name[len(P):]: b for b in rig.pose.bones if b.name.startswith(P)}
        for b in rig.pose.bones:
            b.rotation_mode = "QUATERNION"
        rest = {n: self.pb[n].bone.head_local.copy() for n in ("LeftFoot", "LeftToeBase", "RightFoot", "RightToeBase")}
        # titik kontak tanah (rest, di dasar sol z=0): tumit & bola kaki ikut Foot, ujung jari ikut ToeBase
        self.contacts = []
        for s in ("Left", "Right"):
            f, t = rest[s + "Foot"], rest[s + "ToeBase"]
            self.contacts += [(s + "Foot", Vector((f.x, f.y + 0.05, 0.0))), (s + "Foot", Vector((t.x, t.y, 0.0))),
                              (s + "ToeBase", Vector((t.x, t.y - 0.075, 0.0)))]

    def reset(self):
        for b in self.rig.pose.bones:
            b.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()

    def rot(self, name, axis, deg):
        """Putar bone di sekitar kepalanya pada sumbu dunia (anak ikut)."""
        if abs(deg) < 1e-6:
            return
        pb = self.pb[name]
        piv = pb.matrix.to_translation()
        pb.matrix = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-piv) @ pb.matrix
        bpy.context.view_layer.update()

    def lift(self, dz):
        pb = self.pb["Hips"]
        pb.matrix = Matrix.Translation((0, 0, dz)) @ pb.matrix
        bpy.context.view_layer.update()

    def ground_z(self):
        return min((self.pb[b].matrix @ self.pb[b].bone.matrix_local.inverted() @ p).z for b, p in self.contacts)

    def curl_fingers(self, amount):
        for n, pb in self.pb.items():
            if "Hand" in n and n not in ("LeftHand", "RightHand"):
                k = 0.55 if "Thumb" in n else 1.0
                pb.rotation_quaternion = Matrix.Rotation(math.radians(amount * k), 4, "X").to_quaternion()
        bpy.context.view_layer.update()

    def key(self, frame):
        for pb in self.rig.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=frame)
        self.pb["Hips"].keyframe_insert("location", frame=frame)


def pose_arms(ps, abd, arm_l, arm_r, el_l, el_r):
    for side, sgn, a, e in (("Left", 1, arm_l, el_l), ("Right", -1, arm_r, el_r)):
        ps.rot(side + "Arm", "Y", sgn * abd)        # lengan dari A-pose turun ke samping badan
        ps.rot(side + "Arm", "X", -a)               # ayun: + = ke depan
        ps.rot(side + "ForeArm", "X", -e)           # tekuk siku


def pose_gait(ps, g, phase):
    st = g["stance"]
    ps.reset()
    ps.curl_fingers(38)
    phl, phr = phase % 1.0, (phase + 0.5) % 1.0
    # panggul berputar mengikuti kaki depan, dada berlawanan
    yaw = -g["yaw"] * math.cos(2 * math.pi * (phl - 0.95))
    ps.rot("Hips", "Z", yaw)
    ps.rot("Spine", "X", g["lean"] * 0.6)
    ps.rot("Spine1", "X", g["lean"] * 0.4)
    ps.rot("Spine2", "Z", -yaw * 1.6)
    ps.rot("Neck", "X", -g["lean"] * 0.5)
    ps.rot("Head", "X", -g["lean"] * 0.4)
    ps.rot("Neck", "Z", yaw * 0.6)
    for side, sgn, ph in (("Left", 1, phl), ("Right", -1, phr)):
        hip, knee, ankle = leg_angles(g, ph)
        ps.rot(side + "UpLeg", "Y", sgn * 5)       # kaki mendarat di bawah badan (rest kaki agak terbuka)
        ps.rot(side + "UpLeg", "X", -hip)
        ps.rot(side + "Leg", "X", knee)
        ps.rot(side + "Foot", "X", ankle)
    ab, aa = g["arm"]
    e0, e1 = g["elbow"]
    arm = lambda ph: ab + aa * math.cos(2 * math.pi * (ph - st))
    elb = lambda ph: e0 + e1 * math.cos(2 * math.pi * (ph - st))
    pose_arms(ps, g["abd"], arm(phl), arm(phr), elb(phl), elb(phr))
    # menapak tanah + fase melayang (kedua kaki di udara)
    dz = -ps.ground_z()
    for start in (st, 0.5 + st):
        u = ((phase - start) % 1.0) / (0.5 - st) if st < 0.5 else 2.0
        if 0 <= u <= 1:
            dz += g["flight"] * math.sin(math.pi * u)
    ps.lift(dz)


def pose_idle(ps, t):
    ps.reset()
    ps.curl_fingers(22)
    br = math.sin(2 * math.pi * t)
    ps.rot("Hips", "Y", 1.2 * math.sin(2 * math.pi * t * 0.5 + 0.3))
    ps.rot("Spine1", "X", -1.0 * br)
    ps.rot("Spine2", "X", -0.8 * br)
    ps.rot("Head", "X", 0.8 * br)
    for side, sgn in (("Left", 1), ("Right", -1)):
        ps.rot(side + "UpLeg", "Y", sgn * 2.5)
        ps.rot(side + "Leg", "X", 4)
        ps.rot(side + "Foot", "X", -3)
    pose_arms(ps, 38, 2 + 1.5 * br, 2 - 1.5 * br, -30, -30)
    ps.lift(-ps.ground_z())


def build_actions(rig):
    ps = Poser(rig)
    rig.animation_data_create()
    made = []
    specs = [("Idle", IDLE_FRAMES, lambda f, n: pose_idle(ps, f / n))]
    for name, g in GAITS.items():
        n = round(FPS * 120 / g["cadence"])
        specs.append((name, n, (lambda g: lambda f, n: pose_gait(ps, g, f / n))(g)))
    for name, n, poser in specs:
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        rig.animation_data.action = act
        for f in range(n + 1):                      # frame n = frame 0 -> loop mulus
            poser(f, n)
            ps.key(f)
        act.frame_range = (0, n)
        made.append((name, n))
        print(f"[SK_Runner_Anim] {name}: {n} frame"
              + (f", cadence {GAITS[name]['cadence']} spm" if name in GAITS else ""))
    rig.animation_data.action = None
    ps.reset()
    return made


def previews(rig, made, pdir):
    import tempfile
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 300, 420
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.55, 0.6, 0.66, 1), 0.9
    sc.world = w
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(55), 0, math.radians(-35))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", 2.0
    sc.camera = cam
    tmp = tempfile.mkdtemp(dir=pdir)
    for name, n in made:
        act = bpy.data.actions[name]
        rig.animation_data.action = act
        for view, loc in (("side", (5, 0, 0.95)), ("34", (3, -4, 1.4))):
            cam.location = loc
            cam.rotation_euler = (Vector((0, 0, 0.95)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
            frames = [round(n * k / 6) for k in range(6)]
            files = []
            for i, f in enumerate(frames):
                sc.frame_set(f)
                sc.render.filepath = os.path.join(tmp, f"{name}_{view}_{i}.png")
                bpy.ops.render.render(write_still=True)
                files.append(sc.render.filepath)
            subprocess.run(["montage", *files, "-tile", "6x1", "-geometry", "+0+0",
                            os.path.join(pdir, f"anim_{name}_{view}.png")], check=True)
    rig.animation_data.action = None


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    rig = bpy.data.objects["SK_Runner"]
    bpy.context.scene.render.fps, bpy.context.scene.render.fps_base = FPS, 1.0   # FBX memakai fps scene
    for a in list(bpy.data.actions):                # jalankan ulang = bangun ulang
        bpy.data.actions.remove(a)
    made = build_actions(rig)
    assert len(made) == 5 and all(n > 10 for _, n in made), made
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig]
    for o in meshes + [rig]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(
        filepath=FBX, use_selection=True, object_types={"ARMATURE", "MESH"},
        apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y",
        apply_unit_scale=True, use_space_transform=True, bake_space_transform=False,
        add_leaf_bones=False, mesh_smooth_type="FACE", path_mode="RELATIVE",
        bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
        bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0)
    print(f"[SK_Runner_Anim] saved {BLEND} + {FBX}")
    pdir = os.environ.get("SK_PREVIEW_DIR")
    if pdir:
        previews(rig, made, pdir)


main()
