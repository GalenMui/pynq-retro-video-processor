PYTHON ?= python3
VERILATOR ?= verilator

.PHONY: help generate check-generated examples test-python lint-python type-python test-c lint-rtl test-rtl check synth-ooc clean

help:
	@sed -n 's/^## //p' $(MAKEFILE_LIST)

## Generate register bindings and documentation.
generate:
	$(PYTHON) scripts/generate_registers.py
	PYTHONPATH=python $(PYTHON) scripts/generate_presets.py

## Fail if generated register artifacts are stale.
check-generated:
	$(PYTHON) scripts/generate_registers.py --check
	PYTHONPATH=python $(PYTHON) scripts/generate_presets.py --check

## Generate legal synthetic before/after PNG examples and metrics.
examples:
	PYTHONPATH=python $(PYTHON) python/scripts/generate_examples.py

## Run host-side Python unit tests.
test-python: check-generated
	PYTHONPATH=python $(PYTHON) -m pytest -q tests/python

## Check Python formatting/imports/lint after installing requirements-dev.txt.
lint-python:
	$(PYTHON) -m ruff format --check python tests scripts
	$(PYTHON) -m ruff check python tests scripts

## Run practical Python type checks after installing requirements-dev.txt.
type-python:
	PYTHONPATH=python $(PYTHON) -m mypy python/retro_video

## Build and run host-side C tests with strict warnings.
test-c: check-generated
	$(MAKE) -C sw test

## Lint synthesizable RTL with Verilator.
lint-rtl: check-generated
	$(VERILATOR) --lint-only --timing -Wall -Wno-DECLFILENAME --top-module retro_video_axis_top \
		-Irtl/include -Irtl/common \
		rtl/include/retro_video_regs_pkg.sv \
		rtl/common/retro_video_math_pkg.sv \
		rtl/axis/axis_video_register.sv \
		rtl/axis/video_xy_tracker.sv \
		rtl/color/rgb_to_ycbcr.sv \
		rtl/filters/video_fir_horizontal.sv \
		rtl/effects/video_chroma_delay.sv \
		rtl/color/video_color_controls.sv \
		rtl/color/ycbcr_to_rgb.sv \
		rtl/control/retro_video_csr.sv \
		rtl/top/retro_video_axis_top.sv

## Run Cocotb streaming, backpressure, bypass, commit, and reference tests.
test-rtl: check-generated
	$(MAKE) -C tb/cocotb

## Run all cheap verification gates; synthesis is intentionally excluded.
check: test-python test-c lint-rtl test-rtl

## Run gated Vivado out-of-context synthesis for the custom RTL only.
synth-ooc: check
	scripts/synth/run_ooc.sh

## Remove generated build products (source-generated register bindings remain).
clean:
	$(MAKE) -C sw clean
	$(MAKE) -C tb/cocotb clean
	rm -rf build .pytest_cache
