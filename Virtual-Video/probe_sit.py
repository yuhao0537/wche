import bpy, math
from mathutils import Vector, Matrix
bpy.ops.wm.open_mainfile(filepath=r"D:/虚拟视频/walk_world.blend")
arm = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects['RigRoot']
for ob in (root, arm):
    ob.animation_data_clear()
    for c in list(ob.constraints):
        ob.constraints.remove(c)
root.location = (0,0,0); root.rotation_euler = (0,0,0)
arm.location = (0,0,0); arm.rotation_euler = (0,0,0)
for side, deg in (('L', 90.0), ('R', -90.0)):
    pb = arm.pose.bones[f'thigh_ik.{side}']
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (0, math.radians(deg), 0)
for side in ('L', 'R'):
    rp = arm.pose.bones.get(f'upper_arm_parent.{side}')
    if rp is not None: rp['IK_FK'] = 0.0

def pose_test(dz, fy):
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1,0,0,0)
        pb.location = (0,0,0)
    for cname in ('hips', 'chest'):
        pb = arm.pose.bones[cname]
        rq = pb.bone.matrix_local.to_quaternion()
        pb.location = rq.inverted() @ Vector((0, 0, dz))
    for nm, val in (('foot_ik.L', (0.12, fy, 0.10)), ('foot_ik.R', (-0.12, fy, 0.10)),
                    ('hand_ik.L', (0.26, -0.24, 0.46)), ('hand_ik.R', (-0.17, -0.24, 0.46))):
        pb = arm.pose.bones[nm]
        pb.location = Vector(val) - pb.bone.head_local
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    pmin = 999.0
    for nm in ('Sacrum', 'Pubis.L', 'Pubis.R'):
        o = bpy.data.objects.get(nm)
        for v in o.data.vertices:
            pmin = min(pmin, (o.matrix_world @ v.co).z)
    # check hip bone meshes too (Ilia?)
    cr = bpy.data.objects['Cranium']
    zmax = max((cr.matrix_world @ v.co).z for v in cr.data.vertices)
    knee = mw @ arm.pose.bones['DEF-shin.L'].head
    print(f"TEST dz={dz} fy={fy}: rootMW={tuple(round(v,3) for v in root.location)} pelvis_minZ={pmin:.4f} kneeL={tuple(round(v,3) for v in knee)} footL={tuple(round(v,3) for v in (mw @ arm.pose.bones['foot_ik.L'].head))} skullTopZ={zmax:.3f} handR={tuple(round(v,3) for v in (mw @ arm.pose.bones['hand_ik.R'].head))} scaleR={arm.pose.bones['DEF-hand.R'].matrix.to_scale().x:.3f}")

for dz, fy in ((-0.088, -0.19), (-0.14, -0.21), (-0.17, -0.23)):
    pose_test(dz, fy)
