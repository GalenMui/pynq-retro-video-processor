"""Command-line image model."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from retro_video.presets import load_preset
from retro_video.reference.floating import process_frame_float
from retro_video.reference.numpy_fixed import process_array_fixed
from retro_video.test_patterns.patterns import diagnostic_pattern


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply the retro-video reference model to an image")
    parser.add_argument("--input", type=Path, help="local RGB image; omit for a synthetic diagnostic")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--preset", default="composite_anime")
    parser.add_argument("--model", choices=("fixed", "float"), default="fixed")
    args = parser.parse_args()

    if args.input is None:
        source = diagnostic_pattern()
    else:
        with Image.open(args.input) as image:
            source = np.asarray(image.convert("RGB"), dtype=np.uint8)
    config = load_preset(args.preset)
    if args.model == "fixed":
        output, _ = process_array_fixed(source, config)
    else:
        output = np.rint(process_frame_float(source, config)).astype(np.uint8)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(output, mode="RGB").save(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
