"""Application settings loaded from environment variables and the .env file."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from urllib.parse import urlparse

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Settings shared by the publisher, subscriber, API and dashboard."""

    mqtt_host: str
    mqtt_port: int
    mqtt_username: str | None
    mqtt_password: str | None
    mqtt_topic_prefix: str
    device_ids: tuple[str, ...]
    publish_interval_seconds: float
    database_path: str
    api_url: str

    def telemetry_topic(self, device_id: str) -> str:
        """Return the MQTT topic used for a device's sensor readings."""
        return f"{self.mqtt_topic_prefix}/{device_id.lower()}/telemetry"

    @property
    def telemetry_subscription(self) -> str:
        """Return the MQTT topic filter that matches every device's telemetry topic."""
        return f"{self.mqtt_topic_prefix}/+/telemetry"


def _parse_device_ids(raw_devices: str) -> tuple[str, ...]:
    """Split a comma-separated device list, dropping blanks; at least one id is required."""
    device_ids = tuple(part.strip() for part in raw_devices.split(",") if part.strip())
    if not device_ids:
        raise ValueError("DEVICE_IDS must contain at least one device id")
    return device_ids


def _parse_api_url(raw_url: str) -> str:
    """Return the API base URL without a trailing slash; it must be an http(s) URL."""
    api_url = raw_url.strip().rstrip("/")
    parsed_api_url = urlparse(api_url)
    if parsed_api_url.scheme not in ("http", "https") or not parsed_api_url.netloc:
        raise ValueError(
            f"API_URL must be an http(s) URL such as http://127.0.0.1:8000, got {api_url!r}"
        )
    return api_url


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Build Settings from the given mapping, or from .env and os.environ if none is given."""
    if env is None:
        load_dotenv()
        env = os.environ

    port = int(env.get("MQTT_PORT", "1883"))
    if not 1 <= port <= 65535:
        raise ValueError(f"MQTT_PORT must be between 1 and 65535, got {port}")
    interval = float(env.get("PUBLISH_INTERVAL_SECONDS", "2"))
    if interval <= 0:
        raise ValueError(f"PUBLISH_INTERVAL_SECONDS must be positive, got {interval}")
    device_ids = _parse_device_ids(env.get("DEVICE_IDS", "MOTOR-001"))
    database_path = env.get("DATABASE_PATH", "data/sensors.db").strip()
    if not database_path:
        raise ValueError("DATABASE_PATH must not be empty")
    api_url = _parse_api_url(env.get("API_URL", "http://127.0.0.1:8000"))

    return Settings(
        mqtt_host=env.get("MQTT_HOST", "localhost"),
        mqtt_port=port,
        mqtt_username=env.get("MQTT_USERNAME") or None,
        mqtt_password=env.get("MQTT_PASSWORD") or None,
        mqtt_topic_prefix=env.get("MQTT_TOPIC_PREFIX", "factory"),
        device_ids=device_ids,
        publish_interval_seconds=interval,
        database_path=database_path,
        api_url=api_url,
    )
