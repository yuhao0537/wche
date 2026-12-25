from PIL import Image

from aigirl3d.demo import build_demo_scene
from aigirl3d.render import render_scene_gif


def test_demo_scene_contains_two_characters_and_prop():
    scene = build_demo_scene()
    assert set(scene.characters) == {"Alice", "Bob"}
    assert "letter" in scene.props
    assert scene.timeline is not None


def test_cpu_renderer_writes_animated_gif(tmp_path):
    scene = build_demo_scene()
    output = render_scene_gif(
        scene, tmp_path / "preview.gif", duration=0.5, fps=4, size=(480, 320)
    )
    assert output.exists()
    with Image.open(output) as image:
        assert image.format == "GIF"
        assert image.n_frames >= 2
        assert image.size == (480, 320)
