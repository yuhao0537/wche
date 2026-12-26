import bpy, math
from mathutils import Vector

def measure(deg):
    bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\archive\ik_walk_world_v1.blend")
    r = bpy.data.objects['RigifySkeleton']
    root = bpy.data.objects['RigRoot']
    for side in ('L', 'R'):
        pb = r.pose.bones[f'thigh_ik.{side}']
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, math.radians(deg), 0)
    sc = bpy.context.scene
    out = {}
    for side in ('L', 'R'):
        vals = []
        for f in (1, 4, 6, 9, 11, 14):
            sc.frame_set(f)
            bpy.context.view_layer.update()
            inv = root.matrix_world.inverted()
            hip = inv @ (r.matrix_world @ r.pose.bones[f'DEF-thigh.{side}'].head)
            knee = inv @ (r.matrix_world @ r.pose.bones[f'DEF-shin.{side}'].head)
            ankle = inv @ (r.matrix_world @ r.pose.bones[f'DEF-foot.{side}'].head)
            mid = (hip + ankle) * 0.5
            # 角色局部空间：前方向 = -Y
            fwd = (knee - mid).dot(Vector((0, -1, 0)))
            # 屈曲程度：膝在连线上的偏移（大于0=膝凸向前）
            bend = (knee - mid).dot(Vector((0, 0, 1)))
            vals.append((round(fwd, 3), round(bend, 3)))
        out[side] = vals
    print('DEG', deg, out)

for d in (0, 90, -90):
    measure(d)
