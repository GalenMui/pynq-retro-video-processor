"""Pure-Python fixed-point oracle matching the Milestone 1 RTL.

This module intentionally has no NumPy dependency so Cocotb's bundled Python
interpreter can import it. Operator ordering is normative and documented in
docs/fixed_point.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence


Pixel = tuple[int, int, int]


def sat8(value: int) -> int:
    """Clamp an integer to an unsigned eight-bit component."""
    return 0 if value < 0 else 255 if value > 255 else value


def require_pixel(pixel: Sequence[int]) -> Pixel:
    if len(pixel) != 3:
        raise ValueError(f"pixel must have three components, got {pixel!r}")
    values = tuple(int(component) for component in pixel)
    if any(component < 0 or component > 255 for component in values):
        raise ValueError(f"pixel components must be in 0..255, got {pixel!r}")
    return values[0], values[1], values[2]


def rgb_to_ycbcr_pixel(pixel: Sequence[int]) -> Pixel:
    """Convert one full-range RGB pixel using the exact RTL integer matrix."""
    red, green, blue = require_pixel(pixel)
    y_value = sat8((77 * red + 150 * green + 29 * blue + 128) >> 8)
    cb_value = sat8(((-43 * red - 85 * green + 128 * blue + 128) >> 8) + 128)
    cr_value = sat8(((128 * red - 107 * green - 21 * blue + 128) >> 8) + 128)
    return y_value, cb_value, cr_value


def ycbcr_to_rgb_pixel(pixel: Sequence[int]) -> tuple[Pixel, bool]:
    """Convert one YCbCr pixel and report whether an RGB channel saturated."""
    y_value, cb_value, cr_value = require_pixel(pixel)
    cb_delta = cb_value - 128
    cr_delta = cr_value - 128
    red_raw = y_value + ((359 * cr_delta + 128) >> 8)
    green_raw = y_value - ((88 * cb_delta + 183 * cr_delta + 128) >> 8)
    blue_raw = y_value + ((454 * cb_delta + 128) >> 8)
    saturated = any(value < 0 or value > 255 for value in (red_raw, green_raw, blue_raw))
    return (sat8(red_raw), sat8(green_raw), sat8(blue_raw)), saturated


def pack_rgb(pixel: Sequence[int]) -> int:
    red, green, blue = require_pixel(pixel)
    return (red << 16) | (green << 8) | blue


def unpack_rgb(word: int) -> Pixel:
    if not 0 <= word <= 0xFFFFFF:
        raise ValueError(f"RGB word does not fit 24 bits: {word}")
    return (word >> 16) & 0xFF, (word >> 8) & 0xFF, word & 0xFF


@dataclass(frozen=True)
class CompositeConfig:
    """Active arithmetic settings for one complete frame."""

    global_enable: bool = True
    global_bypass: bool = True
    fir_enable: bool = False
    luma_side: int = 0
    luma_center: int = 256
    chroma_side: int = 0
    chroma_center: int = 256
    delay_enable: bool = False
    chroma_delay: int = 0
    color_enable: bool = False
    luma_offset: int = 0
    saturation_q1_7: int = 128

    def validate(self) -> CompositeConfig:
        for name in ("luma_side", "luma_center", "chroma_side", "chroma_center"):
            value = getattr(self, name)
            if not -512 <= value <= 511:
                raise ValueError(f"{name}={value} does not fit signed 10-bit Q2.8")
        if not -2 <= self.chroma_delay <= 2:
            raise ValueError("chroma_delay must be in -2..2")
        if not -128 <= self.luma_offset <= 127:
            raise ValueError("luma_offset must be in -128..127")
        if not 0 <= self.saturation_q1_7 <= 255:
            raise ValueError("saturation_q1_7 must be in 0..255")
        return self


def _fir_channel(samples: Sequence[int], side: int, center: int, enabled: bool) -> list[int]:
    if not samples:
        return []
    previous_1 = int(samples[0])
    previous_2 = int(samples[0])
    output: list[int] = []
    for sample_raw in samples:
        sample = int(sample_raw)
        if enabled:
            output.append(sat8((side * sample + center * previous_1 + side * previous_2 + 128) >> 8))
        else:
            output.append(sample)
        previous_2 = previous_1
        previous_1 = sample
    return output


def fir_line(pixels: Sequence[Sequence[int]], config: CompositeConfig) -> list[Pixel]:
    """Apply independent line-local luma and chroma causal FIRs."""
    checked = [require_pixel(pixel) for pixel in pixels]
    if not checked:
        return []
    y_values = _fir_channel([pixel[0] for pixel in checked], config.luma_side, config.luma_center, config.fir_enable)
    cb_values = _fir_channel([pixel[1] for pixel in checked], config.chroma_side, config.chroma_center, config.fir_enable)
    cr_values = _fir_channel([pixel[2] for pixel in checked], config.chroma_side, config.chroma_center, config.fir_enable)
    return list(zip(y_values, cb_values, cr_values))


def delay_line(pixels: Sequence[Sequence[int]], config: CompositeConfig) -> list[Pixel]:
    """Apply the causal common-delay realization of signed chroma displacement."""
    checked = [require_pixel(pixel) for pixel in pixels]
    if not config.delay_enable or not checked:
        return checked

    delay = max(-2, min(2, config.chroma_delay))
    history: list[Pixel] = [checked[0]] * 4
    output: list[Pixel] = []
    for pixel in checked:
        taps = [pixel, *history]
        y_value = taps[2][0]
        chroma_tap = 2 + delay
        output.append((y_value, taps[chroma_tap][1], taps[chroma_tap][2]))
        history = [pixel, *history[:3]]
    return output


def color_control_pixel(pixel: Sequence[int], config: CompositeConfig) -> Pixel:
    y_value, cb_value, cr_value = require_pixel(pixel)
    if not config.color_enable:
        return y_value, cb_value, cr_value
    y_output = sat8(y_value + config.luma_offset)
    cb_output = sat8((((cb_value - 128) * config.saturation_q1_7 + 64) >> 7) + 128)
    cr_output = sat8((((cr_value - 128) * config.saturation_q1_7 + 64) >> 7) + 128)
    return y_output, cb_output, cr_output


def process_line_fixed(
    pixels: Sequence[Sequence[int]], config: CompositeConfig
) -> tuple[list[Pixel], list[bool]]:
    """Process one line and return RGB pixels plus inverse-matrix clip flags."""
    config.validate()
    original = [require_pixel(pixel) for pixel in pixels]
    converted = [rgb_to_ycbcr_pixel(pixel) for pixel in original]
    filtered = fir_line(converted, config)
    delayed = delay_line(filtered, config)
    controlled = [color_control_pixel(pixel, config) for pixel in delayed]
    processed_with_flags = [ycbcr_to_rgb_pixel(pixel) for pixel in controlled]
    flags = [item[1] for item in processed_with_flags]
    if not config.global_enable or config.global_bypass:
        return original, flags
    return [item[0] for item in processed_with_flags], flags


def process_frame_fixed(
    frame: Iterable[Sequence[Sequence[int]]], config: CompositeConfig
) -> tuple[list[list[Pixel]], list[list[bool]]]:
    """Process nested rows; horizontal histories reset for every row."""
    output: list[list[Pixel]] = []
    flags: list[list[bool]] = []
    expected_width: int | None = None
    for line in frame:
        line_output, line_flags = process_line_fixed(line, config)
        if expected_width is None:
            expected_width = len(line_output)
        elif len(line_output) != expected_width:
            raise ValueError("frame rows must have equal width")
        output.append(line_output)
        flags.append(line_flags)
    return output, flags
