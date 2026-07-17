"""Hardware-control command line with dependency-injected host testing."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Sequence

from retro_video.presets import list_presets

from .backends import DevMemBackend, MockBackend, PynqBackend, RegisterBackend
from .device import RetroVideoDevice


def _integer(text: str) -> int:
    return int(text, 0)


def _boolean(text: str) -> bool:
    lowered = text.lower()
    if lowered in ("1", "true", "on", "yes", "enable", "enabled"):
        return True
    if lowered in ("0", "false", "off", "no", "disable", "disabled"):
        return False
    raise argparse.ArgumentTypeError(f"expected on/off or 1/0, got {text!r}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="retro-video-control")
    parser.add_argument("--backend", choices=("mock", "pynq", "devmem"), default="mock")
    parser.add_argument("--base", type=_integer, default=0x43C00000)
    parser.add_argument("--span", type=_integer, default=0x1000)
    parser.add_argument("--json", action="store_true")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("status")
    subparsers.add_parser("reset")
    bypass = subparsers.add_parser("bypass")
    bypass.add_argument("state", type=_boolean)
    bypass.add_argument("--no-wait", action="store_true")

    preset = subparsers.add_parser("preset")
    preset_sub = preset.add_subparsers(dest="preset_command", required=True)
    preset_sub.add_parser("list")
    preset_load = preset_sub.add_parser("load")
    preset_load.add_argument("name")
    preset_load.add_argument("--no-wait", action="store_true")

    effect = subparsers.add_parser("effect")
    effect_sub = effect.add_subparsers(dest="effect_command", required=True)
    effect_sub.add_parser("list")
    effect_set = effect_sub.add_parser("set")
    effect_set.add_argument("name")
    effect_set.add_argument("parameter")
    effect_set.add_argument("value")

    set_parser = subparsers.add_parser("set")
    set_parser.add_argument("register")
    set_parser.add_argument("value", type=_integer)

    commit = subparsers.add_parser("commit")
    commit.add_argument("--no-wait", action="store_true")
    commit.add_argument("--timeout", type=float, default=1.0)

    monitor = subparsers.add_parser("monitor")
    monitor.add_argument("--count", type=int, default=0, help="zero means run until interrupted")
    monitor.add_argument("--interval", type=float, default=1.0)
    return parser


def _open_backend(args: argparse.Namespace) -> RegisterBackend:
    if args.backend == "mock":
        return MockBackend()
    if args.backend == "pynq":
        return PynqBackend(args.base, args.span)
    return DevMemBackend(args.base, args.span)


def _print(payload: object, as_json: bool) -> None:
    if as_json or isinstance(payload, (dict, list)):
        print(json.dumps(payload, sort_keys=True if as_json else False))
    else:
        print(payload)


def main(argv: Sequence[str] | None = None, *, backend: RegisterBackend | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    owned_backend = backend is None
    selected_backend = backend if backend is not None else _open_backend(args)
    device = RetroVideoDevice(selected_backend)
    try:
        if args.command == "status":
            _print(device.status(), args.json)
        elif args.command == "reset":
            device.soft_reset()
            _print({"reset": True}, args.json)
        elif args.command == "bypass":
            version = device.set_bypass(args.state)
            if not args.no_wait:
                version = device.commit()
            _print({"bypass": args.state, "version": version}, args.json)
        elif args.command == "preset":
            if args.preset_command == "list":
                _print(list_presets(), args.json)
            else:
                version = device.load_preset(args.name)
                if not args.no_wait:
                    version = device.commit()
                _print({"preset": args.name, "version": version}, args.json)
        elif args.command == "effect":
            if args.effect_command == "list":
                _print(list(device.EFFECTS), args.json)
            else:
                raw_value = args.value
                try:
                    value: int | bool = _boolean(raw_value)
                except argparse.ArgumentTypeError:
                    value = _integer(raw_value)
                version = device.set_effect(args.name, **{args.parameter: value})
                _print({"effect": args.name, "pending_version": version}, args.json)
        elif args.command == "set":
            version = device.set_register(args.register, args.value)
            _print({"register": args.register.upper(), "pending_version": version}, args.json)
        elif args.command == "commit":
            version = device.commit(wait=not args.no_wait, timeout=args.timeout)
            _print({"active_version" if not args.no_wait else "pending_version": version}, args.json)
        elif args.command == "monitor":
            count = 0
            while args.count == 0 or count < args.count:
                _print(device.status(), args.json)
                count += 1
                if args.count == 0 or count < args.count:
                    time.sleep(args.interval)
        return 0
    except (KeyError, ValueError, PermissionError, RuntimeError, TimeoutError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    finally:
        if owned_backend:
            device.close()


if __name__ == "__main__":
    raise SystemExit(main())
