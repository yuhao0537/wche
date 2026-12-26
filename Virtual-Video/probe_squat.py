import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\action_demo.blend")
r = bpy.data.objects['RigifySkeleton']
sc = bpy.context.scene

def pos(name):
    pb = r.pose.bones[name]
    return r.matrix_world @ pb.head

def dist(a, b, f):
    sc.frame_set(f)
    bpy.context.view_layer.update()
    return (pos(a) - pos(b)).length

pairs = [('DEF-spine', 'DEF-thigh.L'), ('DEF-thigh.L', 'DEF-shin.L'),
         ('DEF-shin.L', 'DEF-foot.L'), ('DEF-upper_arm.L', 'DEF-hand.L'),
         ('DEF-upper_arm.L', 'DEF-forearm.L'), ('DEF-forearm.L', 'DEF-hand.L'),
         ('DEF-spine.003', 'DEF-upper_arm.L'), ('DEF-spine.005', 'DEF-spine.006')]
for f in (1, 13, 24, 36):
    sc.frame_set(f)
    bpy.context.view_layer.update()
    print('F', f, {f'{a.split("-")[1]}|{b.split("-")[1]}': round(dist(a, b, f), 3) for a, b in pairs})
    for n in ('hips', 'DEF-spine', 'DEF-thigh.L', 'DEF-shin.L', 'DEF-foot.L',
              'DEF-upper_arm.L', 'DEF-hand.L', 'foot_ik.L', 'hand_ik.L'):
        pb = r.pose.bones.get(n)
        if pb:
            w = r.matrix_world @ pb.head
            print('   ', n, tuple(round(v, 3) for v in w), 'scl', tuple(round(v, 2) for v in pb.matrix.to_scale()))
