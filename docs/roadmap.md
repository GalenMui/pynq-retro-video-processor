# Roadmap and build gates

The gates are evidence barriers. A later gate cannot turn an earlier failure into an “expected” result.

## Gate A — repository and environment

- [x] Empty-repository audit completed.
- [x] Host tools and missing PYNQ dependencies recorded.
- [x] Fixed-order architecture selected.
- [x] Register schema and top-level build entry points established.
- [x] Generated views pass freshness checking.

## Gate B — software models

- [x] Floating exploratory conversion/filter/delay/color path.
- [x] Pure-Python fixed-point oracle with RTL operator ordering.
- [x] Legal synthetic patterns.
- [x] Composite-anime before/after output and numeric metrics.
- [x] Unit tests for boundaries, coefficients, delay, and presets.

## Gate C — streaming infrastructure

- [x] AXI4-Stream top with seven cycles of elastic latency compiles.
- [x] Exact bypass survives randomized valid/ready stalls.
- [x] SOF/EOL remain aligned with pixels.
- [x] Reset behavior is deterministic.
- [x] AXI4-Lite shadow registers and status reads pass simulation.
- [x] Frame-boundary drain/commit is verified.

## Gate D — first effect path

- [x] Fixed RGB↔YCbCr matches Python vectors.
- [x] Separate Y/C FIR impulse, step, constant, alternating, and boundary tests pass.
- [x] Every signed chroma delay matches the oracle.
- [x] Color controls and saturation flags match.
- [x] Stacked `composite_anime` output matches exactly.

## Gate E — Tier 1 stack (Milestone 2)

- [ ] Restrained luma ringing.
- [ ] Brightness-dependent scanlines.
- [ ] Deterministic/free-running bounded noise.
- [ ] Framing and overscan mask.
- [ ] Clean post-effect OSD.
- [ ] Extended preset and randomized-stack tests.

## Gate F — custom RTL synthesis smoke

- [x] All Gates A–D cheap checks pass.
- [x] Vivado OOC synthesis targets `xc7z020clg400-1` at 74.25 MHz.
- [x] LUT/FF/BRAM/DSP and inferred memory reports retained.
- [x] Timing summary and every critical warning reviewed.

OOC timing is not board or full-overlay closure.

## Gate G — integrated implementation

- [ ] Pin a compatible official PYNQ release and Vivado/IP set.
- [ ] Recreate its working HDMI input/output hierarchy.
- [ ] Insert normalized 24-bit stream core and AXI4-Lite control.
- [ ] Validate addresses, clocks, reset, and `.hwh` metadata.
- [ ] Run implementation once preceding checks are clean.
- [ ] Retain timing/utilization/DRC/critical-warning reports and package `.bit`/`.hwh`.

## Gate H — board bring-up

- [ ] Load overlay and establish 720p60 input/output lock.
- [ ] Verify clean pass-through, global bypass, then one stage at a time.
- [ ] Load and atomically commit presets from Python and `retroctl`.
- [ ] Observe zero protocol errors during a defined stability run.
- [ ] Retain raw status/console logs and document recovery behavior.

## Later candidates

Tier 2 candidates are per-line jitter, moving tracking band, convergence offsets, bounded bloom/halation, lightweight phosphor mask, composite-interference approximation, temporally coherent film grain, sparse dust, and short horizontal ghosting. Each needs an effect-specific model, budget, bypass, and test plan before RTL.

Tier 3 begins only with a separate DDR/VDMA architecture proposal: curvature/warp, scaling, frame blending, trails, persistence, gate weave, full dropout simulation, frame roll, cadence, interlacing, and previous-frame shader passes.
