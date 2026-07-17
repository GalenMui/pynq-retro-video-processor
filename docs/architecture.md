# Architecture

## Partition and fixed processing order

The ARM processing system owns policy: presets, validation, status presentation, and atomic configuration requests. Programmable logic owns every per-pixel operation and status event. The first implementation uses one fixed path with bypasses rather than a runtime crossbar:

```text
HDMI input frontend (planned integration)
        │ 24-bit RGB AXI4-Stream Video
        ▼
coordinate/status tracker
        │
RGB → full-range YCbCr          logical stage 1 (2 cycles)
        │
independent causal Y/Cb/Cr FIR  logical stage 2 (1 cycle)
        │
signed causal chroma delay      logical stage 3 (1 cycle)
        │
luma offset / chroma scale      logical stage 4 (1 cycle)
        │
YCbCr → RGB + saturation flag   logical stage 5 (2 cycles)
        │
exact-original / processed select
        ▼
HDMI output frontend (planned integration)
```

Framing, ringing, noise, scanlines, future bloom/convergence/mask insertion points, and clean OSD follow in later milestones in the documented order. Arbitrary reordering is not planned for the first overlay.

## External stream contract

The custom top accepts and produces one pixel per AXI4-Stream beat:

- `tdata[23:16]`: red
- `tdata[15:8]`: green
- `tdata[7:0]`: blue
- `tuser[0]`: first active pixel of a frame
- `tlast`: last active pixel of a line
- transfer: `tvalid && tready`

No state advances without a transfer. Each elastic stage holds data, `tuser`, `tlast`, and any private sidecar stable while stalled. Backpressure propagates from output to input. Reset drops all held valid state, clears horizontal histories/counters, restores shadow and active controls to exact bypass, and produces no output until a post-reset input is accepted.

The write-only `SOFT_RESET.REQUEST` command generates one synchronous core-reset cycle while the AXI4-Lite slave remains alive to return its write response. Video ready/valid and sidebands are suppressed during that cycle; datapath histories, traffic counters, active/shadow controls, pending commits, versions, and commit count return to bypass-safe reset values.

The public width is a Milestone 1 choice, not an assumption about every PYNQ overlay. If the selected official HDMI hierarchy packs 32-bit pixels, a byte-lane adapter belongs outside this core and must have its own packing tests.

## Bit-exact bypass

RGB↔YCbCr is quantized and therefore cannot be the clean bypass. Stage 1 creates a 48-bit internal payload:

```text
{original RGB[23:0], processed YCbCr[23:0]}
```

Every stage carries the original pixel with identical metadata and elastic latency. The output chooses this sidecar whenever global enable is zero or global bypass is one. Thus even a fully occupied, stalled pipeline can switch only through a frame-safe commit and still return the original bits exactly. Per-stage disable selects an arithmetic identity at that stage while retaining its register and latency.

## Elastic latency

Each arithmetic module is elastic and register-valid. Both color conversions have two entries so their multiply/add networks are split from final clipping. With continuous valid/ready, the first output transfer occurs seven clock cycles after its input transfer and thereafter throughput is one pixel per clock.

| Stage | Nominal cycles | Stateful horizontal history | Disabled behavior |
|---|---:|---|---|
| RGB to YCbCr | 2 | no | conversion still runs; original sidecar makes global bypass exact |
| Y/C FIR | 1 | two samples/channel | current YCbCr |
| Chroma delay | 1 | four samples/channel | current YCbCr |
| Color controls | 1 | no | current YCbCr |
| YCbCr to RGB | 2 | no | conversion still runs |
| **Total** | **7** | line-local only | **same latency** |

At 74.25 MHz, seven cycles are approximately 0.094 µs. This is a design calculation, not a measured board result. Backpressure increases wall-clock residence time while preserving transfer ordering; it does not change the number of accepted upstream pixels represented by each output.

## Horizontal filter and boundaries

For channel sample `x[n]`, enabled FIR output is:

```text
sat8((side × x[n] + center × x[n−1] + side × x[n−2] + 128) >>> 8)
```

Luma has its own Q2.8 coefficients; Cb and Cr share a second pair. Coefficients are signed 10-bit. Presets normally keep `2×side + center = 256` for unit DC gain, but restrained sharpening may use negative side taps. The first accepted pixel of each line replicates into both history slots, preventing line-to-line contamination. Disabled output is the current sample, not a delayed coefficient special case.

This is a causal realization. Its nominal kernel center is one pixel behind current metadata when enabled. The model and tests preserve that phase explicitly rather than pretending to implement an acausal centered neighborhood.

## Signed chroma displacement

A negative visual delay is implemented causally by delaying every channel by a common two pixels. When enabled:

- luma selects history tap 2;
- Cb and Cr select tap `2 + signed_setting`;
- the setting range is −2 through +2.

Positive settings therefore make chroma lag luma; negative settings make it lead relative to delayed luma. Four old samples are sufficient. Histories replicate at start-of-line. The stage is transparent when disabled, so the common delay is incurred only when requested.

## Frame-safe configuration

AXI4-Lite writes update one shadow bank. Writing `COMMIT.REQUEST` queues activation and records the software-selected pending version. At the next asserted input SOF:

1. The top withholds ready from that SOF and presents no new pixel to stage 1.
2. Existing elastic stages drain normally into the ready sink.
3. Once the pipeline is empty, CSR active registers copy from shadow, `ACTIVE_VERSION` changes, and the commit counter increments.
4. On the following cycle, the still-held SOF is accepted using only the new active bank.

The maximum intentional boundary bubble is the occupied pipeline depth plus one activation cycle. This avoids carrying a very wide per-pixel configuration sideband and guarantees no tail pixels from the prior frame see new coefficients. If the downstream remains stalled, commit waits safely. Immediate mode is intentionally absent from Milestone 1.

## AXI4-Lite behavior

The initial CSR slave supports one outstanding transaction. It captures write address and write data independently, applies byte strobes when both are present, responds `OKAY`, and keeps `BVALID` until accepted. Reads return one aligned 32-bit register and retain `RDATA/RRESP/RVALID` while stalled. Unknown or unaligned addresses return `SLVERR`; read-only writes are ignored with `SLVERR`. All AXI4-Lite and video signals share `aclk` in the custom top. A future block design may insert a supported AXI clock converter between PS control and the video domain.

## Coordinates and status

`video_xy_tracker` advances only on accepted input beats. SOF establishes coordinate `(0,0)`; EOL moves to the next row. Configured width/height checks detect misplaced EOL or an unexpected SOF. Counters are saturating 32-bit where practical so an overflow cannot masquerade as zero. Saturation events count processed output transfers whose RGB conversion clipped at least one channel, even if the original sidecar is selected; software can distinguish this diagnostic from visible clipping through bypass status.

## Clock/reset and HDMI plan

The intended video core clock is the AXI4-Stream processing clock supplied by the selected official PYNQ video hierarchy, with synchronous active-low reset deassertion in that domain. For 720p60 and one pixel per clock, 74.25 MHz is the conservative timing target. HDMI receive clock recovery, EDID/HPD, timing detection, AXI video conversion, output timing, and TMDS generation remain responsibilities of the proven frontend/backend.

The official PYNQ-Z2 base Tcl currently describes a Digilent `dvi2rgb` receiver, `v_vid_in_axi4s`, VTC, color conversion/packing, and an output path using the matching video bridge and `rgb2dvi`. Integration must pin a PYNQ release, obtain its IP repositories, inspect its actual AXI packing and clocks, then insert `retro_video_axis_top` between normalized 24-bit streams. Vivado 2025.2 IP upgrade results must be reviewed rather than assumed compatible.

## Future DDR boundary

No Milestone 1 module accesses DDR. Effects needing arbitrary `(x,y)` remapping, a previous frame, scaling, frame blending, temporal persistence, or cadence conversion sit beyond a future VDMA boundary. That boundary requires an explicit bandwidth/latency budget and is not allowed to silently enter the low-latency path.

## Module contracts

| Module | Purpose | Reset/bypass | Verification focus | Resource expectation |
|---|---|---|---|---|
| `retro_video_axis_top` | datapath, commit drain, CSR integration | exact RGB bypass | randomized full-path stalls and commit | control/mux plus stages |
| `retro_video_csr` | AXI4-Lite shadow/active state | safe defaults | decoupled reads/writes, errors, commit | FF/LUT only |
| `video_xy_tracker` | coordinate and traffic counters | clears state | SOF/EOL geometry under stalls | counters |
| `rgb_to_ycbcr` | fixed matrix and sidecar | empty stage | known/random vectors | 7 DSP48s and 109 LUTs in current OOC report |
| `video_fir_horizontal` | separate Y and C filters | clears histories | impulse/step/line boundaries | 9 DSP48s and 76 LUTs in current OOC report |
| `video_chroma_delay` | ±2 relative chroma offset | clears histories | edges and no line contamination | registers/SRL candidates |
| `video_color_controls` | luma offset/saturation | arithmetic identity | clipping and signed offset | two multipliers/adders |
| `ycbcr_to_rgb` | inverse matrix, clipping flag | empty stage | round trip and boundaries | multipliers/adders |

The hierarchical figures above are post-synthesis estimates for the custom core only. Full-overlay placement and routing can change utilization and timing.
