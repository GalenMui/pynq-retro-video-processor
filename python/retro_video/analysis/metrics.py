"""Metrics that complement exact-match verification."""

from __future__ import annotations

from typing import Any

import numpy as np


def image_metrics(reference: np.ndarray, candidate: np.ndarray) -> dict[str, Any]:
    first = np.asarray(reference)
    second = np.asarray(candidate)
    if first.shape != second.shape:
        raise ValueError(f"shape mismatch: {first.shape} != {second.shape}")
    if first.ndim != 3 or first.shape[-1] != 3:
        raise ValueError("image metrics expect HxWx3 arrays")
    difference = np.abs(first.astype(np.int32) - second.astype(np.int32))
    channel_names = ("red", "green", "blue")
    return {
        "shape": list(first.shape),
        "max_absolute_error": int(difference.max(initial=0)),
        "mean_absolute_error": float(difference.mean()),
        "exact_match_percentage": float(np.mean(difference == 0) * 100.0),
        "channels": {
            name: {
                "max_absolute_error": int(difference[:, :, index].max(initial=0)),
                "mean_absolute_error": float(difference[:, :, index].mean()),
            }
            for index, name in enumerate(channel_names)
        },
    }


def fir_frequency_response(side: int, center: int, points: int = 257) -> dict[str, list[float]]:
    if points < 2:
        raise ValueError("frequency response needs at least two points")
    coefficients = np.asarray((side, center, side), dtype=np.float64) / 256.0
    omega = np.linspace(0.0, np.pi, points)
    indices = np.arange(3, dtype=np.float64)
    response = np.exp(-1j * omega[:, None] * indices[None, :]) @ coefficients
    return {
        "normalized_frequency": (omega / np.pi).tolist(),
        "magnitude": np.abs(response).tolist(),
        "phase_radians": np.angle(response).tolist(),
    }
