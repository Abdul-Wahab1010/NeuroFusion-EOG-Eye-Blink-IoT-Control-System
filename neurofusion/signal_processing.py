"""Signal preprocessing and filtering for EOG blink detection."""

from __future__ import annotations

import numpy as np
from scipy.signal import butter, filtfilt, medfilt, savgol_filter

from neurofusion.config import (
    FILTER_HIGH_CUT_HZ,
    FILTER_LOW_CUT_HZ,
    FILTER_ORDER,
    SMOOTHING_POLY_ORDER,
    SMOOTHING_WINDOW,
)


def preprocess_signal(signal: np.ndarray) -> np.ndarray:
    """Remove baseline offset and suppress isolated spikes."""

    values = np.asarray(signal, dtype=float)
    if values.size == 0:
        return values

    centered = values - np.nanmedian(values)
    if centered.size >= 5:
        return medfilt(centered, kernel_size=5)
    return centered


def smooth_signal(
    signal: np.ndarray,
    window_length: int = SMOOTHING_WINDOW,
    polyorder: int = SMOOTHING_POLY_ORDER,
) -> np.ndarray:
    """Smooth EOG data with a Savitzky-Golay filter before band-pass filtering."""

    values = np.asarray(signal, dtype=float)
    if values.size < 5:
        return values

    window = min(window_length, values.size if values.size % 2 == 1 else values.size - 1)
    if window <= polyorder:
        window = polyorder + 2
        if window % 2 == 0:
            window += 1

    if window > values.size or window < 5:
        return values

    return savgol_filter(values, window_length=window, polyorder=polyorder)


def bandpass_filter(
    signal: np.ndarray,
    sampling_rate_hz: float,
    low_cut_hz: float = FILTER_LOW_CUT_HZ,
    high_cut_hz: float = FILTER_HIGH_CUT_HZ,
    order: int = FILTER_ORDER,
) -> np.ndarray:
    """Apply a Butterworth band-pass filter suitable for blink-like EOG events."""

    values = np.asarray(signal, dtype=float)
    if values.size < 12 or sampling_rate_hz <= 0:
        return values

    nyquist = 0.5 * sampling_rate_hz
    adjusted_high = min(high_cut_hz, nyquist * 0.95)
    adjusted_low = max(low_cut_hz, 0.01)

    if adjusted_low >= adjusted_high:
        return values

    b_coeff, a_coeff = butter(
        order,
        [adjusted_low / nyquist, adjusted_high / nyquist],
        btype="band",
    )

    pad_length = 3 * (max(len(a_coeff), len(b_coeff)) - 1)
    if values.size <= pad_length:
        return values

    return filtfilt(b_coeff, a_coeff, values)


def normalize_signal(signal: np.ndarray) -> np.ndarray:
    """Normalize signal for stable thresholding across recording sessions."""

    values = np.asarray(signal, dtype=float)
    if values.size == 0:
        return values

    scale = np.nanstd(values)
    if not np.isfinite(scale) or scale == 0:
        return values - np.nanmean(values)

    return (values - np.nanmean(values)) / scale
