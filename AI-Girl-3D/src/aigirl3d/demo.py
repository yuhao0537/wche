from __future__ import annotations

from pathlib import Path

from .render import render_scene_gif
from .script import load_story_json


DEFAULT_STORY = Path(__file__).resolve().parents[2] / "stories" / "letter_handoff.json"


def build_demo_scene():
    """Load the editable bundled JSON story into a live scene."""
    scene, _, _ = load_story_json(DEFAULT_STORY)
    return scene


def make_demo_film(output_path="output/first_short.gif", *, fps=12, script_path=None):
    """Compile a JSON story and render its animated CPU preview."""
    scene, duration, title = load_story_json(script_path or DEFAULT_STORY)
    return render_scene_gif(
        scene,
        output_path,
        duration=duration,
        fps=fps,
        title=f"{title}  |  AI-Girl-3D",
    )


__all__ = ["build_demo_scene", "make_demo_film", "DEFAULT_STORY"]
