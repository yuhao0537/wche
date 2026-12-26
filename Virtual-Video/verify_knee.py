import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\ik_walk_world.blend")
r = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects['RigRoot']
sc = bpy.context.scene
for side in ('L', 'R'):
    vals = []
    for f in range(1, 44):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        inv = root.matrix_world.inverted()
        hip = inv @ (r.matrix_world @ r.pose.bones[f'DEF-thigh.{side}'].head)
        knee = inv @ (r.matrix_world @ r.pose.bones[f'DEF-shin.{side}'].head)
        ankle = inv @ (r.matrix_world @ r.pose.bones[f'DEF-foot.{side}'].head)
        mid = (hip + ankle) * 0.5
        vals.append((knee - mid).dot(Vector((0, -1, 0))))
    print('KNEE', side, 'max_fwd', round(max(vals), 3), 'min_fwd', round(min(vals), 3),
          'avg', round(sum(vals) / len(vals), 3))
    # 每帧前凸值，看是否始终 >= -0.01（不反）
    bad = [i + 1 for i, v in enumerate(vals) if v < -0.005]
    print('KNEE', side, 'bad_frames', bad)
