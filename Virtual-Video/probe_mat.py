import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:/虚拟视频/walk_world.blend")
arm = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects['RigRoot']
for o in (root, arm):
    print(o.name, "parent=", o.parent, "loc=", tuple(round(v,4) for v in o.location),
          "rot_mode=", o.rotation_mode, "rot_eul=", tuple(round(v,4) for v in o.rotation_euler),
          "delta_loc=", tuple(round(v,4) for v in o.delta_location),
          "delta_rot=", tuple(round(v,4) for v in o.delta_rotation_euler))
    print("   matrix_parent_inverse:", [[round(v,3) for v in row] for row in o.matrix_parent_inverse])
    print("   constraints:", [(c.name, c.type, getattr(c, 'influence', None)) for c in o.constraints])
print("root children count", len(root.children))
print("sample mesh parents:", set((o.parent.name if o.parent else None) for o in bpy.data.objects if o.type=='MESH' and o.name in ('Cranium','Femur.L','Humerus.L','Pelvis.L','Sacrum')))
# list pelvis/hip meshes and their parents
pm = [o.name for o in bpy.data.objects if o.type=='MESH' and any(k in o.name.lower() for k in ('pelv', 'sacr', 'hip', 'iliac', 'femur', 'pubis'))]
print("pelvis-ish meshes:", pm, [bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None for n in pm])
# bone parents of pelvis def
for pb in arm.pose.bones:
    if 'pelvis' in pb.name or pb.name in ('hips', 'torso', 'root', 'foot_ik.L'):
        print("PB", pb.name, "constraints:", [(c.type, c.target.name if c.target else None, c.subtarget, round(c.influence,2)) for c in pb.constraints])
