SIM ?= verilator
TOPLEVEL_LANG := verilog
TOPLEVEL := retro_video_axis_top
COCOTB_TEST_MODULES := test_retro_video
PYTHON_BIN := $(shell cocotb-config --python-bin)
export PYTHONPATH := $(abspath ../../python):$(PYTHONPATH)

ROOT := $(abspath ../..)
VERILOG_SOURCES := \
	$(ROOT)/rtl/include/retro_video_regs_pkg.sv \
	$(ROOT)/rtl/common/retro_video_math_pkg.sv \
	$(ROOT)/rtl/axis/video_xy_tracker.sv \
	$(ROOT)/rtl/color/rgb_to_ycbcr.sv \
	$(ROOT)/rtl/filters/video_fir_horizontal.sv \
	$(ROOT)/rtl/effects/video_chroma_delay.sv \
	$(ROOT)/rtl/color/video_color_controls.sv \
	$(ROOT)/rtl/color/ycbcr_to_rgb.sv \
	$(ROOT)/rtl/control/retro_video_csr.sv \
	$(ROOT)/rtl/top/retro_video_axis_top.sv \
	$(ROOT)/tb/assertions/axis_video_protocol_sva.sv

COMPILE_ARGS += -I$(ROOT)/rtl/include -I$(ROOT)/rtl/common
ifeq ($(SIM),verilator)
COMPILE_ARGS += -GEXPECTED_WIDTH=16 -GEXPECTED_HEIGHT=4 -DRETRO_ENABLE_SVA
else
COMPILE_ARGS += -Pretro_video_axis_top.EXPECTED_WIDTH=16
COMPILE_ARGS += -Pretro_video_axis_top.EXPECTED_HEIGHT=4
endif

include $(shell cocotb-config --makefiles)/Makefile.sim
