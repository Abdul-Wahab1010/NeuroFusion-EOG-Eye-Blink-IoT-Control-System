"""CSV loading helpers for prerecorded and live LabScribe exports."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class EOGData:
    """Validated EOG dataframe and the columns used by processing code."""

    frame: pd.DataFrame
    time_column: str
    signal_column: str


def read_eog_csv(
    csv_path: str | Path,
    time_column: str | None = None,
    signal_column: str | None = None,
    max_rows: int | None = None,
) -> EOGData:
    """Read an EOG CSV and coerce selected columns to numeric values.

    LabScribe exports can include extra metadata columns. The dashboard lets the
    user choose which columns represent time and voltage/amplitude.
    """

    path = Path(csv_path).expanduser()
    if not path.exists():
        raise FileNotFoundError(f"CSV file was not found: {path}")

    frame = pd.read_csv(path)
    if frame.empty:
        raise ValueError("CSV file is empty.")

    selected_time_column = time_column or _guess_time_column(frame)
    selected_signal_column = signal_column or _guess_signal_column(frame, selected_time_column)

    missing_columns = [
        column
        for column in (selected_time_column, selected_signal_column)
        if column not in frame.columns
    ]
    if missing_columns:
        raise ValueError(f"Missing column(s): {', '.join(missing_columns)}")

    clean = frame[[selected_time_column, selected_signal_column]].copy()
    clean[selected_time_column] = pd.to_numeric(clean[selected_time_column], errors="coerce")
    clean[selected_signal_column] = pd.to_numeric(clean[selected_signal_column], errors="coerce")
    clean = clean.dropna().sort_values(selected_time_column)

    if max_rows and len(clean) > max_rows:
        clean = clean.tail(max_rows)

    if clean.empty:
        raise ValueError("No numeric EOG rows were found after cleaning the CSV.")

    return EOGData(
        frame=clean.reset_index(drop=True),
        time_column=selected_time_column,
        signal_column=selected_signal_column,
    )


def list_csv_columns(csv_path: str | Path) -> list[str]:
    """Return CSV column names without forcing the user to load the full file."""

    path = Path(csv_path).expanduser()
    if not path.exists():
        return []
    try:
        return list(pd.read_csv(path, nrows=5).columns)
    except pd.errors.EmptyDataError:
        return []


def estimate_sampling_rate(frame: pd.DataFrame, time_column: str, fallback_hz: float) -> float:
    """Estimate sampling rate from the time column."""

    time_values = pd.to_numeric(frame[time_column], errors="coerce").dropna()
    if len(time_values) < 3:
        return fallback_hz

    deltas = time_values.diff().dropna()
    median_delta = float(deltas[deltas > 0].median()) if not deltas.empty else 0.0
    if median_delta <= 0:
        return fallback_hz

    return 1.0 / median_delta


def _guess_time_column(frame: pd.DataFrame) -> str:
    lower_to_original = {column.lower(): column for column in frame.columns}
    for candidate in ("time", "timestamp", "seconds", "sec", "t"):
        if candidate in lower_to_original:
            return lower_to_original[candidate]
    return frame.columns[0]


def _guess_signal_column(frame: pd.DataFrame, time_column: str) -> str:
    lower_to_original = {column.lower(): column for column in frame.columns}
    for candidate in ("eog", "signal", "voltage", "amplitude", "channel 1", "ch1"):
        if candidate in lower_to_original and lower_to_original[candidate] != time_column:
            return lower_to_original[candidate]

    numeric_candidates = [
        column
        for column in frame.columns
        if column != time_column and pd.api.types.is_numeric_dtype(frame[column])
    ]
    return numeric_candidates[0] if numeric_candidates else frame.columns[-1]
