"""MMIO backends separated from control policy."""

from __future__ import annotations

import mmap
import os
import struct
from collections.abc import MutableMapping
from typing import Protocol, runtime_checkable

from . import registers


@runtime_checkable
class RegisterBackend(Protocol):
    def read32(self, offset: int) -> int: ...

    def write32(self, offset: int, value: int) -> None: ...

    def close(self) -> None: ...


class MockBackend:
    """Host backend with register permissions and controllable commit completion."""

    def __init__(self, *, auto_commit: bool = True) -> None:
        self.memory: MutableMapping[int, int] = {
            register.offset: register.reset for register in registers.REGISTERS.values()
        }
        self.auto_commit = auto_commit
        self.commit_pending = False
        self.pipeline_busy = False
        self.video_locked = False
        self.writes: list[tuple[int, int]] = []
        self.closed = False

    def _register(self, offset: int) -> registers.Register:
        if offset & 3:
            raise ValueError(f"unaligned MMIO offset 0x{offset:x}")
        try:
            return registers.REGISTERS_BY_OFFSET[offset]
        except KeyError as error:
            raise ValueError(f"unknown MMIO offset 0x{offset:x}") from error

    def read32(self, offset: int) -> int:
        register = self._register(offset)
        if register.access == "wo":
            return 0
        if offset == registers.REG_VIDEO_STATUS:
            return (
                int(self.video_locked)
                | (int(self.commit_pending) << registers.VIDEO_STATUS_COMMIT_PENDING_SHIFT)
                | (int(self.pipeline_busy) << registers.VIDEO_STATUS_PIPELINE_BUSY_SHIFT)
            )
        return int(self.memory[offset]) & 0xFFFFFFFF

    def write32(self, offset: int, value: int) -> None:
        register = self._register(offset)
        if register.access == "ro":
            raise PermissionError(f"{register.name} is read-only")
        if not 0 <= value <= 0xFFFFFFFF:
            raise ValueError("MMIO writes must fit 32 bits")
        self.writes.append((offset, value))
        if offset == registers.REG_SOFT_RESET:
            if value & registers.SOFT_RESET_REQUEST_MASK:
                self.memory = {
                    item.offset: item.reset for item in registers.REGISTERS.values()
                }
                self.commit_pending = False
                self.pipeline_busy = False
            return
        if offset == registers.REG_COMMIT:
            if value & registers.COMMIT_REQUEST_MASK:
                self.commit_pending = True
                if self.auto_commit:
                    self.apply_pending_commit()
            return
        self.memory[offset] = value

    def apply_pending_commit(self) -> None:
        if not self.commit_pending:
            return
        self.memory[registers.REG_ACTIVE_VERSION] = self.memory[registers.REG_PENDING_VERSION]
        self.memory[registers.REG_COMMIT_COUNT] = (
            self.memory[registers.REG_COMMIT_COUNT] + 1
        ) & 0xFFFFFFFF
        self.commit_pending = False

    def set_status(self, register_name: str, value: int) -> None:
        register = registers.REGISTERS[register_name]
        if register.access != "ro":
            raise ValueError("set_status is only for read-only mock registers")
        self.memory[register.offset] = value & 0xFFFFFFFF

    def close(self) -> None:
        self.closed = True


class DevMemBackend:
    """Carefully bounded early-bring-up `/dev/mem` mapping.

    This backend requires privilege and a known physical AXI address. Prefer a
    UIO or PYNQ MMIO binding after the device tree/overlay is stable.
    """

    def __init__(self, base_address: int, span: int = 0x1000, device: str = "/dev/mem") -> None:
        if base_address < 0 or span <= 0:
            raise ValueError("base address and span must be positive")
        page_size = mmap.PAGESIZE
        self._page_base = base_address & ~(page_size - 1)
        self._page_offset = base_address - self._page_base
        self._span = span
        map_length = self._page_offset + span
        self._fd = os.open(device, os.O_RDWR | os.O_SYNC)
        try:
            self._mapping = mmap.mmap(
                self._fd,
                map_length,
                flags=mmap.MAP_SHARED,
                prot=mmap.PROT_READ | mmap.PROT_WRITE,
                offset=self._page_base,
            )
        except Exception:
            os.close(self._fd)
            raise
        self._closed = False

    def _position(self, offset: int) -> int:
        if offset & 3 or not 0 <= offset <= self._span - 4:
            raise ValueError(f"MMIO offset 0x{offset:x} is outside the mapping")
        return self._page_offset + offset

    def read32(self, offset: int) -> int:
        return struct.unpack_from("<I", self._mapping, self._position(offset))[0]

    def write32(self, offset: int, value: int) -> None:
        if not 0 <= value <= 0xFFFFFFFF:
            raise ValueError("MMIO writes must fit 32 bits")
        struct.pack_into("<I", self._mapping, self._position(offset), value)

    def close(self) -> None:
        if not self._closed:
            self._mapping.close()
            os.close(self._fd)
            self._closed = True


class PynqBackend:
    """Adapter for `pynq.MMIO`, imported only on a PYNQ runtime."""

    def __init__(self, base_address: int, span: int = 0x1000) -> None:
        try:
            from pynq import MMIO  # type: ignore[import-not-found]
        except ImportError as error:
            raise RuntimeError("PYNQ Python package is not installed") from error
        self._mmio = MMIO(base_address, span)

    def read32(self, offset: int) -> int:
        return int(self._mmio.read(offset)) & 0xFFFFFFFF

    def write32(self, offset: int, value: int) -> None:
        if not 0 <= value <= 0xFFFFFFFF:
            raise ValueError("MMIO writes must fit 32 bits")
        self._mmio.write(offset, value)

    def close(self) -> None:
        # pynq.MMIO has no required close operation.
        return
