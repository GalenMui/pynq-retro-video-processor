"""Load, validate, override, and save software presets."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

import yaml

from retro_video.reference.fixed import CompositeConfig


DEFAULT_PRESET_DIRECTORY = Path(__file__).resolve().parents[3] / "config" / "presets"


def list_presets(directory: Path = DEFAULT_PRESET_DIRECTORY) -> list[str]:
    return sorted(path.stem for path in directory.glob("*.yaml"))


def _require_mapping(value: Any, context: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{context} must be a mapping")
    return value


def config_from_preset_data(data: dict[str, Any]) -> CompositeConfig:
    effects = _require_mapping(data.get("effects"), "effects")
    allowed_effects = {"global", "fir", "chroma_delay", "color"}
    unknown_effects = set(effects) - allowed_effects
    if unknown_effects:
        raise ValueError(f"unknown effects: {sorted(unknown_effects)}")
    global_values = _require_mapping(effects.get("global", {}), "effects.global")
    fir_values = _require_mapping(effects.get("fir", {}), "effects.fir")
    delay_values = _require_mapping(effects.get("chroma_delay", {}), "effects.chroma_delay")
    color_values = _require_mapping(effects.get("color", {}), "effects.color")

    allowed = {
        "global": {"enable", "bypass"},
        "fir": {"enable", "luma_side", "luma_center", "chroma_side", "chroma_center"},
        "chroma_delay": {"enable", "pixels"},
        "color": {"enable", "luma_offset", "saturation_q1_7"},
    }
    for name, values in (
        ("global", global_values),
        ("fir", fir_values),
        ("chroma_delay", delay_values),
        ("color", color_values),
    ):
        unknown = set(values) - allowed[name]
        if unknown:
            raise ValueError(f"unknown {name} parameters: {sorted(unknown)}")

    config = CompositeConfig(
        global_enable=bool(global_values.get("enable", True)),
        global_bypass=bool(global_values.get("bypass", True)),
        fir_enable=bool(fir_values.get("enable", False)),
        luma_side=int(fir_values.get("luma_side", 0)),
        luma_center=int(fir_values.get("luma_center", 256)),
        chroma_side=int(fir_values.get("chroma_side", 0)),
        chroma_center=int(fir_values.get("chroma_center", 256)),
        delay_enable=bool(delay_values.get("enable", False)),
        chroma_delay=int(delay_values.get("pixels", 0)),
        color_enable=bool(color_values.get("enable", False)),
        luma_offset=int(color_values.get("luma_offset", 0)),
        saturation_q1_7=int(color_values.get("saturation_q1_7", 128)),
    )
    return config.validate()


def load_preset(name_or_path: str | Path, directory: Path = DEFAULT_PRESET_DIRECTORY) -> CompositeConfig:
    path = Path(name_or_path)
    if not path.suffix:
        path = directory / f"{path.name}.yaml"
    if not path.is_file():
        raise FileNotFoundError(f"preset not found: {path}")
    with path.open("r", encoding="utf-8") as stream:
        data = yaml.safe_load(stream)
    return config_from_preset_data(_require_mapping(data, "preset"))


def override_config(config: CompositeConfig, **values: Any) -> CompositeConfig:
    unknown = set(values) - set(config.__dataclass_fields__)
    if unknown:
        raise ValueError(f"unknown configuration fields: {sorted(unknown)}")
    return replace(config, **values).validate()


def preset_data(name: str, description: str, config: CompositeConfig) -> dict[str, Any]:
    config.validate()
    return {
        "name": name,
        "description": description,
        "effects": {
            "global": {"enable": config.global_enable, "bypass": config.global_bypass},
            "fir": {
                "enable": config.fir_enable,
                "luma_side": config.luma_side,
                "luma_center": config.luma_center,
                "chroma_side": config.chroma_side,
                "chroma_center": config.chroma_center,
            },
            "chroma_delay": {"enable": config.delay_enable, "pixels": config.chroma_delay},
            "color": {
                "enable": config.color_enable,
                "luma_offset": config.luma_offset,
                "saturation_q1_7": config.saturation_q1_7,
            },
        },
    }


def save_preset(path: Path, name: str, description: str, config: CompositeConfig) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as stream:
        yaml.safe_dump(preset_data(name, description, config), stream, sort_keys=False)
