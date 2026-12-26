import bpy, os
from mathutils import Vector, Matrix
bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\ik_walk_world.blend")
sc = bpy.context.scene
cam = bpy.data.objects['Cam']
cam.data.lens = 55
root = bpy.data.objects['RigRoot']
out = r"D:\虚拟视频\snap"
os.makedirs(out, exist_ok=True)
sc.render.resolution_x = 640
sc.render.resolution_y = 480
sc.eevee.taa_render_samples = 8
for f in (1, 6, 11, 17):
    sc.frame_set(f)
    bpy.context.view_layer.update()
    p = root.matrix_world.translation
    yaw = root.rotation_euler.z
    R = Matrix.Rotation(yaw, 4, 'Z')
    # 侧面机位（相机在角色左侧 +X，看膝盖前后弯向）
    cam.location = p + R @ Vector((2.6, 0.15, 0.62))
    tgt = p + Vector((0, 0, 0.42))
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, f"side_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
print("SNAP_DONE")
