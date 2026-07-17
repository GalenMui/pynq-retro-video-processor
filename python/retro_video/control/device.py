"""Typed high-level control of shadow configuration and status."""

from __future__ import annotations

import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

from retro_video.presets import load_preset as load_preset_file
from retro_video.presets import save_preset
from retro_video.reference.fixed import CompositeConfig

from . import registers
from .backends import RegisterBackend


class CoreIdentityError(RuntimeError):
    pass


def _replace_field(original: int, mask: int, shift: int, value: int) -> int:
    return (original & ~mask) | ((value << shift) & mask)


def _decode_signed(value: int, width: int) -> int:
    masked = value & ((1 << width) - 1)
    sign = 1 << (width - 1)
    return masked - (1 << width) if masked & sign else masked


class RetroVideoDevice:
    """Control one retro-video register bank through an injected backend."""

    EFFECTS = ("color", "fir", "chroma_blur", "chroma_delay")

    def __init__(self, backend: RegisterBackend, *, validate_identity: bool = True) -> None:
        self.backend = backend
        if validate_identity:
            self.validate_identity()

    def __enter__(self) -> RetroVideoDevice:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        self.backend.close()

    def read(self, register_name: str) -> int:
        return self.backend.read32(registers.REGISTERS[register_name].offset)

    def _write_encoded(self, register_name: str, value: int) -> None:
        register = registers.REGISTERS[register_name]
        if register.access not in ("wo", "rw", "rw_shadow"):
            raise PermissionError(f"{register_name} is not writable")
        encoded = registers.encode_register(register_name, int(value))
        self.backend.write32(register.offset, encoded)

    def validate_identity(self) -> None:
        observed = self.backend.read32(registers.REG_CORE_ID)
        if observed != registers.CORE_ID:
            raise CoreIdentityError(
                f"unexpected core ID 0x{observed:08x}; expected 0x{registers.CORE_ID:08x}"
            )

    def _ensure_new_pending_version(self) -> int:
        active = self.read("ACTIVE_VERSION")
        pending = self.read("PENDING_VERSION")
        if pending == active:
            pending = (active + 1) & 0xFFFFFFFF
            self._write_encoded("PENDING_VERSION", pending)
        return pending

    def get_config(self) -> CompositeConfig:
        global_control = self.read("GLOBAL_CONTROL")
        module_enable = self.read("MODULE_ENABLE")
        return CompositeConfig(
            global_enable=bool(global_control & registers.GLOBAL_CONTROL_ENABLE_MASK),
            global_bypass=bool(global_control & registers.GLOBAL_CONTROL_BYPASS_MASK),
            color_enable=bool(module_enable & registers.MODULE_ENABLE_COLOR_MASK),
            fir_enable=bool(module_enable & registers.MODULE_ENABLE_FIR_MASK),
            delay_enable=bool(module_enable & registers.MODULE_ENABLE_CHROMA_DELAY_MASK),
            luma_side=_decode_signed(self.read("LUMA_FIR_SIDE"), 10),
            luma_center=_decode_signed(self.read("LUMA_FIR_CENTER"), 10),
            chroma_side=_decode_signed(self.read("CHROMA_FIR_SIDE"), 10),
            chroma_center=_decode_signed(self.read("CHROMA_FIR_CENTER"), 10),
            chroma_delay=_decode_signed(self.read("CHROMA_DELAY"), 3),
            luma_offset=_decode_signed(self.read("LUMA_OFFSET"), 9),
            saturation_q1_7=self.read("SATURATION_Q1_7") & 0xFF,
        ).validate()

    def configure(self, config: CompositeConfig) -> int:
        config.validate()
        global_control = 0
        global_control = _replace_field(
            global_control,
            registers.GLOBAL_CONTROL_ENABLE_MASK,
            registers.GLOBAL_CONTROL_ENABLE_SHIFT,
            int(config.global_enable),
        )
        global_control = _replace_field(
            global_control,
            registers.GLOBAL_CONTROL_BYPASS_MASK,
            registers.GLOBAL_CONTROL_BYPASS_SHIFT,
            int(config.global_bypass),
        )
        module_enable = 0
        module_enable = _replace_field(
            module_enable,
            registers.MODULE_ENABLE_COLOR_MASK,
            registers.MODULE_ENABLE_COLOR_SHIFT,
            int(config.color_enable),
        )
        module_enable = _replace_field(
            module_enable,
            registers.MODULE_ENABLE_FIR_MASK,
            registers.MODULE_ENABLE_FIR_SHIFT,
            int(config.fir_enable),
        )
        module_enable = _replace_field(
            module_enable,
            registers.MODULE_ENABLE_CHROMA_DELAY_MASK,
            registers.MODULE_ENABLE_CHROMA_DELAY_SHIFT,
            int(config.delay_enable),
        )
        self._write_encoded("GLOBAL_CONTROL", global_control)
        self._write_encoded("MODULE_ENABLE", module_enable)
        self._write_encoded("LUMA_FIR_SIDE", config.luma_side)
        self._write_encoded("LUMA_FIR_CENTER", config.luma_center)
        self._write_encoded("CHROMA_FIR_SIDE", config.chroma_side)
        self._write_encoded("CHROMA_FIR_CENTER", config.chroma_center)
        self._write_encoded("CHROMA_DELAY", config.chroma_delay)
        self._write_encoded("LUMA_OFFSET", config.luma_offset)
        self._write_encoded("SATURATION_Q1_7", config.saturation_q1_7)
        return self._ensure_new_pending_version()

    def load_preset(self, name_or_path: str | Path) -> int:
        return self.configure(load_preset_file(name_or_path))

    def save_custom_preset(self, path: Path, name: str, description: str) -> None:
        save_preset(path, name, description, self.get_config())

    def set_bypass(self, enabled: bool) -> int:
        return self.configure(
            CompositeConfig(**{**asdict(self.get_config()), "global_bypass": bool(enabled)})
        )

    def soft_reset(self) -> None:
        self.backend.write32(registers.REG_SOFT_RESET, registers.SOFT_RESET_REQUEST_MASK)

    def set_effect(self, effect: str, **parameters: Any) -> int:
        normalized = effect.lower().replace("-", "_")
        if normalized in ("noise", "scanline", "scanlines", "ringing", "osd", "framing"):
            raise NotImplementedError(f"{effect} is planned after the Milestone 1 signal path")
        config_values = asdict(self.get_config())
        if "enabled" in parameters:
            if "enable" in parameters:
                raise ValueError("use either enable or enabled, not both")
            parameters["enable"] = parameters.pop("enabled")

        mappings = {
            "color": {
                "enable": "color_enable",
                "luma_offset": "luma_offset",
                "saturation_q1_7": "saturation_q1_7",
            },
            "fir": {
                "enable": "fir_enable",
                "luma_side": "luma_side",
                "luma_center": "luma_center",
                "chroma_side": "chroma_side",
                "chroma_center": "chroma_center",
            },
            "chroma_delay": {"enable": "delay_enable", "pixels": "chroma_delay"},
        }
        if normalized == "chroma_blur":
            allowed = {"enable", "strength", "side"}
            unknown = set(parameters) - allowed
            if unknown:
                raise ValueError(f"unknown chroma_blur parameters: {sorted(unknown)}")
            if "enable" in parameters:
                config_values["fir_enable"] = bool(parameters["enable"])
            if "strength" in parameters and "side" in parameters:
                raise ValueError("use strength or side, not both")
            if "strength" in parameters or "side" in parameters:
                side = int(parameters.get("strength", parameters.get("side")))
                if not 0 <= side <= 127:
                    raise ValueError("chroma blur strength must be in 0..127")
                config_values["chroma_side"] = side
                config_values["chroma_center"] = 256 - 2 * side
            return self.configure(CompositeConfig(**config_values))
        try:
            mapping = mappings[normalized]
        except KeyError as error:
            raise ValueError(f"unknown effect {effect!r}; available: {', '.join(self.EFFECTS)}") from error
        unknown = set(parameters) - set(mapping)
        if unknown:
            raise ValueError(f"unknown {normalized} parameters: {sorted(unknown)}")
        for parameter, value in parameters.items():
            field = mapping[parameter]
            config_values[field] = bool(value) if parameter == "enable" else int(value)
        return self.configure(CompositeConfig(**config_values))

    def set_register(self, register_name: str, value: int) -> int:
        name = register_name.upper()
        register = registers.REGISTERS[name]
        if register.access != "rw_shadow":
            raise PermissionError(f"{name} is not a shadow configuration register")
        self._write_encoded(name, value)
        return self._ensure_new_pending_version()

    def commit(self, *, wait: bool = True, timeout: float = 1.0, poll_interval: float = 0.001) -> int:
        target = self._ensure_new_pending_version()
        self.backend.write32(registers.REG_COMMIT, registers.COMMIT_REQUEST_MASK)
        if not wait:
            return target
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            status = self.read("VIDEO_STATUS")
            active = self.read("ACTIVE_VERSION")
            if active == target and not (status & registers.VIDEO_STATUS_COMMIT_PENDING_MASK):
                return active
            time.sleep(poll_interval)
        raise TimeoutError(f"configuration version {target} did not become active within {timeout}s")

    def status(self) -> dict[str, Any]:
        status_value = self.read("VIDEO_STATUS")
        version_value = self.read("VERSION")
        return {
            "core_id": f"0x{self.read('CORE_ID'):08x}",
            "version": {
                "major": (version_value >> 24) & 0xFF,
                "minor": (version_value >> 16) & 0xFF,
                "patch": version_value & 0xFFFF,
            },
            "capabilities": f"0x{self.read('CAPABILITIES'):08x}",
            "input": {"width": self.read("INPUT_WIDTH"), "height": self.read("INPUT_HEIGHT")},
            "locked": bool(status_value & registers.VIDEO_STATUS_LOCKED_MASK),
            "commit_pending": bool(status_value & registers.VIDEO_STATUS_COMMIT_PENDING_MASK),
            "pipeline_busy": bool(status_value & registers.VIDEO_STATUS_PIPELINE_BUSY_MASK),
            "pending_version": self.read("PENDING_VERSION"),
            "active_version": self.read("ACTIVE_VERSION"),
            "counters": {
                "frames": self.read("FRAME_COUNT"),
                "lines": self.read("LINE_COUNT"),
                "pixels": self.read("PIXEL_COUNT"),
                "protocol_errors": self.read("PROTOCOL_ERRORS"),
                "saturations": self.read("SATURATION_COUNT"),
                "commits": self.read("COMMIT_COUNT"),
            },
            "configuration": asdict(self.get_config()),
        }
