"""Shared render profiles for Virtual-Video Blender scenes."""
PROFILES = {
    "preview": {"resolution": (640, 360), "samples": 24},
    "standard": {"resolution": (1280, 720), "samples": 64},
    "cinematic": {"resolution": (1920, 1080), "samples": 96},
}
def apply_profile(scene, name="standard"):
    p=PROFILES.get(name, PROFILES["standard"])
    scene.render.engine="BLENDER_EEVEE"
    scene.eevee.taa_render_samples=p["samples"]
    scene.render.resolution_x, scene.render.resolution_y=p["resolution"]
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="Standard"
    scene.render.image_settings.file_format="PNG"
    return dict(p)
