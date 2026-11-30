from dataclasses import FrozenInstanceError

import pytest

from dashboard.alarms import (
    DEFAULT_THRESHOLDS,
    MEASUREMENTS,
    Alarm,
    Threshold,
    check_reading,
    find_alarms,
)


def make_reading(device_id="MOTOR-001", timestamp="2026-12-01T10:00:00Z", **values):
    reading = {
        "device_id": device_id,
        "timestamp": timestamp,
        "temperature": 50.0,
        "humidity": 50.0,
        "vibration": 3.0,
        "current": 8.0,
    }
    reading.update(values)
    return reading


def test_normal_reading_has_no_alarms():
    assert check_reading(make_reading(), DEFAULT_THRESHOLDS) == []


def test_value_above_maximum_raises_alarm():
    [alarm] = check_reading(make_reading(temperature=85.5), DEFAULT_THRESHOLDS)

    assert alarm == Alarm(
        device_id="MOTOR-001",
        timestamp="2026-12-01T10:00:00Z",
        measurement="temperature",
        value=85.5,
        limit=80.0,
        direction="above",
    )


def test_value_below_minimum_raises_alarm():
    thresholds = {"humidity": Threshold(minimum=35.0)}

    [alarm] = check_reading(make_reading(humidity=31.2), thresholds)

    assert (alarm.measurement, alarm.direction, alarm.limit) == ("humidity", "below", 35.0)


def test_values_equal_to_limits_are_normal():
    thresholds = {"current": Threshold(minimum=2.0, maximum=14.0)}

    assert check_reading(make_reading(current=14.0), thresholds) == []
    assert check_reading(make_reading(current=2.0), thresholds) == []


def test_every_measurement_outside_its_range_is_reported():
    reading = make_reading(temperature=90, humidity=70, vibration=9.5, current=15)

    alarms = check_reading(reading, DEFAULT_THRESHOLDS)

    assert [alarm.measurement for alarm in alarms] == list(MEASUREMENTS)


def test_only_measurements_with_thresholds_are_checked():
    reading = make_reading(temperature=200)

    assert check_reading(reading, {"humidity": Threshold(maximum=65)}) == []


def test_find_alarms_keeps_reading_order():
    readings = [
        make_reading(device_id="MOTOR-002", vibration=9.0),
        make_reading(device_id="MOTOR-001"),
        make_reading(device_id="MOTOR-003", current=15.0),
    ]

    alarms = find_alarms(readings, DEFAULT_THRESHOLDS)

    assert [(a.device_id, a.measurement) for a in alarms] == [
        ("MOTOR-002", "vibration"),
        ("MOTOR-003", "current"),
    ]


def test_threshold_rejects_minimum_above_maximum():
    with pytest.raises(ValueError, match="minimum"):
        Threshold(minimum=10, maximum=5)


def test_thresholds_cannot_be_modified():
    with pytest.raises(FrozenInstanceError):
        DEFAULT_THRESHOLDS["temperature"].maximum = 1


def test_default_thresholds_cover_every_measurement():
    assert set(DEFAULT_THRESHOLDS) == set(MEASUREMENTS)


@pytest.mark.parametrize(
    ("measurement", "value", "limit", "direction", "expected"),
    [
        ("temperature", 85.5, 80.0, "above", "Sıcaklık 85.5 °C > 80 °C"),
        ("humidity", 31.2, 35.0, "below", "Nem 31.2 % < 35 %"),
    ],
)
def test_alarm_message_is_readable(measurement, value, limit, direction, expected):
    alarm = Alarm("MOTOR-001", "t", measurement, value, limit, direction)

    assert alarm.message == expected
