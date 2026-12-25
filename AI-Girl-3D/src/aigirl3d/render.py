from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


DEFAULT_PALETTE = [(66, 139, 202), (222, 126, 91), (108, 170, 135), (166, 132, 198)]


def render_scene_gif(
    scene,
    output_path: str | Path,
    *,
    duration: float,
    fps: int = 12,
    size: tuple[int, int] = (960, 540),
    title: str = "AI-Girl-3D",
    camera_center_x: float = 0.0,
    pixels_per_meter: float = 190.0,
) -> Path:
    """Render a deterministic scene preview GIF from CPU FK transforms.

    This is a lightweight 2D camera projection of the 3D skeleton runtime,
    intended as a runnable preview backend rather than a final 3D renderer.
    """
    from .scene import SceneRuntime

    if not isinstance(scene, SceneRuntime):
        raise TypeError("scene must be a SceneRuntime")
    duration = float(duration)
    fps = int(fps)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("duration must be finite and positive")
    if fps < 1 or fps > 30:
        raise ValueError("fps must be between 1 and 30")
    width, height = map(int, size)
    if width < 320 or height < 240:
        raise ValueError("size must be at least 320x240")
    if not math.isfinite(pixels_per_meter) or pixels_per_meter <= 0:
        raise ValueError("pixels_per_meter must be positive")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame_count = max(2, int(math.ceil(duration * fps)) + 1)
    frame_ms = max(1, round(1000 / fps))
    frames = []
    font = ImageFont.load_default()
    bone_names = {
        "pelvis", "spine", "chest", "neck", "head",
        "left_shoulder", "left_upper_arm", "left_forearm", "left_hand",
        "right_shoulder", "right_upper_arm", "right_forearm", "right_hand",
        "left_thigh", "left_shin", "left_foot",
        "right_thigh", "right_shin", "right_foot",
    }

    def project(position):
        x = width / 2 + (float(position[0]) - camera_center_x) * pixels_per_meter
        y = height - 105 - float(position[1]) * pixels_per_meter
        return int(round(x)), int(round(y))

    for frame_index in range(frame_count):
        timestamp = min(duration, frame_index / fps)
        if frame_index:
            scene.update(timestamp - scene.time)
        image = Image.new("RGB", (width, height), (20, 27, 40))
        draw = ImageDraw.Draw(image)
        # Simple studio backdrop and floor.
        for y in range(height - 170):
            shade = int(24 + 18 * y / max(1, height - 170))
            draw.line((0, y, width, y), fill=(shade, shade + 7, shade + 19))
        floor_y = height - 105
        draw.rectangle((0, floor_y, width, height), fill=(34, 43, 55))
        draw.line((0, floor_y, width, floor_y), fill=(100, 119, 139), width=2)
        for x in range(0, width, 48):
            draw.line((x, floor_y, x - 55, height), fill=(48, 59, 72), width=1)

        draw.text((28, 22), title, font=font, fill=(235, 240, 248))
        draw.text((width - 120, 22), f"{timestamp:04.1f}s", font=font, fill=(174, 190, 208))

        for actor_index, (character_id, character) in enumerate(scene.characters.items()):
            transforms = character.world_transforms()
            color = DEFAULT_PALETTE[actor_index % len(DEFAULT_PALETTE)]
            joint_points = {name: project(item.position) for name, item in transforms.items()}
            # Bones are drawn parent-to-child; root and face are intentionally simple.
            for name in character.skeleton.order:
                bone = character.skeleton.bones[name]
                if bone.parent is None or name not in bone_names:
                    continue
                if bone.parent not in joint_points:
                    continue
                a, b = joint_points[bone.parent], joint_points[name]
                draw.line((a, b), fill=color, width=9 if name in {"spine", "chest"} else 6)
                radius = 4
                draw.ellipse((b[0]-radius, b[1]-radius, b[0]+radius, b[1]+radius), fill=(224, 218, 208))
            if "head" in joint_points:
                hx, hy = joint_points["head"]
                draw.ellipse((hx-15, hy-18, hx+15, hy+18), fill=(225, 205, 184), outline=color, width=3)
                draw.ellipse((hx-5, hy-3, hx-2, hy), fill=(45, 48, 55))
                draw.ellipse((hx+4, hy-3, hx+7, hy), fill=(45, 48, 55))
            root = joint_points.get("root", (width // 2, floor_y))
            label = character_id
            box = draw.textbbox((0, 0), label, font=font)
            draw.rounded_rectangle((root[0]-18, floor_y+12, root[0]+max(38, box[2]+12), floor_y+34),
                                   radius=7, fill=(15, 20, 30))
            draw.text((root[0]-12, floor_y+18), label, font=font, fill=(235, 240, 248))

        for prop_id, prop in scene.props.items():
            transform = prop.world_transform(scene)
            px, py = project(transform.position)
            draw.rounded_rectangle((px-18, py-12, px+18, py+12), radius=3,
                                   fill=(230, 194, 105), outline=(255, 232, 170), width=2)
            draw.text((px+22, py-6), prop_id, font=font, fill=(245, 224, 174))

        active_dialogue = None
        if scene.timeline is not None:
            for action in scene.timeline.actions:
                if (hasattr(action, "speaker_id") and hasattr(action, "text")
                        and action.start <= timestamp < action.end):
                    active_dialogue = action
                    break
        if active_dialogue is not None:
            speaker = active_dialogue.speaker_id
            caption = f"{speaker}: {active_dialogue.text}"
            draw.rounded_rectangle((28, height-74, width-28, height-24), radius=12,
                                   fill=(9, 13, 22), outline=(92, 108, 128), width=1)
            draw.text((48, height-57), caption, font=font, fill=(250, 250, 250))
        else:
            draw.text((28, height-42), "CPU scene preview  |  story timeline + FK + props",
                      font=font, fill=(174, 190, 208))
        frames.append(image)

    frames[0].save(
        output,
        save_all=True,
        append_images=frames[1:],
        duration=frame_ms,
        loop=0,
        disposal=2,
        optimize=False,
    )
    return output


__all__ = ["render_scene_gif"]
