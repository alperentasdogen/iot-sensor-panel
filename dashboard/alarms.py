"""Alarm thresholds and checks for sensor readings.

The subscriber stores out-of-range values on purpose (they may point to a
fault), so this module is where they are turned into alarms. It has no
Streamlit dependency and can be tested on its own.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Measurement:
    label: str
    unit: str


MEASUREMENTS: dict[str, Measurement] = {
    "temperature": Measurement("Sıcaklık", "°C"),
    "humidity": Measurement("Nem", "%"),
    "vibration": Measurement("Titreşim", "mm/s"),
    "current": Measurement("Akım", "A"),
}


@dataclass(frozen=True)
class Threshold:
    """Allowed range of a measurement. A missing limit means no check on that side.

    Values equal to a limit are still normal.
    """

    minimum: float | None = None
    maximum: float | None = None

    def __post_init__(self) -> None:
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ValueError(f"minimum {self.minimum} is greater than maximum {self.maximum}")


DEFAULT_THRESHOLDS: dict[str, Threshold] = {
    "temperature": Threshold(maximum=80.0),
    "humidity": Threshold(maximum=65.0),
    "vibration": Threshold(maximum=8.0),
    "current": Threshold(maximum=14.0),
}


@dataclass(frozen=True)
class Alarm:
    device_id: str
    timestamp: str
    measurement: str
    value: float
    limit: float
    direction: Literal["above", "below"]

    @property
    def message(self) -> str:
        info = MEASUREMENTS[self.measurement]
        sign = ">" if self.direction == "above" else "<"
        return f"{info.label} {self.value:g} {info.unit} {sign} {self.limit:g} {info.unit}"


def check_reading(reading: Mapping, thresholds: Mapping[str, Threshold]) -> list[Alarm]:
    """Return one alarm for every measurement of the reading outside its threshold."""
    alarms = []
    for measurement, threshold in thresholds.items():
        value = reading[measurement]
        if threshold.maximum is not None and value > threshold.maximum:
            limit, direction = threshold.maximum, "above"
        elif threshold.minimum is not None and value < threshold.minimum:
            limit, direction = threshold.minimum, "below"
        else:
            continue
        alarms.append(
            Alarm(
                device_id=reading["device_id"],
                timestamp=reading["timestamp"],
                measurement=measurement,
                value=value,
                limit=limit,
                direction=direction,
            )
        )
    return alarms


def find_alarms(readings: Iterable[Mapping], thresholds: Mapping[str, Threshold]) -> list[Alarm]:
    """Check every reading and return all alarms, keeping the order of the readings."""
    return [alarm for reading in readings for alarm in check_reading(reading, thresholds)]
