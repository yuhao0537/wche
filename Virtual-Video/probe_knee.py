import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\ik_walk_world.blend")
r = bpy.data.objects['RigifySkeleton']
for n in ['thigh_parent.L', 'thigh_parent.R', 'thigh_ik.L', 'thigh_ik.R',
          'VIS_thigh_ik_pole.L', 'VIS_thigh_ik_pole.R', 'MCH-thigh_ik_target.L',
          'MCH-foot_ik.parent.L', 'MCH-thigh_ik_swing.L']:
    pb = r.pose.bones.get(n)
    if not pb:
        print('MISSING', n)
        continue
    props = {k: pb[k] for k in pb.keys() if not k.startswith('_')}
    print('PB', n, 'head', tuple(round(v, 3) for v in pb.bone.head_local),
          'parent', pb.bone.parent.name if pb.bone.parent else '-', 'props', props,
          'cons', [(c.type, c.name, getattr(c, 'subtarget', ''), round(c.influence, 2)) for c in pb.constraints][:5])
# 膝盖实际位置（看两帧）
for f in (1, 11):
    bpy.context.scene.frame_set(f)
    bpy.context.view_layer.update()
    for n in ('shin_fk.L', 'shin_fk.R', 'DEF-shin.L', 'DEF-shin.R', 'VIS_thigh_ik_pole.L', 'thigh_ik.L'):
        pb = r.pose.bones.get(n)
        if pb:
            w = (r.matrix_world @ pb.matrix).translation
            print('POS', f, n, tuple(round(v, 3) for v in w))
