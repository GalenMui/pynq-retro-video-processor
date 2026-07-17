"""Runtime register access with mock, PYNQ, and bounded /dev/mem backends.

Exports are lazy so the generated register module remains usable by Cocotb's
minimal interpreter without importing the YAML-backed preset layer.
"""

from __future__ import annotations

from typing import Any

__all__ = [
    "CoreIdentityError",
    "DevMemBackend",
    "MockBackend",
    "PynqBackend",
    "RegisterBackend",
    "RetroVideoDevice",
]


def __getattr__(name: str) -> Any:
    if name in {"DevMemBackend", "MockBackend", "PynqBackend", "RegisterBackend"}:
        from . import backends

        return getattr(backends, name)
    if name in {"CoreIdentityError", "RetroVideoDevice"}:
        from . import device

        return getattr(device, name)
    raise AttributeError(name)
