#!/usr/bin/env python3
"""Validate config/registers.yaml and generate all language bindings."""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "config" / "registers.yaml"


@dataclass(frozen=True)
class Output:
    path: Path
    content: str


def as_int(value: Any, context: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{context} must be an integer, got {value!r}")
    return value


def load_and_validate() -> dict[str, Any]:
    with SCHEMA_PATH.open("r", encoding="utf-8") as stream:
        data = yaml.safe_load(stream)
    if not isinstance(data, dict):
        raise ValueError("top-level register schema must be a mapping")
    if data.get("schema_version") != 1:
        raise ValueError("only register schema_version 1 is supported")

    core = data.get("core")
    registers = data.get("registers")
    regions = data.get("regions")
    capabilities = data.get("capabilities")
    if not isinstance(core, dict) or not isinstance(registers, list):
        raise ValueError("core mapping and registers list are required")
    if not isinstance(regions, list) or not isinstance(capabilities, list):
        raise ValueError("regions and capabilities lists are required")

    address_width = as_int(core.get("address_width"), "core.address_width")
    address_limit = 1 << address_width
    seen_names: set[str] = set()
    seen_offsets: set[int] = set()
    valid_access = {"ro", "wo", "rw", "rw_shadow"}

    for index, reg in enumerate(registers):
        if not isinstance(reg, dict):
            raise ValueError(f"register {index} must be a mapping")
        name = reg.get("name")
        if not isinstance(name, str) or not name or name.upper() != name:
            raise ValueError(f"register {index} name must be nonempty uppercase text")
        if name in seen_names:
            raise ValueError(f"duplicate register name {name}")
        seen_names.add(name)

        offset = as_int(reg.get("offset"), f"{name}.offset")
        if offset & 0x3:
            raise ValueError(f"{name} offset 0x{offset:x} is not 32-bit aligned")
        if not 0 <= offset < address_limit:
            raise ValueError(f"{name} offset is outside {address_width}-bit address space")
        if offset in seen_offsets:
            raise ValueError(f"duplicate register offset 0x{offset:03x}")
        seen_offsets.add(offset)

        access = reg.get("access")
        if access not in valid_access:
            raise ValueError(f"{name} access must be one of {sorted(valid_access)}")
        reset = as_int(reg.get("reset"), f"{name}.reset")
        if not 0 <= reset <= 0xFFFFFFFF:
            raise ValueError(f"{name} reset does not fit 32 bits")
        if not isinstance(reg.get("description"), str):
            raise ValueError(f"{name} needs a description")

        width = as_int(reg.get("width", 32), f"{name}.width")
        if not 1 <= width <= 32:
            raise ValueError(f"{name} width must be 1..32")
        if width < 32:
            mask = (1 << width) - 1
            if reset & ~mask:
                raise ValueError(f"{name} reset 0x{reset:x} exceeds declared width {width}")
        minimum = reg.get("minimum")
        maximum = reg.get("maximum")
        if (minimum is None) != (maximum is None):
            raise ValueError(f"{name} must provide both minimum and maximum")
        if minimum is not None:
            min_value = as_int(minimum, f"{name}.minimum")
            max_value = as_int(maximum, f"{name}.maximum")
            if min_value > max_value:
                raise ValueError(f"{name} minimum exceeds maximum")

        used_bits = 0
        for field in reg.get("fields", []):
            if not isinstance(field, dict):
                raise ValueError(f"{name} field must be a mapping")
            field_name = field.get("name")
            if not isinstance(field_name, str) or field_name.upper() != field_name:
                raise ValueError(f"{name} field names must be uppercase")
            lsb = as_int(field.get("lsb"), f"{name}.{field_name}.lsb")
            field_width = as_int(field.get("width"), f"{name}.{field_name}.width")
            if lsb < 0 or field_width < 1 or lsb + field_width > 32:
                raise ValueError(f"{name}.{field_name} is outside the register")
            field_mask = ((1 << field_width) - 1) << lsb
            if used_bits & field_mask:
                raise ValueError(f"overlapping fields in {name}")
            used_bits |= field_mask

    sorted_offsets = [reg["offset"] for reg in registers]
    if sorted_offsets != sorted(sorted_offsets):
        raise ValueError("registers must be ordered by ascending offset")

    region_spans: list[tuple[int, int, str]] = []
    for region in regions:
        name = str(region.get("name", ""))
        base = as_int(region.get("base"), f"region {name}.base")
        size = as_int(region.get("size"), f"region {name}.size")
        if not name or base & 0x3 or size <= 0 or base + size > address_limit:
            raise ValueError(f"invalid region {name!r}")
        for other_base, other_end, other_name in region_spans:
            if base < other_end and other_base < base + size:
                raise ValueError(f"regions {name} and {other_name} overlap")
        region_spans.append((base, base + size, name))

    for reg in registers:
        if not any(base <= reg["offset"] < end for base, end, _ in region_spans):
            raise ValueError(f"{reg['name']} is not inside a declared region")

    capability_bits: set[int] = set()
    for capability in capabilities:
        bit = as_int(capability.get("bit"), "capability.bit")
        if not 0 <= bit < 32 or bit in capability_bits:
            raise ValueError(f"invalid or duplicate capability bit {bit}")
        capability_bits.add(bit)
    return data


def hex32(value: int) -> str:
    return f"0x{value & 0xFFFFFFFF:08x}"


def render_sv(data: dict[str, Any]) -> str:
    core = data["core"]
    address_width = core["address_width"]
    lines = [
        "// Generated from config/registers.yaml. Do not edit.",
        "/* verilator lint_off UNUSEDPARAM */",
        "package retro_video_regs_pkg;",
        f"  localparam int unsigned RETRO_ADDR_WIDTH = {address_width};",
        f"  localparam logic [31:0] RETRO_CORE_ID = 32'h{core['id']:08x};",
    ]
    for capability in data["capabilities"]:
        lines.append(
            f"  localparam int unsigned RETRO_CAP_{capability['name'].upper()}_BIT = "
            f"{capability['bit']};"
        )
    lines.append("")
    for reg in data["registers"]:
        name = reg["name"]
        lines.append(
            f"  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_{name} = "
            f"{address_width}'h{reg['offset']:03x};"
        )
        lines.append(
            f"  localparam logic [31:0] RETRO_RESET_{name} = 32'h{reg['reset']:08x};"
        )
        for field in reg.get("fields", []):
            field_name = f"RETRO_{name}_{field['name']}"
            mask = ((1 << field["width"]) - 1) << field["lsb"]
            lines.append(f"  localparam int unsigned {field_name}_LSB = {field['lsb']};")
            lines.append(f"  localparam logic [31:0] {field_name}_MASK = 32'h{mask:08x};")
        lines.append("")
    lines.append("endpackage")
    lines.append("/* verilator lint_on UNUSEDPARAM */")
    return "\n".join(lines) + "\n"


def render_c(data: dict[str, Any]) -> str:
    core = data["core"]
    lines = [
        "/* Generated from config/registers.yaml. Do not edit. */",
        "#ifndef RETRO_VIDEO_REGS_H",
        "#define RETRO_VIDEO_REGS_H",
        "",
        "#include <stdint.h>",
        "",
        f"#define RETRO_CORE_ID UINT32_C(0x{core['id']:08x})",
    ]
    for capability in data["capabilities"]:
        lines.append(
            f"#define RETRO_CAP_{capability['name'].upper()} "
            f"(UINT32_C(1) << {capability['bit']})"
        )
    lines.append("")
    for reg in data["registers"]:
        name = reg["name"]
        lines.append(f"#define RETRO_REG_{name} UINT32_C(0x{reg['offset']:03x})")
        lines.append(f"#define RETRO_RESET_{name} UINT32_C(0x{reg['reset']:08x})")
        for field in reg.get("fields", []):
            prefix = f"RETRO_{name}_{field['name']}"
            mask = ((1 << field["width"]) - 1) << field["lsb"]
            lines.append(f"#define {prefix}_SHIFT {field['lsb']}u")
            lines.append(f"#define {prefix}_MASK UINT32_C(0x{mask:08x})")
        lines.append("")
    lines.extend(
        [
            "static inline uint32_t retro_field_get(uint32_t value, uint32_t mask, unsigned shift)",
            "{",
            "    return (value & mask) >> shift;",
            "}",
            "",
            "static inline uint32_t retro_field_replace(uint32_t original, uint32_t mask,",
            "                                           unsigned shift, uint32_t value)",
            "{",
            "    return (original & ~mask) | ((value << shift) & mask);",
            "}",
            "",
            "#endif /* RETRO_VIDEO_REGS_H */",
        ]
    )
    return "\n".join(lines) + "\n"


def render_python(data: dict[str, Any]) -> str:
    core = data["core"]
    lines = [
        '"""Generated from config/registers.yaml. Do not edit."""',
        "",
        "from __future__ import annotations",
        "",
        "from dataclasses import dataclass",
        "",
        "",
        "@dataclass(frozen=True)",
        "class Register:",
        "    name: str",
        "    offset: int",
        "    access: str",
        "    reset: int",
        "    width: int = 32",
        "    signed: bool = False",
        "    minimum: int | None = None",
        "    maximum: int | None = None",
        "",
        "",
        f"CORE_ID = 0x{core['id']:08X}",
    ]
    version_parts = [int(part) for part in str(core["semantic_version"]).split(".")]
    lines.append(f"SEMANTIC_VERSION = ({version_parts[0]}, {version_parts[1]}, {version_parts[2]})")
    lines.append("")
    for capability in data["capabilities"]:
        lines.append(f"CAP_{capability['name'].upper()} = 1 << {capability['bit']}")
    lines.append("")
    for reg in data["registers"]:
        lines.append(f"REG_{reg['name']} = 0x{reg['offset']:03X}")
        for field in reg.get("fields", []):
            prefix = f"{reg['name']}_{field['name']}"
            mask = ((1 << field["width"]) - 1) << field["lsb"]
            lines.append(f"{prefix}_SHIFT = {field['lsb']}")
            lines.append(f"{prefix}_MASK = 0x{mask:08X}")
    lines.extend(["", "REGISTERS = {"])
    for reg in data["registers"]:
        minimum = repr(reg.get("minimum"))
        maximum = repr(reg.get("maximum"))
        lines.append(
            f"    {reg['name']!r}: Register({reg['name']!r}, 0x{reg['offset']:03X}, "
            f"{reg['access']!r}, 0x{reg['reset']:08X}, {reg.get('width', 32)}, "
            f"{bool(reg.get('signed', False))}, {minimum}, {maximum}),"
        )
    lines.extend(
        [
            "}",
            "REGISTERS_BY_OFFSET = {register.offset: register for register in REGISTERS.values()}",
            "",
            "",
            "def encode_register(name: str, value: int) -> int:",
            "    \"\"\"Validate and encode a semantic value without silent truncation.\"\"\"",
            "    register = REGISTERS[name]",
            "    if register.minimum is not None and value < register.minimum:",
            "        raise ValueError(f\"{name} value {value} is below {register.minimum}\")",
            "    if register.maximum is not None and value > register.maximum:",
            "        raise ValueError(f\"{name} value {value} is above {register.maximum}\")",
            "    if register.signed:",
            "        low = -(1 << (register.width - 1))",
            "        high = (1 << (register.width - 1)) - 1",
            "        if not low <= value <= high:",
            "            raise ValueError(f\"{name} value {value} does not fit signed {register.width} bits\")",
            "        return value & ((1 << register.width) - 1)",
            "    if not 0 <= value < (1 << register.width):",
            "        raise ValueError(f\"{name} value {value} does not fit unsigned {register.width} bits\")",
            "    return value",
        ]
    )
    return "\n".join(lines) + "\n"


def render_markdown(data: dict[str, Any]) -> str:
    lines = [
        "# Register map",
        "",
        "> Generated from `config/registers.yaml`; do not edit this file directly.",
        "",
        f"Core ID: `{hex32(data['core']['id'])}`. Address width: {data['core']['address_width']} bits. "
        "All registers are 32-bit little-endian AXI4-Lite words.",
        "",
        "Access `rw_shadow` means writes change the shadow bank and become active only after `COMMIT.REQUEST` at a legal SOF.",
        "",
        "## Address regions",
        "",
        "| Region | Base | Size | State |",
        "|---|---:|---:|---|",
    ]
    for region in data["regions"]:
        lines.append(
            f"| `{region['name']}` | `0x{region['base']:03x}` | `0x{region['size']:03x}` | {region['state']} |"
        )
    lines.extend(
        [
            "",
            "## Registers",
            "",
            "| Offset | Name | Access | Reset | Format/range | Description |",
            "|---:|---|---|---:|---|---|",
        ]
    )
    for reg in data["registers"]:
        signed = "signed " if reg.get("signed") else "unsigned "
        width = reg.get("width", 32)
        fmt = f"{signed}{width}-bit"
        if "minimum" in reg:
            fmt += f"; {reg['minimum']}…{reg['maximum']}"
        lines.append(
            f"| `0x{reg['offset']:03x}` | `{reg['name']}` | `{reg['access']}` | "
            f"`{hex32(reg['reset'])}` | {fmt} | {reg['description']} |"
        )
        fields = reg.get("fields", [])
        if fields:
            lines.extend(["", f"Fields in `{reg['name']}`:", ""])
            for field in fields:
                high = field["lsb"] + field["width"] - 1
                bit_text = str(field["lsb"]) if high == field["lsb"] else f"{high}:{field['lsb']}"
                lines.append(f"- `{field['name']}` bits `{bit_text}`: {field['description']}")
            lines.append("")
    lines.extend(["## Capabilities", ""])
    for capability in data["capabilities"]:
        lines.append(
            f"- Bit {capability['bit']} `{capability['name']}`: {capability['description']}."
        )
    lines.extend(
        [
            "",
            "## Reserved policy",
            "",
            "Reserved regions read as zero and reject writes until a future semantic-version update implements them. Software must discover support from `CAPABILITIES`, not from a preset name.",
        ]
    )
    return "\n".join(lines) + "\n"


def outputs(data: dict[str, Any]) -> list[Output]:
    return [
        Output(ROOT / "rtl/include/retro_video_regs_pkg.sv", render_sv(data)),
        Output(ROOT / "sw/include/retro_video_regs.h", render_c(data)),
        Output(ROOT / "python/retro_video/control/registers.py", render_python(data)),
        Output(ROOT / "docs/register_map.md", render_markdown(data)),
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail instead of updating stale files")
    args = parser.parse_args()
    try:
        data = load_and_validate()
        stale: list[Path] = []
        for output in outputs(data):
            current = output.path.read_text(encoding="utf-8") if output.path.exists() else None
            if current == output.content:
                continue
            stale.append(output.path.relative_to(ROOT))
            if not args.check:
                output.path.parent.mkdir(parents=True, exist_ok=True)
                output.path.write_text(output.content, encoding="utf-8")
        if args.check and stale:
            for path in stale:
                print(f"stale generated file: {path}", file=sys.stderr)
            return 1
        action = "checked" if args.check else "generated"
        print(f"{action} {len(outputs(data))} register artifacts from {SCHEMA_PATH.relative_to(ROOT)}")
        return 0
    except (OSError, ValueError, yaml.YAMLError) as error:
        print(f"register generation failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
