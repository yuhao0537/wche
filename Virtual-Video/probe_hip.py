import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:/虚拟视频/walk_world.blend")
arm = bpy.data.objects['RigifySkeleton']
inv = arm.matrix_world.inverted()
# find meshes weighted to pelvis/hips DEF bones
hip_groups = set()
for b in arm.data.bones:
    if any(k in b.name.lower() for k in ('pelvis', 'sacrum', 'ilium', 'hip', 'spine.001', 'spine.002')) and b.name.startswith('DEF'):
        hip_groups.add(b.name)
print("HIP DEF BONES:", sorted(hip_groups))
zs = []
for o in bpy.data.objects:
    if o.type != 'MESH' or o.parent != bpy.data.objects['RigRoot']:
        continue
    gnames = [g.name for g in o.vertex_groups]
    if any(g in hip_groups for g in gnames):
        lzs = [(inv @ (o.matrix_world @ v.co)).z for v in o.data.vertices]
        zs.extend(lzs)
print("PELVIS VERT Z MIN/MAX:", min(zs), max(zs))
# hip bone joint positions
for bn in ('hips', 'DEF-spine.001', 'DEF-spine.002', 'DEF-pelvis.L', 'DEF-pelvis.R'):
    b = arm.data.bones.get(bn)
    if b: print(bn, tuple(round(v,4) for v in b.head_local), tuple(round(v,4) for v in b.tail_local))
# thigh IK bone current head/tail and knee
bpy.context.scene.frame_set(1)
