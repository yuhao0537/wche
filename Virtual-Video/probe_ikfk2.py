import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\ik_walk_world.blend")
r = bpy.data.objects['RigifySkeleton']
ui = bpy.data.texts.get('RIG-SkeletonMetaRig_ui.py')
if ui:
    for i, line in enumerate(ui.as_string().splitlines()):
        if 'IK_FK' in line:
            print('UI', i, line.strip()[:160])
# 看 DEF 上臂骨被什么驱动
for n in ('DEF-upper_arm.L', 'DEF-upper_arm.L.001', 'ORG-upper_arm.L', 'upper_arm_fk.L'):
    b = r.pose.bones.get(n)
    if b:
        print('BONE', n, 'parent', b.parent.name if b.parent else '-', 'constraints', [(c.type, c.name, getattr(c, 'subtarget', '')) for c in b.constraints][:6])
for n in ('MCH-upper_arm_ik.L', 'MCH-upper_arm_fk.L', 'upper_arm_parent.L', 'hand_ik.L'):
    b = r.pose.bones.get(n)
    if b:
        print('BONE', n, 'parent', b.parent.name if b.parent else '-', 'constraints', [(c.type, c.name, getattr(c, 'subtarget', '')) for c in b.constraints][:8])
