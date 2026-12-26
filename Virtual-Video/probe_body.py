# -*- coding: utf-8 -*-
import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\walk_world.blend")
rig = bpy.data.objects['RigifySkeleton']
print('RIG_PARENT', rig.parent.name if rig.parent else None)
names = ['hips', 'chest', 'spine', 'spine.001', 'spine.002', 'spine.003', 'spine.004', 'spine.005', 'spine.006',
         'neck', 'head', 'shoulder.L', 'shoulder.R',
         'upper_arm_fk.L', 'forearm_fk.L', 'hand_fk.L',
         'upper_arm_fk.R', 'forearm_fk.R', 'hand_fk.R',
         'hand_ik.L', 'hand_ik.R', 'foot_ik.L', 'foot_ik.R',
         'thigh_ik.L', 'thigh_ik.R', 'torso', 'root',
         'DEF-spine', 'DEF-spine.001', 'DEF-spine.002', 'DEF-spine.003', 'DEF-spine.004', 'DEF-spine.005', 'DEF-spine.006',
         'DEF-shoulder.L', 'DEF-upper_arm.L', 'DEF-forearm.L', 'DEF-hand.L',
         'DEF-thigh.L', 'DEF-shin.L', 'DEF-foot.L', 'DEF-toe.L',
         'DEF-upper_arm.R', 'DEF-forearm.R', 'DEF-hand.R',
         'DEF-thigh.R', 'DEF-shin.R', 'DEF-foot.R', 'DEF-toe.R']
for n in names:
    b = rig.data.bones.get(n)
    if not b:
        print('MISS', n)
        continue
    h = b.head_local
    t = b.tail_local
    print(f'BONE {n:18s} head=({h.x:+.3f},{h.y:+.3f},{h.z:+.3f}) tail=({t.x:+.3f},{t.y:+.3f},{t.z:+.3f}) len={b.length:.3f} parent={b.parent.name if b.parent else "-"}')
