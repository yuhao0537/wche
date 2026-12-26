import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\ik_walk_world.blend")
r = bpy.data.objects['RigifySkeleton']
for n in ['hand_ik.L', 'hand_ik.R', 'upper_arm_fk.L', 'upper_arm_parent.L', 'foot_ik.L', 'torso', 'root']:
    pb = r.pose.bones.get(n)
    if pb:
        props = {k: pb[k] for k in pb.keys() if not k.startswith('_')}
        print('PB', n, 'props', props)
print('RIG_PROPS', {k: r[k] for k in r.keys() if not k.startswith('_')})
# 检查 upper_arm_fk 是否有约束/驱动被 IK 覆盖
pb = r.pose.bones.get('upper_arm_fk.L')
if pb:
    print('UPPER_FK_CONSTRAINTS', [(c.type, c.name) for c in pb.constraints])
    for n in ['hand_ik.L', 'hand_ik.R']:
        p = r.pose.bones.get(n)
        if p:
            print('CTRL', n, 'head_local', tuple(round(v, 3) for v in p.bone.head_local),
                  'rest_rot_euler', tuple(round(v, 3) for v in p.bone.matrix_local.to_euler()))
