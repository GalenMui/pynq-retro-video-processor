# Project proposal

## Summary

`pynq-retro-video-processor` is a reusable, real-time HDMI effects pipeline for the Digilent PYNQ-Z2. A laptop supplies unprotected 1280×720 at 60 Hz video, programmable logic applies independently bypassable visual models, and the result leaves through HDMI for a modern monitor. ARM-side C and Python software configure one fixed-order pipeline through AXI4-Lite.

The project models selected source, signal/recording, and display characteristics; it does not claim exhaustive emulation of a CRT, NTSC decoder, film transfer, or VHS deck. No analog output, physical CRT drive, or HDCP workflow is in scope.

## Engineering objective

The finished core must sustain one 24-bit RGB pixel per clock after fill, preserve AXI4-Stream Video metadata and backpressure, and avoid mandatory full-frame DDR buffering. Every included effect has a transparent bypass, runtime parameters, a documented latency/resource cost, a fixed-point reference, and independent plus stacked verification. Software presets are register configurations, not different bitstreams.

The initial board target is the Zynq-7020 (`xc7z020clg400-1`) on PYNQ-Z2. The desired active mode is 1280×720 at 60 frames/s. A conventional 720p60 frontend uses a 74.25 MHz pixel timing domain; because AXI4-Stream Video carries active pixels rather than blanking, the custom pipeline must tolerate legal gaps while still accepting one transfer each cycle during active runs.

## Scope boundaries

### Milestone 1: Composite Anime vertical slice

- Generated AXI4-Lite register map with C, Python, SystemVerilog, and Markdown views.
- Five-logical-stage, seven-cycle elastic AXI4-Stream datapath with exact RGB bypass.
- Fixed-point RGB↔YCbCr conversion.
- Independent symmetric three-tap horizontal luma and chroma FIR settings.
- Signed conceptual chroma displacement from −2 through +2 pixels using causal delays.
- Luma offset and chroma saturation scaling.
- Shadow configuration and atomic activation at the next input start-of-frame.
- Frame, line, pixel, protocol-error, saturation, and commit counters.
- Python exploratory and RTL-equivalent models, legal synthetic patterns, image metrics, randomized Cocotb tests, and host C/Python control tests.
- Out-of-context synthesis only after all cheap checks pass.

Scanlines are intentionally excluded until this signal-processing slice matches its fixed-point oracle.

### Later milestones

Milestone 2 adds luma ringing, brightness-dependent scanlines, deterministic noise, framing/overscan, OSD, and the integrated live HDMI overlay. Milestone 3 may add bounded line jitter, tracking bands, convergence, lightweight masks, bloom/halation approximations, and selected film artifacts.

Geometric warping, scaling, previous-frame effects, persistence, cadence manipulation, accurate interlacing, and full NTSC/VHS simulation remain outside the low-latency stream. They require an explicit future VDMA/DDR architecture and bandwidth analysis.

## Initial audit and integration decision

The repository was empty at the start of work on 2026-07-16. The host has Vivado 2025.2, XSim/XVLog, Verilator 5.051, Icarus 14.0, Yosys 0.66, Cocotb 2.1 development, Python 3.10, Make 4.3, and GCC 11.4. It does not have a PYNQ runtime package, PYNQ-Z2 board definition, or ARM cross-compiler. Cocotb is bundled with a separate Python 3.11 that lacks NumPy.

The official PYNQ-Z2 base design exposes a useful HDMI path built around Digilent `dvi2rgb`/`rgb2dvi`, AMD Video In/Out AXI4-Stream bridges, video timing control, and PYNQ HLS packing/conversion blocks. That design and its exact IP repositories are not installed locally, and its release/tool compatibility cannot be assumed under Vivado 2025.2. Therefore this milestone targets the FPGA part directly for custom-RTL simulation and out-of-context synthesis. Full integration will start from a pinned official PYNQ release and adapt a copy of its working HDMI hierarchy; it will not reimplement TMDS.

## Deliverables and evidence

Implemented work is evidence-backed by source plus passing commands in [verification](verification.md). Synthesis metrics are accepted only from retained Vivado reports. Board status requires raw console logs, `.bit`/`.hwh` provenance, timing/utilization reports, photos or legal captures where useful, and an explicit test procedure. Planned or blocked work is never represented as measured.

## Acceptance criteria

Milestone 1 is complete when a reviewer can:

1. Regenerate all register bindings and prove they are fresh.
2. Generate legal test patterns and a composite-anime before/after example.
3. Run Python, C, RTL lint, and Cocotb gates without unexplained failures.
4. Observe exact bypass under randomized source/sink stalls.
5. Compare processed RTL pixels exactly with the pure-Python fixed-point model.
6. Verify configuration changes occur only on a legal SOF boundary.
7. Inspect a real OOC utilization/timing report, or see synthesis clearly marked blocked with the reason.

Live HDMI and board acceptance are separate criteria and are not required to call the custom core verified in simulation.
