#!/usr/bin/env python3
"""Generate the compact C preset table from config/presets YAML."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from retro_video.presets import config_from_preset_data


ROOT = Path(__file__).resolve().parents[1]
PRESET_DIRECTORY = ROOT / "config" / "presets"
OUTPUT = ROOT / "sw" / "src" / "retro_presets_generated.c"


def c_string(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def render() -> str:
    entries: list[tuple[str, str, object]] = []
    for path in sorted(PRESET_DIRECTORY.glob("*.yaml")):
        with path.open("r", encoding="utf-8") as stream:
            data = yaml.safe_load(stream)
        if not isinstance(data, dict):
            raise ValueError(f"{path} must contain a mapping")
        name = data.get("name")
        description = data.get("description")
        if not isinstance(name, str) or name != path.stem:
            raise ValueError(f"{path} name must match its filename")
        if not isinstance(description, str):
            raise ValueError(f"{path} needs a description")
        entries.append((name, description, config_from_preset_data(data)))

    lines = [
        "/* Generated from the YAML files in config/presets. Do not edit. */",
        '#include "retro_presets.h"',
        "",
        "#include <string.h>",
        "",
        "static const retro_named_preset_t presets[] = {",
    ]
    for name, description, config in entries:
        lines.extend(
            [
                "    {",
                f"        .name = {c_string(name)},",
                f"        .description = {c_string(description)},",
                "        .config = {",
                f"            .global_enable = {'true' if config.global_enable else 'false'},",
                f"            .global_bypass = {'true' if config.global_bypass else 'false'},",
                f"            .fir_enable = {'true' if config.fir_enable else 'false'},",
                f"            .luma_side = {config.luma_side},",
                f"            .luma_center = {config.luma_center},",
                f"            .chroma_side = {config.chroma_side},",
                f"            .chroma_center = {config.chroma_center},",
                f"            .delay_enable = {'true' if config.delay_enable else 'false'},",
                f"            .chroma_delay = {config.chroma_delay},",
                f"            .color_enable = {'true' if config.color_enable else 'false'},",
                f"            .luma_offset = {config.luma_offset},",
                f"            .saturation_q1_7 = {config.saturation_q1_7}u,",
                "        },",
                "    },",
            ]
        )
    lines.extend(
        [
            "};",
            "",
            "size_t retro_preset_count(void)",
            "{",
            "    return sizeof(presets) / sizeof(presets[0]);",
            "}",
            "",
            "const retro_named_preset_t *retro_preset_at(size_t index)",
            "{",
            "    return index < retro_preset_count() ? &presets[index] : NULL;",
            "}",
            "",
            "const retro_named_preset_t *retro_preset_find(const char *name)",
            "{",
            "    size_t index;",
            "    if (name == NULL) {",
            "        return NULL;",
            "    }",
            "    for (index = 0; index < retro_preset_count(); ++index) {",
            "        if (strcmp(name, presets[index].name) == 0) {",
            "            return &presets[index];",
            "        }",
            "    }",
            "    return NULL;",
            "}",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        expected = render()
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else None
        if current == expected:
            print("checked 1 generated C preset artifact" if args.check else "generated 1 C preset artifact")
            return 0
        if args.check:
            print(f"stale generated file: {OUTPUT.relative_to(ROOT)}", file=sys.stderr)
            return 1
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(expected, encoding="utf-8")
        print("generated 1 C preset artifact")
        return 0
    except (OSError, ValueError, yaml.YAMLError) as error:
        print(f"preset generation failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
