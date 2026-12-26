import bpy, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"D:/虚拟视频/walk_world.blend")
arm = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects['RigRoot']
for ob in (root, arm):
    ob.animation_data_clear()
    for c in list(ob.constraints):
        ob.constraints.remove(c)
root.location = (0,0,0); root.rotation_euler = (0,0,0)
arm.location = (0,0,0); arm.rotation_euler = (0,0,0)

for degL in (0, 45, -45, 135, -135, 180):
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1,0,0,0); pb.location = (0,0,0)
    for side, sgn in (('L', 1), ('R', -1)):
        pb = arm.pose.bones[f'thigh_ik.{side}']
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, math.radians(degL * sgn), 0)
        rp = arm.pose.bones.get(f'upper_arm_parent.{side}')
        if rp is not None: rp['IK_FK'] = 0.0
    for cname in ('hips', 'chest'):
        p = arm.pose.bones[cname]
        p.location = p.bone.matrix_local.to_quaternion().inverted() @ Vector((0, 0, -0.088))
    for nm, val in (('foot_ik.L', (0.12, -0.19, 0.10)), ('foot_ik.R', (-0.12, -0.19, 0.10))):
        pb = arm.pose.bones[nm]
        pb.location = Vector(val) - pb.bone.head_local
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    res = []
    for s in ('L', 'R'):
        hip = mw @ arm.pose.bones[f'DEF-thigh.{s}'].head
        knee = mw @ arm.pose.bones[f'DEF-shin.{s}'].head
        ank = mw @ arm.pose.bones[f'DEF-foot.{s}'].head
        mid = (hip + ank) * 0.5
        v = knee - mid
        res.append(f"{s}:v=({v.x:+.3f},{v.y:+.3f},{v.z:+.3f}) knee=({knee.x:.3f},{knee.y:.3f},{knee.z:.3f}) ank=({ank.x:.3f},{ank.y:.3f},{ank.z:.3f})")
    print(f"POLE {degL:+4d} | " + " | ".join(res))
