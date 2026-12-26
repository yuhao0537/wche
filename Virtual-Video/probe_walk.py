import bpy
p = r"D:\虚拟视频\anim_lib_rpm\animation-library-master\masculine\glb\locomotion\M_Walk_001.glb"
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=p)
o = bpy.data.objects['LeftUpLeg']
print('EMPTY', o.name, 'parent', o.parent.name if o.parent else '-')
print('AD', o.animation_data.action.name if o.animation_data and o.animation_data.action else None,
      'use_nla', o.animation_data.use_nla if o.animation_data else None)
for t in o.animation_data.nla_tracks:
    for s in t.strips:
        print('STRIP', s.name, 'frame', s.frame_start, s.frame_end, 'action_frame', s.action_frame_start, s.action_frame_end)
a = o.animation_data.action
if a:
    print('ACT_RANGE', a.frame_range)
    for fc in a.fcurves[:4]:
        print('FC', fc.data_path, fc.array_index, [round(fc.evaluate(f), 3) for f in (1, 15, 30, 45, 57)])
for f in (1, 15, 30, 45, 57):
    bpy.context.scene.frame_set(f)
    bpy.context.view_layer.update()
    print('FRAME', f, 'quat', tuple(round(v, 3) for v in o.rotation_quaternion),
          'world', tuple(round(v, 3) for v in o.matrix_world.to_quaternion()))
