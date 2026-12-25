from __future__ import annotations

import argparse

from .demo import DEFAULT_STORY, make_demo_film


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="aigirl3d",
        description="Compile a JSON story into a CPU-rendered animated preview.",
    )
    parser.add_argument("--script", default=str(DEFAULT_STORY),
                        help="Path to a story JSON file")
    parser.add_argument("--output", default="output/first_short.gif",
                        help="Output GIF path (default: output/first_short.gif)")
    parser.add_argument("--fps", type=int, default=12, help="Preview frame rate (1-30)")
    args = parser.parse_args(argv)
    output = make_demo_film(args.output, fps=args.fps, script_path=args.script)
    print(f"Rendered short film: {output.resolve()}")


if __name__ == "__main__":
    main()
