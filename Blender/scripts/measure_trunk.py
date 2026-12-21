"""Ukur gerak badan (putaran panggul & bahu, condong, kepala). blender -b Blender/SK_Runner.blend --factory-startup --python Blender/scripts/measure_trunk.py"""
import bpy, math
rig = bpy.data.objects["SK_Runner"]; P="mixamorig:"
W = lambda b: rig.matrix_world @ rig.pose.bones[P+b].head
def yaw(a,b):
    v=W(b)-W(a); v = v if v.x > 0 else -v; return math.degrees(math.atan2(v.y, v.x))
def rng(xs): return max(xs)-min(xs)
for name in ("Walk","SlowJog","Jog","Run","Sprint"):
    act=bpy.data.actions[name]; rig.animation_data.action=act; n=int(act.frame_range[1])
    pel=[];sho=[];pitch=[];lat=[];hp=[];hy=[];shz=[]
    for f in range(n):
        bpy.context.scene.frame_set(f)
        pel.append(yaw("LeftUpLeg","RightUpLeg")); sho.append(yaw("LeftArm","RightArm"))
        h,nk=W("Hips"),W("Neck"); v=nk-h
        pitch.append(math.degrees(math.atan2(-v.y, v.z))); lat.append(math.degrees(math.atan2(v.x, v.z)))
        hm=rig.matrix_world@rig.pose.bones[P+"Head"].matrix
        e=hm.to_euler(); hp.append(math.degrees(e.x)); hy.append(math.degrees(e.z))
        shz.append((W("LeftShoulder").z-W("LeftArm").z)*100)
    print(f"TR {name}: panggul yaw {rng(pel):.1f}°, bahu yaw {rng(sho):.1f}°, condong {min(pitch):.1f}..{max(pitch):.1f}°, miring samping {rng(lat):.1f}°, kepala pitch {rng(hp):.1f}° yaw {rng(hy):.1f}°, bahu-klavikula z {rng(shz):.1f} cm")
