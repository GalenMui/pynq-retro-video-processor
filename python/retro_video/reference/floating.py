"""NumPy exploratory model for visual tuning, not the RTL oracle."""

from __future__ import annotations

import numpy as np

from .fixed import CompositeConfig


def _require_triplet_array(image: np.ndarray, *, clip: bool) -> np.ndarray:
    array = np.asarray(image)
    if array.ndim != 3 or array.shape[2] != 3:
        raise ValueError(f"expected HxWx3 RGB array, got {array.shape}")
    converted = array.astype(np.float64)
    return np.clip(converted, 0.0, 255.0) if clip else converted


def rgb_to_ycbcr_float(image: np.ndarray) -> np.ndarray:
    rgb = _require_triplet_array(image, clip=True)
    red, green, blue = np.moveaxis(rgb, -1, 0)
    y_value = 0.299 * red + 0.587 * green + 0.114 * blue
    cb_value = -0.168736 * red - 0.331264 * green + 0.5 * blue + 128.0
    cr_value = 0.5 * red - 0.418688 * green - 0.081312 * blue + 128.0
    return np.stack((y_value, cb_value, cr_value), axis=-1)


def ycbcr_to_rgb_float(image: np.ndarray) -> np.ndarray:
    # Matrix-generated full-range chroma can land fractionally outside 0..255
    # for saturated colors. Do not quantize/clip that exploratory precision
    # before applying the inverse matrix.
    ycbcr = _require_triplet_array(image, clip=False)
    y_value, cb_value, cr_value = np.moveaxis(ycbcr, -1, 0)
    cb_delta = cb_value - 128.0
    cr_delta = cr_value - 128.0
    red = y_value + 1.402 * cr_delta
    green = y_value - 0.344136 * cb_delta - 0.714136 * cr_delta
    blue = y_value + 1.772 * cb_delta
    return np.clip(np.stack((red, green, blue), axis=-1), 0.0, 255.0)


def _causal_fir_channel(channel: np.ndarray, side: float, center: float) -> np.ndarray:
    current = channel
    previous_1 = np.concatenate((channel[:, :1], channel[:, :-1]), axis=1)
    previous_2 = np.concatenate((channel[:, :1], channel[:, :1], channel[:, :-2]), axis=1)
    return side * current + center * previous_1 + side * previous_2


def _history_tap(channel: np.ndarray, delay: int) -> np.ndarray:
    if delay == 0:
        return channel
    return np.concatenate((np.repeat(channel[:, :1], delay, axis=1), channel[:, :-delay]), axis=1)


def process_frame_float(image: np.ndarray, config: CompositeConfig) -> np.ndarray:
    """Apply a high-precision version of the same causal effect topology."""
    config.validate()
    original = _require_triplet_array(image, clip=True)
    ycbcr = rgb_to_ycbcr_float(original)
    if config.fir_enable:
        ycbcr = np.stack(
            (
                _causal_fir_channel(ycbcr[:, :, 0], config.luma_side / 256.0, config.luma_center / 256.0),
                _causal_fir_channel(ycbcr[:, :, 1], config.chroma_side / 256.0, config.chroma_center / 256.0),
                _causal_fir_channel(ycbcr[:, :, 2], config.chroma_side / 256.0, config.chroma_center / 256.0),
            ),
            axis=-1,
        )
    if config.delay_enable:
        delay = max(-2, min(2, config.chroma_delay))
        ycbcr = np.stack(
            (
                _history_tap(ycbcr[:, :, 0], 2),
                _history_tap(ycbcr[:, :, 1], 2 + delay),
                _history_tap(ycbcr[:, :, 2], 2 + delay),
            ),
            axis=-1,
        )
    if config.color_enable:
        ycbcr[:, :, 0] = np.clip(ycbcr[:, :, 0] + config.luma_offset, 0.0, 255.0)
        scale = config.saturation_q1_7 / 128.0
        ycbcr[:, :, 1:] = np.clip(128.0 + (ycbcr[:, :, 1:] - 128.0) * scale, 0.0, 255.0)
    processed = ycbcr_to_rgb_float(ycbcr)
    return original if (not config.global_enable or config.global_bypass) else processed
