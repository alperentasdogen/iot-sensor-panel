from datetime import UTC, datetime, timedelta, timezone

from dashboard.alarms import DEFAULT_THRESHOLDS, Alarm, Threshold
from dashboard.views import (
    DeviceState,
    alarm_table,
    device_state,
    measurement_chart,
    readings_frame,
)

ISTANBUL = timezone(timedelta(hours=3))
NOW = datetime(2026, 12, 1, 10, 0, 0, tzinfo=UTC)


def make_reading(device_id="MOTOR-001", timestamp="2026-12-01T10:00:00Z", **values):
    reading = {
        "id": 1,
        "device_id": device_id,
        "timestamp": timestamp,
        "temperature": 50.0,
        "humidity": 50.0,
        "vibration": 3.0,
        "current": 8.0,
        "received_at": timestamp,
    }
    reading.update(values)
    return reading


def test_device_with_recent_normal_reading_is_ok():
    assert device_state(make_reading(), DEFAULT_THRESHOLDS, NOW) is DeviceState.OK


def test_device_with_value_over_threshold_is_alarm():
    reading = make_reading(temperature=95.0)

    assert device_state(reading, DEFAULT_THRESHOLDS, NOW) is DeviceState.ALARM


def test_device_without_recent_reading_is_stale_even_with_alarm_values():
    reading = make_reading(timestamp="2026-12-01T09:59:29Z", temperature=95.0)

    assert device_state(reading, DEFAULT_THRESHOLDS, NOW) is DeviceState.STALE


def test_device_exactly_at_stale_limit_is_not_stale():
    reading = make_reading(timestamp="2026-12-01T09:59:30Z")

    assert device_state(reading, DEFAULT_THRESHOLDS, NOW) is DeviceState.OK


def test_readings_frame_sorts_by_time_and_converts_time_zone():
    readings = [
        make_reading(device_id="MOTOR-002", timestamp="2026-12-01T10:00:05Z"),
        make_reading(device_id="MOTOR-001", timestamp="2026-12-01T10:00:00Z"),
    ]

    frame = readings_frame(readings, tz=ISTANBUL)

    assert list(frame["device_id"]) == ["MOTOR-001", "MOTOR-002"]
    assert frame["timestamp"][0].hour == 13
    assert "id" not in frame.columns


def test_readings_frame_of_no_readings_is_empty_with_columns():
    frame = readings_frame([], tz=UTC)

    assert frame.empty
    assert list(frame.columns) == [
        "device_id",
        "timestamp",
        "temperature",
        "humidity",
        "vibration",
        "current",
    ]


def test_measurement_chart_draws_one_line_per_device_and_threshold_lines():
    readings = [
        make_reading(device_id=device, timestamp=f"2026-12-01T10:00:0{second}Z")
        for device in ("MOTOR-001", "MOTOR-002")
        for second in (0, 2)
    ]
    frame = readings_frame(readings, tz=UTC)

    figure = measurement_chart(frame, "humidity", Threshold(minimum=35.0, maximum=65.0))

    assert sorted(trace.name for trace in figure.data) == ["MOTOR-001", "MOTOR-002"]
    assert sorted(shape.y0 for shape in figure.layout.shapes) == [35.0, 65.0]
    assert figure.layout.title.text == "Nem (%)"


def test_measurement_chart_without_limits_has_no_threshold_lines():
    frame = readings_frame([make_reading()], tz=UTC)

    figure = measurement_chart(frame, "current", Threshold())

    assert figure.layout.shapes == ()


def test_alarm_table_has_turkish_columns_and_local_times():
    alarm = Alarm("MOTOR-003", "2026-12-01T10:00:00+00:00", "vibration", 9.4, 8.0, "above")

    table = alarm_table([alarm], tz=ISTANBUL)

    assert list(table.columns) == ["Zaman", "Cihaz", "Ölçüm", "Değer", "Eşik", "Açıklama"]
    row = table.iloc[0]
    assert row["Zaman"].hour == 13
    assert (row["Cihaz"], row["Ölçüm"], row["Değer"]) == ("MOTOR-003", "Titreşim", 9.4)
    assert row["Açıklama"] == "Titreşim 9.4 mm/s > 8 mm/s"


def test_alarm_table_of_no_alarms_is_empty():
    assert alarm_table([], tz=UTC).empty


def test_measurement_chart_shows_clock_time_and_legend_on_top():
    frame = readings_frame([make_reading()], tz=UTC)

    figure = measurement_chart(frame, "temperature", DEFAULT_THRESHOLDS["temperature"])

    assert figure.layout.xaxis.tickformat == "%H:%M:%S"
    assert figure.layout.legend.orientation == "h"
