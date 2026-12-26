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
for side, deg in (('L', 90.0), ('R', -90.0)):
    pb = arm.pose.bones[f'thigh_ik.{side}']
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (0, math.radians(deg), 0)
for side in ('L', 'R'):
    rp = arm.pose.bones.get(f'upper_arm_parent.{side}')
    if rp is not None: rp['IK_FK'] = 0.0

def set_fk(pb, rot):
    rest = pb.bone.matrix_local.to_quaternion()
    ax, ay, az = (math.radians(v) for v in rot)
    from mathutils import Quaternion
    q = Quaternion((1,0,0), ax) @ Quaternion((0,1,0), ay) @ Quaternion((0,0,1), az)
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = rest.inverted() @ q @ rest

def test(dz, fy, extra=None):
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1,0,0,0); pb.location = (0,0,0)
    for cname in ('hips', 'chest'):
        pb = arm.pose.bones[cname]
        pb.location = pb.bone.matrix_local.to_quaternion().inverted() @ Vector((0, 0, dz))
    for nm, val in (('foot_ik.L', (0.12, fy, 0.10)), ('foot_ik.R', (-0.12, fy, 0.10)),
                    ('hand_ik.L', (0.26, -0.24, 0.46)), ('hand_ik.R', (-0.17, -0.24, 0.46))):
        pb = arm.pose.bones[nm]
        pb.location = Vector(val) - pb.bone.head_local
    if extra: extra()
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    mw = arm.matrix_world
    # buttock meshes weighted to DEF-pelvis
    bmin = 999.0; bmaxy_back = 999.0
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.parent != root: continue
        if not any(g.name.startswith('DEF-pelvis') for g in o.vertex_groups): continue
        oe = o.evaluated_get(dg)
        for v in oe.data.vertices:
            p = oe.matrix_world @ v.co
            if p.z < bmin: bmin = p.z
    cr = bpy.data.objects['Cranium']
    cre = cr.evaluated_get(dg)
    czs = [(cre.matrix_world @ v.co).z for v in cre.data.vertices]
    # head bone matrix position of sunglasses anchor (armature local (0,-0.272,1.008))
    hb = arm.pose.bones['DEF-spine.006']
    rest_hb = arm.data.bones['DEF-spine.006'].matrix_local
    sung_rest = Vector((0.0, -0.272, 1.008))
    sung_now = mw @ (hb.matrix @ (rest_hb.inverted() @ sung_rest))
    sscale = max(arm.pose.bones['DEF-hand.R'].matrix.to_scale())
    print(f"dz={dz} fy={fy}: buttMinZ={bmin:.4f} skullTop={max(czs):.3f} skullCenterZ={0.5*(max(czs)+min(czs)):.3f} sungWorld={tuple(round(v,3) for v in sung_now)} hipThigh={tuple(round(v,3) for v in (mw @ arm.pose.bones['DEF-thigh.L'].head))} knee={tuple(round(v,3) for v in (mw @ arm.pose.bones['DEF-shin.L'].head))} handRscale={sscale:.3f}")

test(-0.088, -0.19)
test(-0.15, -0.21)
# glasses push test
def extra_g():
    pb = arm.pose.bones['hand_ik.R']
    pb.location = Vector((-0.18, -0.155, 0.88)) - pb.bone.head_local
test(-0.15, -0.21, extra_g)
