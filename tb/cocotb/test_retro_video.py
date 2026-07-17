"""End-to-end AXI video and AXI-Lite tests for the Milestone 1 core."""

from __future__ import annotations

import random
from dataclasses import dataclass

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, RisingEdge, Timer, with_timeout

from retro_video.control import registers
from retro_video.reference.fixed import CompositeConfig, pack_rgb, process_frame_fixed, unpack_rgb


WIDTH = 16
HEIGHT = 4


@dataclass(frozen=True)
class Beat:
    data: int
    user: int
    last: int


def make_frame(seed: int) -> tuple[list[list[tuple[int, int, int]]], list[Beat]]:
    randomizer = random.Random(seed)
    frame: list[list[tuple[int, int, int]]] = []
    beats: list[Beat] = []
    edge_colors = ((255, 0, 0), (0, 255, 255), (0, 0, 255), (255, 255, 0))
    for y_value in range(HEIGHT):
        line: list[tuple[int, int, int]] = []
        for x_value in range(WIDTH):
            if y_value == 0:
                pixel = edge_colors[min(3, x_value // 4)]
            elif y_value == 1:
                level = x_value * 255 // (WIDTH - 1)
                pixel = (level, level, level)
            elif y_value == 2:
                pixel = (255, 255, 255) if x_value & 1 else (0, 0, 0)
            else:
                pixel = tuple(randomizer.randrange(256) for _ in range(3))
            line.append(pixel)
            beats.append(
                Beat(
                    data=pack_rgb(pixel),
                    user=int(y_value == 0 and x_value == 0),
                    last=int(x_value == WIDTH - 1),
                )
            )
        frame.append(line)
    return frame, beats


def output_beats(frame: list[list[tuple[int, int, int]]]) -> list[Beat]:
    beats: list[Beat] = []
    for y_value, line in enumerate(frame):
        for x_value, pixel in enumerate(line):
            beats.append(
                Beat(
                    data=pack_rgb(pixel),
                    user=int(y_value == 0 and x_value == 0),
                    last=int(x_value == WIDTH - 1),
                )
            )
    return beats


def idle_inputs(dut) -> None:
    dut.s_axis_tdata.value = 0
    dut.s_axis_tvalid.value = 0
    dut.s_axis_tuser.value = 0
    dut.s_axis_tlast.value = 0
    dut.m_axis_tready.value = 0
    dut.video_locked.value = 0
    dut.s_axi_awaddr.value = 0
    dut.s_axi_awvalid.value = 0
    dut.s_axi_wdata.value = 0
    dut.s_axi_wstrb.value = 0
    dut.s_axi_wvalid.value = 0
    dut.s_axi_bready.value = 0
    dut.s_axi_araddr.value = 0
    dut.s_axi_arvalid.value = 0
    dut.s_axi_rready.value = 0


async def reset_dut(dut) -> None:
    idle_inputs(dut)
    dut.aresetn.value = 0
    await ClockCycles(dut.aclk, 4)
    dut.aresetn.value = 1
    await ClockCycles(dut.aclk, 2)


async def _drive_aw(dut, address: int, delay: int) -> None:
    for _ in range(delay):
        await FallingEdge(dut.aclk)
    await FallingEdge(dut.aclk)
    dut.s_axi_awaddr.value = address
    dut.s_axi_awvalid.value = 1
    while True:
        await Timer(1, unit="ns")
        ready = int(dut.s_axi_awready.value)
        await RisingEdge(dut.aclk)
        if ready:
            break
        await FallingEdge(dut.aclk)
    await FallingEdge(dut.aclk)
    dut.s_axi_awvalid.value = 0


async def _drive_w(dut, data: int, strobe: int, delay: int) -> None:
    for _ in range(delay):
        await FallingEdge(dut.aclk)
    await FallingEdge(dut.aclk)
    dut.s_axi_wdata.value = data & 0xFFFFFFFF
    dut.s_axi_wstrb.value = strobe
    dut.s_axi_wvalid.value = 1
    while True:
        await Timer(1, unit="ns")
        ready = int(dut.s_axi_wready.value)
        await RisingEdge(dut.aclk)
        if ready:
            break
        await FallingEdge(dut.aclk)
    await FallingEdge(dut.aclk)
    dut.s_axi_wvalid.value = 0


async def axi_write(
    dut, address: int, data: int, *, strobe: int = 0xF, aw_delay: int = 0, w_delay: int = 0
) -> int:
    dut.s_axi_bready.value = 1
    aw_task = cocotb.start_soon(_drive_aw(dut, address, aw_delay))
    w_task = cocotb.start_soon(_drive_w(dut, data, strobe, w_delay))
    await aw_task
    await w_task
    while True:
        await FallingEdge(dut.aclk)
        valid = int(dut.s_axi_bvalid.value)
        response = int(dut.s_axi_bresp.value)
        if valid:
            await RisingEdge(dut.aclk)
            break
    await FallingEdge(dut.aclk)
    dut.s_axi_bready.value = 0
    return response


async def axi_read(dut, address: int) -> tuple[int, int]:
    await FallingEdge(dut.aclk)
    dut.s_axi_araddr.value = address
    dut.s_axi_arvalid.value = 1
    dut.s_axi_rready.value = 1
    while True:
        await Timer(1, unit="ns")
        ready = int(dut.s_axi_arready.value)
        await RisingEdge(dut.aclk)
        if ready:
            break
        await FallingEdge(dut.aclk)
    await FallingEdge(dut.aclk)
    dut.s_axi_arvalid.value = 0
    while True:
        await Timer(1, unit="ns")
        valid = int(dut.s_axi_rvalid.value)
        data = int(dut.s_axi_rdata.value)
        response = int(dut.s_axi_rresp.value)
        await RisingEdge(dut.aclk)
        if valid:
            break
        await FallingEdge(dut.aclk)
    await FallingEdge(dut.aclk)
    dut.s_axi_rready.value = 0
    return data, response


async def drive_stream(dut, beats: list[Beat], *, seed: int, valid_probability: float) -> None:
    randomizer = random.Random(seed)
    index = 0
    presenting = False
    while index < len(beats):
        await FallingEdge(dut.aclk)
        if not presenting and randomizer.random() <= valid_probability:
            beat = beats[index]
            dut.s_axis_tdata.value = beat.data
            dut.s_axis_tuser.value = beat.user
            dut.s_axis_tlast.value = beat.last
            dut.s_axis_tvalid.value = 1
            presenting = True
        elif not presenting:
            dut.s_axis_tvalid.value = 0
            dut.s_axis_tuser.value = 0
            dut.s_axis_tlast.value = 0
        await Timer(1, unit="ns")
        ready = int(dut.s_axis_tready.value)
        await RisingEdge(dut.aclk)
        if presenting and ready:
            index += 1
            presenting = False
    await FallingEdge(dut.aclk)
    dut.s_axis_tvalid.value = 0
    dut.s_axis_tuser.value = 0
    dut.s_axis_tlast.value = 0


async def collect_stream(
    dut, count: int, *, seed: int, ready_probability: float
) -> list[Beat]:
    randomizer = random.Random(seed)
    collected: list[Beat] = []
    stalled_payload: Beat | None = None
    while len(collected) < count:
        await FallingEdge(dut.aclk)
        ready = int(randomizer.random() <= ready_probability)
        dut.m_axis_tready.value = ready
        await Timer(1, unit="ns")
        valid = int(dut.m_axis_tvalid.value)
        payload = Beat(
            int(dut.m_axis_tdata.value), int(dut.m_axis_tuser.value), int(dut.m_axis_tlast.value)
        )
        if stalled_payload is not None:
            assert valid, "TVALID dropped while the sink stalled"
            assert payload == stalled_payload, "output payload changed while stalled"
        stalled_payload = payload if valid and not ready else None
        await RisingEdge(dut.aclk)
        if valid and ready:
            collected.append(payload)
    await FallingEdge(dut.aclk)
    dut.m_axis_tready.value = 0
    return collected


async def transfer(
    dut,
    source: list[Beat],
    *,
    expected: list[Beat],
    seed: int,
    valid_probability: float = 0.72,
    ready_probability: float = 0.63,
) -> None:
    sink_task = cocotb.start_soon(
        collect_stream(dut, len(expected), seed=seed ^ 0xA5A5, ready_probability=ready_probability)
    )
    await with_timeout(
        drive_stream(dut, source, seed=seed, valid_probability=valid_probability), 2, "ms"
    )
    observed = await with_timeout(sink_task, 2, "ms")
    assert observed == expected


async def write_config(dut, config: CompositeConfig, version: int) -> None:
    global_control = int(config.global_enable) | (int(config.global_bypass) << 1)
    module_enable = (
        int(config.color_enable) | (int(config.fir_enable) << 1) | (int(config.delay_enable) << 2)
    )
    writes = (
        (registers.REG_GLOBAL_CONTROL, global_control),
        (registers.REG_MODULE_ENABLE, module_enable),
        (registers.REG_LUMA_FIR_SIDE, config.luma_side & 0x3FF),
        (registers.REG_LUMA_FIR_CENTER, config.luma_center & 0x3FF),
        (registers.REG_CHROMA_FIR_SIDE, config.chroma_side & 0x3FF),
        (registers.REG_CHROMA_FIR_CENTER, config.chroma_center & 0x3FF),
        (registers.REG_CHROMA_DELAY, config.chroma_delay & 0x7),
        (registers.REG_LUMA_OFFSET, config.luma_offset & 0x1FF),
        (registers.REG_SATURATION_Q1_7, config.saturation_q1_7),
        (registers.REG_PENDING_VERSION, version),
    )
    for index, (address, value) in enumerate(writes):
        response = await axi_write(
            dut, address, value, aw_delay=(index & 1) * 2, w_delay=((index + 1) & 1) * 2
        )
        assert response == 0


@cocotb.test()
async def exact_bypass_random_backpressure_and_counters(dut) -> None:
    cocotb.start_soon(Clock(dut.aclk, 10, unit="ns").start())
    await reset_dut(dut)
    core_id, response = await axi_read(dut, registers.REG_CORE_ID)
    assert response == 0
    assert core_id == registers.CORE_ID

    _, first = make_frame(11)
    _, second = make_frame(22)
    source = first + second
    await transfer(dut, source, expected=source, seed=0x101)

    assert (await axi_read(dut, registers.REG_FRAME_COUNT))[0] == 2
    assert (await axi_read(dut, registers.REG_LINE_COUNT))[0] == 2 * HEIGHT
    assert (await axi_read(dut, registers.REG_PIXEL_COUNT))[0] == 2 * WIDTH * HEIGHT
    assert (await axi_read(dut, registers.REG_PROTOCOL_ERRORS))[0] == 0


@cocotb.test()
async def shadow_is_inactive_until_sof_commit_then_matches_fixed_model(dut) -> None:
    cocotb.start_soon(Clock(dut.aclk, 10, unit="ns").start())
    await reset_dut(dut)
    frame, source = make_frame(33)
    config = CompositeConfig(
        global_enable=True,
        global_bypass=False,
        fir_enable=True,
        luma_side=24,
        luma_center=208,
        chroma_side=64,
        chroma_center=128,
        delay_enable=True,
        chroma_delay=1,
        color_enable=True,
        luma_offset=0,
        saturation_q1_7=120,
    )
    await write_config(dut, config, 1)

    # Shadow writes alone must leave the active exact-bypass bank untouched.
    await transfer(dut, source, expected=source, seed=0x202)
    assert (await axi_read(dut, registers.REG_ACTIVE_VERSION))[0] == 0

    assert await axi_write(dut, registers.REG_COMMIT, 1) == 0
    expected_frame, _ = process_frame_fixed(frame, config)
    expected = output_beats(expected_frame)
    await transfer(dut, source, expected=expected, seed=0x203)
    assert (await axi_read(dut, registers.REG_ACTIVE_VERSION))[0] == 1
    assert (await axi_read(dut, registers.REG_COMMIT_COUNT))[0] == 1


@cocotb.test()
async def signed_chroma_delay_settings_match_oracle(dut) -> None:
    cocotb.start_soon(Clock(dut.aclk, 10, unit="ns").start())
    await reset_dut(dut)
    frame, source = make_frame(44)
    for version, setting in enumerate((-2, -1, 0, 1, 2), start=1):
        config = CompositeConfig(
            global_enable=True,
            global_bypass=False,
            delay_enable=True,
            chroma_delay=setting,
        )
        await write_config(dut, config, version)
        assert await axi_write(dut, registers.REG_COMMIT, 1) == 0
        expected_frame, _ = process_frame_fixed(frame, config)
        await transfer(
            dut,
            source,
            expected=output_beats(expected_frame),
            seed=0x300 + version,
            valid_probability=0.81,
            ready_probability=0.71,
        )
        assert (await axi_read(dut, registers.REG_ACTIVE_VERSION))[0] == version


@cocotb.test()
async def axi_lite_decoupling_byte_strobes_and_error_responses(dut) -> None:
    cocotb.start_soon(Clock(dut.aclk, 10, unit="ns").start())
    await reset_dut(dut)
    assert await axi_write(
        dut, registers.REG_PENDING_VERSION, 0xAABBCCDD, strobe=0x3, aw_delay=4, w_delay=0
    ) == 0
    assert (await axi_read(dut, registers.REG_PENDING_VERSION))[0] == 0x0000CCDD
    assert await axi_write(
        dut, registers.REG_PENDING_VERSION, 0x11223344, strobe=0xC, aw_delay=0, w_delay=4
    ) == 0
    assert (await axi_read(dut, registers.REG_PENDING_VERSION))[0] == 0x1122CCDD
    assert await axi_write(dut, registers.REG_CORE_ID, 0) == 2
    _, response = await axi_read(dut, registers.REG_CORE_ID + 1)
    assert response == 2


@cocotb.test()
async def reset_between_frames_drops_pipeline_and_restores_safe_defaults(dut) -> None:
    cocotb.start_soon(Clock(dut.aclk, 10, unit="ns").start())
    await reset_dut(dut)
    _, source = make_frame(55)
    await transfer(dut, source, expected=source, seed=0x401)
    await reset_dut(dut)
    assert int(dut.m_axis_tvalid.value) == 0
    assert (await axi_read(dut, registers.REG_PIXEL_COUNT))[0] == 0
    global_control = (await axi_read(dut, registers.REG_GLOBAL_CONTROL))[0]
    assert global_control == 0x3
    await transfer(dut, source, expected=source, seed=0x402)


@cocotb.test()
async def software_reset_clears_state_and_restores_exact_bypass(dut) -> None:
    cocotb.start_soon(Clock(dut.aclk, 10, unit="ns").start())
    await reset_dut(dut)
    _, source = make_frame(56)
    await transfer(dut, source, expected=source, seed=0x411)
    assert (await axi_read(dut, registers.REG_PIXEL_COUNT))[0] == len(source)
    assert await axi_write(
        dut, registers.REG_MODULE_ENABLE, registers.MODULE_ENABLE_FIR_MASK
    ) == 0
    assert await axi_write(
        dut, registers.REG_SOFT_RESET, registers.SOFT_RESET_REQUEST_MASK
    ) == 0
    await ClockCycles(dut.aclk, 2)
    assert int(dut.m_axis_tvalid.value) == 0
    assert (await axi_read(dut, registers.REG_PIXEL_COUNT))[0] == 0
    assert (await axi_read(dut, registers.REG_GLOBAL_CONTROL))[0] == 0x3
    assert (await axi_read(dut, registers.REG_MODULE_ENABLE))[0] == 0
    assert (await axi_read(dut, registers.REG_ACTIVE_VERSION))[0] == 0
    await transfer(dut, source, expected=source, seed=0x412)


@cocotb.test()
async def continuous_flow_has_seven_cycle_transaction_latency(dut) -> None:
    cocotb.start_soon(Clock(dut.aclk, 10, unit="ns").start())
    await reset_dut(dut)
    _, beats = make_frame(66)
    beats = beats[:10]
    dut.m_axis_tready.value = 1
    source_index = 0
    input_cycles: dict[int, int] = {}
    output_cycles: dict[int, int] = {}
    cycle = 0
    while len(output_cycles) < len(beats):
        await FallingEdge(dut.aclk)
        if source_index < len(beats):
            beat = beats[source_index]
            dut.s_axis_tdata.value = beat.data
            dut.s_axis_tuser.value = beat.user
            dut.s_axis_tlast.value = beat.last
            dut.s_axis_tvalid.value = 1
        else:
            dut.s_axis_tvalid.value = 0
            dut.s_axis_tuser.value = 0
            dut.s_axis_tlast.value = 0
        await Timer(1, unit="ns")
        input_transfer = int(dut.s_axis_tvalid.value) and int(dut.s_axis_tready.value)
        output_transfer = int(dut.m_axis_tvalid.value) and int(dut.m_axis_tready.value)
        if input_transfer:
            input_cycles[source_index] = cycle
        if output_transfer:
            output_index = len(output_cycles)
            assert int(dut.m_axis_tdata.value) == beats[output_index].data
            output_cycles[output_index] = cycle
        await RisingEdge(dut.aclk)
        if input_transfer:
            source_index += 1
        cycle += 1
        assert cycle < 40
    assert [output_cycles[index] - input_cycles[index] for index in range(len(beats))] == [7] * len(beats)


@cocotb.test()
async def isolated_conversion_fir_and_color_paths_match_oracle(dut) -> None:
    cocotb.start_soon(Clock(dut.aclk, 10, unit="ns").start())
    await reset_dut(dut)
    frame, source = make_frame(77)
    configurations = (
        CompositeConfig(global_enable=True, global_bypass=False),
        CompositeConfig(
            global_enable=True,
            global_bypass=False,
            fir_enable=True,
            luma_side=-16,
            luma_center=288,
            chroma_side=48,
            chroma_center=160,
        ),
        CompositeConfig(
            global_enable=True,
            global_bypass=False,
            color_enable=True,
            luma_offset=64,
            saturation_q1_7=220,
        ),
    )
    expected_saturations = 0
    for version, config in enumerate(configurations, start=1):
        await write_config(dut, config, version)
        assert await axi_write(dut, registers.REG_COMMIT, 1) == 0
        expected_frame, flags = process_frame_fixed(frame, config)
        expected_saturations += sum(sum(int(flag) for flag in line) for line in flags)
        await transfer(
            dut,
            source,
            expected=output_beats(expected_frame),
            seed=0x500 + version,
            valid_probability=0.69,
            ready_probability=0.58,
        )
    assert (await axi_read(dut, registers.REG_SATURATION_COUNT))[0] == expected_saturations
