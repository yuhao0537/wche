import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\ik_walk_world.blend")
r = bpy.data.objects['RigifySkeleton']
org = r.pose.bones['ORG-upper_arm.L']
for c in org.constraints:
    if c.type == 'COPY_TRANSFORMS':
        print('CON', c.name, 'target', c.target.name if c.target else None, c.subtarget, 'infl', c.influence,
              'mute', c.mute)
# 找 driver
ad = r.animation_data
if ad:
    for d in ad.drivers:
        if 'upper_arm' in d.data_path:
            print('DRV', d.data_path, d.array_index, d.driver.expression,
                  [(v.name, v.type, [t.id.name if t.id else None for t in v.targets]) for v in d.driver.variables])
# 直接看属性变化后约束 influence 的实际值
r.pose.bones['upper_arm_parent.L']['IK_FK'] = 1.0
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
re = r.evaluated_get(deps)
for c in re.pose.bones['ORG-upper_arm.L'].constraints:
    if c.type == 'COPY_TRANSFORMS':
        print('EVAL_CON', c.name, c.subtarget, 'infl', round(c.influence, 3))
