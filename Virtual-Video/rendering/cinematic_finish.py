# -*- coding: utf-8 -*-
"""Cinematic finishing for Virtual-Video (Blender 3.6+ / Eevee).

Select quality with VIDEO_QUALITY=preview|standard|cinematic.
This module only changes render/post settings; it does not touch rigs or animation.
"""
import os

PROFILES = {
    "preview": {"resolution": (640, 360), "samples": 24},
    "standard": {"resolution": (1280, 720), "samples": 64},
    "cinematic": {"resolution": (1920, 1080), "samples": 96},
}


def _set_if(obj, name, value):
    if hasattr(obj, name):
        setattr(obj, name, value)


def apply_cinematic_finish(scene, camera, quality=None):
    quality = (quality or os.environ.get("VIDEO_QUALITY", "standard")).lower()
    profile = PROFILES.get(quality, PROFILES["standard"])

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = profile["resolution"]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.fps = scene.render.fps or 30

    eevee = scene.eevee
    _set_if(eevee, "taa_render_samples", profile["samples"])
    _set_if(eevee, "use_gtao", True)
    _set_if(eevee, "gtao_distance", 3.0)
    _set_if(eevee, "gtao_factor", 1.25)
    _set_if(eevee, "use_soft_shadows", True)

    # Filmic keeps neon highlights and warm desk lights from clipping harshly.
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    # Soft contact shadows help feet, desk props and bones sit in the scene.
    for ob in scene.objects:
        if ob.type == "LIGHT" and hasattr(ob.data, "use_shadow"):
            ob.data.use_shadow = True
            _set_if(ob.data, "use_contact_shadow", True)

    # A restrained compositor glow replaces the old Eevee bloom dependency.
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    layers = tree.nodes.new("CompositorNodeRLayers")
    glare = tree.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.4
    glare.size = 7
    composite = tree.nodes.new("CompositorNodeComposite")
    layers.location = (-320, 40)
    glare.location = (-80, 40)
    composite.location = (180, 40)
    tree.links.new(layers.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], composite.inputs["Image"])

    # DOF stays off by default so both speaking characters remain sharp.\n    # A shot-specific focus object can enable it later when the director marks a close-up.
    if camera and camera.type == "CAMERA":
        camera.data.dof.use_dof = False
        camera.data.dof.aperture_fstop = 8.0
        camera.data.dof.aperture_blades = 6

    return dict(profile, quality=quality)
