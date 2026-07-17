# References and provenance

Links were checked during the 2026-07-16/17 environment and architecture audit. Moving documentation and repository branches must be pinned before board integration. No external shader or RTL source has been copied into this project.

## FPGA, AXI, and video architecture

1. AMD, [AXI4-Stream Video IP and System Design Guide (UG934)](https://docs.amd.com/r/en-US/ug934_axi_videoIP/AXI4-Stream-Signaling-Interface). Normative interpretation of active-video transfers, `TUSER` as start-of-frame, and `TLAST` as end-of-line.
2. AMD, [Video In to AXI4-Stream Product Guide (PG043)](https://docs.amd.com/r/en-US/pg043_v_vid_in_axi4s/Overview). Frontend bridge behavior and video timing relationship.
3. AMD, [Zynq-7000 SoC Data Sheet: Overview (DS190)](https://www.amd.com/content/dam/xilinx/support/documents/data_sheets/ds190-Zynq-7000-Overview.pdf). XC7Z020 programmable-logic and DSP context.
4. AMD, [Zynq-7000 SoC Technical Reference Manual (UG585), DSP slice](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Digital-Signal-Processing-DSP-Slice). DSP48E1 multiplier/pre-adder capabilities relevant to symmetric FIR implementation.
5. Xilinx, [PYNQ repository](https://github.com/Xilinx/PYNQ). Official BSD-3-Clause PYNQ source and board overlays.
6. Xilinx, [PYNQ-Z2 base overlay directory](https://github.com/Xilinx/PYNQ/tree/master/boards/Pynq-Z2/base) and [generated base Tcl](https://github.com/Xilinx/PYNQ/blob/master/boards/Pynq-Z2/base/base.tcl). Audit source for the `dvi2rgb`, `v_vid_in_axi4s`, VTC, packing/conversion, output bridge, and `rgb2dvi` topology. `master` is suitable for discovery only; integration must pin a release/commit and respect the BSD-3-Clause repository license plus licenses of bundled Digilent IP.
7. Digilent, [PYNQ-Z2 reference manual](https://digilent.com/reference/programmable-logic/pynq-z2/reference-manual). Board connectors, clocks, Zynq part, and HDMI port context. Confirm the current official download and revision during board bring-up.
8. Digilent, [Vivado board files repository](https://github.com/Digilent/vivado-boards). Candidate source for a PYNQ-Z2 board definition; license and Vivado compatibility must be reviewed before vendoring or installing.

## Color and signal models

9. ITU-R, [Recommendation BT.601](https://www.itu.int/rec/R-REC-BT.601/). Basis for familiar luma/chroma weighting. This project uses documented integer full-range approximations and does not claim that its internal coding is a broadcast BT.601 interface.
10. Charles Poynton, [Frequently Asked Questions about Color](https://poynton.ca/PDFs/ColorFAQ.pdf). Background on luma versus luminance, nonlinear component video, and matrix conventions.
11. Keith Jack, *Video Demystified*, multiple editions. Background reference for composite bandwidth, component delay, ringing, and video timing. No text or code is reproduced.

## CRT, film, and VHS effect research plan

The later display/source effects need sources specific enough to prevent folklore-driven implementation. Before those modules are accepted, add primary or technically authoritative references covering beam-current/spot-size behavior, phosphor or aperture structures, blooming/high-voltage behavior, tape time-base errors, head switching, dropout statistics, film-grain temporal behavior, and optical halation. Shader screenshots and unlabeled social-media comparisons are not sufficient engineering references. Any adapted implementation must have an explicitly compatible license recorded in `third_party/README.md`.

## Media policy

Committed images are generated patterns or project-authored diagrams. Users may evaluate local animation, anime screenshots, and short clips they are authorized to use, but those files and derived frame dumps remain ignored and must not be redistributed through this repository.
