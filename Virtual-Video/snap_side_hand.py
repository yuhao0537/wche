import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\action_demo.blend")
sc = bpy.context.scene
cam = bpy.data.objects['Cam']
cam.data.lens = 45
cam.location = (3.0, -0.55, 0.85)
tgt = Vector((0.0, -0.42, 0.25))
cam.rotation_euler = (tgt - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
sc.render.resolution_x = 640
sc.render.resolution_y = 480
sc.eevee.taa_render_samples = 8
for f in (105, 118, 253):
    sc.frame_set(f)
    sc.render.filepath = rf"D:\虚拟视频\action_snap\sidehand_{f}.png"
    bpy.ops.render.render(write_still=True)
print('SIDEHAND_DONE')
