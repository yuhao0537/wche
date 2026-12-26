import bpy
p = r"D:\虚拟视频\anim_lib_rpm\animation-library-master\masculine\glb\locomotion\M_Walk_001.glb"
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=p)
print('OBJECTS', len(bpy.data.objects))
for o in bpy.data.objects:
    ad = o.animation_data
    if ad and (ad.action or ad.nla_tracks):
        print('ANIM_OBJ', o.type, o.name,
              'action=', ad.action.name if ad.action else None,
              'nla=', [t.name for t in ad.nla_tracks])
print('ACTIONS', len(bpy.data.actions))
for a in list(bpy.data.actions)[:8]:
    print('ACT', a.name, 'fc=', len(a.fcurves), 'dp=', a.fcurves[0].data_path if a.fcurves else '-',
          'range=', tuple(round(x,1) for x in a.frame_range))
arm = bpy.data.objects.get('Armature')
if arm:
    print('ARM_AD', arm.animation_data.action if arm.animation_data else None,
          'NLA', len(arm.animation_data.nla_tracks) if arm.animation_data else 0)
    print('ARM_BONES', len(arm.data.bones))
    print('POSE_BONE_ANIM', [(pb.name, pb.rotation_mode) for pb in arm.pose.bones][:5])
