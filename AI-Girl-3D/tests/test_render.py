from PIL import Image

from aigirl3d.demo import build_demo_scene
from aigirl3d.render import render_scene_gif
from aigirl3d.script import load_story_json, scene_from_dict


def test_demo_scene_contains_two_characters_and_prop():
    scene = build_demo_scene()
    assert set(scene.characters) == {"Alice", "Bob"}
    assert "letter" in scene.props
    assert scene.timeline is not None


def test_json_story_compiles_and_renders(tmp_path):
    scene, duration, title = load_story_json(
        __import__("aigirl3d.demo", fromlist=["DEFAULT_STORY"]).DEFAULT_STORY
    )
    assert duration == 4.0
    assert title == "The Letter"
    output = render_scene_gif(
        scene, tmp_path / "preview.gif", duration=0.5, fps=4, size=(480, 320)
    )
    with Image.open(output) as image:
        assert image.format == "GIF"
        assert image.n_frames >= 2
        assert image.size == (480, 320)


def test_story_compiler_rejects_unknown_action():
    import pytest
    with pytest.raises(ValueError, match="unsupported type"):
        scene_from_dict({
            "characters": [{"id": "hero"}],
            "actions": [{"type": "magic", "start": 0, "duration": 1}],
        })
