# Verification

## Reproducible commands and observed results

The following results were obtained on 2026-07-17. `make check` excludes synthesis by design.

| Command | Observed result |
|---|---|
| `make check-generated` | four register artifacts and one generated C preset artifact fresh |
| `make test-python` | 50 passed |
| `make test-c` | strict C11 build passed; mock/file MMIO tests and four CLI smoke commands passed |
| `make lint-rtl` | Verilator fatal-warning lint passed |
| `make test-rtl` | 8/8 Cocotb tests passed with Verilator and bound SVA |
| `make check` | all cheap gates above passed |
| `make examples` | 20 legal synthetic PNG/JSON outputs generated |
| `./scripts/synth/run_ooc.sh` | Vivado OOC synthesis completed; +1.058 ns WNS, zero critical warnings/errors |

`make lint-python` and `make type-python` are defined using Ruff and Mypy from `requirements-dev.txt`. Neither executable/module was installed on the audited host, so those two checks were not run and are not silently counted by `make check`.

The final synthesis report corresponds to the exact RTL revision described here. An exploratory Icarus/Cocotb run was not accepted as a clean gate because the bundled integration crashed during teardown after its executed tests passed; Verilator is the documented default.

## Python coverage

- Known RGB vectors, clipping boundaries, and deterministic randomized round trips.
- FIR constant, impulse/step, alternating, negative sharpening, short-line, and line-isolation cases.
- Every chroma-delay setting and colored vertical edges.
- Color-control unity, desaturation, luma offset, and clipping.
- Floating/fixed model shape and comparison bounds.
- Four preset files, overrides, validation failures, register generation, and mock commit semantics.
- Fourteen generated pattern classes: bars, ramps, one-pixel checkerboard, impulse, saturated edges, flat fields, line art, horizontal/vertical chirps, subtitle/text, brightness/scanline stimulus, and combined diagnostic art.
- Per-channel maximum/mean absolute error and exact-match percentage.

## Cocotb and assertion coverage

The source randomizes `TVALID`; the monitor randomizes `TREADY`. Scoreboards compare accepted transactions rather than wall-clock cycles.

- Exact RGB bypass, no loss/duplication/reordering, and metadata alignment under backpressure.
- Output payload/sideband stability while stalled; invalid SOF/EOL sidebands are zero.
- Deterministic reset between frames.
- Software reset clears held pixels/counters/configuration and restores exact bypass defaults.
- AXI4-Lite independent address/data ordering, byte strobes, response stability, and error responses.
- Shadow writes remain inactive until pending SOF is stalled, the old pipeline drains, and one new version activates.
- RGB↔YCbCr, isolated FIR/color paths, every signed chroma delay, and the stacked composite path match the dependency-free Python fixed-point oracle exactly.
- Continuous ready/valid flow has a measured seven-transfer-cycle latency and one beat/cycle throughput after fill.
- Saturation and geometry/status counters match expected accepted transactions.

`axis_video_protocol_sva` is bound to the top-level output in the default Verilator build. It asserts stable `{tdata,tuser,tlast}` and retained valid while stalled, and prohibits SOF/EOL sidebands when valid is low. Cocotb duplicates the important checks for simulator-independent scoreboarding.

## Image regression

`make examples` writes generated source, fixed output, floating output, comparison sheet, amplified difference image, pattern suite, and JSON metrics under ignored `results/examples/`. For the current 320×180 `composite_anime` example, fixed versus floating maximum absolute channel error is 3, mean absolute error is approximately 0.315, and exact component match is approximately 72.17%. This measures model quantization agreement, not subjective quality.

## Synthesis evidence

The OOC Tcl reads only custom RTL, targets `xc7z020clg400-1`, uses a 13.468 ns clock period, and models 0.0/0.5 ns min/max synchronous port delays. Retained `results/synth_ooc/` reports show 1,111 slice LUTs, 972 slice registers, no BRAM, 16 DSP48E1s, +1.058 ns WNS, and 0.000 ns TNS. `check_timing` has no unconstrained endpoints; methodology has zero findings; Vivado reports no critical warnings or errors.

The DRC report retains 44 DSP-pipelining recommendations plus the expected PS7-missing warning for a part-targeted OOC top. No placement, routing, PS, HDMI IP, board I/O, clock-domain integration, maximum frequency, bitstream, or board timing is represented by these figures.
