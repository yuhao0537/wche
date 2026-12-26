import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\walk_world.blend")
r = bpy.data.objects['RigifySkeleton']
for name in ['foot_ik.L', 'foot_ik.R', 'thigh_ik.L', 'thigh_ik.R', 'VIS_thigh_ik_pole.L', 'hips', 'root']:
    b = r.pose.bones.get(name)
    if b:
        print('BONE', name, 'head', tuple(round(v, 3) for v in b.bone.head_local),
              'tail', tuple(round(v, 3) for v in b.bone.tail_local),
              'parent', b.bone.parent.name if b.bone.parent else '-')
        print('  CONSTRAINTS', [(c.name, c.type, getattr(c, 'target', None).name if getattr(c, 'target', None) else '') for c in b.constraints])
print('ROOT', bpy.data.objects['RigRoot'].location, [c.type for c in bpy.data.objects['RigRoot'].constraints])
