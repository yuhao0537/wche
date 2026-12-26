import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\ik_walk_world.blend")
r = bpy.data.objects['RigifySkeleton']
arm = r.animation_data
print('ACTION', arm.action.name if arm and arm.action else None,
      'nla', len(arm.nla_tracks) if arm else 0)
a = arm.action
for key in ('upper_arm_fk.L', 'forearm_fk.L', 'spine_fk', 'head', 'hips'):
    fs = [fc for fc in a.fcurves if f'pose.bones["{key}"]' in fc.data_path]
    print('FC', key, len(fs), sorted(set(fc.data_path.split('.')[-1] for fc in fs)))
    for f in (1, 6, 11):
        vals = [round(fc.evaluate(f), 3) for fc in sorted(fs, key=lambda x: x.array_index)]
        print('   f', f, vals)
print('IKFK', r.pose.bones['upper_arm_parent.L']['IK_FK'], r.pose.bones['upper_arm_parent.R']['IK_FK'])
for f in (1, 11):
    bpy.context.scene.frame_set(f)
    bpy.context.view_layer.update()
    for n in ('upper_arm_fk.L', 'spine_fk', 'head'):
        pb = r.pose.bones[n]
        print('POSE', f, n, 'quat', tuple(round(v, 3) for v in pb.rotation_quaternion),
              'mode', pb.rotation_mode,
              'world_head', tuple(round(v, 3) for v in (r.matrix_world @ pb.matrix).translation))
