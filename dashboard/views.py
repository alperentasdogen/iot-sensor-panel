"""Turn API data into tables, charts and device states for the dashboard.

Kept free of Streamlit calls so it can be unit tested.
"""

from collections.abc import Iterable, Mapping
from datetime import datetime, timedelta, tzinfo
from enum import Enum

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dashboard.alarms import MEASUREMENTS, Alarm, Threshold, check_reading

READING_COLUMNS = ["device_id", "timestamp", *MEASUREMENTS]
STALE_AFTER = timedelta(seconds=30)


def local_time_zone() -> tzinfo:
    return datetime.now().astimezone().tzinfo


class DeviceState(Enum):
    OK = "🟢 Normal"
    ALARM = "🔴 Alarm"
    STALE = "⚪ Veri gelmiyor"


def device_state(
    reading: Mapping,
    thresholds: Mapping[str, Threshold],
    now: datetime,
    stale_after: timedelta = STALE_AFTER,
) -> DeviceState:
    """Classify a device by its latest reading.

    A device whose latest reading is older than stale_after is STALE even if
    its last values were normal: it may have lost its connection.
    """
    if now - datetime.fromisoformat(reading["timestamp"]) > stale_after:
        return DeviceState.STALE
    if check_reading(reading, thresholds):
        return DeviceState.ALARM
    return DeviceState.OK


def readings_frame(readings: Iterable[Mapping], tz: tzinfo | None = None) -> pd.DataFrame:
    """Return readings as a DataFrame sorted by time, with times in the given zone."""
    frame = pd.DataFrame(list(readings), columns=READING_COLUMNS)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True).dt.tz_convert(
        tz or local_time_zone()
    )
    return frame.sort_values(["timestamp", "device_id"], ignore_index=True)


def measurement_chart(frame: pd.DataFrame, measurement: str, threshold: Threshold) -> go.Figure:
    """Line chart of one measurement, one line per device, thresholds as dashed red lines."""
    info = MEASUREMENTS[measurement]
    figure = px.line(
        frame,
        x="timestamp",
        y=measurement,
        color="device_id",
        title=f"{info.label} ({info.unit})",
        labels={"timestamp": "Zaman", measurement: info.unit, "device_id": "Cihaz"},
    )
    for limit in (threshold.minimum, threshold.maximum):
        if limit is not None:
            figure.add_hline(
                y=limit,
                line_dash="dash",
                line_color="red",
                annotation_text=f"Eşik {limit:g}",
                annotation_position="top left",
            )
    figure.update_layout(
        height=320,
        margin={"l": 10, "r": 10, "t": 50, "b": 10},
        # Legend above the plot, so the lines get the full width.
        legend={"orientation": "h", "x": 1, "xanchor": "right", "y": 1.02, "yanchor": "bottom"},
        legend_title_text="",
    )
    # Clock time only: the window is at most 30 minutes and the default date
    # label would be in English.
    figure.update_xaxes(title_text=None, tickformat="%H:%M:%S")
    return figure


def alarm_table(alarms: Iterable[Alarm], tz: tzinfo | None = None) -> pd.DataFrame:
    """Return alarms as a table with Turkish column names, times in the given zone."""
    zone = tz or local_time_zone()
    rows = [
        {
            "Zaman": datetime.fromisoformat(alarm.timestamp).astimezone(zone),
            "Cihaz": alarm.device_id,
            "Ölçüm": MEASUREMENTS[alarm.measurement].label,
            "Değer": alarm.value,
            "Eşik": alarm.limit,
            "Açıklama": alarm.message,
        }
        for alarm in alarms
    ]
    return pd.DataFrame(rows, columns=["Zaman", "Cihaz", "Ölçüm", "Değer", "Eşik", "Açıklama"])
