import bpy, math
from mathutils import Vector

bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\archive\ik_walk_world_v1.blend")
r = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects['RigRoot']
sc = bpy.context.scene

def measure_side(side, deg):
    pb = r.pose.bones[f'thigh_ik.{side}']
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (0, math.radians(deg), 0)
    best = -1.0
    avg = 0.0
    for f in (1, 4, 6, 9, 11, 14):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        inv = root.matrix_world.inverted()
        hip = inv @ (r.matrix_world @ r.pose.bones[f'DEF-thigh.{side}'].head)
        knee = inv @ (r.matrix_world @ r.pose.bones[f'DEF-shin.{side}'].head)
        ankle = inv @ (r.matrix_world @ r.pose.bones[f'DEF-foot.{side}'].head)
        mid = (hip + ankle) * 0.5
        fwd = (knee - mid).dot(Vector((0, -1, 0)))
        best = max(best, fwd)
        avg += fwd / 6.0
    return best, avg

for side in ('L', 'R'):
    print('SIDE', side)
    for deg in range(-180, 181, 30):
        b, a = measure_side(side, deg)
        print(f'  {deg:4d}  max_fwd={b:+.3f}  avg_fwd={a:+.3f}')
