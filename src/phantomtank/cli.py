from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import GenerationConfig, generate_mobile_output, parse_size


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate QQ phantom tank images.")
    parser.add_argument("--gui", action="store_true", help="Launch the GUI")
    parser.add_argument("--cover", required=True, help="Cover/source image (.png, .jpg, .jpeg)")
    parser.add_argument("--hidden", required=True, help="Hidden/source image (.png, .jpg, .jpeg)")
    parser.add_argument("--out-dir", required=True, help="Output directory")
    parser.add_argument("--size", default=None, help="Canvas size, for example 1024x1024")
    parser.add_argument("--fit", choices=("cover", "contain"), default="cover")
    parser.add_argument("--mobile-black-light", type=float, default=0.12)
    parser.add_argument("--mobile-black-color", type=float, default=0.60)
    parser.add_argument("--white-light", type=float, default=1.25)
    parser.add_argument("--white-color", type=float, default=0.60)
    return parser


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if not argv or "--gui" in argv:
        from .gui import main as gui_main

        return gui_main(argv)
    parser = build_parser()
    args = parser.parse_args(argv)

    config = GenerationConfig(
        size=parse_size(args.size),
        fit=args.fit,
        mobile_white_light=args.white_light,
        mobile_black_light=args.mobile_black_light,
        mobile_white_color=args.white_color,
        mobile_black_color=args.mobile_black_color,
    )
    outputs = generate_mobile_output(args.cover, args.hidden, args.out_dir, config)
    for name, path in outputs.items():
        print(f"{name}: {Path(path).resolve()}")
    return 0
