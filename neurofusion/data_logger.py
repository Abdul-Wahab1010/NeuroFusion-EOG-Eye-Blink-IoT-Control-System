"""Detection event logging."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


EVENT_COLUMNS = ["Timestamp", "Blink Type", "MQTT Command"]


def append_detection_event(
    log_path: str | Path,
    timestamp: str,
    blink_type: str,
    mqtt_command: str,
) -> None:
    """Append one detection event to the persistent CSV log."""

    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    event = pd.DataFrame(
        [
            {
                "Timestamp": timestamp,
                "Blink Type": blink_type,
                "MQTT Command": mqtt_command,
            }
        ],
        columns=EVENT_COLUMNS,
    )
    event.to_csv(path, mode="a", header=not path.exists(), index=False)


def read_detection_log(log_path: str | Path, limit: int = 100) -> pd.DataFrame:
    """Read recent detection events for dashboard display."""

    path = Path(log_path)
    if not path.exists():
        return pd.DataFrame(columns=EVENT_COLUMNS)

    frame = pd.read_csv(path)
    if frame.empty:
        return pd.DataFrame(columns=EVENT_COLUMNS)

    return frame.reindex(columns=EVENT_COLUMNS).tail(limit).iloc[::-1].reset_index(drop=True)
