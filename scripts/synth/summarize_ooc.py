#!/usr/bin/env python3
"""Extract a small truthful JSON summary from retained Vivado OOC reports."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "results" / "synth_ooc"


def table_value(text: str, labels: tuple[str, ...]) -> float | None:
    for label in labels:
        match = re.search(
            rf"^\|\s*{re.escape(label)}\*?\s*\|\s*([0-9.]+)\s*\|",
            text,
            flags=re.MULTILINE,
        )
        if match:
            return float(match.group(1))
    return None


def timing_values(text: str) -> dict[str, float | None]:
    header = re.search(r"WNS\(ns\).*?TNS\(ns\).*?WPWS\(ns\).*?TPWS\(ns\)", text)
    if not header:
        return {"wns_ns": None, "tns_ns": None, "whs_ns": None, "ths_ns": None}
    following = text[header.end() :]
    numbers = re.search(
        r"^\s*([-+]?\d+(?:\.\d+)?)\s+([-+]?\d+(?:\.\d+)?)\s+\d+\s+\d+\s+"
        r"([-+]?\d+(?:\.\d+)?)\s+([-+]?\d+(?:\.\d+)?)",
        following,
        flags=re.MULTILINE,
    )
    if not numbers:
        return {"wns_ns": None, "tns_ns": None, "whs_ns": None, "ths_ns": None}
    values = [float(value) for value in numbers.groups()]
    return dict(zip(("wns_ns", "tns_ns", "whs_ns", "ths_ns"), values))


def main() -> int:
    utilization_path = RESULT / "utilization.rpt"
    timing_path = RESULT / "timing_summary.rpt"
    if not utilization_path.is_file() or not timing_path.is_file():
        raise SystemExit("Vivado reports are missing; synthesis did not complete")
    utilization = utilization_path.read_text(encoding="utf-8", errors="replace")
    timing = timing_path.read_text(encoding="utf-8", errors="replace")
    metrics: dict[str, Any] = {
        "scope": "post-synthesis out-of-context custom RTL; not placed, routed, or board timing",
        "part": "xc7z020clg400-1",
        "target_clock_mhz": 74.25,
        "target_period_ns": 13.468,
        "pipeline_latency_cycles": 7,
        "pipeline_latency_microseconds_at_target": 7.0 / 74.25,
        "utilization": {
            "slice_luts": table_value(utilization, ("Slice LUTs", "CLB LUTs")),
            "slice_registers": table_value(utilization, ("Slice Registers", "CLB Registers")),
            "bram_tiles": table_value(utilization, ("Block RAM Tile",)),
            "dsp_blocks": table_value(utilization, ("DSPs", "DSP48E1 only")),
        },
        "timing": timing_values(timing),
        "reports": sorted(path.name for path in RESULT.glob("*.rpt")),
    }
    (RESULT / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
