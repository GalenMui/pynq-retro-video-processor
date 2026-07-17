# Current status

Status is reconciled from source, command output, and retained reports. “Implemented” means source exists; “simulated/host-tested” means an automated test passed; synthesis and board columns require their own evidence.

Last reconciled: 2026-07-17 after Milestone 1 verification and custom-RTL OOC synthesis.

| Component | Implemented | Simulated / host-tested | Synthesized | Board-tested | Notes |
|---|---|---|---|---|---|
| Repository/build scaffold | yes | yes | n/a | n/a | `make check` is the cheap aggregate gate |
| Register schema/generator | yes | yes | n/a | no | YAML generates fresh SV, C, Python, and Markdown views |
| Four named presets | yes | yes | n/a | no | software data; unsupported later effects are not encoded |
| Floating and fixed-point models | yes | yes | n/a | n/a | fixed model is the RTL oracle |
| Synthetic pattern/example generation | yes | yes | n/a | n/a | 14 pattern classes plus before/fixed/float/difference outputs |
| Python control library/CLI | yes | yes | n/a | no | mock, bounded `/dev/mem`, and lazy PYNQ backends |
| C `retroctl` and MMIO library | yes | yes | n/a | no | strict host build and mock/file-backed tests; no ARM build yet |
| Exact AXI stream bypass | yes | yes | yes | no | randomized `TVALID`/`TREADY`, stable stalls, SOF/EOL alignment |
| RGB↔YCbCr conversion | yes | yes | yes | no | exact fixed-point comparison; original RGB sidecar preserves bypass |
| Separate Y/C horizontal FIR | yes | yes | yes | no | signed Q2.8 taps, line replication, 9 DSP48s in OOC synthesis |
| Signed chroma delay | yes | yes | yes | no | every setting −2…+2 checked against the oracle |
| Luma offset/saturation controls | yes | yes | yes | no | clipping and saturation counter checked |
| AXI4-Lite CSR and frame-safe commit | yes | yes | yes | no | decoupled channels, strobes, errors, drain-at-SOF commit |
| Software reset | yes | yes | yes | no | write-only command clears datapath/status and restores exact bypass defaults |
| Coordinate/status counters | yes | yes | yes | no | geometry/error/frame/line/pixel/saturation/commit counters |
| Bound protocol assertions | yes | yes | n/a | no | enabled in default Verilator Cocotb run |
| Custom-RTL OOC synthesis | yes | n/a | yes | no | positive post-synthesis estimate at 74.25 MHz; details below |
| Scanlines/ringing/noise/framing/OSD | no | no | no | no | deliberately deferred to Milestone 2 |
| Integrated PYNQ HDMI overlay | no | no | no | no | blocked on pinned compatible PYNQ sources/IP and board files |

## Verified OOC synthesis snapshot

Vivado 2025.2 synthesized `retro_video_axis_top` for `xc7z020clg400-1` with a 13.468 ns constraint. This is an unplaced, unrouted custom-core result, not full-overlay or board timing closure.

| Metric | Result |
|---|---:|
| Pipeline throughput | 1 pixel/clock after fill |
| Deterministic no-stall latency | 7 cycles / approximately 0.094 µs at 74.25 MHz |
| Slice LUTs | 1,111 |
| Slice registers | 972 |
| BRAM tiles | 0 |
| DSP48E1 | 16 |
| WNS / TNS | +1.058 ns / 0.000 ns |
| Vivado critical warnings / errors | 0 / 0 |
| Methodology findings | 0 |

The OOC DRC report contains 45 warnings: 44 recommendations to add more DSP input/output pipelining and one expected `ZPS7-1` warning because a part-targeted OOC design omits the PS7 block. These are retained and must be reconsidered during integrated placement/implementation.

## Environment truth

| Tool | Detected version / state |
|---|---|
| Vivado / XSim / XVLog | 2025.2 |
| Verilator | 5.051 development build |
| Icarus Verilog | 14.0 development build |
| Yosys | 0.66 development build |
| Cocotb | 2.1.0 development build under bundled Python 3.11 |
| System Python | 3.10.12; NumPy 2.2.6, Pillow 9.0.1, Pytest 9.1.1, PyYAML 6.0.3 |
| Make / GCC | 4.3 / 11.4.0 |
| Ruff / Mypy | not detected; targets provided but not counted as passing |
| ARM cross compiler | not detected |
| PYNQ host package/runtime | not detected |
| PYNQ-Z2 Vivado board file | not detected |
| Physical board access | not established by this task |

Cocotb’s bundled interpreter does not contain NumPy, so RTL tests import the dependency-free fixed-point core. The default RTL simulator is Verilator. An exploratory Icarus run passed its executed tests but its bundled Cocotb integration crashed during teardown; it is not counted as a clean gate.

## Claims explicitly not made

No full implementation, bitstream, `.hwh`, live-HDMI, board control, visual capture, maximum-frequency, or long-duration stability result exists. Generated examples and OOC reports under `results/` are reproducible evidence but remain ignored build products.
