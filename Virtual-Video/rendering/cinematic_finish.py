# -*- coding: utf-8 -*-
"""Cinematic finishing for Virtual-Video (Blender 3.6+ / Eevee).

This is a look-development pass only: it does not alter rigs, animation,
timeline, dialogue, lipsync, scene geometry, or camera blocking.
Select quality with VIDEO_QUALITY=preview|standard|cinematic.
"""
import os

PROFILES = {
    "preview": {"resolution": (640, 360), "samples": 32},
    "standard": {"resolution": (1280, 720), "samples": 80},
    "cinematic": {"resolution": (1920, 1080), "samples": 128},
}


def _set_if(obj, name, value):
    if hasattr(obj, name):
        try:
            setattr(obj, name, value)
        except (TypeError, ValueError, AttributeError):
            pass


def apply_cinematic_finish(scene, camera, quality=None):
    quality = (quality or os.environ.get("VIDEO_QUALITY", "standard")).lower()
    profile = PROFILES.get(quality, PROFILES["standard"])

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = profile["resolution"]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.fps = scene.render.fps or 30

    # More temporal samples reduce shimmer on moving characters and thin props.
    eevee = scene.eevee
    _set_if(eevee, "taa_render_samples", profile["samples"])
    _set_if(eevee, "use_gtao", True)
    # Keep AO local: a large AO radius makes the whole scene muddy.
    _set_if(eevee, "gtao_distance", 1.0)
    _set_if(eevee, "gtao_factor", 1.18)
    _set_if(eevee, "use_soft_shadows", True)

    # Preserve highlight detail while giving the night-office scene richer contrast.
    scene.view_settings.view_transform = "Filmic"
    _set_if(scene.view_settings, "look", "High Contrast")
    scene.view_settings.exposure = 0.15
    scene.view_settings.gamma = 1.0

    # Enable soft/contact shadows where supported by the Blender version.
    for ob in scene.objects:
        if ob.type == "LIGHT":
            _set_if(ob.data, "use_shadow", True)
            _set_if(ob.data, "use_contact_shadow", True)

    # Restrained glow only on bright practicals/neon; avoid washing out the image.
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    layers = tree.nodes.new("CompositorNodeRLayers")
    glare = tree.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 2.0
    glare.size = 6
    _set_if(glare, "mix", -0.92)
    composite = tree.nodes.new("CompositorNodeComposite")
    layers.location = (-320, 40)
    glare.location = (-80, 40)
    composite.location = (180, 40)
    tree.links.new(layers.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], composite.inputs["Image"])

    # Keep dialogue two-shots sharp. DOF can be enabled later per close-up shot.
    if camera and camera.type == "CAMERA":
        camera.data.dof.use_dof = False
        camera.data.dof.aperture_fstop = 8.0
        camera.data.dof.aperture_blades = 6

    return dict(profile, quality=quality)
