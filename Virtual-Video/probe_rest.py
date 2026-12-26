import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:/虚拟视频/walk_world.blend")
sc = bpy.context.scene
arm = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects['RigRoot']
root.animation_data_clear()
arm.animation_data_clear()
root.location = (0,0,0); root.rotation_euler = (0,0,0); root.scale = (1,1,1)
arm.location = (0,0,0); arm.rotation_euler = (0,0,0); arm.scale = (1,1,1)
for pb in arm.pose.bones:
    pb.matrix_basis.identity()
for c in arm.constraints:
    pass
bpy.context.view_layer.update()
# print world matrices of root and arm
print("ARM_MW", arm.matrix_world)
for bn in ('hips', 'torso', 'chest', 'head', 'DEF-spine.006', 'hand_ik.L', 'hand_ik.R', 'foot_ik.L', 'thigh_ik.L', 'thigh_ik.R'):
    b = arm.data.bones.get(bn)
    if b:
        print(f"REST {bn:14s} head={tuple(round(v,4) for v in b.head_local)} tail={tuple(round(v,4) for v in b.tail_local)} len={b.length:.4f} parent={b.parent.name if b.parent else None}")
for nm in ('Cranium', 'BrowRidge', 'CheekBone.L', 'CheekBone.R', 'EyeSocket.L', 'EyeSocket.R', 'SoulGlow.L', 'SoulGlow.R'):
    o = bpy.data.objects.get(nm)
    verts = [o.matrix_world @ v.co for v in o.data.vertices]
    xs = [v.x for v in verts]; ys = [v.y for v in verts]; zs = [v.z for v in verts]
    print(f"M {nm:14s} x[{min(xs):.4f},{max(xs):.4f}] y[{min(ys):.4f},{max(ys):.4f}] z[{min(zs):.4f},{max(zs):.4f}]")
# materials on bone and SoulGlow
cr = bpy.data.objects['Cranium']
print("CRANIUM MATS", [m.name for m in cr.data.materials], cr.color)
sg = bpy.data.objects['SoulGlow.L']
print("SOUL MATS", [m.name for m in sg.data.materials])
print("LIGHTS", [(o.name, o.data.energy, o.parent.name if o.parent else None) for o in bpy.data.objects if o.type=='LIGHT'])
print("OTHER NON-CITY MESHES", [o.name for o in bpy.data.objects if o.type=='MESH' and o.parent != root and not o.name.startswith('City')][:30])
