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

def run(dz, fy, pole):
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1,0,0,0); pb.location = (0,0,0)
    for side, deg in (('L', pole), ('R', -pole)):
        pb = arm.pose.bones[f'thigh_ik.{side}']
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, math.radians(deg), 0)
    for side in ('L', 'R'):
        rp = arm.pose.bones.get(f'upper_arm_parent.{side}')
        if rp is not None: rp['IK_FK'] = 0.0
    for cname in ('hips', 'chest'):
        p = arm.pose.bones[cname]
        p.location = p.bone.matrix_local.to_quaternion().inverted() @ Vector((0, 0, dz))
    for nm, val in (('foot_ik.L', (0.12, fy, 0.10)), ('foot_ik.R', (-0.12, fy, 0.10)),
                    ('hand_ik.L', (0.26, -0.24, 0.46)), ('hand_ik.R', (-0.17, -0.24, 0.46))):
        pb = arm.pose.bones[nm]
        pb.location = Vector(val) - pb.bone.head_local
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    mw = arm.matrix_world
    # min z over lower-body bone meshes (bone names starting with Pelvis/Hip/Ischium/Femur/Pubis/Sacrum)
    bmin = 999.0
    names = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.parent != root: continue
        if any(o.name.startswith(p) for p in ('Femur', 'Pubis', 'Sacrum', 'Hip', 'Isch')):
            oe = o.evaluated_get(dg)
            lo = min((oe.matrix_world @ v.co).z for v in oe.data.vertices)
            bmin = min(bmin, lo)
            names.append((o.name, round(lo,3)))
    hip = mw @ arm.pose.bones['DEF-thigh.L'].head
    knee = mw @ arm.pose.bones['DEF-shin.L'].head
    ank = mw @ arm.pose.bones['DEF-foot.L'].head
    print(f"dz={dz} fy={fy} pole={pole}: bmin={bmin:.3f} hip=({hip.x:.3f},{hip.y:.3f},{hip.z:.3f}) knee=({knee.x:.3f},{knee.y:.3f},{knee.z:.3f}) ank=({ank.x:.3f},{ank.y:.3f},{ank.z:.3f})")
    if dz == -0.088 and pole == 90:
        print("  lower mesh z:", sorted(names, key=lambda x: x[1])[:8])

run(-0.088, -0.19, 90)
run(-0.12, -0.19, 90)
run(-0.14, -0.20, 90)
