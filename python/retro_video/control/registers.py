"""Generated from config/registers.yaml. Do not edit."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Register:
    name: str
    offset: int
    access: str
    reset: int
    width: int = 32
    signed: bool = False
    minimum: int | None = None
    maximum: int | None = None


CORE_ID = 0x52565431
SEMANTIC_VERSION = (0, 1, 0)

CAP_RGB_YCBCR = 1 << 0
CAP_HORIZONTAL_FIR = 1 << 1
CAP_CHROMA_DELAY = 1 << 2
CAP_COLOR_CONTROLS = 1 << 3
CAP_FRAME_COMMIT = 1 << 4
CAP_SOFT_RESET = 1 << 5

REG_CORE_ID = 0x000
REG_VERSION = 0x004
REG_CAPABILITIES = 0x008
REG_GLOBAL_CONTROL = 0x00C
GLOBAL_CONTROL_ENABLE_SHIFT = 0
GLOBAL_CONTROL_ENABLE_MASK = 0x00000001
GLOBAL_CONTROL_BYPASS_SHIFT = 1
GLOBAL_CONTROL_BYPASS_MASK = 0x00000002
REG_MODULE_ENABLE = 0x010
MODULE_ENABLE_COLOR_SHIFT = 0
MODULE_ENABLE_COLOR_MASK = 0x00000001
MODULE_ENABLE_FIR_SHIFT = 1
MODULE_ENABLE_FIR_MASK = 0x00000002
MODULE_ENABLE_CHROMA_DELAY_SHIFT = 2
MODULE_ENABLE_CHROMA_DELAY_MASK = 0x00000004
REG_COMMIT = 0x014
COMMIT_REQUEST_SHIFT = 0
COMMIT_REQUEST_MASK = 0x00000001
REG_PENDING_VERSION = 0x018
REG_ACTIVE_VERSION = 0x01C
REG_INPUT_WIDTH = 0x020
REG_INPUT_HEIGHT = 0x024
REG_FRAME_COUNT = 0x028
REG_LINE_COUNT = 0x02C
REG_PIXEL_COUNT = 0x030
REG_PROTOCOL_ERRORS = 0x034
REG_SATURATION_COUNT = 0x038
REG_VIDEO_STATUS = 0x03C
VIDEO_STATUS_LOCKED_SHIFT = 0
VIDEO_STATUS_LOCKED_MASK = 0x00000001
VIDEO_STATUS_COMMIT_PENDING_SHIFT = 1
VIDEO_STATUS_COMMIT_PENDING_MASK = 0x00000002
VIDEO_STATUS_PIPELINE_BUSY_SHIFT = 2
VIDEO_STATUS_PIPELINE_BUSY_MASK = 0x00000004
REG_COMMIT_COUNT = 0x040
REG_SOFT_RESET = 0x044
SOFT_RESET_REQUEST_SHIFT = 0
SOFT_RESET_REQUEST_MASK = 0x00000001
REG_LUMA_FIR_SIDE = 0x100
REG_LUMA_FIR_CENTER = 0x104
REG_CHROMA_FIR_SIDE = 0x108
REG_CHROMA_FIR_CENTER = 0x10C
REG_CHROMA_DELAY = 0x110
REG_LUMA_OFFSET = 0x200
REG_SATURATION_Q1_7 = 0x204

REGISTERS = {
    'CORE_ID': Register('CORE_ID', 0x000, 'ro', 0x52565431, 32, False, None, None),
    'VERSION': Register('VERSION', 0x004, 'ro', 0x00010000, 32, False, None, None),
    'CAPABILITIES': Register('CAPABILITIES', 0x008, 'ro', 0x0000003F, 32, False, None, None),
    'GLOBAL_CONTROL': Register('GLOBAL_CONTROL', 0x00C, 'rw_shadow', 0x00000003, 32, False, None, None),
    'MODULE_ENABLE': Register('MODULE_ENABLE', 0x010, 'rw_shadow', 0x00000000, 32, False, None, None),
    'COMMIT': Register('COMMIT', 0x014, 'wo', 0x00000000, 32, False, None, None),
    'PENDING_VERSION': Register('PENDING_VERSION', 0x018, 'rw_shadow', 0x00000000, 32, False, None, None),
    'ACTIVE_VERSION': Register('ACTIVE_VERSION', 0x01C, 'ro', 0x00000000, 32, False, None, None),
    'INPUT_WIDTH': Register('INPUT_WIDTH', 0x020, 'ro', 0x00000500, 32, False, None, None),
    'INPUT_HEIGHT': Register('INPUT_HEIGHT', 0x024, 'ro', 0x000002D0, 32, False, None, None),
    'FRAME_COUNT': Register('FRAME_COUNT', 0x028, 'ro', 0x00000000, 32, False, None, None),
    'LINE_COUNT': Register('LINE_COUNT', 0x02C, 'ro', 0x00000000, 32, False, None, None),
    'PIXEL_COUNT': Register('PIXEL_COUNT', 0x030, 'ro', 0x00000000, 32, False, None, None),
    'PROTOCOL_ERRORS': Register('PROTOCOL_ERRORS', 0x034, 'ro', 0x00000000, 32, False, None, None),
    'SATURATION_COUNT': Register('SATURATION_COUNT', 0x038, 'ro', 0x00000000, 32, False, None, None),
    'VIDEO_STATUS': Register('VIDEO_STATUS', 0x03C, 'ro', 0x00000000, 32, False, None, None),
    'COMMIT_COUNT': Register('COMMIT_COUNT', 0x040, 'ro', 0x00000000, 32, False, None, None),
    'SOFT_RESET': Register('SOFT_RESET', 0x044, 'wo', 0x00000000, 32, False, None, None),
    'LUMA_FIR_SIDE': Register('LUMA_FIR_SIDE', 0x100, 'rw_shadow', 0x00000000, 10, True, None, None),
    'LUMA_FIR_CENTER': Register('LUMA_FIR_CENTER', 0x104, 'rw_shadow', 0x00000100, 10, True, None, None),
    'CHROMA_FIR_SIDE': Register('CHROMA_FIR_SIDE', 0x108, 'rw_shadow', 0x00000000, 10, True, None, None),
    'CHROMA_FIR_CENTER': Register('CHROMA_FIR_CENTER', 0x10C, 'rw_shadow', 0x00000100, 10, True, None, None),
    'CHROMA_DELAY': Register('CHROMA_DELAY', 0x110, 'rw_shadow', 0x00000000, 3, True, -2, 2),
    'LUMA_OFFSET': Register('LUMA_OFFSET', 0x200, 'rw_shadow', 0x00000000, 9, True, -128, 127),
    'SATURATION_Q1_7': Register('SATURATION_Q1_7', 0x204, 'rw_shadow', 0x00000080, 8, False, 0, 255),
}
REGISTERS_BY_OFFSET = {register.offset: register for register in REGISTERS.values()}


def encode_register(name: str, value: int) -> int:
    """Validate and encode a semantic value without silent truncation."""
    register = REGISTERS[name]
    if register.minimum is not None and value < register.minimum:
        raise ValueError(f"{name} value {value} is below {register.minimum}")
    if register.maximum is not None and value > register.maximum:
        raise ValueError(f"{name} value {value} is above {register.maximum}")
    if register.signed:
        low = -(1 << (register.width - 1))
        high = (1 << (register.width - 1)) - 1
        if not low <= value <= high:
            raise ValueError(f"{name} value {value} does not fit signed {register.width} bits")
        return value & ((1 << register.width) - 1)
    if not 0 <= value < (1 << register.width):
        raise ValueError(f"{name} value {value} does not fit unsigned {register.width} bits")
    return value
