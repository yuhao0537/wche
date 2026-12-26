import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:/虚拟视频/walk_world.blend")
sc = bpy.context.scene
arm = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects['RigRoot']
print("ROOT", tuple(root.location), tuple(root.rotation_euler), tuple(root.scale))
sc.frame_set(1)
bpy.context.view_layer.update()
# clear pose to inspect rest offsets
for pb in arm.pose.bones:
    pb.matrix_basis = pb.matrix_basis.__class__()
bpy.context.view_layer.update()
print("ARM", tuple(arm.location), tuple(arm.rotation_euler), tuple(arm.scale))
print("ARM matrix_world", arm.matrix_world)
for bn in ('head', 'DEF-head', 'hips', 'torso', 'hand_ik.L', 'foot_ik.L'):
    pb = arm.pose.bones.get(bn)
    if pb:
        print("BONE", bn, "head_w", tuple(round(v,4) for v in (arm.matrix_world @ pb.head)), "tail_w", tuple(round(v,4) for v in (arm.matrix_world @ pb.tail)))
for nm in ('Cranium', 'BrowRidge', 'CheekBone.L', 'CheekBone.R', 'EyeSocket.L', 'EyeSocket.R', 'SoulGlow.L', 'SoulGlow.R', 'NasalBone'):
    o = bpy.data.objects.get(nm)
    if o:
        verts = [o.matrix_world @ v.co for v in o.data.vertices]
        xs = [v.x for v in verts]; ys = [v.y for v in verts]; zs = [v.z for v in verts]
        print(f"MESH {nm:14s} x[{min(xs):.4f},{max(xs):.4f}] y[{min(ys):.4f},{max(ys):.4f}] z[{min(zs):.4f},{max(zs):.4f}]")
print("NON-MESH/EMPTY CHILDREN OF ROOT:", [o.name for o in root.children][:10])
# find bones that vertices of Cranium weight to
cr = bpy.data.objects['Cranium']
groups = [g.name for g in cr.vertex_groups]
print("Cranium groups:", groups[:8])
# list all non-bone meshes not under root
others = [o.name for o in bpy.data.objects if o.type == 'MESH' and o.parent != root]
print("OTHER MESHES count", len(others), others[:15])
