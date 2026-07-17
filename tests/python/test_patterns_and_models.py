from __future__ import annotations

import numpy as np
import pytest

from retro_video.analysis.metrics import fir_frequency_response, image_metrics
from retro_video.presets import load_preset
from retro_video.reference.floating import process_frame_float, rgb_to_ycbcr_float, ycbcr_to_rgb_float
from retro_video.reference.numpy_fixed import process_array_fixed
from retro_video.test_patterns.patterns import (
    checkerboard,
    color_bars,
    diagnostic_pattern,
    fine_line_art,
    flat_field,
    grayscale_ramp,
    horizontal_frequency_sweep,
    impulse,
    rgb_ramps,
    saturated_edges,
    scanline_brightness_test,
    save_pattern_suite,
    subtitle_pattern,
    vertical_frequency_sweep,
)


@pytest.mark.parametrize(
    ("factory", "shape"),
    [
        (lambda: color_bars(160, 90), (90, 160, 3)),
        (lambda: grayscale_ramp(160, 90), (90, 160, 3)),
        (lambda: rgb_ramps(160, 90), (90, 160, 3)),
        (lambda: checkerboard(160, 90), (90, 160, 3)),
        (lambda: impulse(160, 90), (90, 160, 3)),
        (lambda: saturated_edges(160, 90), (90, 160, 3)),
        (lambda: flat_field(160, 90), (90, 160, 3)),
        (lambda: fine_line_art(160, 90), (90, 160, 3)),
        (lambda: horizontal_frequency_sweep(160, 90), (90, 160, 3)),
        (lambda: vertical_frequency_sweep(160, 90), (90, 160, 3)),
        (lambda: subtitle_pattern(160, 90), (90, 160, 3)),
        (lambda: scanline_brightness_test(160, 90), (90, 160, 3)),
        (lambda: diagnostic_pattern(160, 96), (96, 160, 3)),
    ],
)
def test_pattern_shape_range_and_type(factory, shape: tuple[int, int, int]) -> None:
    pattern = factory()
    assert pattern.shape == shape
    assert pattern.dtype == np.uint8
    assert int(pattern.min()) >= 0
    assert int(pattern.max()) <= 255


def test_pattern_suite_writes_legal_pngs(tmp_path) -> None:
    paths = save_pattern_suite(tmp_path, 160, 96)
    assert len(paths) == 14
    assert all(path.is_file() and path.suffix == ".png" for path in paths)


def test_float_color_round_trip() -> None:
    source = diagnostic_pattern(160, 96)
    recovered = ycbcr_to_rgb_float(rgb_to_ycbcr_float(source))
    assert float(np.max(np.abs(recovered - source))) < 1e-3


def test_fixed_and_float_composite_models_are_close_but_not_assumed_exact() -> None:
    source = diagnostic_pattern(160, 96)
    config = load_preset("composite_anime")
    fixed, flags = process_array_fixed(source, config)
    floating = np.rint(process_frame_float(source, config)).astype(np.uint8)
    metrics = image_metrics(fixed, floating)
    assert fixed.shape == source.shape
    assert flags.shape == source.shape[:2]
    assert metrics["max_absolute_error"] <= 6
    assert metrics["mean_absolute_error"] < 1.2


def test_image_metrics_are_channel_specific() -> None:
    first = np.zeros((2, 3, 3), dtype=np.uint8)
    second = first.copy()
    second[0, 0, 1] = 7
    metrics = image_metrics(first, second)
    assert metrics["max_absolute_error"] == 7
    assert metrics["channels"]["red"]["max_absolute_error"] == 0
    assert metrics["channels"]["green"]["max_absolute_error"] == 7
    assert metrics["exact_match_percentage"] == pytest.approx(100.0 * 17.0 / 18.0)


def test_fir_frequency_response_reports_dc_gain() -> None:
    response = fir_frequency_response(64, 128, 33)
    assert response["magnitude"][0] == pytest.approx(1.0)
    assert len(response["normalized_frequency"]) == 33
