from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from retro_video.control import registers
from retro_video.presets import (
    config_from_preset_data,
    list_presets,
    load_preset,
    override_config,
    save_preset,
)


def test_all_repository_presets_load() -> None:
    assert list_presets() == [
        "clean_digital",
        "clean_pvm",
        "composite_anime",
        "vhs_fansub_preview",
    ]
    for name in list_presets():
        load_preset(name).validate()


def test_composite_anime_values() -> None:
    config = load_preset("composite_anime")
    assert not config.global_bypass
    assert config.fir_enable
    assert (config.luma_side, config.luma_center) == (24, 208)
    assert (config.chroma_side, config.chroma_center) == (64, 128)
    assert config.chroma_delay == 1
    assert config.saturation_q1_7 == 120


def test_override_and_save_round_trip(tmp_path: Path) -> None:
    base = load_preset("clean_digital")
    custom = override_config(base, global_bypass=False, color_enable=True, luma_offset=9)
    path = tmp_path / "custom.yaml"
    save_preset(path, "custom", "host test", custom)
    assert load_preset(path) == custom


def test_unknown_preset_fields_are_rejected() -> None:
    data = {
        "name": "bad",
        "effects": {
            "global": {"enable": True, "bypass": True},
            "fir": {"enable": False, "mystery": 4},
        },
    }
    with pytest.raises(ValueError, match="unknown fir"):
        config_from_preset_data(data)


def test_generated_register_constants_and_signed_encoding() -> None:
    assert registers.CORE_ID == 0x52565431
    assert registers.REG_CHROMA_DELAY == 0x110
    assert registers.encode_register("CHROMA_DELAY", -2) == 0b110
    assert registers.encode_register("LUMA_OFFSET", -1) == 0x1FF
    assert registers.encode_register("SATURATION_Q1_7", 255) == 255
    with pytest.raises(ValueError, match="above"):
        registers.encode_register("CHROMA_DELAY", 3)
    with pytest.raises(ValueError, match="below"):
        registers.encode_register("LUMA_OFFSET", -129)


def test_register_schema_has_unique_aligned_offsets() -> None:
    root = Path(__file__).resolve().parents[2]
    data = yaml.safe_load((root / "config" / "registers.yaml").read_text(encoding="utf-8"))
    offsets = [register["offset"] for register in data["registers"]]
    assert len(offsets) == len(set(offsets))
    assert all(offset % 4 == 0 for offset in offsets)
    assert offsets == sorted(offsets)
