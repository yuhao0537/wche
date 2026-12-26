"""Shared render profiles for Virtual-Video Blender scenes.

Kept in sync with rendering.cinematic_finish. These settings only affect
render quality; they do not change animation or scene timing.
"""
PROFILES = {
    "preview": {"resolution": (640, 360), "samples": 32},
    "standard": {"resolution": (1280, 720), "samples": 80},
    "cinematic": {"resolution": (1920, 1080), "samples": 128},
}


def apply_profile(scene, name="standard"):
    profile = PROFILES.get(name, PROFILES["standard"])
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = profile["samples"]
    scene.render.resolution_x, scene.render.resolution_y = profile["resolution"]
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "High Contrast"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    return dict(profile)
