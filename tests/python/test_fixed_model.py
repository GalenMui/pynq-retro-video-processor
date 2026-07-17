from __future__ import annotations

import random

import pytest

from retro_video.reference.fixed import (
    CompositeConfig,
    delay_line,
    fir_line,
    pack_rgb,
    process_frame_fixed,
    process_line_fixed,
    rgb_to_ycbcr_pixel,
    unpack_rgb,
    ycbcr_to_rgb_pixel,
)


def test_known_rgb_to_ycbcr_vectors() -> None:
    assert rgb_to_ycbcr_pixel((0, 0, 0)) == (0, 128, 128)
    assert rgb_to_ycbcr_pixel((255, 255, 255)) == (255, 128, 128)
    assert rgb_to_ycbcr_pixel((255, 0, 0)) == (77, 85, 255)
    assert rgb_to_ycbcr_pixel((0, 255, 0)) == (149, 43, 21)
    assert rgb_to_ycbcr_pixel((0, 0, 255)) == (29, 255, 107)


def test_round_trip_error_is_bounded() -> None:
    randomizer = random.Random(0x52565431)
    maximum_error = 0
    for _ in range(5000):
        source = tuple(randomizer.randrange(256) for _ in range(3))
        recovered, _ = ycbcr_to_rgb_pixel(rgb_to_ycbcr_pixel(source))
        maximum_error = max(maximum_error, *(abs(a - b) for a, b in zip(source, recovered)))
    assert maximum_error <= 3


def test_pack_unpack_and_validation() -> None:
    assert pack_rgb((0x12, 0x34, 0x56)) == 0x123456
    assert unpack_rgb(0xABCDEF) == (0xAB, 0xCD, 0xEF)
    with pytest.raises(ValueError):
        pack_rgb((256, 0, 0))
    with pytest.raises(ValueError):
        unpack_rgb(1 << 24)


def test_fir_impulse_and_constant_field() -> None:
    config = CompositeConfig(
        global_bypass=False,
        fir_enable=True,
        luma_side=64,
        luma_center=128,
        chroma_side=32,
        chroma_center=192,
    )
    impulse = [(0, 128, 128), (255, 128, 128), (0, 128, 128), (0, 128, 128)]
    output = fir_line(impulse, config)
    assert [pixel[0] for pixel in output] == [0, 64, 128, 64]
    assert fir_line([(73, 91, 203)] * 8, config) == [(73, 91, 203)] * 8


def test_fir_disabled_is_current_sample_not_center_delay() -> None:
    config = CompositeConfig(fir_enable=False, luma_side=64, luma_center=128)
    line = [(10, 20, 30), (40, 50, 60), (70, 80, 90)]
    assert fir_line(line, config) == line


@pytest.mark.parametrize("setting", [-2, -1, 0, 1, 2])
def test_chroma_delay_taps(setting: int) -> None:
    config = CompositeConfig(delay_enable=True, chroma_delay=setting)
    line = [(index, 10 + index, 20 + index) for index in range(8)]
    output = delay_line(line, config)
    for index, pixel in enumerate(output):
        assert pixel[0] == max(0, index - 2)
        assert pixel[1] == 10 + max(0, index - (2 + setting))
        assert pixel[2] == 20 + max(0, index - (2 + setting))


def test_line_histories_do_not_cross_rows() -> None:
    config = CompositeConfig(
        global_bypass=False,
        fir_enable=True,
        luma_side=64,
        luma_center=128,
        chroma_side=64,
        chroma_center=128,
        delay_enable=True,
        chroma_delay=2,
    )
    frame = [[(255, 0, 0)] * 7, [(0, 0, 255)] * 7]
    output, _ = process_frame_fixed(frame, config)
    isolated, _ = process_line_fixed(frame[1], config)
    assert output[1] == isolated


def test_global_bypass_is_exact_despite_internal_clipping() -> None:
    config = CompositeConfig(
        global_enable=True,
        global_bypass=True,
        fir_enable=True,
        luma_side=-128,
        luma_center=511,
        chroma_side=-128,
        chroma_center=511,
        color_enable=True,
        luma_offset=127,
        saturation_q1_7=255,
    )
    source = [(1, 2, 3), (254, 17, 239), (0, 255, 0)]
    output, flags = process_line_fixed(source, config)
    assert output == source
    assert len(flags) == len(source)


def test_configuration_range_checks() -> None:
    with pytest.raises(ValueError, match="chroma_delay"):
        CompositeConfig(chroma_delay=3).validate()
    with pytest.raises(ValueError, match="saturation"):
        CompositeConfig(saturation_q1_7=256).validate()
    with pytest.raises(ValueError, match="luma_side"):
        CompositeConfig(luma_side=-513).validate()


def test_ragged_frame_is_rejected() -> None:
    with pytest.raises(ValueError, match="equal width"):
        process_frame_fixed([[(0, 0, 0)], [(0, 0, 0), (1, 1, 1)]], CompositeConfig())
