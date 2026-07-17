from __future__ import annotations

import json
from pathlib import Path

import pytest

from retro_video.control import registers
from retro_video.control.backends import DevMemBackend, MockBackend
from retro_video.control.cli import main as control_main
from retro_video.control.device import CoreIdentityError, RetroVideoDevice


def test_device_validates_core_identity() -> None:
    backend = MockBackend()
    backend.set_status("CORE_ID", 0xDEADBEEF)
    with pytest.raises(CoreIdentityError, match="deadbeef"):
        RetroVideoDevice(backend)


def test_load_preset_commit_and_status() -> None:
    backend = MockBackend()
    device = RetroVideoDevice(backend)
    pending = device.load_preset("composite_anime")
    assert pending == 1
    shadow = device.get_config()
    assert shadow.fir_enable
    assert shadow.chroma_delay == 1
    assert shadow.saturation_q1_7 == 120
    assert device.status()["active_version"] == 0
    assert device.commit() == 1
    status = device.status()
    assert status["active_version"] == 1
    assert status["counters"]["commits"] == 1


def test_no_wait_commit_and_explicit_mock_frame_boundary() -> None:
    backend = MockBackend(auto_commit=False)
    device = RetroVideoDevice(backend)
    assert device.set_bypass(False) == 1
    assert device.commit(wait=False) == 1
    assert backend.commit_pending
    assert device.status()["active_version"] == 0
    backend.apply_pending_commit()
    assert device.status()["active_version"] == 1


def test_commit_timeout_is_reported() -> None:
    backend = MockBackend(auto_commit=False)
    device = RetroVideoDevice(backend)
    device.set_bypass(False)
    with pytest.raises(TimeoutError):
        device.commit(timeout=0.001, poll_interval=0.0)


def test_effect_override_and_range_validation() -> None:
    device = RetroVideoDevice(MockBackend())
    device.set_effect("chroma_blur", enabled=True, strength=48)
    config = device.get_config()
    assert config.fir_enable
    assert (config.chroma_side, config.chroma_center) == (48, 160)
    device.set_effect("chroma_delay", pixels=-2, enable=True)
    assert device.get_config().chroma_delay == -2
    with pytest.raises(ValueError, match="0..127"):
        device.set_effect("chroma_blur", strength=128)
    with pytest.raises(NotImplementedError, match="planned"):
        device.set_effect("noise", amplitude=3)


def test_raw_register_set_never_silently_truncates() -> None:
    device = RetroVideoDevice(MockBackend())
    device.set_register("LUMA_OFFSET", -128)
    assert device.get_config().luma_offset == -128
    with pytest.raises(ValueError, match="above"):
        device.set_register("LUMA_OFFSET", 128)
    with pytest.raises(PermissionError):
        device.set_register("CORE_ID", 0)


def test_mock_status_counter_injection() -> None:
    backend = MockBackend()
    backend.video_locked = True
    backend.set_status("FRAME_COUNT", 17)
    backend.set_status("PROTOCOL_ERRORS", 2)
    status = RetroVideoDevice(backend).status()
    assert status["locked"]
    assert status["counters"]["frames"] == 17
    assert status["counters"]["protocol_errors"] == 2


def test_soft_reset_restores_safe_defaults() -> None:
    backend = MockBackend()
    device = RetroVideoDevice(backend)
    device.load_preset("composite_anime")
    device.commit()
    backend.set_status("PIXEL_COUNT", 99)
    device.soft_reset()
    status = device.status()
    assert status["active_version"] == 0
    assert status["counters"]["pixels"] == 0
    assert status["configuration"]["global_bypass"]
    assert not status["configuration"]["fir_enable"]


def test_cli_status_and_preset_load(capsys) -> None:
    backend = MockBackend()
    assert control_main(["--json", "status"], backend=backend) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["core_id"] == "0x52565431"

    assert control_main(["--json", "preset", "load", "composite_anime"], backend=backend) == 0
    result = json.loads(capsys.readouterr().out)
    assert result == {"preset": "composite_anime", "version": 1}

    assert control_main(["--json", "reset"], backend=backend) == 0
    assert json.loads(capsys.readouterr().out) == {"reset": True}


def test_cli_reports_invalid_effect(capsys) -> None:
    assert control_main(["effect", "set", "noise", "amplitude", "3"], backend=MockBackend()) == 2
    assert "planned" in capsys.readouterr().err


def test_devmem_backend_is_bounded_and_little_endian(tmp_path: Path) -> None:
    device_file = tmp_path / "fake_mem"
    device_file.write_bytes(bytes(4096))
    backend = DevMemBackend(0, 0x1000, str(device_file))
    try:
        backend.write32(0x10, 0x78563412)
        assert backend.read32(0x10) == 0x78563412
        with pytest.raises(ValueError, match="outside"):
            backend.read32(0x1000)
        with pytest.raises(ValueError, match="outside|offset"):
            backend.write32(3, 0)
    finally:
        backend.close()
    assert device_file.read_bytes()[0x10:0x14] == b"\x12\x34\x56\x78"


def test_generated_access_metadata_matches_driver_expectations() -> None:
    assert registers.REGISTERS["GLOBAL_CONTROL"].access == "rw_shadow"
    assert registers.REGISTERS["VIDEO_STATUS"].access == "ro"
    assert registers.GLOBAL_CONTROL_BYPASS_MASK == 0x2
