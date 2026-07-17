"""Generate compact synthetic images that expose streaming-video faults."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def color_bars(width: int = 320, height: int = 180) -> np.ndarray:
    if width < 8 or height < 1:
        raise ValueError("color bars require width >= 8 and positive height")
    colors = np.asarray(
        [
            (255, 255, 255),
            (255, 255, 0),
            (0, 255, 255),
            (0, 255, 0),
            (255, 0, 255),
            (255, 0, 0),
            (0, 0, 255),
            (0, 0, 0),
        ],
        dtype=np.uint8,
    )
    indices = np.minimum(np.arange(width) * len(colors) // width, len(colors) - 1)
    return np.repeat(colors[indices][None, :, :], height, axis=0)


def grayscale_ramp(width: int = 256, height: int = 32) -> np.ndarray:
    if width < 2 or height < 1:
        raise ValueError("ramp requires width >= 2 and positive height")
    values = np.rint(np.linspace(0, 255, width)).astype(np.uint8)
    row = np.stack((values, values, values), axis=-1)
    return np.repeat(row[None, :, :], height, axis=0)


def rgb_ramps(width: int = 256, height: int = 96) -> np.ndarray:
    if height < 3:
        raise ValueError("RGB ramps require height >= 3")
    values = np.rint(np.linspace(0, 255, width)).astype(np.uint8)
    output = np.zeros((height, width, 3), dtype=np.uint8)
    thirds = (height // 3, (2 * height) // 3)
    output[: thirds[0], :, 0] = values
    output[thirds[0] : thirds[1], :, 1] = values
    output[thirds[1] :, :, 2] = values
    return output


def checkerboard(width: int = 320, height: int = 180, cell: int = 1) -> np.ndarray:
    if width < 1 or height < 1 or cell < 1:
        raise ValueError("checkerboard dimensions and cell must be positive")
    yy, xx = np.indices((height, width))
    values = (((xx // cell) + (yy // cell)) & 1).astype(np.uint8) * 255
    return np.repeat(values[:, :, None], 3, axis=2)


def impulse(width: int = 65, height: int = 9) -> np.ndarray:
    if width < 3 or height < 1:
        raise ValueError("impulse requires width >= 3 and positive height")
    output = np.zeros((height, width, 3), dtype=np.uint8)
    output[:, width // 2, :] = 255
    return output


def saturated_edges(width: int = 320, height: int = 64) -> np.ndarray:
    if width < 8 or height < 4:
        raise ValueError("edge pattern is too small")
    output = np.zeros((height, width, 3), dtype=np.uint8)
    colors = ((255, 0, 0), (0, 255, 255), (0, 0, 255), (255, 255, 0))
    for index, color in enumerate(colors):
        start = index * width // len(colors)
        end = (index + 1) * width // len(colors)
        output[:, start:end, :] = color
    return output


def flat_field(width: int = 320, height: int = 180, value: int = 128) -> np.ndarray:
    if not 0 <= value <= 255:
        raise ValueError("flat-field value must be in 0..255")
    return np.full((height, width, 3), value, dtype=np.uint8)


def fine_line_art(width: int = 320, height: int = 180) -> np.ndarray:
    if width < 32 or height < 32:
        raise ValueError("fine line art requires at least 32x32")
    image = Image.new("RGB", (width, height), (16, 16, 16))
    draw = ImageDraw.Draw(image)
    for x in range(0, width, 8):
        color = (255, 255, 255) if (x // 8) & 1 else (0, 255, 255)
        draw.line((x, 0, x, height - 1), fill=color, width=1)
    for y in range(0, height, 8):
        color = (255, 255, 0) if (y // 8) & 1 else (255, 64, 64)
        draw.line((0, y, width - 1, y), fill=color, width=1)
    inset = min(width, height) // 8
    while inset < min(width, height) // 2:
        draw.rectangle((inset, inset, width - 1 - inset, height - 1 - inset), outline=(255, 255, 255))
        inset += 7
    return np.asarray(image, dtype=np.uint8)


def horizontal_frequency_sweep(width: int = 320, height: int = 180) -> np.ndarray:
    if width < 16 or height < 1:
        raise ValueError("horizontal frequency sweep requires width >= 16")
    x = np.linspace(0.0, 1.0, width, dtype=np.float64)
    phase = np.pi * (width / 4.0) * x * x
    values = np.rint((np.sin(phase) * 0.5 + 0.5) * 255.0).astype(np.uint8)
    row = np.repeat(values[:, None], 3, axis=1)
    return np.repeat(row[None, :, :], height, axis=0)


def vertical_frequency_sweep(width: int = 320, height: int = 180) -> np.ndarray:
    if height < 16 or width < 1:
        raise ValueError("vertical frequency sweep requires height >= 16")
    y = np.linspace(0.0, 1.0, height, dtype=np.float64)
    phase = np.pi * (height / 4.0) * y * y
    values = np.rint((np.sin(phase) * 0.5 + 0.5) * 255.0).astype(np.uint8)
    column = np.repeat(values[:, None, None], 3, axis=2)
    return np.repeat(column, width, axis=1)


def subtitle_pattern(width: int = 320, height: int = 180) -> np.ndarray:
    if width < 160 or height < 64:
        raise ValueError("subtitle pattern requires at least 160x64")
    image = Image.new("RGB", (width, height), (24, 40, 72))
    draw = ImageDraw.Draw(image)
    for y in range(height):
        shade = 24 + (96 * y // max(1, height - 1))
        draw.line((0, y, width - 1, y), fill=(shade // 2, shade, min(255, shade + 48)))
    first = "SYNTHETIC SUBTITLE EDGE TEST"
    second = "white / yellow / outline"
    first_width = int(draw.textlength(first))
    second_width = int(draw.textlength(second))
    baseline = height * 3 // 4
    draw.rectangle((0, baseline - 7, width - 1, baseline + 23), fill=(0, 0, 0))
    draw.text(((width - first_width) // 2, baseline - 6), first, fill=(255, 255, 255))
    draw.text(((width - second_width) // 2, baseline + 7), second, fill=(255, 232, 64))
    return np.asarray(image, dtype=np.uint8)


def scanline_brightness_test(width: int = 320, height: int = 180) -> np.ndarray:
    if width < 4 or height < 4:
        raise ValueError("scanline brightness test is too small")
    output = np.zeros((height, width, 3), dtype=np.uint8)
    output[:, : width // 2, :] = 40
    output[:, width // 2 :, :] = 220
    output[1::2, : width // 2, :] = 16
    output[1::2, width // 2 :, :] = 128
    return output


def diagnostic_pattern(width: int = 320, height: int = 180) -> np.ndarray:
    """Combine bars, ramps, colored edges, fine detail, and authored text."""
    if width < 160 or height < 96:
        raise ValueError("diagnostic pattern requires at least 160x96")
    output = color_bars(width, height)
    bar_end = height * 2 // 5
    output[bar_end:, :, :] = 24

    ramp_height = max(8, height // 8)
    ramp = grayscale_ramp(width, ramp_height)
    output[bar_end : bar_end + ramp_height] = ramp

    edge_start = bar_end + ramp_height
    edge_height = max(12, height // 6)
    output[edge_start : edge_start + edge_height] = saturated_edges(width, edge_height)

    detail_start = edge_start + edge_height
    remaining = height - detail_start
    if remaining > 0:
        output[detail_start:, : width // 2] = checkerboard(width // 2, remaining, 1)
        yy, xx = np.indices((remaining, width - width // 2))
        sweep = ((xx * xx // max(1, width // 2)) + yy) & 1
        output[detail_start:, width // 2 :] = np.repeat((sweep * 255).astype(np.uint8)[:, :, None], 3, axis=2)

    image = Image.fromarray(output, mode="RGB")
    draw = ImageDraw.Draw(image)
    label = "SYNTHETIC 720p PIPELINE TEST"
    draw.rectangle((4, height - 16, min(width - 4, 194), height - 3), fill=(0, 0, 0))
    draw.text((7, height - 15), label, fill=(255, 255, 255))
    return np.asarray(image, dtype=np.uint8)


def save_pattern_suite(directory: Path, width: int = 320, height: int = 180) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    patterns = {
        "color_bars.png": color_bars(width, height),
        "grayscale_ramp.png": grayscale_ramp(width, height),
        "rgb_ramps.png": rgb_ramps(width, height),
        "checkerboard_1px.png": checkerboard(width, height, 1),
        "impulse.png": impulse(width, height),
        "saturated_edges.png": saturated_edges(width, height),
        "flat_dark.png": flat_field(width, height, 24),
        "flat_bright.png": flat_field(width, height, 224),
        "fine_line_art.png": fine_line_art(width, height),
        "horizontal_frequency_sweep.png": horizontal_frequency_sweep(width, height),
        "vertical_frequency_sweep.png": vertical_frequency_sweep(width, height),
        "subtitle_pattern.png": subtitle_pattern(width, height),
        "scanline_brightness_test.png": scanline_brightness_test(width, height),
        "diagnostic.png": diagnostic_pattern(width, height),
    }
    paths: list[Path] = []
    for name, array in patterns.items():
        path = directory / name
        Image.fromarray(array, mode="RGB").save(path)
        paths.append(path)
    return paths
