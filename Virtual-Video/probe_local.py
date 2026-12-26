import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"D:/虚拟视频/walk_world.blend")
arm = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects['RigRoot']
print("ROOT rotmode", root.rotation_mode, "ARM rotmode", arm.rotation_mode, "ARM parent", arm.parent, "constraints", [c.type for c in arm.constraints])
print("ROOT rot_quat", tuple(root.rotation_quaternion), "ARM rot_quat", tuple(arm.rotation_quaternion))
inv = arm.matrix_world.inverted()
for nm in ('Cranium', 'BrowRidge', 'CheekBone.L', 'CheekBone.R', 'EyeSocket.L', 'EyeSocket.R', 'SoulGlow.L', 'SoulGlow.R'):
    o = bpy.data.objects.get(nm)
    verts = [inv @ (o.matrix_world @ v.co) for v in o.data.vertices]
    xs = [v.x for v in verts]; ys = [v.y for v in verts]; zs = [v.z for v in verts]
    print(f"L {nm:14s} x[{min(xs):.4f},{max(xs):.4f}] y[{min(ys):.4f},{max(ys):.4f}] z[{min(zs):.4f},{max(zs):.4f}]")
# Check bone deform groups for hand / tube attach
for bn in ('DEF-hand.L', 'DEF-hand.R', 'DEF-spine.006'):
    b = arm.data.bones.get(bn)
    print("BONE", bn, bool(b), tuple(round(v,4) for v in b.head_local) if b else None)
