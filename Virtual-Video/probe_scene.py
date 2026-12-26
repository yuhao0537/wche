import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"D:/虚拟视频/rigify_skeleton.blend")
sc = bpy.context.scene
print("OBJECTS:", [(o.name, o.type) for o in bpy.data.objects if o.type != 'MESH'][:20])
arm = bpy.data.objects.get('RigifySkeleton')
head_bones = [b.name for b in arm.data.bones if 'head' in b.name or 'eye' in b.name.lower()]
print("HEAD BONES:", head_bones)
for bn in head_bones:
    b = arm.data.bones[bn]
    print("  ", bn, "head", tuple(round(v,4) for v in b.head_local), "tail", tuple(round(v,4) for v in b.tail_local))
meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent and 'Root' in o.parent.name]
print("MESH COUNT under root:", len(meshes))
# bounding boxes of head/eye/jaw related meshes in rest pose (world)
for o in meshes:
    nm = o.name.lower()
    if any(k in nm for k in ('skull', 'cranium', 'jaw', 'eye', 'soul', 'cheek', 'teeth', 'brow', 'forehead')):
        verts = [o.matrix_world @ v.co for v in o.data.vertices]
        xs = [v.x for v in verts]; ys = [v.y for v in verts]; zs = [v.z for v in verts]
        print(f"  {o.name:30s} x[{min(xs):.3f},{max(xs):.3f}] y[{min(ys):.3f},{max(ys):.3f}] z[{min(zs):.3f},{max(zs):.3f}]")
