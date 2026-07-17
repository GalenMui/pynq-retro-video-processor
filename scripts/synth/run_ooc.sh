#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
result_dir="${repo_root}/results/synth_ooc"
mkdir -p "${result_dir}"

vivado -mode batch -notrace \
  -source "${repo_root}/vivado/tcl/synth_ooc.tcl" \
  -log "${result_dir}/vivado.log" \
  -journal "${result_dir}/vivado.jou"

PYTHONPATH="${repo_root}/python" python3 "${repo_root}/scripts/synth/summarize_ooc.py"
