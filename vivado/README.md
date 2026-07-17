# Vivado flows

`tcl/synth_ooc.tcl` is the only Milestone 1 Vivado flow. It reads custom SystemVerilog, targets `xc7z020clg400-1`, applies a 74.25 MHz clock, and writes evidence under `results/synth_ooc/`. The current post-synthesis result is +1.058 ns WNS with 1,111 LUTs, 972 registers, 16 DSP48E1s, and no BRAM. It neither creates a Zynq block design nor claims placed/routed or board timing closure.

Full overlay work is deferred until a PYNQ release and matching Digilent/AMD video IP repositories are pinned. The future Tcl flow must create the project, set part/board, source or reconstruct the official HDMI input/output hierarchy, insert the custom AXI stream core and PS AXI4-Lite path, assign addresses, validate the design, generate wrappers, run synthesis/implementation once gated, export `.bit`/`.hwh`, and retain DRC/timing/utilization reports.

Do not add generated `.xpr`, `.runs`, `.cache`, `.gen`, `.srcs`, `.Xil`, bitstreams, or proprietary copied IP to source control.
