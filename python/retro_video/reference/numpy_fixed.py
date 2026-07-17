"""Array adapter around the dependency-free fixed-point oracle."""

from __future__ import annotations

import numpy as np

from .fixed import CompositeConfig, process_frame_fixed


def process_array_fixed(image: np.ndarray, config: CompositeConfig) -> tuple[np.ndarray, np.ndarray]:
    array = np.asarray(image)
    if array.ndim != 3 or array.shape[2] != 3:
        raise ValueError(f"expected HxWx3 RGB array, got {array.shape}")
    source = np.clip(array, 0, 255).astype(np.uint8)
    rows = [[tuple(int(component) for component in pixel) for pixel in row] for row in source]
    output, flags = process_frame_fixed(rows, config)
    return np.asarray(output, dtype=np.uint8), np.asarray(flags, dtype=bool)
