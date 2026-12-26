# Reusable cinematic environment helpers for Blender 3.6+
import bpy, math
from mathutils import Vector

def make_principled(name, color, roughness=0.55, metallic=0.0, emission=None, strength=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Roughness"].default_value=roughness
    p.inputs["Metallic"].default_value=metallic
    if emission:
        sock=p.inputs.get("Emission Color") or p.inputs.get("Emission")
        if sock: sock.default_value=(*emission,1)
        if "Emission Strength" in p.inputs: p.inputs["Emission Strength"].default_value=strength
    return m

def add_area_light(scene, name, location, target, energy, size, color):
    data=bpy.data.lights.new(name,'AREA'); data.energy=energy; data.shape='DISK'; data.size=size; data.color=color
    ob=bpy.data.objects.new(name,data); scene.collection.objects.link(ob); ob.location=location
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob

def apply_cinematic_profile(scene, profile="standard"):
    profiles={"preview":(640,360,24),"standard":(1280,720,64),"cinematic":(1920,1080,96)}
    w,h,samples=profiles.get(profile,profiles["standard"])
    scene.render.engine='BLENDER_EEVEE'
    scene.eevee.taa_render_samples=samples
    scene.render.resolution_x=w; scene.render.resolution_y=h; scene.render.resolution_percentage=100
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='Medium High Contrast'
    scene.view_settings.exposure=0.0
    scene.view_settings.gamma=1.0
    scene.render.image_settings.file_format='PNG'
    return {"width":w,"height":h,"samples":samples}

def build_warm_town_starter(scene, radius=18.0):
    """Create a reusable, lightweight warm-town backdrop with foreground/midground/far layers."""
    stone=make_principled("Town_Stone",(0.30,0.25,0.20),0.82)
    plaster=make_principled("Town_Plaster",(0.72,0.54,0.37),0.78)
    roof=make_principled("Town_Roof",(0.20,0.12,0.11),0.7)
    leaf=make_principled("Town_Leaf",(0.12,0.28,0.17),0.85)
    bpy.ops.mesh.primitive_plane_add(size=radius*2,location=(0,0,-0.02))
    bpy.context.object.name="Town_Ground"; bpy.context.object.data.materials.append(stone)
    # Midground houses, offset to preserve a clean performance area at the center.
    for i,(x,y,h,w) in enumerate(((-7,5,5,4),(-12,9,7,4),(7,6,6,4),(12,10,8,5))):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,h/2))
        o=bpy.context.object; o.name="Town_House_%02d"%i; o.scale=(w,3,h); o.data.materials.append(plaster)
        bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=w*0.78,radius2=0,depth=2.8,location=(x,y,h+1.4),rotation=(0,0,math.pi/4))
        bpy.context.object.name="Town_Roof_%02d"%i; bpy.context.object.data.materials.append(roof)
    # Distant tree silhouettes.
    for i in range(12):
        x=-16+i*2.9; y=13+(i%3)*1.4
        bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=0.22,depth=2,location=(x,y,1))
        bpy.context.object.data.materials.append(stone)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1.5,location=(x,y,3))
        bpy.context.object.name="Town_Tree_%02d"%i; bpy.context.object.data.materials.append(leaf)
    add_area_light(scene,"Town_Key",(-8,-10,15),(0,0,2),1800,8,(1.0,0.72,0.48))
    add_area_light(scene,"Town_Fill",(9,-7,9),(0,0,2),900,10,(0.60,0.78,1.0))
    add_area_light(scene,"Town_Rim",(0,12,12),(0,0,2),1600,7,(1.0,0.55,0.30))
