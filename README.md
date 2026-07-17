# PYNQ Retro Video Processor

A real-time, low-latency HDMI video processor for the PYNQ-Z2 with a stackable RTL pipeline for composite-video, CRT, film, and VHS-inspired visual effects, plus embedded C control software and Python reference models.

The first milestone is deliberately narrower than the eventual visual-effects stack: it implements and verifies a streaming “composite anime” signal path made from RGB↔YCbCr conversion, independent horizontal luma/chroma filtering, signed chroma displacement, and basic luma/saturation controls. The clean path carries the original RGB pixel alongside processed data, so bypass is bit exact.

```text
laptop HDMI (unprotected 720p60)
        │
PYNQ HDMI input frontend                 ARM Cortex-A9
        │ AXI4-Stream Video                  │
        ▼                                    │ AXI4-Lite
┌────────────────────────────────────────────┴──────────────┐
│ coordinate/status → RGB→YCbCr → Y/C FIR → chroma delay   │
│                    → color controls → YCbCr→RGB → bypass  │
└───────────────────────────────────────────────────────────┘
        │ AXI4-Stream Video
        ▼
PYNQ HDMI output frontend → modern monitor
```

## Current status

This repository started empty. The Milestone 1 custom core is now implemented, simulation-verified, and synthesized out of context. It has a fixed seven-cycle latency and one-pixel-per-clock throughput after fill. Live HDMI integration and board results are not yet claimed. See [current status](docs/current_status.md) for the evidence matrix and [architecture](docs/architecture.md) for interfaces and latency.

Implemented in this release:

- Exact global bypass and per-stage arithmetic bypasses.
- Fixed-point RGB↔YCbCr, separate luma/chroma FIRs, signed chroma displacement, luma offset, and saturation control.
- AXI4-Lite shadow registers with atomic SOF commit, software reset, versioning, and status counters.
- Python floating/fixed models, 14 legal pattern classes, presets, mock/PYNQ/MMIO control APIs, and a tuning notebook.
- Host-testable C MMIO library and `retroctl` commands for status, reset, bypass, presets, parameters, commit, and monitoring.

| Verified result | Value | Scope |
|---|---:|---|
| Python tests | 50 passed | host |
| Cocotb tests | 8 passed | Verilator simulation with SVA |
| Pipeline latency | 7 cycles / ~0.094 µs | calculated and simulated at 74.25 MHz |
| Slice LUTs / registers | 1,111 / 972 | Vivado post-synthesis OOC |
| BRAM / DSP48E1 | 0 / 16 | Vivado post-synthesis OOC |
| WNS / TNS | +1.058 / 0.000 ns | synthesized, unplaced/unrouted OOC |
| Board results | none | integration not built |

## Quick start

The host-side gates use Python 3.10+, GNU Make, GCC, Verilator, and Cocotb. Icarus is available for exploratory runs but is not the default gate in this environment:

```bash
make generate
make test-python
make lint-python  # after installing requirements-dev.txt
make type-python  # after installing requirements-dev.txt
make test-c
make lint-rtl
make test-rtl
```

Generate legal synthetic before/after examples with:

```bash
make examples
```

Out-of-context synthesis is a separate, gated action:

```bash
make synth-ooc
```

It targets `xc7z020clg400-1` directly and does not prove full-overlay timing closure.

Board integration and cable/recovery expectations are documented in [PYNQ-Z2 bring-up](docs/pynq_z2_bringup.md). Deployment remains intentionally gated on a real matching `.bit`/`.hwh` pair.

## Controls and presets

`config/registers.yaml` is the register-map source of truth. Generated SystemVerilog, C, Python, and Markdown bindings are checked for freshness by `make check-generated`. Presets are data files under `config/presets/`; they do not select different hardware builds.

Example:

```yaml
name: composite_anime
effects:
  global: {enable: true, bypass: false}
  fir: {enable: true, luma_side: 24, luma_center: 208,
        chroma_side: 64, chroma_center: 128}
  chroma_delay: {enable: true, pixels: 1}
  color: {enable: true, luma_offset: 0, saturation_q1_7: 120}
```

## Repository map

- `config/`: register schema, named presets, and tool-version expectations.
- `docs/`: proposal, architecture, effect theory, verification, bring-up, roadmap, references, and live status.
- `python/retro_video/`: exploratory and bit-accurate models, pattern generation, analysis, presets, and hardware control.
- `rtl/`: AXI streaming datapath, control/status logic, color conversion, filters, and common packages.
- `tb/cocotb/`: randomized AXI backpressure and Python-versus-RTL tests.
- `sw/`: host-testable C MMIO library and `retroctl` foundation.
- `vivado/`: part-targeted out-of-context synthesis Tcl and future board integration notes.
- `scripts/`: generation, synthesis, and a validation-first board deployment entry point.
- `results/`: generated reports and examples; large/generated artifacts stay untracked.

## Honest limits

- No physical CRT or analog composite output is generated; output remains HDMI.
- No HDCP-protected source is supported or intended.
- The initial path has no full-frame buffer and performs causal horizontal processing only.
- Scanlines, ringing, noise, framing, OSD, VHS tracking faults, curvature, and temporal effects are planned after the composite signal path is correct.
- Vivado 2025.2 is installed on the development host, but no compatible local PYNQ base-overlay HDMI design or PYNQ-Z2 board file was found during the initial audit.

The project is MIT licensed; third-party board files, IP, and media retain their own licenses and are not vendored automatically.
