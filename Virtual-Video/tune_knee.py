import bpy, os, math
from mathutils import Vector, Matrix

DEG = float(os.environ.get('KNEE_DEG', '90'))
bpy.ops.wm.open_mainfile(filepath=r"D:\虚拟视频\ik_walk_world.blend")
r = bpy.data.objects['RigifySkeleton']
for side in ('L', 'R'):
    pb = r.pose.bones[f'thigh_ik.{side}']
    b = pb.bone
    print('THIGH_IK', side, 'head', tuple(round(v, 3) for v in b.head_local),
          'tail', tuple(round(v, 3) for v in b.tail_local))
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (0, math.radians(DEG), 0)

scene = bpy.context.scene
scene.frame_set(6)
bpy.context.view_layer.update()
root = bpy.data.objects['RigRoot']
p = root.matrix_world.translation
yaw = root.rotation_euler.z
R = Matrix.Rotation(yaw, 4, 'Z')
cam = bpy.data.objects['Cam']
cam.data.lens = 55
cam.location = p + R @ Vector((0.35, -2.3, 0.75))
tgt = p + Vector((0, 0, 0.42))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
scene.render.resolution_x = 640
scene.render.resolution_y = 480
scene.eevee.taa_render_samples = 8
os.makedirs(r"D:\虚拟视频\knee_test", exist_ok=True)
scene.render.filepath = rf"D:\虚拟视频\knee_test\knee_{int(DEG)}.png"
bpy.ops.render.render(write_still=True)
print('KNEE_DONE', DEG)
