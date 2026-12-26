import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\action_demo.blend")
sc = bpy.context.scene
out = r"D:\虚拟视频\action_snap"
os.makedirs(out, exist_ok=True)
sc.render.resolution_x = 640
sc.render.resolution_y = 480
sc.eevee.taa_render_samples = 8
cam = bpy.data.objects['Cam']
cam.data.lens = 35
cam.location = (1.35, -3.05, 1.30)
tgt = Vector((0.0, -0.38, 0.50))
cam.rotation_euler = (tgt - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
for nm, fr in (('squat36', 36), ('down105', 105), ('push118', 118), ('push140', 140),
               ('wave220', 220), ('jump253', 253)):
    sc.frame_set(fr)
    sc.render.filepath = os.path.join(out, f"k_{nm}.png")
    bpy.ops.render.render(write_still=True)
print('SNAP2_DONE')
