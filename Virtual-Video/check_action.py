import bpy, math
bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\rigify_action_library.blend")
a = bpy.data.actions['RPM_locomotion_M_Walk_001']
for k in ['thigh_fk.L', 'shin_fk.L', 'foot_fk.L', 'hips']:
    fs = sorted([fc for fc in a.fcurves if k in fc.data_path], key=lambda x: x.array_index)
    print('BONE', k, 'idx', [f.array_index for f in fs])
    for f in (1, 12, 24, 36, 46):
        q = tuple(fc.evaluate(f) for fc in fs)
        ang = math.degrees(2 * math.acos(min(1.0, abs(q[3])))) if len(q) == 4 else 0
        print('  F', f, 'q', tuple(round(v, 3) for v in q), 'deg', round(ang, 1))
