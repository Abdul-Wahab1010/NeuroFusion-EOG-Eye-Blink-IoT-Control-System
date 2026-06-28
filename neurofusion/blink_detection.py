"""Blink peak detection and single/double blink classification."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.signal import find_peaks

from neurofusion.config import (
    DEFAULT_MIN_PEAK_DISTANCE_SECONDS,
    DEFAULT_PEAK_PROMINENCE,
    DOUBLE_BLINK_WINDOW_SECONDS,
    SINGLE_BLINK_WINDOW_SECONDS,
)


@dataclass(frozen=True)
class BlinkDetectionResult:
    classification: str
    peak_indices: np.ndarray
    peak_times: np.ndarray
    peak_values: np.ndarray
    peak_count: int
    command_device: str | None
    command_topic: str | None
    command_message: str | None


def detect_blinks(
    time_values: np.ndarray,
    filtered_signal: np.ndarray,
    sampling_rate_hz: float,
    peak_prominence: float = DEFAULT_PEAK_PROMINENCE,
    min_peak_distance_seconds: float = DEFAULT_MIN_PEAK_DISTANCE_SECONDS,
) -> BlinkDetectionResult:
    """Detect blink peaks and classify the latest blink pattern."""

    times = np.asarray(time_values, dtype=float)
    values = np.asarray(filtered_signal, dtype=float)
    if values.size == 0 or times.size != values.size:
        return _result("No Blink")

    normalized = _robust_normalize(values)
    distance_samples = max(1, int(sampling_rate_hz * min_peak_distance_seconds))
    peak_indices, _ = find_peaks(
        normalized,
        prominence=peak_prominence,
        distance=distance_samples,
    )
    if peak_indices.size == 0:
        return _result("No Blink")

    peak_times = times[peak_indices]
    peak_values = values[peak_indices]
    classification = classify_latest_pattern(peak_times, times[-1])

    device, topic, message = _command_for_classification(classification)
    return BlinkDetectionResult(
        classification=classification,
        peak_indices=peak_indices,
        peak_times=peak_times,
        peak_values=peak_values,
        peak_count=int(peak_indices.size),
        command_device=device,
        command_topic=topic,
        command_message=message,
    )


def classify_latest_pattern(peak_times: np.ndarray, current_time: float) -> str:
    """Classify recent peaks as no blink, single blink, or double blink."""

    if peak_times.size == 0:
        return "No Blink"

    latest_peak_time = peak_times[-1]
    latest_peak_is_recent = latest_peak_time >= current_time - DOUBLE_BLINK_WINDOW_SECONDS
    if peak_times.size >= 2 and latest_peak_is_recent:
        latest_peak_gap = latest_peak_time - peak_times[-2]
        if 0 <= latest_peak_gap <= DOUBLE_BLINK_WINDOW_SECONDS:
            return "Double Blink"

    if latest_peak_time >= current_time - SINGLE_BLINK_WINDOW_SECONDS:
        return "Single Blink"

    return "No Blink"


def _robust_normalize(values: np.ndarray) -> np.ndarray:
    median = np.nanmedian(values)
    mad = np.nanmedian(np.abs(values - median))
    scale = 1.4826 * mad if mad > 0 else np.nanstd(values)
    if not np.isfinite(scale) or scale == 0:
        return values - median
    return (values - median) / scale


def _command_for_classification(classification: str) -> tuple[str | None, str | None, str | None]:
    if classification == "Single Blink":
        return "Bulb", "home/bulb", "TOGGLE"
    if classification == "Double Blink":
        return "Fan", "home/fan", "TOGGLE"
    return None, None, None


def _result(classification: str) -> BlinkDetectionResult:
    return BlinkDetectionResult(
        classification=classification,
        peak_indices=np.array([], dtype=int),
        peak_times=np.array([], dtype=float),
        peak_values=np.array([], dtype=float),
        peak_count=0,
        command_device=None,
        command_topic=None,
        command_message=None,
    )
